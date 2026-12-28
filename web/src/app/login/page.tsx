"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Lock, Sparkles } from "lucide-react";
import { createClient } from "@/lib/supabase/client";

export default function LoginPage() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setMsg(null);
    setErr(null);
    const sb = createClient();

    if (mode === "login") {
      const { error } = await sb.auth.signInWithPassword({ email, password });
      if (error) {
        setErr(error.message);
      } else {
        router.push("/");
        router.refresh();
      }
    } else {
      const { data, error } = await sb.auth.signUp({ email, password });
      if (error) {
        setErr(error.message);
      } else if (data.session) {
        router.push("/");
        router.refresh();
      } else {
        setMsg("Konto erstellt! Bitte bestaetige deine E-Mail (oder melde dich direkt an, falls Mail-Confirm aus ist).");
      }
    }
    setLoading(false);
  }

  return (
    <main className="flex min-h-screen items-center justify-center px-4">
      <div className="w-full max-w-md rounded-2xl border border-slate-800 bg-slate-900/80 p-7 shadow-2xl">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-sky-500 to-indigo-600 text-white">
            <Sparkles className="h-6 w-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-white">TikTokAuto KI-Analyzer</h1>
            <p className="text-xs text-slate-400">Privates Cloud-Dashboard (Supabase Auth)</p>
          </div>
        </div>

        <div className="mb-5 grid grid-cols-2 gap-1 rounded-xl bg-slate-950 p-1 text-xs font-semibold">
          <button
            type="button"
            onClick={() => setMode("login")}
            className={`rounded-lg py-2 transition ${mode === "login" ? "bg-sky-500 text-white" : "text-slate-400 hover:text-white"}`}
          >
            Anmelden
          </button>
          <button
            type="button"
            onClick={() => setMode("signup")}
            className={`rounded-lg py-2 transition ${mode === "signup" ? "bg-sky-500 text-white" : "text-slate-400 hover:text-white"}`}
          >
            Erst-Registrierung
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">E-Mail</label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="name@beispiel.de"
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white outline-none focus:border-sky-500"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-slate-300">Passwort (min. 6 Zeichen)</label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5 text-sm text-white outline-none focus:border-sky-500"
            />
          </div>

          {err && <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-300">{err}</div>}
          {msg && <div className="rounded-lg border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-300">{msg}</div>}

          <button
            type="submit"
            disabled={loading}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-sky-500 py-2.5 text-sm font-semibold text-white transition hover:bg-sky-400 disabled:opacity-50"
          >
            <Lock className="h-4 w-4" />
            {loading ? "Bitte warten..." : mode === "login" ? "Einloggen" : "Owner-Konto erstellen"}
          </button>
        </form>

        <p className="mt-4 text-[11px] leading-relaxed text-slate-500">
          Sicherheit: Nur das allererste registrierte Konto wird automatisch als alleiniger Owner freigeschaltet. Weitere
          Fremd-Konten erhalten durch Row-Level Security (RLS) keinen Zugriff auf deine Daten.
        </p>
      </div>
    </main>
  );
}
