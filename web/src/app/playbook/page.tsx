import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { createClient } from "@/lib/supabase/server";
import type { VideoAnalysisRow } from "@/lib/types";

export const dynamic = "force-dynamic";

function topEntries(map: Map<string, number>, limit = 10) {
  return Array.from(map.entries())
    .sort((a, b) => b[1] - a[1])
    .slice(0, limit);
}

export default async function PlaybookPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  const { data } = await supabase
    .from("video_analyses")
    .select("*")
    .order("niche_virality_score", { ascending: false })
    .order("views", { ascending: false })
    .limit(200);

  const videos = (data ?? []) as VideoAnalysisRow[];
  const cats = new Map<string, number>();
  const triggers = new Map<string, number>();
  const colors = new Map<string, number>();
  const locations = new Map<string, number>();
  const music = new Map<string, number>();
  const gaps = new Map<string, number>();

  for (const v of videos) {
    if (v.primary_category) cats.set(v.primary_category, (cats.get(v.primary_category) || 0) + 1);
    for (const hx of v.dominant_colors || []) colors.set(hx, (colors.get(hx) || 0) + 1);
    const a = (v.analysis || {}) as Record<string, Record<string, unknown>>;
    for (const tg of ((a.retention_boost || {}).triggers_found as string[] | undefined) || []) {
      triggers.set(tg, (triggers.get(tg) || 0) + 1);
    }
    for (const loc of ((a.world_consistency || {}).locations as string[] | undefined) || []) {
      locations.set(loc, (locations.get(loc) || 0) + 1);
    }
    for (const m of ((a.music_audio_animation || {}).music_genre_and_mood_by_act as string[] | undefined) || []) {
      music.set(m, (music.get(m) || 0) + 1);
    }
    for (const g of (v.analysis?.rubric_violations_and_gaps as string[] | undefined) || []) {
      gaps.set(g, (gaps.get(g) || 0) + 1);
    }
  }

  const topHooks = [...videos]
    .sort((a, b) => b.hook_score - a.hook_score || b.views - a.views)
    .slice(0, 10);

  return (
    <div className="min-h-screen">
      <Navbar email={user.email || ""} />
      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-xl font-bold text-white">Live Viral-Playbook</h1>
            <p className="text-xs text-slate-400">Automatische Muster-Auswertung aus {videos.length} analysierten Videos</p>
          </div>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="mb-3 text-sm font-semibold text-sky-400">Top-Kategorien</h2>
            <div className="space-y-2 text-sm">
              {topEntries(cats, 8).map(([k, n]) => (
                <div key={k} className="flex justify-between rounded-lg bg-slate-950/60 px-3 py-2">
                  <span>{k}</span>
                  <span className="font-bold text-sky-300">{n}x</span>
                </div>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="mb-3 text-sm font-semibold text-emerald-400">Top-Retention-Trigger</h2>
            <div className="space-y-2 text-sm">
              {topEntries(triggers, 8).map(([k, n]) => (
                <div key={k} className="flex justify-between rounded-lg bg-slate-950/60 px-3 py-2">
                  <span>{k}</span>
                  <span className="font-bold text-emerald-300">{n}x</span>
                </div>
              ))}
            </div>
          </section>
        </div>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="mb-3 text-sm font-semibold text-amber-400">Dominante Farbpaletten (HEX)</h2>
          <div className="flex flex-wrap gap-2">
            {topEntries(colors, 18).map(([hx, n]) => (
              <div key={hx} className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-950 px-2.5 py-1.5 text-xs">
                <span className="h-5 w-5 rounded border border-white/20" style={{ backgroundColor: hx }} />
                <span className="font-mono text-white">{hx}</span>
                <span className="text-slate-400">{n}x</span>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
          <h2 className="mb-3 text-sm font-semibold text-indigo-400">Staerste Hooks (0-2 Sekunden)</h2>
          <div className="space-y-2.5">
            {topHooks.map((v) => {
              const hk = ((v.analysis || {}) as Record<string, Record<string, unknown>>).hook_and_structure || {};
              return (
                <div key={v.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2 font-semibold text-white">
                    <span>{v.title}</span>
                    <span className="text-sky-300">
                      Hook {v.hook_score}/100 · {v.views.toLocaleString("de-DE")} Views
                    </span>
                  </div>
                  <div className="mt-1 text-slate-300">
                    <b>Gesprochen:</b> {String(hk.hook_0_to_2s_spoken || "-")}
                  </div>
                  <div className="mt-0.5 text-slate-400">
                    <b>Visuell:</b> {String(hk.hook_0_to_2s_visual || "-")}
                  </div>
                </div>
              );
            })}
          </div>
        </section>

        <div className="grid gap-4 md:grid-cols-2">
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-200">Haeufigste Schauplaetze</h2>
            <div className="flex flex-wrap gap-2 text-xs">
              {topEntries(locations, 14).map(([k, n]) => (
                <span key={k} className="rounded-lg bg-slate-950 px-2.5 py-1 text-slate-300">
                  {k} ({n}x)
                </span>
              ))}
            </div>
          </section>
          <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
            <h2 className="mb-3 text-sm font-semibold text-rose-400">Haeufigste 15-Bilder-Luecken</h2>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {topEntries(gaps, 8).map(([k, n]) => (
                <li key={k}>• {k} ({n}x)</li>
              ))}
            </ul>
          </section>
        </div>
      </main>
    </div>
  );
}
