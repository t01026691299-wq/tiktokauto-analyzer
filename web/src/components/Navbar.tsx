"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { BarChart3, BookOpen, Download, LogOut, Settings, Sparkles } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export function Navbar({ email }: { email: string }) {
  const pathname = usePathname();
  const router = useRouter();

  async function handleLogout() {
    const sb = createClient();
    await sb.auth.signOut();
    router.push("/login");
    router.refresh();
  }

  const navItems = [
    { href: "/", label: "Videos", icon: BarChart3 },
    { href: "/playbook", label: "Playbook", icon: BookOpen },
    { href: "/settings", label: "Einstellungen", icon: Settings },
  ];

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#0b1020]/90 backdrop-blur">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 text-white shadow-lg shadow-sky-500/20">
            <Sparkles className="h-5 w-5" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-white">TikTokAuto KI-Analyzer</div>
            <div className="text-[11px] text-slate-400">15-Bilder-Regelwerk · Cloud & OneDrive</div>
          </div>
        </div>

        <nav className="flex items-center gap-1.5">
          {navItems.map((item) => {
            const active = pathname === item.href;
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                  active
                    ? "bg-sky-500/20 text-sky-300 ring-1 ring-sky-500/40"
                    : "text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <Icon className="h-4 w-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
          <a
            href="/api/export-xlsx"
            className="flex items-center gap-1.5 rounded-lg bg-emerald-600/20 px-3 py-1.5 text-sm font-medium text-emerald-300 ring-1 ring-emerald-500/30 transition hover:bg-emerald-600/30"
          >
            <Download className="h-4 w-4" />
            <span className="hidden sm:inline">Excel</span>
          </a>
        </nav>

        <div className="flex items-center gap-2">
          <span className="hidden text-xs text-slate-400 md:inline">{email}</span>
          <button
            onClick={handleLogout}
            className="flex items-center gap-1.5 rounded-lg border border-slate-700/80 bg-slate-900/70 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:border-slate-600 hover:text-white"
            title="Abmelden"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span className="hidden sm:inline">Logout</span>
          </button>
        </div>
      </div>
    </header>
  );
}
