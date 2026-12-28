import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

export async function POST(req: Request) {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Nicht angemeldet" }, { status: 401 });
  }

  // Verify user is an authorized owner via RLS-protected settings query
  const { data: settings, error: sErr } = await supabase
    .from("analyzer_settings")
    .select("github_repo")
    .eq("id", 1)
    .single();
  if (sErr || !settings) {
    return NextResponse.json({ error: "Kein Owner-Zugriff auf Einstellungen" }, { status: 403 });
  }

  const pat = (process.env.GITHUB_PAT || "").trim();
  const repo = (settings.github_repo || process.env.GITHUB_REPO || "").trim();
  if (!pat || !repo) {
    return NextResponse.json(
      { error: "GITHUB_PAT oder github_repo fehlt in den Vercel-Umgebungsvariablen." },
      { status: 400 }
    );
  }

  const body = (await req.json().catch(() => ({}))) as {
    single_url?: string;
    override_limit?: string;
  };

  const ghResp = await fetch(
    `https://api.github.com/repos/${repo}/actions/workflows/daily_analyze.yml/dispatches`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${pat}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        ref: "main",
        inputs: {
          single_url: String(body.single_url || "").trim(),
          override_limit: String(body.override_limit || "").trim(),
          trigger_source: "manual_web",
        },
      }),
    }
  );

  if (!ghResp.ok) {
    const errText = await ghResp.text();
    return NextResponse.json(
      { error: `GitHub Actions Fehler (${ghResp.status}): ${errText.slice(0, 260)}` },
      { status: 502 }
    );
  }

  return NextResponse.json({ ok: true, message: "Cloud-Lauf in GitHub Actions gestartet." });
}
