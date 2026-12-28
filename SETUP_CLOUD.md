# Cloud Setup (Supabase + GitHub Actions + Vercel + OneDrive)

## 1. Supabase (bereits fertig eingerichtet!)
- **Projekt:** `tiktokauto-analyzer` (`brldmnnanguqlnshdzhb`, Frankfurt)
- **URL:** `https://brldmnnanguqlnshdzhb.supabase.co`
- **Tabellen + RLS + Storage-Bucket `analyzer-media`:** bereits migriert und geprüft (0 Security-Lints).
- **Noch kopieren:** In Supabase → *Project Settings → API Keys* deinen **`service_role`** (bzw. `secret`) Key kopieren.

## 2. Privates GitHub-Repo pushen & Secrets setzen
1. Auf https://github.com/new ein privates Repo **`tiktokauto-analyzer`** erstellen (ohne README).
2. In PowerShell:
   ```powershell
   cd C:\TikTokAuto\cloud_app
   git init -b main
   git add .
   git commit -m "Initial cloud analyzer + Next.js dashboard"
   git remote add origin https://github.com/t01026691299-wq/tiktokauto-analyzer.git
   git push -u origin main
   ```
3. Im GitHub-Repo unter **Settings → Secrets and variables → Actions → New repository secret** eintragen:
   - `SUPABASE_URL` = `https://brldmnnanguqlnshdzhb.supabase.co`
   - `SUPABASE_SERVICE_ROLE_KEY` = *(dein Supabase Secret / service_role Key)*
   - `GEMINI_API_KEY` = *(dein Gemini Key)*
   - `APIFY_API_TOKEN` = *(dein Apify Token)*
   - *(später für OneDrive ohne PC)*: `ONEDRIVE_CLIENT_ID`, `ONEDRIVE_CLIENT_SECRET`, `ONEDRIVE_REFRESH_TOKEN`

## 3. Kostenlose Webseite auf Vercel deployen (2 Klicks)
1. Auf https://vercel.com/new → Repo **`t01026691299-wq/tiktokauto-analyzer`** importieren.
2. **Root Directory** auf **`web`** stellen (wichtig!).
3. **Environment Variables** eintragen:
   - `NEXT_PUBLIC_SUPABASE_URL` = `https://brldmnnanguqlnshdzhb.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` = `sb_publishable_OUlmkSizadXnDuC24cyUlg_G0U2NgBu`
   - *(optional für „Jetzt starten“-Button)*: `GITHUB_PAT` (Fine-Grained PAT mit *Actions: Read & Write* für das Repo) und `GITHUB_REPO` = `t01026691299-wq/tiktokauto-analyzer`
4. **Deploy** klicken → auf der fertigen URL unter **Erst-Registrierung** dein Konto anlegen (wird automatisch alleiniger Owner!).

## 4. Bereits lokal analysierte Videos einmalig in Supabase hochladen
```powershell
$env:SUPABASE_URL="https://brldmnnanguqlnshdzhb.supabase.co"
$env:SUPABASE_SERVICE_ROLE_KEY="<DEIN_SERVICE_ROLE_KEY>"
cd C:\TikTokAuto\cloud_app
C:\TikTokAuto\.venv\Scripts\python.exe -m worker.sync_local_to_supabase
```

## 5. OneDrive-Cloud-Upload aktivieren (später, 1 Minute)
1. In Azure Portal (`portal.azure.com`) → *Microsoft Entra ID → App registrations → New registration* (`TikTokAuto-OneDrive`, *Personal Microsoft accounts only*, Redirect URI Web `http://localhost:8765/callback`).
2. `Client ID` + `Client Secret` erstellen und einmal lokal ausführen:
   ```powershell
   cd C:\TikTokAuto\cloud_app
   C:\TikTokAuto\.venv\Scripts\python.exe -m worker.onedrive_sync --auth --client-id "<CLIENT_ID>" --client-secret "<CLIENT_SECRET>"
   ```
3. Die 3 Werte (`ONEDRIVE_CLIENT_ID`, `ONEDRIVE_CLIENT_SECRET`, `ONEDRIVE_REFRESH_TOKEN`) als GitHub Actions Secrets eintragen — fertig!
