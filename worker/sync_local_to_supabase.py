"""One-command sync of all existing local SQLite analyzed videos + contact sheets into Supabase."""

from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path

from dotenv import load_dotenv

from worker.supabase_client import SupabaseAdminClient

load_dotenv(Path(r"C:\TikTokAuto\.env"))


def main() -> int:
    db_path = Path(os.environ.get("ANALYZER_DATA_DIR", r"C:\Users\donut\OneDrive\Tiktokauto-analyzer")) / "analyzer.db"
    if not db_path.is_file():
        raise FileNotFoundError(f"Lokale DB nicht gefunden: {db_path}")

    sb = SupabaseAdminClient()
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT * FROM video_analyses ORDER BY id ASC").fetchall()
    conn.close()

    print(f"Synchronisiere {len(rows)} lokale Videos nach Supabase...", flush=True)
    ok = 0
    for r in rows:
        meta = json.loads(r["source_meta_json"] or "{}")
        media = json.loads(r["media_metrics_json"] or "{}")
        analysis = json.loads(r["analysis_json"] or "{}")
        plat = str(r["platform"])
        vid = str(r["video_id"])
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", f"{plat}_{vid}")[:80]

        storage_path = ""
        cs_path = Path(str(media.get("contact_sheet_path") or ""))
        if cs_path.is_file():
            try:
                storage_path = sb.upload_contact_sheet(cs_path, f"contact_sheets/{safe}.png")
            except Exception as exc:
                print(f"  [Storage-Hinweis {safe}] {exc}", flush=True)

        sb.upsert_video(
            meta=meta,
            media=media,
            analysis=analysis,
            model_used=str(r["model_used"] or ""),
            contact_sheet_storage_path=storage_path,
        )
        ok += 1
        print(f"  [{ok}/{len(rows)}] synced {safe} (views={r['views']:,}, storage={bool(storage_path)})", flush=True)

    print(f"SYNC_LOCAL_DONE count={ok}/{len(rows)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
