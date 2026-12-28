"""Cloud Apify & yt-dlp Collector with optional Apify direct-video fallback for datacenter reliability."""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import time
from typing import Any

import requests

from worker.media_extract import find_ytdlp

APIFY_BASE = "https://api.apify.com/v2"
TIKTOK_SCRAPER_ACTOR = "clockworks~tiktok-scraper"
YOUTUBE_SCRAPER_ACTOR = "streamers~youtube-scraper"

INDIESERSTADT_NICHE_KEYWORDS = {
    "indieserstadt",
    "in dieser stadt",
    "inthistown",
    "in this town",
    "roblox",
    "stories",
    "story",
    "animation",
}


def _apify_token() -> str:
    tok = os.environ.get("APIFY_API_TOKEN", "").strip()
    if not tok:
        raise RuntimeError("APIFY_API_TOKEN fehlt.")
    return tok


def _run_apify_actor(
    actor_id: str, run_input: dict[str, Any], *, max_cost_usd: float = 1.00, timeout_sec: int = 480
) -> list[dict[str, Any]]:
    """Start Apify actor asynchronously, poll until finished (no HTTP read timeout!), and read dataset items."""
    headers = {"Authorization": f"Bearer {_apify_token()}"}
    cap = max(0.50, min(float(max_cost_usd), 5.00))
    start_resp = requests.post(
        f"{APIFY_BASE}/acts/{actor_id}/runs",
        headers=headers,
        params={"maxTotalChargeUsd": f"{cap:.2f}", "timeout": str(min(timeout_sec, 600))},
        json=run_input,
        timeout=30,
    )
    if start_resp.status_code == 402:
        raise RuntimeError("Apify-Guthaben aufgebraucht (HTTP 402).")
    if not start_resp.ok:
        raise RuntimeError(f"Apify {actor_id} Start-Fehler HTTP {start_resp.status_code}: {start_resp.text[:300]}")

    run_data = start_resp.json().get("data") or {}
    run_id = str(run_data.get("id") or "")
    dataset_id = str(run_data.get("defaultDatasetId") or "")
    if not run_id or not dataset_id:
        raise RuntimeError(f"Apify {actor_id} lieferte keine run_id/dataset_id.")

    deadline = time.time() + timeout_sec
    status = str(run_data.get("status") or "RUNNING")
    while status in ("READY", "RUNNING") and time.time() < deadline:
        time.sleep(5.0)
        pr = requests.get(f"{APIFY_BASE}/actor-runs/{run_id}", headers=headers, timeout=20)
        if pr.ok:
            status = str((pr.json().get("data") or {}).get("status") or status)
    print(f"  Apify {actor_id} status={status} (run={run_id})", flush=True)

    # Fetch whatever items were collected (even on partial/timed-out runs)
    ir = requests.get(
        f"{APIFY_BASE}/datasets/{dataset_id}/items",
        headers=headers,
        params={"clean": "true", "format": "json"},
        timeout=60,
    )
    if not ir.ok:
        raise RuntimeError(f"Apify Dataset-Fehler HTTP {ir.status_code}: {ir.text[:300]}")
    data = ir.json()
    return data if isinstance(data, list) else []


def _niche_relevance(caption: str, hashtags: list[str]) -> tuple[int, list[str]]:
    blob = f"{caption} {' '.join(hashtags)}".lower()
    tags_lower = {h.lstrip("#").lower() for h in hashtags}
    matched: list[str] = []
    score = 0
    for kw in INDIESERSTADT_NICHE_KEYWORDS:
        if kw in tags_lower or kw in blob:
            matched.append(kw)
            if kw in ("indieserstadt", "in dieser stadt", "inthistown", "in this town"):
                score += 4
            elif kw == "roblox":
                score += 3
            else:
                score += 1
    return score, sorted(set(matched))


