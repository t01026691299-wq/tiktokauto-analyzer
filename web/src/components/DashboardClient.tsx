"use client";

import { useMemo, useState } from "react";
import { ExternalLink, Eye, Filter, Heart, MessageCircle, Search, Share2, X } from "lucide-react";
import type { VideoAnalysisRow } from "@/lib/types";

function scoreBadge(score: number) {
  if (score >= 88) return "bg-emerald-500/20 text-emerald-300 ring-1 ring-emerald-500/40";
  if (score >= 72) return "bg-amber-500/20 text-amber-300 ring-1 ring-amber-500/40";
  return "bg-rose-500/20 text-rose-300 ring-1 ring-rose-500/40";
}

function fmtNum(n: number) {
  return new Intl.NumberFormat("de-DE").format(n || 0);
}

export function DashboardClient({ initialVideos }: { initialVideos: VideoAnalysisRow[] }) {
  const [search, setSearch] = useState("");
  const [platform, setPlatform] = useState("all");
  const [category, setCategory] = useState("all");
  const [sortBy, setSortBy] = useState<"virality" | "rubric" | "views" | "likes" | "recent">("views");
  const [selected, setSelected] = useState<VideoAnalysisRow | null>(null);
  const [signedImg, setSignedImg] = useState<string | null>(null);

  const categories = useMemo(() => {
    const s = new Set<string>();
    initialVideos.forEach((v) => v.primary_category && s.add(v.primary_category));
    return Array.from(s).sort();
  }, [initialVideos]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return initialVideos
      .filter((v) => (platform === "all" ? true : v.platform === platform))
      .filter((v) => (category === "all" ? true : v.primary_category === category))
      .filter((v) => {
        if (!q) return true;
        const blob = `${v.title} ${v.author} ${v.caption} ${(v.hashtags || []).join(" ")} ${v.primary_category}`.toLowerCase();
        return blob.includes(q);
      })
      .sort((a, b) => {
        if (sortBy === "views") return b.views - a.views;
        if (sortBy === "likes") return b.likes - a.likes;
        if (sortBy === "rubric") return b.overall_15img_score - a.overall_15img_score;
        if (sortBy === "recent") return b.analyzed_at.localeCompare(a.analyzed_at);
        return b.niche_virality_score - a.niche_virality_score || b.views - a.views;
      });
  }, [initialVideos, search, platform, category, sortBy]);

  const kpis = useMemo(() => {
    const n = initialVideos.length || 1;
    const totalViews = initialVideos.reduce((s, v) => s + (v.views || 0), 0);
    const avgVir = (initialVideos.reduce((s, v) => s + (v.niche_virality_score || 0), 0) / n).toFixed(1);
    const avgRub = (initialVideos.reduce((s, v) => s + (v.overall_15img_score || 0), 0) / n).toFixed(1);
    const avgCpm = (initialVideos.reduce((s, v) => s + (v.cuts_per_minute || 0), 0) / n).toFixed(1);
    return { count: initialVideos.length, totalViews, avgVir, avgRub, avgCpm };
  }, [initialVideos]);

  async function openDetail(v: VideoAnalysisRow) {
    setSelected(v);
    setSignedImg(null);
    if (v.contact_sheet_path) {
      try {
        const res = await fetch(`/api/storage-url?path=${encodeURIComponent(v.contact_sheet_path)}`);
        if (res.ok) {
          const data = (await res.json()) as { url?: string };
          if (data.url) setSignedImg(data.url);
        }
      } catch {
        // optional preview
      }
    }
  }

  const selAnalysis = (selected?.analysis || {}) as Record<string, Record<string, unknown>>;
  const selScenes = Array.isArray(selected?.analysis?.scenes)
    ? (selected.analysis.scenes as Record<string, unknown>[])
    : [];
  const selChars = Array.isArray((selAnalysis.character_consistency || {}).characters)
    ? ((selAnalysis.character_consistency || {}).characters as Record<string, unknown>[])
    : [];

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-6">
      {/* KPI Strip */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Analysierte Videos</div>
          <div className="mt-1 text-2xl font-bold text-white">{kpis.count}</div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Gesamt-Views</div>
          <div className="mt-1 text-2xl font-bold text-sky-400">{fmtNum(kpis.totalViews)}</div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Ø Virality / 15-Bilder</div>
          <div className="mt-1 text-2xl font-bold text-emerald-400">
            {kpis.avgVir} <span className="text-sm font-normal text-slate-400">/ {kpis.avgRub}</span>
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="text-xs text-slate-400">Ø Schnitte / Minute</div>
          <div className="mt-1 text-2xl font-bold text-indigo-400">{kpis.avgCpm}</div>
        </div>
      </div>

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-2.5 rounded-2xl border border-slate-800 bg-slate-900/60 p-3">
        <div className="relative min-w-[200px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Suche nach Titel, Kanal, #Hashtag..."
            className="w-full rounded-xl border border-slate-700 bg-slate-950 py-2 pl-9 pr-3 text-sm text-white outline-none focus:border-sky-500"
          />
        </div>
        <div className="flex items-center gap-1.5 text-xs text-slate-400">
          <Filter className="h-3.5 w-3.5" />
          <select
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
          >
            <option value="all">Alle Plattformen</option>
            <option value="tiktok">TikTok</option>
            <option value="youtube_shorts">YouTube Shorts</option>
            <option value="local">Lokal</option>
          </select>
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
          >
            <option value="all">Alle Kategorien</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {c}
              </option>
            ))}
          </select>
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-2.5 py-2 text-xs text-white"
          >
            <option value="views">Sort: Views</option>
            <option value="likes">Sort: Likes</option>
            <option value="virality">Sort: Virality</option>
            <option value="rubric">Sort: 15-Bilder-Score</option>
            <option value="recent">Sort: Neueste</option>
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/60">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-800 bg-slate-950/70 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Video & Kanal</th>
                <th className="px-3 py-3">Performance</th>
                <th className="px-3 py-3">Scores</th>
                <th className="px-3 py-3">Kategorie & Pacing</th>
                <th className="px-3 py-3">Farben</th>
                <th className="px-3 py-3 text-right">Aktion</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-12 text-center text-slate-400">
                    Noch keine Videos in Supabase. Starte einen Lauf unter <b>Einstellungen</b> oder synchronisiere deine lokalen Videos.
                  </td>
                </tr>
              ) : (
                filtered.map((v) => (
                  <tr
                    key={v.id}
                    onClick={() => openDetail(v)}
                    className="cursor-pointer transition hover:bg-slate-800/40"
                  >
                    <td className="max-w-xs px-4 py-3">
                      <div className="flex items-center gap-2">
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] font-semibold uppercase text-sky-300">
                          {v.platform === "youtube_shorts" ? "YT Short" : v.platform}
                        </span>
                        <span className="text-xs font-medium text-slate-300">@{v.author || "unbekannt"}</span>
                      </div>
                      <div className="mt-1 line-clamp-2 font-medium text-white">{v.title || v.video_id}</div>
                      <div className="mt-1 line-clamp-1 text-[11px] text-slate-400">
                        {(v.hashtags || []).slice(0, 5).join(" ")}
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3 text-xs text-slate-300">
                      <div className="flex items-center gap-1.5 font-semibold text-white">
                        <Eye className="h-3.5 w-3.5 text-sky-400" /> {fmtNum(v.views)}
                      </div>
                      <div className="mt-1 flex items-center gap-3 text-[11px] text-slate-400">
                        <span className="flex items-center gap-1">
                          <Heart className="h-3 w-3 text-rose-400" /> {fmtNum(v.likes)}
                        </span>
                        <span className="flex items-center gap-1">
                          <MessageCircle className="h-3 w-3 text-amber-400" /> {fmtNum(v.comments)}
                        </span>
                        <span className="flex items-center gap-1">
                          <Share2 className="h-3 w-3 text-emerald-400" /> {fmtNum(v.shares)}
                        </span>
                      </div>
                    </td>
                    <td className="whitespace-nowrap px-3 py-3">
                      <div className="flex items-center gap-1.5">
                        <span className={`rounded-md px-2 py-0.5 text-xs font-bold ${scoreBadge(v.niche_virality_score)}`}>
                          V {v.niche_virality_score}
                        </span>
                        <span className={`rounded-md px-2 py-0.5 text-xs font-bold ${scoreBadge(v.overall_15img_score)}`}>
                          15B {v.overall_15img_score}
                        </span>
                      </div>
                      <div className="mt-1 text-[11px] text-slate-400">
                        Hook {v.hook_score} · Style {v.style_lock_score} · Ret {v.retention_score}
                      </div>
                    </td>
                    <td className="px-3 py-3 text-xs">
                      <div className="font-medium text-slate-200">{v.primary_category || "-"}</div>
                      <div className="mt-1 text-[11px] text-slate-400">
                        {v.duration_sec.toFixed(0)}s · {v.cuts_per_minute.toFixed(1)} Schnitte/Min · {v.language_detected || "-"}
                      </div>
                    </td>
                    <td className="px-3 py-3">
                      <div className="flex items-center gap-1">
                        {(v.dominant_colors || []).slice(0, 5).map((hx) => (
                          <span
                            key={hx}
                            title={hx}
                            className="h-5 w-5 rounded border border-white/20"
                            style={{ backgroundColor: hx }}
                          />
                        ))}
                      </div>
                    </td>
                    <td className="px-3 py-3 text-right" onClick={(e) => e.stopPropagation()}>
                      {v.url && (
                        <a
                          href={v.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs font-medium text-sky-300 hover:bg-slate-700"
                        >
                          Link <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Detail Modal */}
      {selected && (
        <div className="fixed inset-0 z-50 flex items-center justify-end bg-black/70 backdrop-blur-sm">
          <div className="h-full w-full max-w-3xl overflow-y-auto border-l border-slate-800 bg-[#0d1426] p-6 shadow-2xl">
            <div className="flex items-start justify-between gap-4 border-b border-slate-800 pb-4">
              <div>
                <div className="flex items-center gap-2 text-xs text-sky-300">
                  <span className="uppercase">{selected.platform}</span>
                  <span>·</span>
                  <span>@{selected.author}</span>
                  {selected.url && (
                    <a href={selected.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 underline">
                      Original oeffnen <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </div>
                <h2 className="mt-1 text-lg font-bold text-white">{selected.title}</h2>
                <div className="mt-2 flex flex-wrap gap-1.5 text-xs text-slate-300">
                  {(selected.hashtags || []).map((h) => (
                    <span key={h} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-sky-200">
                      {h}
                    </span>
                  ))}
                </div>
              </div>
              <button
                onClick={() => setSelected(null)}
                className="rounded-lg bg-slate-800 p-2 text-slate-300 hover:text-white"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-5 space-y-5 text-sm">
              {/* Contact Sheet */}
              {signedImg && (
                <div>
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
                    Szenen-Kontaktbogen & Farbpaletten
                  </h3>
                  <img
                    src={signedImg}
                    alt="Kontaktbogen"
                    className="w-full rounded-xl border border-slate-800"
                  />
                </div>
              )}

              {/* Score Grid */}
              <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
                {[
                  ["Virality", selected.niche_virality_score],
                  ["15-Bilder", selected.overall_15img_score],
                  ["Hook", selected.hook_score],
                  ["Style Lock", selected.style_lock_score],
                  ["Charaktere", selected.character_score],
                  ["Welt", selected.world_score],
                  ["Flow", selected.flow_score],
                  ["Dialog", selected.dialogue_score],
                  ["Retention", selected.retention_score],
                  ["YT-Opt", selected.youtube_opt_score],
                ].map(([label, val]) => (
                  <div key={String(label)} className="rounded-xl border border-slate-800 bg-slate-900/70 p-2.5 text-center">
                    <div className="text-[11px] text-slate-400">{label}</div>
                    <div className="text-base font-bold text-white">{val}</div>
                  </div>
                ))}
              </div>

              {/* Hook & Story */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-sky-400">Hook (0-2s) & Story</h3>
                <p><b>Gesprochen:</b> {String((selAnalysis.hook_and_structure || {}).hook_0_to_2s_spoken || "-")}</p>
                <p><b>Visuell:</b> {String((selAnalysis.hook_and_structure || {}).hook_0_to_2s_visual || "-")}</p>
                <p><b>Setup:</b> {String((selAnalysis.story_beats || {}).setup || "-")}</p>
                <p><b>Konflikt:</b> {String((selAnalysis.story_beats || {}).conflict || "-")}</p>
                <p><b>Twist:</b> {String((selAnalysis.story_beats || {}).twist || "-")}</p>
                <p><b>Ende/Payoff:</b> {String((selAnalysis.story_beats || {}).ending_payoff || "-")}</p>
              </div>

              {/* Music, Animation, World */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-indigo-400">Musik, SFX, Animation & Umgebung</h3>
                <p><b>Farb- & Lichtstimmung:</b> {String((selAnalysis.music_audio_animation || {}).color_mood_and_palette_summary || "-")}</p>
                <p><b>Musik:</b> {((selAnalysis.music_audio_animation || {}).music_genre_and_mood_by_act as string[] | undefined)?.join(" -> ") || "-"}</p>
                <p><b>SFX:</b> {((selAnalysis.music_audio_animation || {}).sfx_with_timestamps as string[] | undefined)?.join(" | ") || "-"}</p>
                <p><b>Animation:</b> {String((selAnalysis.music_audio_animation || {}).animation_style_and_rig || "-")}</p>
                <p><b>Umgebung:</b> {String((selAnalysis.world_consistency || {}).environment_details_summary || "-")}</p>
              </div>

              {/* Characters */}
              {selChars.length > 0 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-400">Charakter-Steckbriefe</h3>
                  {selChars.map((c, idx) => (
                    <div key={idx} className="rounded-lg bg-slate-950/70 p-2.5 text-xs">
                      <div className="font-semibold text-white">{String(c.name_or_role || "Figur")}</div>
                      <div className="mt-1 text-slate-300">{String(c.full_appearance_prompt || "")}</div>
                    </div>
                  ))}
                </div>
              )}

              {/* Scenes */}
              {selScenes.length > 0 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-amber-400">Szenen-Ablauf</h3>
                  {selScenes.map((sc, idx) => (
                    <div key={idx} className="rounded-lg bg-slate-950/70 p-2.5 text-xs space-y-1">
                      <div className="font-semibold text-white">
                        Szene {String(sc.scene_number)} ({String(sc.start_sec)}s - {String(sc.end_sec)}s) · {String(sc.camera_angle || "")}
                      </div>
                      <div className="text-slate-300">{String(sc.character_actions || "")} ({String(sc.facial_expressions || "")})</div>
                      <div className="text-slate-400">Cliffhanger: {String(sc.mini_cliffhanger || "-")}</div>
                    </div>
                  ))}
                </div>
              )}

              {/* Transcript */}
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
                <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">Voll-Transkript</h3>
                <p className="whitespace-pre-wrap text-xs leading-relaxed text-slate-300">
                  {String(selected.analysis?.full_transcript || "-")}
                </p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
