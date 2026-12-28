"""Multi-sheet formatted Excel (.xlsx) exporter containing every single collected & analyzed video field."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1E293B")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
SUBHEADER_FILL = PatternFill("solid", fgColor="334155")
SUBHEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
LINK_FONT = Font(name="Calibri", size=10, color="1D4ED8", underline="single")
BODY_FONT = Font(name="Calibri", size=10, color="0F172A")
ZEBRA_FILL = PatternFill("solid", fgColor="F8FAFC")
GOOD_FILL = PatternFill("solid", fgColor="DCFCE7")
WARN_FILL = PatternFill("solid", fgColor="FEF9C3")
BAD_FILL = PatternFill("solid", fgColor="FEE2E2")


def _yn(val: Any) -> str:
    return "JA" if bool(val) else "NEIN"


def _join(vals: Any, sep: str = " | ") -> str:
    if not vals:
        return ""
    if isinstance(vals, list):
        return sep.join(str(v) for v in vals if v is not None and str(v).strip())
    return str(vals)


def _contrast_text(hex_color: str) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "0F172A"
    try:
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        lum = 0.299 * r + 0.587 * g + 0.114 * b
        return "FFFFFF" if lum < 130 else "0F172A"
    except ValueError:
        return "0F172A"


def _apply_hex_swatch(cell: Any, hex_val: str) -> None:
    h = str(hex_val or "").strip().lstrip("#").upper()
    if len(h) == 6 and all(c in "0123456789ABCDEF" for c in h):
        cell.fill = PatternFill("solid", fgColor=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color=_contrast_text(h))
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _style_table_sheet(ws: Any, headers: list[str], *, wrap_cols: set[int] | None = None) -> None:
    ws.append(headers)
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}1"
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 28
    ws._wrap_cols = wrap_cols or set()  # type: ignore[attr-defined]


def _finalize_widths(ws: Any, max_col_width: int = 44) -> None:
    wrap_cols: set[int] = getattr(ws, "_wrap_cols", set())
    for col_idx in range(1, ws.max_column + 1):
        col_letter = get_column_letter(col_idx)
        best = 10
        for row_idx in range(1, min(ws.max_row + 1, 200)):
            val = ws.cell(row=row_idx, column=col_idx).value
            if val is None:
                continue
            first_line = str(val).splitlines()[0] if str(val) else ""
            best = max(best, min(len(first_line) + 3, max_col_width))
        if col_idx in wrap_cols:
            best = max(best, 32)
        ws.column_dimensions[col_letter].width = min(best, max_col_width)
    if ws.max_row >= 1 and ws.max_column >= 1:
        ws.auto_filter.ref = f"A1:{get_column_letter(ws.max_column)}{ws.max_row}"


def _score_fill(val: Any) -> PatternFill | None:
    try:
        n = int(val)
    except (TypeError, ValueError):
        return None
    if n >= 85:
        return GOOD_FILL
    if n >= 65:
        return WARN_FILL
    return BAD_FILL


def build_excel_workbook(rows: list[dict[str, Any]], playbook: dict[str, Any], out_path: Path) -> Path:
    """Create formatted 5-sheet Excel workbook with every collected & analyzed metric."""
    wb = Workbook()

    # =========================================================================
    # TAB 1: Videos_Alle_Daten (every metric, link, hashtag, score & breakdown)
    # =========================================================================
    ws1 = wb.active
    ws1.title = "Videos_Alle_Daten"
    headers1 = [
        # Basis, Links & Hashtags
        "Plattform",
        "Video_ID",
        "Kanal",
        "Titel",
        "Video_Link",
        "Veröffentlicht_am",
        "Hashtags",
        "Original_Caption",
        "Musik_Titel_Meta",
        "Musik_Autor_Meta",
        "Report_Pfad",
        "Kontaktbogen_Pfad",
        # Performance
        "Views",
        "Likes",
        "Kommentare",
        "Shares",
        "Engagement_%",
        "Nischen_Relevanz",
        # Technik, Bilder & Farben
        "Dauer_Sek",
        "Auflösung",
        "FPS",
        "Schnitte_Anzahl",
        "Schnitte_pro_Min",
        "Szenen_Timestamps",
        "Audio_Mean_dB",
        "Audio_Max_dB",
        "Dominante_Farben_HEX",
        "Farb_Sättigung",
        "Farb_Helligkeit",
        "Keyframes_Anzahl",
        # Gesamt-Scores & Kategorie
        "Virality_Score",
        "15_Bilder_Score",
        "Kategorie",
        "Sekundär_Kategorien",
        "Story_Titel_KI",
        "One_Line_Beschreibung",
        # 15-Bilder: Safety (Bild 1)
        "Safety_Score",
        "Family_Friendly",
        "Kid_Safe",
        "Advertiser_Friendly",
        "Original",
        "Emotionally_Engaging",
        "Retention_Optimiert",
        # 15-Bilder: Visual Style Lock (Bild 3)
        "Style_Lock_Score",
        "Roblox_3D",
        "Bright_Colorful",
        "Soft_Cinematic_Lighting",
        "Soft_Shadows",
        "High_Quality_Render",
        "Cartoon_Visuals",
        "Roblox_Avatars_Only",
        "VERBOT_Realistic_Humans",
        "VERBOT_Celebrity",
        "VERBOT_Live_Action",
        "VERBOT_Graphic",
        # 15-Bilder: Charaktere (Bilder 4-5)
        "Character_Score",
        "Charaktere_Anzahl",
        "Zero_Redesigns",
        "Charaktere_Liste",
        # 15-Bilder: Welt (Bild 6)
        "World_Score",
        "Eine_Roblox_Welt",
        "Continuous_Movie",
        "Schauplätze",
        "Wetter_Partikel",
        "Weitwinkel_Nutzung",
        "Textur_Detailgrad",
        "Umgebung_Details",
        # 15-Bilder: Flow Continuity (Bilder 7, 9)
        "Flow_Score",
        "Nahtlose_Übergänge",
        "Anschluss_1_2s",
        "Keine_Ortswechsel",
        "Keine_Resets",
        "Starke_End_Frames",
        # 15-Bilder: Hook & Szenenbau (Bild 10)
        "Hook_Score",
        "Hook_0_2s_Gesprochen",
        "Hook_0_2s_Visuell",
        "Hook_Typ",
        "Neugier_in_2s",
        "Kein_Langsames_Intro",
        "Frage_Was_Passiert",
        "Frage_Wie_Weiter",
        "Szenen_Geschätzt",
        "Ø_Szenendauer_Sek",
        "Passt_9x8s",
        "Untertitel_Stil",
        # 15-Bilder: Visual Storytelling & Dialog (Bilder 12-13)
        "Dialog_Score",
        "Visual_Storytelling_OK",
        "Sprache",
        "Hat_Narrator",
        "Hat_VoiceOver",
        "Nur_Charaktere_Sprechen",
        "Minimaler_Dialog",
        "Simple_American_English",
        "15_Bilder_Dialog_Konform",
        "Nische_vs_Regelwerk",
        # 15-Bilder: Retention & Payoff (Bilder 13-14)
        "Retention_Score",
        "Retention_Trigger",
        "Jede_Szene_Trigger",
        "Jede_Szene_Mini_Cliffhanger",
        "Nicht_Vorzeitig_Fertig",
        "Zufriedenstellender_Payoff",
        "Payoff_Beschreibung",
        # 15-Bilder: YouTube Optimierung (Bild 15)
        "YouTube_Opt_Score",
        "Curiosity_Gaps",
        "Emotional_Moments",
        "Unexpected_Twists",
        "Retention_Hooks",
        "Visual_Contrast",
        "Surprise_Events",
        "Rich_vs_Poor",
        "Secret_Discoveries",
        "Hidden_Opportunities",
        "Mystery_Elements",
        "Satisfying_Ending",
        "Clickability_Grund",
        # Story-Beats, Musik, SFX, Animation & Auswertung
        "Story_Setup",
        "Story_Konflikt",
        "Story_Eskalation",
        "Story_Twist",
        "Story_Ende_Payoff",
        "Farb_Licht_Stimmung",
        "Bloom_Stil",
        "Musik_nach_Akt",
        "Musikwechsel_Timestamps",
        "Musik_Energiekurve",
        "SFX_mit_Timestamps",
        "Stimme_Pacing",
        "Animation_Rig",
        "Animation_Audio_Sync",
        "Kamera_Stil",
        "Top_Stärken",
        "Regelverstöße_Lücken",
        "Verbesserungen",
        "Voll_Transkript",
        "KI_Modell",
        "Analysiert_am",
    ]
    wrap_set1 = {
        headers1.index(n) + 1
        for n in (
            "Original_Caption",
            "Hashtags",
            "One_Line_Beschreibung",
            "Hook_0_2s_Gesprochen",
            "Hook_0_2s_Visuell",
            "Umgebung_Details",
            "Nische_vs_Regelwerk",
            "Story_Setup",
            "Story_Konflikt",
            "Story_Eskalation",
            "Story_Twist",
            "Story_Ende_Payoff",
            "Musik_nach_Akt",
            "SFX_mit_Timestamps",
            "Top_Stärken",
            "Regelverstöße_Lücken",
            "Verbesserungen",
            "Voll_Transkript",
        )
    }
    score_cols1 = {
        headers1.index(n) + 1
        for n in (
            "Virality_Score",
            "15_Bilder_Score",
            "Safety_Score",
            "Style_Lock_Score",
            "Character_Score",
            "World_Score",
            "Flow_Score",
            "Hook_Score",
            "Dialog_Score",
            "Retention_Score",
            "YouTube_Opt_Score",
        )
    }
    _style_table_sheet(ws1, headers1, wrap_cols=wrap_set1)

    # =========================================================================
    # TAB 2: Szenen_Details
    # =========================================================================
    ws2 = wb.create_sheet("Szenen_Details")
    headers2 = [
        "Plattform",
        "Video_ID",
        "Kanal",
        "Titel",
        "Video_Link",
        "Szene_Nr",
        "Start_Sek",
        "Ende_Sek",
        "Dauer_Sek",
        "Visuelle_Zusammenfassung",
        "Kamera_Winkel",
        "Kamera_Bewegung",
        "Charakter_Aktionen",
        "Mimik",
        "Umgebung_Details",
        "VFX",
        "Emotion",
        "Kontinuität",
        "Mini_Cliffhanger",
        "Retention_Trigger",
        "Gesprochener_Text",
        "Musik_und_SFX",
    ]
    _style_table_sheet(ws2, headers2, wrap_cols={10, 13, 15, 19, 21, 22})

    # =========================================================================
    # TAB 3: Charaktere
    # =========================================================================
    ws3 = wb.create_sheet("Charaktere")
    headers3 = [
        "Plattform",
        "Video_ID",
        "Kanal",
        "Titel",
        "Figur_Rolle",
        "Haarstil",
        "Haarfarbe",
        "Augenfarbe",
        "Gesichtsstil",
        "Mimik_Stil",
        "Kleidungsfarben",
        "Schuhe",
        "Accessoires",
        "Körper_Proportionen",
        "Konstant",
        "Inkonsistenzen",
        "Voll_Prompt_Beschreibung",
    ]
    _style_table_sheet(ws3, headers3, wrap_cols={11, 16, 17})

    # =========================================================================
    # TAB 4: Farben_Keyframes
    # =========================================================================
    ws4 = wb.create_sheet("Farben_Keyframes")
    headers4 = [
        "Plattform",
        "Video_ID",
        "Titel",
        "Szene_Idx",
        "Start_Sek",
        "End_Frame_Sek",
        "Farbe_1",
        "Farbe_2",
        "Farbe_3",
        "Farbe_4",
        "Sättigung",
        "Helligkeit",
        "Keyframe_Pfad",
        "End_Frame_Pfad",
    ]
    _style_table_sheet(ws4, headers4)

    # Populate Tabs 1-4
    for r_idx, r in enumerate(rows, start=2):
        meta = r.get("source_meta") or {}
        media = r.get("media_metrics") or {}
        a = r.get("analysis") or {}
        cc = a.get("content_and_category") or {}
        vs = a.get("visual_style_lock") or {}
        ch = a.get("character_consistency") or {}
        wo = a.get("world_consistency") or {}
        fl = a.get("flow_continuity") or {}
        hk = a.get("hook_and_structure") or {}
        dl = a.get("visual_storytelling_and_dialogue") or {}
        rt = a.get("retention_boost") or {}
        yt = a.get("youtube_optimization") or {}
        ma = a.get("music_audio_animation") or {}
        beats = a.get("story_beats") or {}

        out_dir = Path(str(r.get("out_dir") or ""))
        report_file = str(out_dir / "report.md") if out_dir.name else ""
        cs_file = str(media.get("contact_sheet_path") or "")
        url = str(r.get("url") or meta.get("url") or "")
        res_str = f"{media.get('width', 0)}x{media.get('height', 0)}" if media.get("width") else ""
        chars_list = ch.get("characters") or []

        row_vals = [
            r.get("platform", ""),
            r.get("video_id", ""),
            r.get("author", ""),
            r.get("title", ""),
            url,
            meta.get("published_at", ""),
            " ".join(r.get("hashtags") or []),
            r.get("caption", ""),
            r.get("music_title", ""),
            meta.get("music_author", ""),
            report_file,
            cs_file,
            int(r.get("views") or 0),
            int(r.get("likes") or 0),
            int(r.get("comments") or 0),
            int(r.get("shares") or 0),
            float(r.get("engagement_rate") or 0.0),
            int(meta.get("niche_relevance") or 0),
            round(float(r.get("duration_sec") or 0.0), 2),
            res_str,
            float(media.get("fps") or 0.0),
            int(media.get("scene_cut_count") or 0),
            float(r.get("cuts_per_minute") or 0.0),
            ", ".join(f"{t}s" for t in (media.get("scene_cuts_sec") or [])[:40]),
            media.get("mean_volume_db"),
            media.get("max_volume_db"),
            ", ".join(r.get("dominant_colors") or []),
            media.get("avg_saturation"),
            media.get("avg_brightness"),
            int(media.get("keyframe_count") or 0),
            int(r.get("niche_virality_score") or 0),
            int(r.get("overall_15img_score") or 0),
            r.get("primary_category", ""),
            _join(cc.get("secondary_categories"), ", "),
            cc.get("story_title_guess", ""),
            cc.get("one_line_story_description", ""),
            int(cc.get("score") or 0),
            _yn(cc.get("family_friendly")),
            _yn(cc.get("kid_safe")),
            _yn(cc.get("advertiser_friendly")),
            _yn(cc.get("original")),
            _yn(cc.get("emotionally_engaging")),
            _yn(cc.get("watch_time_retention_optimized")),
            int(vs.get("score") or 0),
            _yn(vs.get("roblox_3d_animation")),
            _yn(vs.get("bright_colorful_environments")),
            _yn(vs.get("soft_cinematic_lighting")),
            _yn(vs.get("soft_shadows")),
            _yn(vs.get("high_quality_rendering")),
            _yn(vs.get("cartoon_visuals")),
            _yn(vs.get("roblox_avatars_only")),
            _yn(vs.get("has_realistic_humans")),
            _yn(vs.get("has_celebrity_likenesses")),
            _yn(vs.get("has_live_action_visuals")),
            _yn(vs.get("has_graphic_content")),
            int(ch.get("score") or 0),
            len(chars_list),
            _yn(ch.get("zero_redesigns_mid_story")),
            _join([c.get("name_or_role", "") for c in chars_list], ", "),
            int(wo.get("score") or 0),
            _yn(wo.get("single_roblox_world")),
            _yn(wo.get("continuous_movie_feel")),
            _join(wo.get("locations"), ", "),
            _join(wo.get("weather_and_particles"), ", "),
            wo.get("wide_shot_usage", ""),
            wo.get("texture_detail_level", ""),
            wo.get("environment_details_summary", ""),
            int(fl.get("score") or 0),
            _yn(fl.get("seamless_transitions")),
            _yn(fl.get("first_1_to_2s_visually_connect")),
            _yn(fl.get("no_sudden_location_changes")),
            _yn(fl.get("no_scene_resets")),
            _yn(fl.get("strong_final_frames_for_google_flow")),
            int(hk.get("score") or 0),
            hk.get("hook_0_to_2s_spoken", ""),
            hk.get("hook_0_to_2s_visual", ""),
            hk.get("hook_type", ""),
            _yn(hk.get("creates_curiosity_within_2s")),
            _yn(hk.get("no_slow_introduction")),
            _yn(hk.get("triggers_what_happened_question")),
            _yn(hk.get("triggers_what_next_question")),
            int(hk.get("estimated_scene_count") or 0),
            float(hk.get("average_scene_duration_sec") or 0.0),
            _yn(hk.get("matches_9x8s_structure")),
            hk.get("subtitle_style", ""),
            int(dl.get("score") or 0),
            _yn(dl.get("visual_storytelling_priority_met")),
            dl.get("language_detected", ""),
            _yn(dl.get("has_narrator")),
            _yn(dl.get("has_voice_over")),
            _yn(dl.get("only_characters_speak")),
            _yn(dl.get("dialogue_is_minimal")),
            _yn(dl.get("simple_american_english")),
            _yn(dl.get("strict_15img_dialogue_compliant")),
            dl.get("niche_vs_rubric_note", ""),
            int(rt.get("score") or 0),
            _join(rt.get("triggers_found"), ", "),
            _yn(rt.get("every_scene_has_trigger")),
            _yn(rt.get("every_scene_ends_mini_cliffhanger")),
            _yn(rt.get("never_feels_complete_early")),
            _yn(rt.get("final_scene_satisfying_payoff")),
            rt.get("payoff_summary", ""),
            int(yt.get("binge_worthy_score") or 0),
            _yn(yt.get("curiosity_gaps")),
            _yn(yt.get("emotional_moments")),
            _yn(yt.get("unexpected_twists")),
            _yn(yt.get("retention_hooks")),
            _yn(yt.get("visual_contrast")),
            _yn(yt.get("surprise_events")),
            _yn(yt.get("rich_vs_poor_contrast")),
            _yn(yt.get("secret_discoveries")),
            _yn(yt.get("hidden_opportunities")),
            _yn(yt.get("mystery_elements")),
            _yn(yt.get("satisfying_ending")),
            yt.get("clickability_reason", ""),
            beats.get("setup", ""),
            beats.get("conflict", ""),
            beats.get("escalation", ""),
            beats.get("twist", ""),
            beats.get("ending_payoff", ""),
            ma.get("color_mood_and_palette_summary", ""),
            ma.get("lighting_and_bloom_style", ""),
            _join(ma.get("music_genre_and_mood_by_act"), " -> "),
            _join(ma.get("music_shift_timestamps"), ", "),
            ma.get("music_energy_arc", ""),
            _join(ma.get("sfx_with_timestamps"), " | "),
            ma.get("voice_style_and_pacing", ""),
            ma.get("animation_style_and_rig", ""),
            ma.get("animation_sync_to_audio", ""),
            ma.get("camera_style_summary", ""),
            _join(a.get("top_strengths"), " | "),
            _join(a.get("rubric_violations_and_gaps"), " | "),
            _join(a.get("actionable_improvements"), " | "),
            a.get("full_transcript", ""),
            r.get("model_used", ""),
            r.get("analyzed_at", ""),
        ]
        ws1.append(row_vals)
        for c_idx in range(1, len(headers1) + 1):
            cell = ws1.cell(row=r_idx, column=c_idx)
            cell.font = BODY_FONT
            cell.alignment = Alignment(vertical="top", wrap_text=(c_idx in wrap_set1))
            if r_idx % 2 == 1:
                cell.fill = ZEBRA_FILL
            if c_idx in score_cols1:
                sf = _score_fill(cell.value)
                if sf:
                    cell.fill = sf
                    cell.alignment = Alignment(horizontal="center", vertical="top")
        # Clickable links
        if url.startswith("http"):
            lc = ws1.cell(row=r_idx, column=5)
            lc.hyperlink = url
            lc.font = LINK_FONT
        for link_col, path_str in ((11, report_file), (12, cs_file)):
            if path_str:
                fc = ws1.cell(row=r_idx, column=link_col)
                fc.hyperlink = Path(path_str).resolve().as_uri()
                fc.font = LINK_FONT
        # Number formats for views/likes/comments/shares
        for num_col in (13, 14, 15, 16):
            ws1.cell(row=r_idx, column=num_col).number_format = "#,##0"
        ws1.cell(row=r_idx, column=17).number_format = "0.00"
        ws1.row_dimensions[r_idx].height = 42

        # Tab 2: Scenes
        for sc in a.get("scenes") or []:
            s_start = float(sc.get("start_sec") or 0.0)
            s_end = float(sc.get("end_sec") or 0.0)
            ws2.append(
                [
                    r.get("platform", ""),
                    r.get("video_id", ""),
                    r.get("author", ""),
                    r.get("title", ""),
                    url,
                    int(sc.get("scene_number") or 0),
                    s_start,
                    s_end,
                    round(max(s_end - s_start, 0.0), 2),
                    sc.get("detailed_visual_summary", ""),
                    sc.get("camera_angle", ""),
                    sc.get("camera_movement", ""),
                    sc.get("character_actions", ""),
                    sc.get("facial_expressions", ""),
                    sc.get("environment_details", ""),
                    sc.get("visual_effects", ""),
                    sc.get("emotional_context", ""),
                    sc.get("story_continuity", ""),
                    sc.get("mini_cliffhanger", ""),
                    _join(sc.get("retention_triggers"), ", "),
                    sc.get("spoken_lines", ""),
                    sc.get("music_and_sfx", ""),
                ]
            )
            cur = ws2.max_row
            if url.startswith("http"):
                lc2 = ws2.cell(row=cur, column=5)
                lc2.hyperlink = url
                lc2.font = LINK_FONT
            for ci in range(1, len(headers2) + 1):
                c2 = ws2.cell(row=cur, column=ci)
                if ci != 5:
                    c2.font = BODY_FONT
                c2.alignment = Alignment(vertical="top", wrap_text=(ci in {10, 13, 15, 19, 21, 22}))

        # Tab 3: Characters
        for cprof in chars_list:
            ws3.append(
                [
                    r.get("platform", ""),
                    r.get("video_id", ""),
                    r.get("author", ""),
                    r.get("title", ""),
                    cprof.get("name_or_role", ""),
                    cprof.get("hair_style", ""),
                    cprof.get("hair_color", ""),
                    cprof.get("eye_color", ""),
                    cprof.get("face_style", ""),
                    cprof.get("facial_expression_style", ""),
                    cprof.get("clothing_colors", ""),
                    cprof.get("shoes", ""),
                    cprof.get("accessories", ""),
                    cprof.get("body_proportions", ""),
                    _yn(cprof.get("consistent_throughout")),
                    cprof.get("inconsistency_notes", ""),
                    cprof.get("full_appearance_prompt", ""),
                ]
            )
            cur = ws3.max_row
            for ci in range(1, len(headers3) + 1):
                c3 = ws3.cell(row=cur, column=ci)
                c3.font = BODY_FONT
                c3.alignment = Alignment(vertical="top", wrap_text=(ci in {11, 16, 17}))

        # Tab 4: Keyframes & HEX Swatches
        for kf in media.get("keyframes") or []:
            hx_list = (kf.get("colors_hex") or []) + ["", "", "", ""]
            kf_p = str(kf.get("path") or "")
            ef_p = str(kf.get("end_frame_path") or "")
            ws4.append(
                [
                    r.get("platform", ""),
                    r.get("video_id", ""),
                    r.get("title", ""),
                    int(kf.get("scene_idx") or 0),
                    float(kf.get("ts") or 0.0),
                    float(kf.get("end_ts") or 0.0),
                    hx_list[0],
                    hx_list[1],
                    hx_list[2],
                    hx_list[3],
                    kf.get("saturation"),
                    kf.get("brightness"),
                    kf_p,
                    ef_p,
                ]
            )
            cur = ws4.max_row
            for ci in (7, 8, 9, 10):
                _apply_hex_swatch(ws4.cell(row=cur, column=ci), hx_list[ci - 7])
            for ci, ps in ((13, kf_p), (14, ef_p)):
                if ps:
                    c4 = ws4.cell(row=cur, column=ci)
                    c4.hyperlink = Path(ps).resolve().as_uri()
                    c4.font = LINK_FONT

    # =========================================================================
    # TAB 5: Playbook_Übersicht
    # =========================================================================
    ws5 = wb.create_sheet("Playbook_Übersicht")
    ws5.append(["Kennzahl", "Wert", "Details"])
    for ci in (1, 2, 3):
        c = ws5.cell(row=1, column=ci)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
    ws5.freeze_panes = "A2"

    summary_rows = [
        ("Stand (UTC)", playbook.get("generated_at", ""), ""),
        ("Analysierte Videos", playbook.get("videos_analyzed", 0), ""),
        ("Ø Dauer (Sek)", playbook.get("avg_duration_sec", 0), ""),
        ("Ø Schnittfrequenz (Schnitte/Min)", playbook.get("avg_cuts_per_minute", 0), ""),
        ("Ø Nischen-Virality-Score", playbook.get("avg_niche_virality_score", 0), "0-100"),
        ("Ø 15-Bilder-Regelwerk-Score", playbook.get("avg_15img_rubric_score", 0), "0-100"),
    ]
    for sr in summary_rows:
        ws5.append(list(sr))

    def _add_section(title: str, items: list[tuple[Any, Any]], hex_col: bool = False) -> None:
        ws5.append([])
        ws5.append([title, "Häufigkeit / Score", "Notiz"])
        hdr_row = ws5.max_row
        for ci in (1, 2, 3):
            c = ws5.cell(row=hdr_row, column=ci)
            c.fill = SUBHEADER_FILL
            c.font = SUBHEADER_FONT
        for k, v in items:
            ws5.append([k, v, ""])
            if hex_col:
                _apply_hex_swatch(ws5.cell(row=ws5.max_row, column=1), str(k))

    _add_section("Top-Kategorien", playbook.get("top_categories") or [])
    _add_section("Top-Retention-Trigger", playbook.get("top_retention_triggers") or [])
    _add_section("Top-Farben (HEX)", playbook.get("top_colors_hex") or [], hex_col=True)
    _add_section("Top-Schauplätze", playbook.get("top_locations") or [])
    _add_section("Top-Musik-Stimmungen", playbook.get("top_music_moods") or [])
    _add_section("Häufigste 15-Bilder-Lücken", playbook.get("common_15img_violations") or [])

    ws5.append([])
    ws5.append(["Stärkste Hooks (Titel)", "Hook / Virality / Views", "Gesprochen & Visuell"])
    hr = ws5.max_row
    for ci in (1, 2, 3):
        c = ws5.cell(row=hr, column=ci)
        c.fill = SUBHEADER_FILL
        c.font = SUBHEADER_FONT
    for h in playbook.get("top_hooks") or []:
        ws5.append(
            [
                h.get("title", ""),
                f"Hook {h.get('hook_score', 0)} | Virality {h.get('virality_score', 0)} | Views {h.get('views', 0):,}",
                f"Gesprochen: {h.get('spoken', '')} || Visuell: {h.get('visual', '')}",
            ]
        )
        ws5.cell(row=ws5.max_row, column=3).alignment = Alignment(wrap_text=True, vertical="top")

    for ws in (ws1, ws2, ws3, ws4, ws5):
        _finalize_widths(ws)
    ws5.column_dimensions["A"].width = 36
    ws5.column_dimensions["B"].width = 34
    ws5.column_dimensions["C"].width = 72

    out_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        wb.save(out_path)
        return out_path
    except PermissionError:
        # If user currently has the .xlsx open in Excel, write timestamped fallback copy instead of failing
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        alt = out_path.with_name(f"{out_path.stem}_{ts}{out_path.suffix}")
        wb.save(alt)
        return alt
