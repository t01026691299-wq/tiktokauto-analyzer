"""Main Cloud Worker entrypoint (GitHub Actions daily cron & manual web dispatch)."""

from __future__ import annotations

import json
import os
import re
import tempfile
import threading
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from worker.collect import collect_single_url, collect_tiktok, collect_youtube_shorts
from worker.excel_export import build_excel_workbook
from worker.gemini_analyze import analyze_video_with_gemini
from worker.media_extract import download_video, extract_media_metrics
from worker.onedrive_sync import is_onedrive_configured, upload_file_to_onedrive
from worker.report_md import write_summary_and_playbook_md, write_video_files
from worker.supabase_client import SupabaseAdminClient

load_dotenv()

_SYNC_LOCK = threading.Lock()


def _build_playbook(rows: list[dict[str, Any]]) -> dict[str, Any]:
    cat_counts: Counter[str] = Counter()
    color_counts: Counter[str] = Counter()
    trigger_counts: Counter[str] = Counter()
    locations: Counter[str] = Counter()
    music_moods: Counter[str] = Counter()
    violations: Counter[str] = Counter()
    top_hooks: list[dict[str, Any]] = []
    durs, cpms, vscores, rscores = [], [], [], []

    for r in rows:
        a = r.get("analysis") or {}
        if r.get("primary_category"):
            cat_counts[r["primary_category"]] += 1
        for hx in r.get("dominant_colors") or []:
            color_counts[hx] += 1
        for tg in (a.get("retention_boost") or {}).get("triggers_found") or []:
            trigger_counts[tg] += 1
        hk = a.get("hook_and_structure") or {}
        if hk.get("hook_0_to_2s_spoken") or hk.get("hook_0_to_2s_visual"):
            top_hooks.append(
                {
                    "title": r.get("title", ""),
                    "views": int(r.get("views") or 0),
                    "virality_score": int(r.get("niche_virality_score") or 0),
                    "hook_score": int(r.get("hook_score") or 0),
                    "spoken": hk.get("hook_0_to_2s_spoken", ""),
                    "visual": hk.get("hook_0_to_2s_visual", ""),
                }
            )
        for m in (a.get("music_audio_animation") or {}).get("music_genre_and_mood_by_act") or []:
            music_moods[m] += 1
        for loc in (a.get("world_consistency") or {}).get("locations") or []:
            locations[loc] += 1
        for v in a.get("rubric_violations_and_gaps") or []:
            violations[v] += 1
        if r.get("duration_sec"):
            durs.append(float(r["duration_sec"]))
        if r.get("cuts_per_minute"):
            cpms.append(float(r["cuts_per_minute"]))
        vscores.append(int(r.get("niche_virality_score") or 0))
        rscores.append(int(r.get("overall_15img_score") or 0))

    top_hooks.sort(key=lambda x: (x["hook_score"], x["virality_score"], x["views"]), reverse=True)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "videos_analyzed": len(rows),
        "avg_duration_sec": round(sum(durs) / max(len(durs), 1), 1),
        "avg_cuts_per_minute": round(sum(cpms) / max(len(cpms), 1), 1),
        "avg_niche_virality_score": round(sum(vscores) / max(len(vscores), 1), 1),
        "avg_15img_rubric_score": round(sum(rscores) / max(len(rscores), 1), 1),
        "top_categories": cat_counts.most_common(6),
        "top_hooks": top_hooks[:12],
        "top_retention_triggers": trigger_counts.most_common(8),
        "top_colors_hex": color_counts.most_common(12),
        "top_locations": locations.most_common(10),
        "top_music_moods": music_moods.most_common(10),
        "common_15img_violations": violations.most_common(10),
    }


def _export_and_sync_onedrive(sb: SupabaseAdminClient, work_dir: Path, folder_path: str) -> bool:
    rows = sb.list_all_videos()
    if not rows:
        return False
    playbook = _build_playbook(rows)
    xlsx_path = build_excel_workbook(rows, playbook, work_dir / "alle_videos_analyse.xlsx")
    pb_json_path = work_dir / "playbook.json"
    pb_json_path.write_text(json.dumps(playbook, ensure_ascii=False, indent=2), encoding="utf-8")
    summary_md, playbook_md = write_summary_and_playbook_md(rows, playbook, work_dir)

    if not is_onedrive_configured():
        print("OneDrive-Secrets noch nicht konfiguriert — Cloud-Upload übersprungen.", flush=True)
        return False

    upload_file_to_onedrive(xlsx_path, remote_folder=folder_path, remote_name="alle_videos_analyse.xlsx")
    upload_file_to_onedrive(pb_json_path, remote_folder=folder_path, remote_name="playbook.json")
    upload_file_to_onedrive(summary_md, remote_folder=folder_path, remote_name="summary.md")
    upload_file_to_onedrive(playbook_md, remote_folder=folder_path, remote_name="playbook.md")
    print(f"OneDrive-Sync OK -> {folder_path}/alle_videos_analyse.xlsx + summary.md + playbook.md ({len(rows)} Videos)", flush=True)
    return True


