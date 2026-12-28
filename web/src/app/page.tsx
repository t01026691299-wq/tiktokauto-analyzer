import { redirect } from "next/navigation";
import { DashboardClient } from "@/components/DashboardClient";
import { Navbar } from "@/components/Navbar";
import { createClient } from "@/lib/supabase/server";
import type { VideoAnalysisRow } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const supabase = await createClient();
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (!user) redirect("/login");

  const { data } = await supabase
    .from("video_analyses")
    .select("*")
    .order("views", { ascending: false })
    .limit(200);

  return (
    <div className="min-h-screen">
      <Navbar email={user.email || ""} />
      <DashboardClient initialVideos={(data ?? []) as VideoAnalysisRow[]} />
    </div>
  );
}
