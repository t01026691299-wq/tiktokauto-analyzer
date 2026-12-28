export interface VideoAnalysisRow {
  id: number;
  platform: string;
  video_id: string;
  url: string;
  author: string;
  title: string;
  caption: string;
  hashtags: string[];
  views: number;
  likes: number;
  comments: number;
  shares: number;
  engagement_rate: number;
  duration_sec: number;
  music_title: string;
  primary_category: string;
  language_detected: string;
  has_narrator: boolean;
  cuts_per_minute: number;
  dominant_colors: string[];
  overall_15img_score: number;
  niche_virality_score: number;
  hook_score: number;
  style_lock_score: number;
  character_score: number;
  world_score: number;
  flow_score: number;
  dialogue_score: number;
  retention_score: number;
  youtube_opt_score: number;
  model_used: string;
  contact_sheet_path: string;
  source_meta: Record<string, unknown>;
  media_metrics: Record<string, unknown>;
  analysis: Record<string, unknown>;
  analyzed_at: string;
}

export interface AnalyzerSettingsRow {
  id: number;
  enabled: boolean;
  schedule_window_label: string;
  platforms: "tiktok" | "youtube" | "both";
  daily_video_limit: number;
  collect_limit: number;
  workers: number;
  tiktok_hashtags: string;
  tiktok_profiles: string;
  youtube_queries: string;
  youtube_channels: string;
  niche_filter_enabled: boolean;
  gemini_model: string;
  apify_max_cost_usd: number;
  apify_download_fallback: boolean;
  onedrive_upload_enabled: boolean;
  onedrive_folder_path: string;
  github_repo: string;
  updated_at: string;
}

export interface AnalyzerRunRow {
  id: number;
  trigger_source: string;
  status: string;
  collected_count: number;
  analyzed_count: number;
  skipped_count: number;
  failed_count: number;
  onedrive_synced: boolean;
  log_summary: string;
  started_at: string;
  finished_at: string | null;
}