def main() -> int:
    sb = SupabaseAdminClient()
    trigger_source = os.environ.get("TRIGGER_SOURCE", "schedule").strip() or "schedule"
    single_url = os.environ.get("SINGLE_URL", "").strip()
    override_limit_raw = os.environ.get("OVERRIDE_LIMIT", "").strip()

    settings = sb.get_settings()
    if trigger_source == "schedule" and not settings.get("enabled", True):
        run_id = sb.start_run(trigger_source)
        sb.finish_run(run_id, status="skipped_disabled", log_summary="Automatik ist in den Einstellungen deaktiviert.")
        print("Automatik ist deaktiviert — Lauf beendet.", flush=True)
        return 0

    run_id = sb.start_run(trigger_source)
    collected_count = 0
    analyzed_count = 0
    skipped_count = 0
    failed_count = 0
    onedrive_ok = False
    logs: list[str] = []

    try:
        with tempfile.TemporaryDirectory(prefix="tiktok_cloud_") as tmp:
            work_dir = Path(tmp)
            items: list[dict[str, Any]] = []

            if single_url:
                print(f"Einzel-URL Modus: {single_url}", flush=True)
                items = [collect_single_url(single_url)]
            else:
                platforms = str(settings.get("platforms") or "tiktok")
                collect_limit = int(settings.get("collect_limit") or 30)
                if override_limit_raw.isdigit():
                    # Keep manual small test runs super fast
                    collect_limit = min(collect_limit, max(int(override_limit_raw) * 4, 10))
                max_cost = float(settings.get("apify_max_cost_usd") or 1.00)
                niche_filter = bool(settings.get("niche_filter_enabled", True))
                dl_fallback = bool(settings.get("apify_download_fallback", True))

                if platforms in ("tiktok", "both"):
                    tags = [t.strip() for t in str(settings.get("tiktok_hashtags") or "indieserstadt").split(",") if t.strip()]
                    profs = [p.strip() for p in str(settings.get("tiktok_profiles") or "").split(",") if p.strip()]
                    print(f"Apify TikTok: tags={tags}, profiles={profs}, limit={collect_limit}, dl_fallback={dl_fallback}", flush=True)
                    try:
                        tt = collect_tiktok(
                            hashtags=tags,
                            profiles=profs,
                            limit=collect_limit,
                            niche_filter=niche_filter,
                            max_cost_usd=max_cost,
                            download_via_apify=False,
                        )
                        items.extend(tt)
                        logs.append(f"TikTok gesammelt: {len(tt)}")
                    except Exception as te:
                        print(f"TikTok Apify Fehler (weiter mit Rest): {te}", flush=True)
                        logs.append(f"TikTok Apify Fehler: {str(te)[:180]}")

                if platforms in ("youtube", "both"):
                    qs = [q.strip() for q in str(settings.get("youtube_queries") or "").split(",") if q.strip()]
                    chs = [c.strip() for c in str(settings.get("youtube_channels") or "").split(",") if c.strip()]
                    print(f"Apify YouTube Shorts: queries={qs}, limit={collect_limit}", flush=True)
                    try:
                        yt = collect_youtube_shorts(queries=qs, channels=chs, limit=collect_limit, max_cost_usd=max_cost)
                        items.extend(yt)
                        logs.append(f"YouTube Shorts gesammelt: {len(yt)}")
                    except Exception as ye:
                        print(f"YouTube Apify Fehler (weiter mit Rest): {ye}", flush=True)
                        logs.append(f"YouTube Apify Fehler: {str(ye)[:180]}")

            collected_count = len(items)
            done_keys = set() if single_url else sb.get_analyzed_keys()
            pending = [
                it for it in items if (str(it.get("platform") or ""), str(it.get("video_id") or "")) not in done_keys
            ]
            skipped_count = len(items) - len(pending)

            daily_limit = int(override_limit_raw) if override_limit_raw.isdigit() else int(settings.get("daily_video_limit") or 25)
            targets = pending[: max(1, daily_limit)]
            workers = max(1, min(int(settings.get("workers") or 3), 4))
            preferred_model = str(settings.get("gemini_model") or "gemini-3.1-flash-lite")

            print(
                f"Gesammelt={collected_count} | Auto-Skip={skipped_count} | Starte={len(targets)} ({workers} Worker, Modell={preferred_model})",
                flush=True,
            )

            def _process_one(idx: int, item: dict[str, Any]) -> str:
                if idx <= workers:
                    time.sleep((idx - 1) * 0.8)
                t0 = time.time()
                plat = str(item.get("platform") or "tiktok")
                vid = str(item.get("video_id") or f"v{idx}")
                safe = re.sub(r"[^A-Za-z0-9_-]", "_", f"{plat}_{vid}")[:80]
                vdir = work_dir / safe
                vdir.mkdir(parents=True, exist_ok=True)
                mp4 = download_video(
                    url=str(item.get("url") or ""),
                    platform=plat,
                    video_id=vid,
                    download_url=str(item.get("download_url") or ""),
                    dest_dir=work_dir / "dl",
                )
                media = extract_media_metrics(mp4, vdir)
                analysis, model_used = analyze_video_with_gemini(
                    video_path=mp4,
                    out_dir=vdir,
                    source_meta=item,
                    media_metrics=media,
                    preferred_model=preferred_model,
                )
                storage_path = ""
                cs_local = Path(str(media.get("contact_sheet_path") or ""))
                if cs_local.is_file():
                    try:
                        storage_path = sb.upload_contact_sheet(cs_local, f"contact_sheets/{safe}.png")
                    except Exception as se:
                        print(f"  [{idx}] Contact-Sheet Storage Hinweis: {se}", flush=True)

                # Also mirror per-video folder (report.md, analysis.json, contact_sheet.png) straight into OneDrive/videos/<id>/
                if settings.get("onedrive_upload_enabled", True) and is_onedrive_configured():
                    try:
                        md_p, js_p = write_video_files(
                            out_dir=vdir, meta=item, media=media, analysis=analysis, model_used=model_used
                        )
                        od_root = str(settings.get("onedrive_folder_path") or "/Tiktokauto-analyzer").rstrip("/")
                        od_video_dir = f"{od_root}/videos/{safe}"
                        upload_file_to_onedrive(md_p, remote_folder=od_video_dir, remote_name="report.md")
                        upload_file_to_onedrive(js_p, remote_folder=od_video_dir, remote_name="analysis.json")
                        if cs_local.is_file():
                            upload_file_to_onedrive(cs_local, remote_folder=od_video_dir, remote_name="contact_sheet.png")
                    except Exception as ode:
                        print(f"  [{idx}] OneDrive Video-Ordner Hinweis: {ode}", flush=True)

                with _SYNC_LOCK:
                    sb.upsert_video(
                        meta=item,
                        media=media,
                        analysis=analysis,
                        model_used=model_used,
                        contact_sheet_storage_path=storage_path,
                    )
                el = round(time.time() - t0, 1)
                msg = f"[{idx}/{len(targets)}] OK {el}s {safe} V={analysis['niche_virality_score']} R={analysis['overall_15img_rubric_score']} ({model_used})"
                print(msg, flush=True)
                return msg

            with ThreadPoolExecutor(max_workers=workers) as pool:
                futs = {pool.submit(_process_one, i, it): i for i, it in enumerate(targets, start=1)}
                for fut in as_completed(futs):
                    i = futs[fut]
                    try:
                        logs.append(fut.result())
                        analyzed_count += 1
                    except Exception as exc:
                        failed_count += 1
                        err_line = f"[{i}/{len(targets)}] FEHLER: {str(exc)[:180]}"
                        print(err_line, flush=True)
                        logs.append(err_line)

            if settings.get("onedrive_upload_enabled", True):
                try:
                    onedrive_ok = _export_and_sync_onedrive(
                        sb, work_dir, str(settings.get("onedrive_folder_path") or "/Tiktokauto-analyzer")
                    )
                except Exception as oe:
                    logs.append(f"OneDrive Fehler: {oe}")
                    print(f"OneDrive Fehler: {oe}", flush=True)

        sb.finish_run(
            run_id,
            status="completed",
            collected_count=collected_count,
            analyzed_count=analyzed_count,
            skipped_count=skipped_count,
            failed_count=failed_count,
            onedrive_synced=onedrive_ok,
            log_summary="\n".join(logs[-40:]),
        )
        print(f"CLOUD_RUN_DONE analyzed={analyzed_count} skipped={skipped_count} failed={failed_count} onedrive={onedrive_ok}", flush=True)
        return 0
    except Exception as exc:
        sb.finish_run(
            run_id,
            status="failed",
            collected_count=collected_count,
            analyzed_count=analyzed_count,
            skipped_count=skipped_count,
            failed_count=failed_count,
            onedrive_synced=onedrive_ok,
            log_summary=f"FATAL: {exc}\n" + "\n".join(logs[-25:]),
        )
        raise


if __name__ == "__main__":
    raise SystemExit(main())