def _normalize_tiktok(it: dict[str, Any]) -> dict[str, Any] | None:
    vid = str(it.get("id") or "")
    url = str(it.get("webVideoUrl") or it.get("url") or "")
    if not vid and url:
        m = re.search(r"/video/(\d+)", url)
        vid = m.group(1) if m else ""
    if not vid or not url:
        return None

    am = it.get("authorMeta") if isinstance(it.get("authorMeta"), dict) else {}
    mm = it.get("musicMeta") if isinstance(it.get("musicMeta"), dict) else {}
    vm = it.get("videoMeta") if isinstance(it.get("videoMeta"), dict) else {}

    hashtags: list[str] = []
    for h in it.get("hashtags") or []:
        if isinstance(h, dict) and h.get("name"):
            hashtags.append(f"#{str(h['name']).lstrip('#')}")
        elif isinstance(h, str) and h.strip():
            hashtags.append(f"#{h.strip().lstrip('#')}")

    caption = str(it.get("text") or "")
    views = int(it.get("playCount") or 0)
    likes = int(it.get("diggCount") or 0)
    comments = int(it.get("commentCount") or 0)
    shares = int(it.get("shareCount") or 0)
    eng = round(((likes + comments + shares) / views) * 100.0, 2) if views > 0 else 0.0
    rel, matches = _niche_relevance(caption, hashtags)

    dl_url = ""
    if isinstance(it.get("mediaUrls"), list) and it["mediaUrls"]:
        dl_url = str(it["mediaUrls"][0])
    elif isinstance(vm.get("downloadAddr"), str):
        dl_url = vm["downloadAddr"]

    return {
        "platform": "tiktok",
        "video_id": vid,
        "url": url,
        "download_url": dl_url,
        "author": str(am.get("name") or am.get("nickName") or ""),
        "title": caption.splitlines()[0][:120] if caption else f"TikTok {vid}",
        "caption": caption,
        "hashtags": hashtags,
        "views": views,
        "likes": likes,
        "comments": comments,
        "shares": shares,
        "engagement_rate": eng,
        "duration_sec": float(vm.get("duration") or 0.0),
        "music_title": str(mm.get("musicName") or ""),
        "music_author": str(mm.get("musicAuthor") or ""),
        "published_at": str(it.get("createTimeISO") or ""),
        "niche_relevance": rel,
        "niche_matches": matches,
    }


def _parse_yt_dur(val: Any) -> float:
    if isinstance(val, (int, float)):
        return float(val)
    parts = [p for p in str(val or "").strip().split(":") if p.isdigit()]
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + int(parts[1])
    if len(parts) == 1:
        return float(parts[0])
    return 0.0


def _normalize_yt(it: dict[str, Any]) -> dict[str, Any] | None:
    vid = str(it.get("id") or "")
    url = str(it.get("url") or "")
    if not vid and url:
        m = re.search(r"(?:/shorts/|v=)([A-Za-z0-9_-]{8,15})", url)
        vid = m.group(1) if m else ""
    if not vid or not url:
        return None
    dur = _parse_yt_dur(it.get("duration"))
    if dur > 180 and "/shorts/" not in url:
        return None
    title = str(it.get("title") or "")
    desc = str(it.get("text") or it.get("description") or "")
    tags = sorted(set(f"#{t.lstrip('#')}" for t in re.findall(r"#([A-Za-z0-9_äöüÄÖÜß]+)", f"{title} {desc}")))
    views = int(it.get("viewCount") or 0)
    likes = int(it.get("likes") or 0)
    comments = int(it.get("commentsCount") or 0)
    eng = round(((likes + comments) / views) * 100.0, 2) if views > 0 else 0.0
    rel, matches = _niche_relevance(f"{title} {desc}", tags)
    return {
        "platform": "youtube_shorts",
        "video_id": vid,
        "url": url,
        "download_url": "",
        "author": str(it.get("channelName") or it.get("channelUsername") or ""),
        "title": title[:120],
        "caption": desc[:1000],
        "hashtags": tags,
        "views": views,
        "likes": likes,
        "comments": comments,
        "shares": 0,
        "engagement_rate": eng,
        "duration_sec": dur,
        "music_title": "",
        "music_author": "",
        "published_at": str(it.get("date") or ""),
        "niche_relevance": rel,
        "niche_matches": matches,
    }


