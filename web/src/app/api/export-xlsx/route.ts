import { NextResponse } from "next/server";
import ExcelJS from "exceljs";
import { createClient } from "@/lib/supabase/server";
import type { VideoAnalysisRow } from "@/lib/types";

const yn = (v: unknown) => (v ? "JA" : "NEIN");
const joinArr = (v: unknown, sep = " | ") => (Array.isArray(v) ? v.filter(Boolean).join(sep) : String(v ?? ""));

export async function GET() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Nicht angemeldet" }, { status: 401 });
  }

  const { data, error } = await supabase
    .from("video_analyses")
    .select("*")
    .order("niche_virality_score", { ascending: false })
    .order("views", { ascending: false });

  if (error) {
    return NextResponse.json({ error: error.message }, { status: 500 });
  }

  const rows = (data ?? []) as VideoAnalysisRow[];
  const wb = new ExcelJS.Workbook();

  // Sheet 1: Videos_Alle_Daten
  const ws1 = wb.addWorksheet("Videos_Alle_Daten", { views: [{ state: "frozen", ySplit: 1 }] });
  ws1.columns = [
    { header: "Plattform", key: "platform", width: 15 },
    { header: "Video_ID", key: "video_id", width: 22 },
    { header: "Kanal", key: "author", width: 20 },
    { header: "Titel", key: "title", width: 38 },
    { header: "Video_Link", key: "url", width: 42 },
    { header: "Hashtags", key: "hashtags", width: 34 },
    { header: "Original_Caption", key: "caption", width: 42 },
    { header: "Musik_Titel", key: "music_title", width: 24 },
    { header: "Views", key: "views", width: 13 },
    { header: "Likes", key: "likes", width: 12 },
    { header: "Kommentare", key: "comments", width: 12 },
    { header: "Shares", key: "shares", width: 12 },
    { header: "Engagement_%", key: "engagement_rate", width: 14 },
    { header: "Dauer_Sek", key: "duration_sec", width: 12 },
    { header: "Schnitte/Min", key: "cuts_per_minute", width: 14 },
    { header: "Dominante_Farben_HEX", key: "colors", width: 32 },
    { header: "Virality_Score", key: "virality", width: 14 },
    { header: "15_Bilder_Score", key: "rubric", width: 15 },
    { header: "Kategorie", key: "category", width: 26 },
    { header: "Sprache", key: "lang", width: 10 },
    { header: "Narrator", key: "narrator", width: 10 },
    { header: "Hook_Score", key: "hook_score", width: 12 },
    { header: "Style_Lock_Score", key: "style_lock_score", width: 16 },
    { header: "Character_Score", key: "character_score", width: 15 },
    { header: "World_Score", key: "world_score", width: 13 },
    { header: "Flow_Score", key: "flow_score", width: 12 },
    { header: "Dialog_Score", key: "dialogue_score", width: 13 },
    { header: "Retention_Score", key: "retention_score", width: 15 },
    { header: "YouTube_Opt_Score", key: "youtube_opt_score", width: 17 },
    { header: "Hook_0_2s_Gesprochen", key: "hook_spoken", width: 38 },
    { header: "Hook_0_2s_Visuell", key: "hook_visual", width: 38 },
    { header: "Retention_Trigger", key: "triggers", width: 32 },
    { header: "Musik_nach_Akt", key: "music_acts", width: 38 },
    { header: "SFX_Timestamps", key: "sfx", width: 38 },
    { header: "Animation_Rig", key: "anim", width: 32 },
    { header: "Schauplaetze", key: "locations", width: 32 },
    { header: "Top_Staerken", key: "strengths", width: 42 },
    { header: "Regelverstoesse", key: "gaps", width: 42 },
    { header: "Verbesserungen", key: "improvements", width: 42 },
    { header: "Voll_Transkript", key: "transcript", width: 55 },
    { header: "KI_Modell", key: "model", width: 22 },
    { header: "Analysiert_am", key: "analyzed_at", width: 22 },
  ];

  // Sheet 2: Szenen_Details
  const ws2 = wb.addWorksheet("Szenen_Details", { views: [{ state: "frozen", ySplit: 1 }] });
  ws2.columns = [
    { header: "Plattform", key: "platform", width: 15 },
    { header: "Video_ID", key: "video_id", width: 22 },
    { header: "Kanal", key: "author", width: 20 },
    { header: "Szene_Nr", key: "scene_number", width: 10 },
    { header: "Start_Sek", key: "start_sec", width: 10 },
    { header: "Ende_Sek", key: "end_sec", width: 10 },
    { header: "Zusammenfassung", key: "summary", width: 40 },
    { header: "Kamera", key: "camera", width: 26 },
    { header: "Aktionen_Mimik", key: "actions", width: 36 },
    { header: "Umgebung_VFX", key: "env", width: 36 },
    { header: "Mini_Cliffhanger", key: "cliffhanger", width: 32 },
    { header: "Trigger", key: "triggers", width: 26 },
    { header: "Text", key: "spoken", width: 36 },
    { header: "Musik_SFX", key: "audio", width: 32 },
  ];

  // Sheet 3: Charaktere
  const ws3 = wb.addWorksheet("Charaktere", { views: [{ state: "frozen", ySplit: 1 }] });
  ws3.columns = [
    { header: "Plattform", key: "platform", width: 15 },
    { header: "Video_ID", key: "video_id", width: 22 },
    { header: "Kanal", key: "author", width: 20 },
    { header: "Figur", key: "name", width: 22 },
    { header: "Haar_Augen_Gesicht", key: "face", width: 32 },
    { header: "Kleidung_Schuhe_Accessoires", key: "outfit", width: 36 },
    { header: "Konstant", key: "consistent", width: 10 },
    { header: "Voll_Prompt_Beschreibung", key: "prompt", width: 58 },
  ];

  for (const r of rows) {
    const a = (r.analysis || {}) as Record<string, Record<string, unknown>>;
    const hk = a.hook_and_structure || {};
    const rt = a.retention_boost || {};
    const ma = a.music_audio_animation || {};
    const wo = a.world_consistency || {};
    const ch = a.character_consistency || {};

    const added = ws1.addRow({
      platform: r.platform,
      video_id: r.video_id,
      author: r.author,
      title: r.title,
      url: r.url ? { text: r.url, hyperlink: r.url } : "",
      hashtags: joinArr(r.hashtags, " "),
      caption: r.caption,
      music_title: r.music_title,
      views: r.views,
      likes: r.likes,
      comments: r.comments,
      shares: r.shares,
      engagement_rate: r.engagement_rate,
      duration_sec: r.duration_sec,
      cuts_per_minute: r.cuts_per_minute,
      colors: joinArr(r.dominant_colors, ", "),
      virality: r.niche_virality_score,
      rubric: r.overall_15img_score,
      category: r.primary_category,
      lang: r.language_detected,
      narrator: yn(r.has_narrator),
      hook_score: r.hook_score,
      style_lock_score: r.style_lock_score,
      character_score: r.character_score,
      world_score: r.world_score,
      flow_score: r.flow_score,
      dialogue_score: r.dialogue_score,
      retention_score: r.retention_score,
      youtube_opt_score: r.youtube_opt_score,
      hook_spoken: String(hk.hook_0_to_2s_spoken ?? ""),
      hook_visual: String(hk.hook_0_to_2s_visual ?? ""),
      triggers: joinArr(rt.triggers_found, ", "),
      music_acts: joinArr(ma.music_genre_and_mood_by_act, " -> "),
      sfx: joinArr(ma.sfx_with_timestamps, " | "),
      anim: String(ma.animation_style_and_rig ?? ""),
      locations: joinArr(wo.locations, ", "),
      strengths: joinArr(r.analysis?.top_strengths, " | "),
      gaps: joinArr(r.analysis?.rubric_violations_and_gaps, " | "),
      improvements: joinArr(r.analysis?.actionable_improvements, " | "),
      transcript: String(r.analysis?.full_transcript ?? ""),
      model: r.model_used,
      analyzed_at: r.analyzed_at,
    });
    added.height = 34;

    const scenes = Array.isArray(r.analysis?.scenes) ? (r.analysis.scenes as Record<string, unknown>[]) : [];
    for (const sc of scenes) {
      ws2.addRow({
        platform: r.platform,
        video_id: r.video_id,
        author: r.author,
        scene_number: sc.scene_number,
        start_sec: sc.start_sec,
        end_sec: sc.end_sec,
        summary: sc.detailed_visual_summary,
        camera: `${sc.camera_angle ?? ""} / ${sc.camera_movement ?? ""}`,
        actions: `${sc.character_actions ?? ""} (${sc.facial_expressions ?? ""})`,
        env: `${sc.environment_details ?? ""} | ${sc.visual_effects ?? ""}`,
        cliffhanger: sc.mini_cliffhanger,
        triggers: joinArr(sc.retention_triggers, ", "),
        spoken: sc.spoken_lines,
        audio: sc.music_and_sfx,
      });
    }

    const chars = Array.isArray(ch.characters) ? (ch.characters as Record<string, unknown>[]) : [];
    for (const c of chars) {
      ws3.addRow({
        platform: r.platform,
        video_id: r.video_id,
        author: r.author,
        name: c.name_or_role,
        face: `${c.hair_style ?? ""}, ${c.hair_color ?? ""}, ${c.eye_color ?? ""}, ${c.face_style ?? ""}`,
        outfit: `${c.clothing_colors ?? ""} | ${c.shoes ?? ""} | ${c.accessories ?? ""}`,
        consistent: yn(c.consistent_throughout),
        prompt: c.full_appearance_prompt,
      });
    }
  }

  for (const ws of [ws1, ws2, ws3]) {
    const hdr = ws.getRow(1);
    hdr.font = { bold: true, color: { argb: "FFFFFFFF" } };
    hdr.fill = { type: "pattern", pattern: "solid", fgColor: { argb: "FF1E293B" } };
    hdr.height = 26;
    ws.autoFilter = {
      from: { row: 1, column: 1 },
      to: { row: ws.rowCount, column: ws.columnCount },
    };
  }

  const buffer = await wb.xlsx.writeBuffer();
  return new NextResponse(Buffer.from(buffer), {
    status: 200,
    headers: {
      "Content-Type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
      "Content-Disposition": 'attachment; filename="alle_videos_analyse.xlsx"',
    },
  });
}
