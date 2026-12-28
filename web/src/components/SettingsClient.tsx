"use client";

import { useState } from "react";
import { CheckCircle2, CloudUpload, Play, Save, Send } from "lucide-react";
import { createClient } from "@/lib/supabase/client";
import type { AnalyzerRunRow, AnalyzerSettingsRow } from "@/lib/types";

export function SettingsClient({
  initialSettings,
  initialRuns,
}: {
  initialSettings: AnalyzerSettingsRow;
  initialRuns: AnalyzerRunRow[];
}) {
  const [form, setForm] = useState<AnalyzerSettingsRow>(initialSettings);
  const [saving, setSaving] = useState(false);
  const [saveMsg, setSaveMsg] = useState<string | null>(null);
  const [triggerMsg, setTriggerMsg] = useState<string | null>(null);
  const [triggerBusy, setTriggerBusy] = useState(false);
  const [singleUrl, setSingleUrl] = useState("");
  const [overrideLimit, setOverrideLimit] = useState("");

  async function saveSettings(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setSaveMsg(null);
    const sb = createClient();
    const { error } = await sb
      .from("analyzer_settings")
      .update({
        enabled: form.enabled,
        platforms: form.platforms,
        daily_video_limit: Number(form.daily_video_limit),
        collect_limit: Number(form.collect_limit),
        workers: Number(form.workers),
        tiktok_hashtags: form.tiktok_hashtags,
        tiktok_profiles: form.tiktok_profiles,
        youtube_queries: form.youtube_queries,
        youtube_channels: form.youtube_channels,
        niche_filter_enabled: form.niche_filter_enabled,
        gemini_model: form.gemini_model,
        apify_max_cost_usd: Number(form.apify_max_cost_usd),
        apify_download_fallback: form.apify_download_fallback,
        onedrive_upload_enabled: form.onedrive_upload_enabled,
        onedrive_folder_path: form.onedrive_folder_path,
        github_repo: form.github_repo,
        updated_at: new Date().toISOString(),
      })
      .eq("id", 1);

    setSaving(false);
    setSaveMsg(error ? `Fehler: ${error.message}` : "Einstellungen gespeichert! Der naechste Cloud-Lauf nutzt sie automatisch.");
  }

  async function triggerCloudRun(urlToRun?: string) {
    setTriggerBusy(true);
    setTriggerMsg(null);
    try {
      const resp = await fetch("/api/trigger-run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          single_url: urlToRun || "",
          override_limit: urlToRun ? "" : overrideLimit,
        }),
      });
      const data = (await resp.json()) as { ok?: boolean; message?: string; error?: string };
      setTriggerMsg(resp.ok ? data.message || "Cloud-Lauf gestartet!" : `Fehler: ${data.error}`);
      if (resp.ok && urlToRun) setSingleUrl("");
    } catch (e) {
      setTriggerMsg(`Netzwerkfehler: ${String(e)}`);
    } finally {
      setTriggerBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-6">
      {/* Manual Trigger & Single URL */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
          <h2 className="text-sm font-bold text-white">Cloud-Lauf sofort starten</h2>
          <p className="mt-1 text-xs text-slate-400">
            Startet GitHub Actions direkt mit deinen gespeicherten Einstellungen (unabhaengig vom taeglichen 12-15 Uhr Cron).
          </p>
          <div className="mt-3 flex gap-2">
            <input
              type="number"
              min={1}
              max={100}
              value={overrideLimit}
              onChange={(e) => setOverrideLimit(e.target.value)}
              placeholder={`Limit (Standard: ${form.daily_video_limit})`}
              className="w-40 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <button
              type="button"
              disabled={triggerBusy}
              onClick={() => triggerCloudRun()}
              className="flex items-center gap-1.5 rounded-xl bg-sky-500 px-4 py-2 text-xs font-semibold text-white hover:bg-sky-400 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5" /> Jetzt starten
            </button>
          </div>
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
          <h2 className="text-sm font-bold text-white">Einzelnes Video sofort analysieren</h2>
          <p className="mt-1 text-xs text-slate-400">TikTok- oder YouTube-Shorts-Link einfuegen und in der Cloud auswerten.</p>
          <div className="mt-3 flex gap-2">
            <input
              type="url"
              value={singleUrl}
              onChange={(e) => setSingleUrl(e.target.value)}
              placeholder="https://www.tiktok.com/@.../video/..."
              className="flex-1 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            />
            <button
              type="button"
              disabled={triggerBusy || !singleUrl.trim()}
              onClick={() => triggerCloudRun(singleUrl)}
              className="flex items-center gap-1.5 rounded-xl bg-indigo-500 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-400 disabled:opacity-50"
            >
              <Send className="h-3.5 w-3.5" /> Pruefen
            </button>
          </div>
        </div>
      </div>

      {triggerMsg && (
        <div className="rounded-xl border border-sky-500/40 bg-sky-500/10 p-3 text-xs text-sky-200">{triggerMsg}</div>
      )}

      {/* Main Settings Form */}
      <form onSubmit={saveSettings} className="space-y-5 rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-4">
          <div>
            <h1 className="text-base font-bold text-white">Automatik- & Analyzer-Einstellungen</h1>
            <p className="text-xs text-slate-400">Zeitfenster: taeglich ca. 12:00–15:00 Uhr DE (GitHub Actions Cron)</p>
          </div>
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold">
            <input
              type="checkbox"
              checked={form.enabled}
              onChange={(e) => setForm({ ...form, enabled: e.target.checked })}
              className="h-4 w-4 accent-sky-500"
            />
            <span className={form.enabled ? "text-emerald-400" : "text-rose-400"}>
              {form.enabled ? "Taegliche Automatik AKTIV" : "Automatik PAUSIERT"}
            </span>
          </label>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Plattformen</label>
            <select
              value={form.platforms}
              onChange={(e) => setForm({ ...form, platforms: e.target.value as AnalyzerSettingsRow["platforms"] })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="tiktok">Nur TikTok</option>
              <option value="youtube">Nur YouTube Shorts</option>
              <option value="both">TikTok + YouTube Shorts</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Videos pro Tag analysieren (z. B. 20–30)</label>
            <input
              type="number"
              min={1}
              max={100}
              value={form.daily_video_limit}
              onChange={(e) => setForm({ ...form, daily_video_limit: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Sammel-Limit pro Plattform (Apify)</label>
            <input
              type="number"
              min={5}
              max={100}
              value={form.collect_limit}
              onChange={(e) => setForm({ ...form, collect_limit: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 block text-xs text-slate-300">TikTok Hashtags (kommagetrennt, ohne #)</label>
            <input
              value={form.tiktok_hashtags}
              onChange={(e) => setForm({ ...form, tiktok_hashtags: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">TikTok Profile (optional, kommagetrennt)</label>
            <input
              value={form.tiktok_profiles}
              onChange={(e) => setForm({ ...form, tiktok_profiles: e.target.value })}
              placeholder="z. B. die.letzten.1, in.dieser_stadt"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">YouTube Shorts Suchbegriffe (kommagetrennt)</label>
            <input
              value={form.youtube_queries}
              onChange={(e) => setForm({ ...form, youtube_queries: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">YouTube Kanal-URLs (optional)</label>
            <input
              value={form.youtube_channels}
              onChange={(e) => setForm({ ...form, youtube_channels: e.target.value })}
              placeholder="https://www.youtube.com/@SensBloxx/shorts"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1 block text-xs text-slate-300">Gemini Modell</label>
            <select
              value={form.gemini_model}
              onChange={(e) => setForm({ ...form, gemini_model: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            >
              <option value="gemini-3.1-flash-lite">gemini-3.1-flash-lite (schnellste)</option>
              <option value="gemini-3.5-flash-lite">gemini-3.5-flash-lite</option>
              <option value="gemini-3.5-flash">gemini-3.5-flash</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Apify Kostenlimit pro Lauf (USD)</label>
            <input
              type="number"
              step="0.10"
              min={0.5}
              max={5}
              value={form.apify_max_cost_usd}
              onChange={(e) => setForm({ ...form, apify_max_cost_usd: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Parallele Worker (1–5)</label>
            <input
              type="number"
              min={1}
              max={5}
              value={form.workers}
              onChange={(e) => setForm({ ...form, workers: Number(e.target.value) })}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
          </div>
        </div>

        <div className="grid gap-4 rounded-xl border border-slate-800 bg-slate-950/60 p-4 sm:grid-cols-2">
          <div>
            <label className="mb-1 flex items-center gap-1.5 text-xs font-semibold text-slate-200">
              <CloudUpload className="h-4 w-4 text-sky-400" /> OneDrive Zielordner (Cloud-Upload ohne PC)
            </label>
            <input
              value={form.onedrive_folder_path}
              onChange={(e) => setForm({ ...form, onedrive_folder_path: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-semibold text-slate-200">GitHub Repo (owner/repo)</label>
            <input
              value={form.github_repo}
              onChange={(e) => setForm({ ...form, github_repo: e.target.value })}
              className="w-full rounded-xl border border-slate-700 bg-slate-900 px-3 py-2 text-sm text-white"
            />
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.onedrive_upload_enabled}
              onChange={(e) => setForm({ ...form, onedrive_upload_enabled: e.target.checked })}
              className="h-4 w-4 accent-sky-500"
            />
            Excel & Playbook automatisch in OneDrive hochladen
          </label>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.apify_download_fallback}
              onChange={(e) => setForm({ ...form, apify_download_fallback: e.target.checked })}
              className="h-4 w-4 accent-sky-500"
            />
            Apify Video-Download-Fallback aktivieren (Cloud-Stabilitaet)
          </label>
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={form.niche_filter_enabled}
              onChange={(e) => setForm({ ...form, niche_filter_enabled: e.target.checked })}
              className="h-4 w-4 accent-sky-500"
            />
            Nischen-Filter aktiv (#indieserstadt / Roblox-Relevanz)
          </label>
        </div>

        {saveMsg && (
          <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-300">
            <CheckCircle2 className="h-4 w-4" /> {saveMsg}
          </div>
        )}

        <button
          type="submit"
          disabled={saving}
          className="flex items-center gap-2 rounded-xl bg-emerald-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
        >
          <Save className="h-4 w-4" /> {saving ? "Speichere..." : "Einstellungen speichern"}
        </button>
      </form>

      {/* Recent Runs */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5">
        <h2 className="mb-3 text-sm font-bold text-white">Letzte Cloud-Laeufe</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Start</th>
                <th className="py-2 pr-3">Ausloeser</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Gesammelt / Analysiert / Skip / Fehler</th>
                <th className="py-2">OneDrive</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {initialRuns.length === 0 ? (
                <tr>
                  <td colSpan={5} className="py-6 text-center text-slate-500">
                    Noch keine Cloud-Laeufe protokolliert.
                  </td>
                </tr>
              ) : (
                initialRuns.map((run) => (
                  <tr key={run.id}>
                    <td className="py-2 pr-3 text-slate-300">{new Date(run.started_at).toLocaleString("de-DE")}</td>
                    <td className="py-2 pr-3 text-slate-400">{run.trigger_source}</td>
                    <td className="py-2 pr-3 font-semibold text-white">{run.status}</td>
                    <td className="py-2 pr-3 text-slate-300">
                      {run.collected_count} / <b className="text-emerald-400">{run.analyzed_count}</b> / {run.skipped_count} /{" "}
                      <span className="text-rose-400">{run.failed_count}</span>
                    </td>
                    <td className="py-2">{run.onedrive_synced ? "JA" : "NEIN"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