def collect_tiktok(
    *,
    hashtags: list[str],
    profiles: list[str],
    limit: int,
    niche_filter: bool,
    max_cost_usd: float,
    download_via_apify: bool = False,
) -> list[dict[str, Any]]:
    run_input: dict[str, Any] = {
        "resultsPerPage": max(limit, 5),
        "shouldDownloadVideos": bool(download_via_apify),
        "shouldDownloadCovers": False,
    }
    if profiles:
        run_input["profiles"] = [p.lstrip("@") for p in profiles]
    else:
        clean = [t.lstrip("#").strip() for t in hashtags if t.strip() and t.lstrip("#").lower() not in {"fy", "fyp", "foryou"}]
        run_input["hashtags"] = clean or ["indieserstadt"]

    raw = _run_apify_actor(TIKTOK_SCRAPER_ACTOR, run_input, max_cost_usd=max_cost_usd)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for it in raw:
        norm = _normalize_tiktok(it)
        if not norm or norm["video_id"] in seen:
            continue
        if niche_filter and not profiles and norm["niche_relevance"] < 3:
            continue
        seen.add(norm["video_id"])
        out.append(norm)
    out.sort(key=lambda x: (x["niche_relevance"], x["views"]), reverse=True)
    return out[:limit]


def collect_youtube_shorts(
    *,
    queries: list[str],
    channels: list[str],
    limit: int,
    max_cost_usd: float,
) -> list[dict[str, Any]]:
    active_queries = [q for q in (queries or ["in dieser stadt roblox animation"]) if q.strip()]
    # Apify applies maxResultsShorts PER query/channel -> split total limit evenly so 7 queries don't scrape 210 items!
    source_count = len(channels) if channels else max(len(active_queries), 1)
    per_source = max(3, math.ceil(limit / source_count))
    run_input: dict[str, Any] = {
        "maxResults": 0,
        "maxResultsShorts": per_source,
        "maxResultStreams": 0,
    }
    if channels:
        run_input["startUrls"] = [{"url": c} for c in channels]
    else:
        run_input["searchQueries"] = active_queries
    raw = _run_apify_actor(YOUTUBE_SCRAPER_ACTOR, run_input, max_cost_usd=max_cost_usd, timeout_sec=180)
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for it in raw:
        norm = _normalize_yt(it)
        if not norm or norm["video_id"] in seen:
            continue
        seen.add(norm["video_id"])
        out.append(norm)
    out.sort(key=lambda x: (x["niche_relevance"], x["views"]), reverse=True)
    return out[:limit]


def collect_single_url(url: str) -> dict[str, Any]:
    ytdlp = find_ytdlp()
    node_bin = shutil.which("node")
    js_args = ["--js-runtimes", f"node:{node_bin}"] if node_bin else []
    proc = subprocess.run([str(ytdlp), *js_args, "--dump-json", "--no-warnings", url], capture_output=True, text=True, timeout=60)
    if proc.returncode == 0:
        for line in proc.stdout.splitlines():
            if line.strip().startswith("{"):
                info = json.loads(line)
                webpage = str(info.get("webpage_url") or url)
                platform = "tiktok" if "tiktok.com" in webpage.lower() else "youtube_shorts"
                title = str(info.get("title") or "")
                desc = str(info.get("description") or "")
                tags = sorted(set(f"#{t.lstrip('#')}" for t in re.findall(r"#([A-Za-z0-9_äöüÄÖÜß]+)", f"{title} {desc}")))
                views = int(info.get("view_count") or 0)
                likes = int(info.get("like_count") or 0)
                comments = int(info.get("comment_count") or 0)
                shares = int(info.get("repost_count") or 0)
                rel, matches = _niche_relevance(f"{title} {desc}", tags)
                return {
                    "platform": platform,
                    "video_id": str(info.get("id") or re.sub(r"[^A-Za-z0-9]", "", webpage)[-12:]),
                    "url": webpage,
                    "download_url": "",
                    "author": str(info.get("uploader") or info.get("channel") or ""),
                    "title": title[:120],
                    "caption": desc[:1000],
                    "hashtags": tags,
                    "views": views,
                    "likes": likes,
                    "comments": comments,
                    "shares": shares,
                    "engagement_rate": round(((likes + comments + shares) / views) * 100.0, 2) if views > 0 else 0.0,
                    "duration_sec": float(info.get("duration") or 0.0),
                    "music_title": str(info.get("track") or ""),
                    "music_author": str(info.get("artist") or ""),
                    "published_at": str(info.get("upload_date") or ""),
                    "niche_relevance": rel,
                    "niche_matches": matches,
                }
    platform = "tiktok" if "tiktok.com" in url.lower() else "youtube_shorts"
    vid = re.sub(r"[^A-Za-z0-9]", "", url)[-12:]
    return {"platform": platform, "video_id": vid, "url": url, "title": vid}
