"""Markdown report builders (per-video report.md, summary.md, playbook.md) for Cloud -> OneDrive sync."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _yn(v: Any) -> str:
    return "JA" if bool(v) else "NEIN"


def write_video_files(
    *,
    out_dir: Path,
    meta: dict[str, Any],
    media: dict[str, Any],
    analysis: dict[str, Any],
    model_used: str,
) -> tuple[Path, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "analysis.json"
    json_path.write_text(
        json.dumps(
            {
                "analyzed_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "model_used": model_used,
                "source_meta": meta,
                "media_metrics": media,
                "analysis": analysis,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    cc = analysis.get("content_and_category") or {}
    vs = analysis.get("visual_style_lock") or {}
    ch = analysis.get("character_consistency") or {}
    wo = analysis.get("world_consistency") or {}
    fl = analysis.get("flow_continuity") or {}
    hk = analysis.get("hook_and_structure") or {}
    dl = analysis.get("visual_storytelling_and_dialogue") or {}
    rt = analysis.get("retention_boost") or {}
    yt = analysis.get("youtube_optimization") or {}
    ma = analysis.get("music_audio_animation") or {}
    beats = analysis.get("story_beats") or {}

    title = meta.get("title") or cc.get("story_title_guess") or meta.get("video_id") or "Video"
    colors = media.get("dominant_colors_hex") or []
    lines = [
        f"# Video-Auswertung: {title}",
        "",
        f"- **Plattform:** `{meta.get('platform', '')}` | **Kanal:** `{meta.get('author', '-')}` | **Modell:** `{model_used}`",
        f"- **URL:** {meta.get('url') or '-'}",
        f"- **Performance:** Views `{int(meta.get('views') or 0):,}` | Likes `{int(meta.get('likes') or 0):,}` | Comments `{int(meta.get('comments') or 0):,}` | Shares `{int(meta.get('shares') or 0):,}` | Engagement `{meta.get('engagement_rate', 0)}%`",
        f"- **Technik:** Dauer `{media.get('duration_sec', 0)}s` | Schnitte `{media.get('scene_cut_count', 0)}` (`{media.get('cuts_per_minute', 0)}/Min`) | Farben `{', '.join(colors)}`",
        f"- **Hashtags:** `{' '.join(meta.get('hashtags') or [])}`",
        "",
        "## Gesamtbewertung",
        f"- **Nischen-Virality:** **{analysis.get('niche_virality_score', 0)} / 100** | **15-Bilder-Regelwerk:** **{analysis.get('overall_15img_rubric_score', 0)} / 100**",
        f"- **Kategorie:** `{cc.get('primary_category', '-')}` | **One-Liner:** {cc.get('one_line_story_description', '')}",
        f"- **Scores:** Safety `{cc.get('score', 0)}` | Style `{vs.get('score', 0)}` | Charaktere `{ch.get('score', 0)}` | Welt `{wo.get('score', 0)}` | Flow `{fl.get('score', 0)}` | Hook `{hk.get('score', 0)}` | Dialog `{dl.get('score', 0)}` | Retention `{rt.get('score', 0)}` | YT-Opt `{yt.get('binge_worthy_score', 0)}`",
        "",
        "## Hook & Story",
        f"- **Hook (0-2s gesprochen):** {hk.get('hook_0_to_2s_spoken', '')}",
        f"- **Hook (0-2s visuell):** {hk.get('hook_0_to_2s_visual', '')}",
        f"- **Setup:** {beats.get('setup', '')}",
        f"- **Konflikt:** {beats.get('conflict', '')}",
        f"- **Twist:** {beats.get('twist', '')}",
        f"- **Payoff:** {beats.get('ending_payoff', '')}",
        "",
        "## Musik, SFX, Animation & Umgebung",
        f"- **Farben/Licht:** {ma.get('color_mood_and_palette_summary', '')} | {ma.get('lighting_and_bloom_style', '')}",
        f"- **Musik:** {' -> '.join(ma.get('music_genre_and_mood_by_act') or [])}",
        f"- **SFX:** {', '.join(ma.get('sfx_with_timestamps') or [])}",
        f"- **Animation:** {ma.get('animation_style_and_rig', '')}",
        f"- **Umgebung:** {wo.get('environment_details_summary', '')}",
        f"- **Dialog-Regel:** Sprache `{dl.get('language_detected', '-')}`, Narrator `{_yn(dl.get('has_narrator'))}`, 15-Bilder-Konform `{_yn(dl.get('strict_15img_dialogue_compliant'))}`",
        "",
        "## Voll-Transkript",
        f"> {analysis.get('full_transcript', '')}",
        "",
        "![Contact Sheet](contact_sheet.png)",
        "",
    ]
    md_path = out_dir / "report.md"
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path, json_path


def write_summary_and_playbook_md(rows: list[dict[str, Any]], playbook: dict[str, Any], out_dir: Path) -> tuple[Path, Path]:
    sum_lines = [
        "# Analysierte Videos — Gesamtuebersicht",
        "",
        f"Stand: `{datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}` | Gesamt: **{len(rows)} Videos**",
        "",
        "| # | Plattform | Kanal | Titel | Views | Dauer | Schnitte/Min | Kategorie | Virality | 15-Bilder | Hook | Farben |",
        "|---:|---|---|---|---:|---:|---:|---|---:|---:|---:|---|",
    ]
    for idx, r in enumerate(rows, start=1):
        cols = " ".join((r.get("dominant_colors") or [])[:3])
        ttl = str(r.get("title") or "").replace("|", "/")[:42]
        sum_lines.append(
            f"| {idx} | {r.get('platform')} | {r.get('author')} | {ttl} | {int(r.get('views') or 0):,} | "
            f"{float(r.get('duration_sec') or 0):.1f}s | {float(r.get('cuts_per_minute') or 0):.1f} | "
            f"{r.get('primary_category', '')} | **{r.get('niche_virality_score', 0)}** | **{r.get('overall_15img_score', 0)}** | "
            f"{r.get('hook_score', 0)} | `{cols}` |"
        )
    summary_path = out_dir / "summary.md"
    summary_path.write_text("\n".join(sum_lines) + "\n", encoding="utf-8")

    pb_lines = [
        "# Viral-Playbook (Cloud-Auswertung)",
        "",
        f"- **Analysierte Videos:** `{playbook.get('videos_analyzed', 0)}`",
        f"- **Ø Dauer:** `{playbook.get('avg_duration_sec', 0)}s` | **Ø Schnittfrequenz:** `{playbook.get('avg_cuts_per_minute', 0)} Schnitte/Min`",
        f"- **Ø Nischen-Virality:** `{playbook.get('avg_niche_virality_score', 0)}/100` | **Ø 15-Bilder-Score:** `{playbook.get('avg_15img_rubric_score', 0)}/100`",
        "",
        "## Top-Kategorien",
        *[f"- {k}: `{v}x`" for k, v in playbook.get("top_categories") or []],
        "",
        "## Staerkste Hooks (0-2s)",
        *[
            f"- **{h.get('title', '')}** (Hook `{h.get('hook_score', 0)}`, Views `{int(h.get('views') or 0):,}`)\n"
            f"  - Gesprochen: *{h.get('spoken', '')}*\n"
            f"  - Visuell: {h.get('visual', '')}"
            for h in playbook.get("top_hooks") or []
        ],
        "",
        "## Haeufigste Retention-Trigger",
        *[f"- {k}: `{v}x`" for k, v in playbook.get("top_retention_triggers") or []],
        "",
        "## Dominante Farbpaletten (HEX)",
        f"- `{', '.join(k for k, _ in playbook.get('top_colors_hex') or [])}`",
        "",
    ]
    playbook_path = out_dir / "playbook.md"
    playbook_path.write_text("\n".join(pb_lines) + "\n", encoding="utf-8")
    return summary_path, playbook_path
