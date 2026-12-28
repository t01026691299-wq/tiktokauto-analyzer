"""Lightweight Supabase PostgREST + Storage client for the Cloud Worker (server-side service_role only)."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SupabaseAdminClient:
    def __init__(self, url: str | None = None, service_key: str | None = None) -> None:
        self.url = (url or os.environ.get("SUPABASE_URL", "")).strip().rstrip("/")
        self.key = (
            service_key
            or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")
            or os.environ.get("SUPABASE_SECRET_KEY", "")
        ).strip()
        if not self.url or not self.key:
            raise RuntimeError("SUPABASE_URL und SUPABASE_SERVICE_ROLE_KEY müssen gesetzt sein.")
        self.rest_url = f"{self.url}/rest/v1"
        self.storage_url = f"{self.url}/storage/v1"

    def _auth_headers(self) -> dict[str, str]:
        # New opaque sb_secret_ keys MUST use apikey header only (passing them as Bearer JWT triggers 401).
        # Legacy JWT service_role keys (eyJ...) work with both apikey and Authorization: Bearer.
        h = {"apikey": self.key}
        if not self.key.startswith("sb_"):
            h["Authorization"] = f"Bearer {self.key}"
        return h

    def _headers(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        h = {
            **self._auth_headers(),
            "Content-Type": "application/json",
        }
        if extra:
            h.update(extra)
        return h

    def get_settings(self) -> dict[str, Any]:
        r = requests.get(
            f"{self.rest_url}/analyzer_settings",
            headers=self._headers(),
            params={"id": "eq.1", "select": "*"},
            timeout=20,
        )
        r.raise_for_status()
        rows = r.json()
        if rows:
            return rows[0]
        return {
            "enabled": True,
            "platforms": "tiktok",
            "daily_video_limit": 25,
            "collect_limit": 30,
            "workers": 3,
            "tiktok_hashtags": "indieserstadt",
            "tiktok_profiles": "",
            "youtube_queries": "in dieser stadt roblox animation,in this town roblox story",
            "youtube_channels": "",
            "niche_filter_enabled": True,
            "gemini_model": "gemini-3.1-flash-lite",
            "apify_max_cost_usd": 1.00,
            "apify_download_fallback": True,
            "onedrive_upload_enabled": True,
            "onedrive_folder_path": "/Tiktokauto-analyzer",
        }

    def get_analyzed_keys(self) -> set[tuple[str, str]]:
        keys: set[tuple[str, str]] = set()
        offset = 0
        page = 1000
        while True:
            r = requests.get(
                f"{self.rest_url}/video_analyses",
                headers=self._headers({"Range": f"{offset}-{offset + page - 1}"}),
                params={"select": "platform,video_id"},
                timeout=20,
            )
            r.raise_for_status()
            rows = r.json()
            for row in rows:
                keys.add((str(row.get("platform") or ""), str(row.get("video_id") or "")))
            if len(rows) < page:
                break
            offset += page
        return keys

    def list_all_videos(self) -> list[dict[str, Any]]:
        all_rows: list[dict[str, Any]] = []
        offset = 0
        page = 500
        while True:
            r = requests.get(
                f"{self.rest_url}/video_analyses",
                headers=self._headers({"Range": f"{offset}-{offset + page - 1}"}),
                params={"select": "*", "order": "niche_virality_score.desc,views.desc,id.desc"},
                timeout=30,
            )
            r.raise_for_status()
            rows = r.json()
            all_rows.extend(rows)
            if len(rows) < page:
                break
            offset += page
        return all_rows

    def upload_contact_sheet(self, local_path: Path, storage_path: str) -> str:
        if not local_path.is_file():
            return ""
        clean_path = storage_path.lstrip("/")
        r = requests.post(
            f"{self.storage_url}/object/analyzer-media/{clean_path}",
            headers={
                **self._auth_headers(),
                "Content-Type": "image/png",
                "x-upsert": "true",
            },
            data=local_path.read_bytes(),
            timeout=45,
        )
        r.raise_for_status()
        return clean_path

    def upsert_video(
        self,
        *,
        meta: dict[str, Any],
        media: dict[str, Any],
        analysis: dict[str, Any],
        model_used: str,
        contact_sheet_storage_path: str = "",
    ) -> dict[str, Any]:
        cc = analysis.get("content_and_category") or {}
        vs = analysis.get("visual_style_lock") or {}
        ch = analysis.get("character_consistency") or {}
        wo = analysis.get("world_consistency") or {}
        fl = analysis.get("flow_continuity") or {}
        hk = analysis.get("hook_and_structure") or {}
        dl = analysis.get("visual_storytelling_and_dialogue") or {}
        rt = analysis.get("retention_boost") or {}
        yt = analysis.get("youtube_optimization") or {}

        views = int(meta.get("views") or 0)
        likes = int(meta.get("likes") or 0)
        comments = int(meta.get("comments") or 0)
        shares = int(meta.get("shares") or 0)
        eng = float(meta.get("engagement_rate") or 0.0)
        if eng == 0.0 and views > 0:
            eng = round(((likes + comments + shares) / views) * 100.0, 2)

        # Strip ephemeral local disk paths from cloud media_metrics payload
        clean_media = {k: v for k, v in media.items() if k not in ("video_path", "contact_sheet_path")}
        if isinstance(clean_media.get("keyframes"), list):
            clean_media["keyframes"] = [
                {
                    "scene_idx": kf.get("scene_idx"),
                    "ts": kf.get("ts"),
                    "end_ts": kf.get("end_ts"),
                    "colors_hex": kf.get("colors_hex") or [],
                    "saturation": kf.get("saturation"),
                    "brightness": kf.get("brightness"),
                }
                for kf in clean_media["keyframes"]
            ]

        payload = {
            "platform": str(meta.get("platform") or "local"),
            "video_id": str(meta.get("video_id") or "unknown"),
            "url": str(meta.get("url") or ""),
            "author": str(meta.get("author") or ""),
            "title": str(meta.get("title") or cc.get("story_title_guess") or "")[:300],
            "caption": str(meta.get("caption") or "")[:2000],
            "hashtags": meta.get("hashtags") or [],
            "views": views,
            "likes": likes,
            "comments": comments,
            "shares": shares,
            "engagement_rate": eng,
            "duration_sec": float(media.get("duration_sec") or meta.get("duration_sec") or 0.0),
            "music_title": str(meta.get("music_title") or ""),
            "primary_category": str(cc.get("primary_category") or ""),
            "language_detected": str(dl.get("language_detected") or ""),
            "has_narrator": bool(dl.get("has_narrator") or dl.get("has_voice_over")),
            "cuts_per_minute": float(media.get("cuts_per_minute") or 0.0),
            "dominant_colors": media.get("dominant_colors_hex") or [],
            "overall_15img_score": max(0, min(100, int(analysis.get("overall_15img_rubric_score") or 0))),
            "niche_virality_score": max(0, min(100, int(analysis.get("niche_virality_score") or 0))),
            "hook_score": max(0, min(100, int(hk.get("score") or 0))),
            "style_lock_score": max(0, min(100, int(vs.get("score") or 0))),
            "character_score": max(0, min(100, int(ch.get("score") or 0))),
            "world_score": max(0, min(100, int(wo.get("score") or 0))),
            "flow_score": max(0, min(100, int(fl.get("score") or 0))),
            "dialogue_score": max(0, min(100, int(dl.get("score") or 0))),
            "retention_score": max(0, min(100, int(rt.get("score") or 0))),
            "youtube_opt_score": max(0, min(100, int(yt.get("binge_worthy_score") or 0))),
            "model_used": model_used,
            "contact_sheet_path": contact_sheet_storage_path,
            "source_meta": meta,
            "media_metrics": clean_media,
            "analysis": analysis,
            "analyzed_at": _utc_now(),
        }
        r = requests.post(
            f"{self.rest_url}/video_analyses",
            headers=self._headers({"Prefer": "resolution=merge-duplicates,return=representation"}),
            params={"on_conflict": "platform,video_id"},
            json=payload,
            timeout=30,
        )
        r.raise_for_status()
        rows = r.json()
        return rows[0] if rows else payload

    def start_run(self, trigger_source: str = "schedule") -> int:
        r = requests.post(
            f"{self.rest_url}/analyzer_runs",
            headers=self._headers({"Prefer": "return=representation"}),
            json={"trigger_source": trigger_source, "status": "running", "started_at": _utc_now()},
            timeout=20,
        )
        r.raise_for_status()
        rows = r.json()
        return int(rows[0]["id"]) if rows else 0

    def finish_run(
        self,
        run_id: int,
        *,
        status: str,
        collected_count: int = 0,
        analyzed_count: int = 0,
        skipped_count: int = 0,
        failed_count: int = 0,
        onedrive_synced: bool = False,
        log_summary: str = "",
    ) -> None:
        if not run_id:
            return
        requests.patch(
            f"{self.rest_url}/analyzer_runs",
            headers=self._headers(),
            params={"id": f"eq.{run_id}"},
            json={
                "status": status,
                "collected_count": collected_count,
                "analyzed_count": analyzed_count,
                "skipped_count": skipped_count,
                "failed_count": failed_count,
                "onedrive_synced": onedrive_synced,
                "log_summary": log_summary[:4000],
                "finished_at": _utc_now(),
            },
            timeout=20,
        ).raise_for_status()
