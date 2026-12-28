import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "TikTokAuto KI-Analyzer",
  description: "Online-Dashboard fuer TikTok & YouTube Shorts Auswertung nach 15-Bilder-Regelwerk",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="de" className="dark">
      <body className="min-h-screen bg-[#0b1020] text-slate-100 antialiased">{children}</body>
    </html>
  );
}
