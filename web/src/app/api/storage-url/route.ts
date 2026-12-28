import { NextResponse } from "next/server";
import { createClient } from "@/lib/supabase/server";

export async function GET(req: Request) {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) {
    return NextResponse.json({ error: "Nicht angemeldet" }, { status: 401 });
  }

  const { searchParams } = new URL(req.url);
  const path = (searchParams.get("path") || "").trim().replace(/^\/+/, "");
  if (!path || path.includes("..")) {
    return NextResponse.json({ error: "Ungueltiger Pfad" }, { status: 400 });
  }

  const { data, error } = await supabase.storage.from("analyzer-media").createSignedUrl(path, 900);
  if (error || !data?.signedUrl) {
    return NextResponse.json({ error: error?.message || "Nicht gefunden" }, { status: 404 });
  }
  return NextResponse.json({ url: data.signedUrl });
}
