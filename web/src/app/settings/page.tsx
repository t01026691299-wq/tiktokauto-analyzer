import { redirect } from "next/navigation";
import { Navbar } from "@/components/Navbar";
import { SettingsClient } from "@/components/SettingsClient";
import { createClient } from "@/lib/supabase/server";
import type { AnalyzerRunRow, AnalyzerSettingsRow } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function SettingsPage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  const [{ data: settingsData }, { data: runsData }] = await Promise.all([
    supabase.from("analyzer_settings").select("*").eq("id", 1).single(),
    supabase.from("analyzer_runs").select("*").order("started_at", { ascending: false }).limit(20),
  ]);

  const fallback: AnalyzerSettingsRow = {
    id: 1,
    enabled: true,
    schedule_window_label: "12:00-15:00 MEZ",
    platforms: "tiktok",
    daily_video_limit: 25,
    collect_limit: 30,
    workers: 3,
    tiktok_hashtags: "indieserstadt",
    tiktok_profiles: "",
    youtube_queries: "in dieser stadt roblox animation,in this town roblox story",
    youtube_channels: "",
    niche_filter_enabled: true,
    gemini_model: "gemini-3.1-flash-lite",
    apify_max_cost_usd: 1.0,
    apify_download_fallback: true,
    onedrive_upload_enabled: true,
    onedrive_folder_path: "/Tiktokauto-analyzer",
    github_repo: "t01026691299-wq/tiktokauto-analyzer",
    updated_at: new Date().toISOString(),
  };

  return (
    <div className="min-h-screen">
      <Navbar email={user.email || ""} />
      <SettingsClient
        initialSettings={(settingsData as AnalyzerSettingsRow | null) || fallback}
        initialRuns={(runsData ?? []) as AnalyzerRunRow[]}
      />
    </div>
  );
}
