"""Microsoft Graph OneDrive Cloud Uploader (no PC required) + one-time local OAuth setup helper."""

from __future__ import annotations

import argparse
import os
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any

import requests

MS_AUTH_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/authorize"
MS_TOKEN_URL = "https://login.microsoftonline.com/consumers/oauth2/v2.0/token"
GRAPH_BASE = "https://graph.microsoft.com/v1.0"
SCOPES = "offline_access Files.ReadWrite User.Read"
REDIRECT_URI = "http://localhost:8765/callback"


def is_onedrive_configured() -> bool:
    return bool(
        os.environ.get("ONEDRIVE_CLIENT_ID", "").strip()
        and os.environ.get("ONEDRIVE_REFRESH_TOKEN", "").strip()
    )


def _get_access_token() -> str:
    client_id = os.environ.get("ONEDRIVE_CLIENT_ID", "").strip()
    client_secret = os.environ.get("ONEDRIVE_CLIENT_SECRET", "").strip()
    refresh_token = os.environ.get("ONEDRIVE_REFRESH_TOKEN", "").strip()
    if not client_id or not refresh_token:
        raise RuntimeError("ONEDRIVE_CLIENT_ID und ONEDRIVE_REFRESH_TOKEN fehlen.")

    data: dict[str, str] = {
        "client_id": client_id,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
        "scope": SCOPES,
    }
    if client_secret:
        data["client_secret"] = client_secret

    resp = requests.post(MS_TOKEN_URL, data=data, timeout=30)
    if not resp.ok:
        raise RuntimeError(f"OneDrive Token-Refresh fehlgeschlagen ({resp.status_code}): {resp.text[:300]}")
    tok = str(resp.json().get("access_token") or "")
    if not tok:
        raise RuntimeError("Microsoft Graph lieferte keinen access_token.")
    return tok


def upload_file_to_onedrive(local_file: Path, remote_folder: str = "/Tiktokauto-analyzer", remote_name: str | None = None) -> dict[str, Any]:
    """Upload a local file to personal OneDrive using Microsoft Graph (supports both <4MB and chunked >4MB)."""
    if not local_file.is_file():
        raise FileNotFoundError(f"Datei nicht gefunden: {local_file}")
    access_token = _get_access_token()
    folder = "/" + remote_folder.strip("/")
    fname = remote_name or local_file.name
    remote_path = f"{folder}/{fname}"
    encoded_path = urllib.parse.quote(remote_path, safe="/")
    size = local_file.stat().st_size
    headers = {"Authorization": f"Bearer {access_token}"}

    if size <= 3_800_000:
        url = f"{GRAPH_BASE}/me/drive/root:{encoded_path}:/content"
        r = requests.put(url, headers=headers, data=local_file.read_bytes(), timeout=60)
        r.raise_for_status()
        return r.json()

    # Large file upload session (>3.8MB)
    sess_url = f"{GRAPH_BASE}/me/drive/root:{encoded_path}:/createUploadSession"
    sr = requests.post(
        sess_url,
        headers={**headers, "Content-Type": "application/json"},
        json={"item": {"@microsoft.graph.conflictBehavior": "replace", "name": fname}},
        timeout=30,
    )
    sr.raise_for_status()
    upload_url = sr.json()["uploadUrl"]

    chunk_size = 3_276_800  # multiple of 320 KiB
    last_resp: dict[str, Any] = {}
    with local_file.open("rb") as f:
        offset = 0
        while offset < size:
            chunk = f.read(chunk_size)
            end = offset + len(chunk) - 1
            pr = requests.put(
                upload_url,
                headers={
                    "Content-Length": str(len(chunk)),
                    "Content-Range": f"bytes {offset}-{end}/{size}",
                },
                data=chunk,
                timeout=120,
            )
            pr.raise_for_status()
            if pr.text:
                last_resp = pr.json()
            offset = end + 1
    return last_resp


def run_interactive_auth(client_id: str, client_secret: str = "") -> str:
    """One-time local browser login to obtain ONEDRIVE_REFRESH_TOKEN for GitHub Actions."""
    params = {
        "client_id": client_id,
        "response_type": "code",
        "redirect_uri": REDIRECT_URI,
        "response_mode": "query",
        "scope": SCOPES,
    }
    auth_url = f"{MS_AUTH_URL}?{urllib.parse.urlencode(params)}"
    captured: dict[str, str] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            if "code" in qs:
                captured["code"] = qs["code"][0]
                msg = b"<h2>OneDrive verbunden! Du kannst dieses Fenster schliessen.</h2>"
            else:
                captured["error"] = str(qs)
                msg = b"<h2>Fehler bei der OneDrive-Anmeldung.</h2>"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(msg)

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

    server = HTTPServer(("127.0.0.1", 8765), Handler)
    print(f"Oeffne Browser fuer OneDrive-Anmeldung:\n{auth_url}\n", flush=True)
    webbrowser.open(auth_url)
    server.handle_request()
    server.server_close()

    code = captured.get("code")
    if not code:
        raise RuntimeError(f"Kein Auth-Code erhalten: {captured}")

    token_data: dict[str, str] = {
        "client_id": client_id,
        "redirect_uri": REDIRECT_URI,
        "code": code,
        "grant_type": "authorization_code",
        "scope": SCOPES,
    }
    if client_secret:
        token_data["client_secret"] = client_secret
    tr = requests.post(MS_TOKEN_URL, data=token_data, timeout=30)
    tr.raise_for_status()
    rt = str(tr.json().get("refresh_token") or "")
    if not rt:
        raise RuntimeError(f"Kein refresh_token erhalten: {tr.text[:300]}")
    print("ONEDRIVE_AUTH_OK! Speichere diesen Wert als GitHub Secret ONEDRIVE_REFRESH_TOKEN:")
    print(rt)
    return rt


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="OneDrive OAuth2 Helper")
    p.add_argument("--auth", action="store_true", help="Einmaligen Refresh-Token im Browser holen")
    p.add_argument("--client-id", default=os.environ.get("ONEDRIVE_CLIENT_ID", ""))
    p.add_argument("--client-secret", default=os.environ.get("ONEDRIVE_CLIENT_SECRET", ""))
    args = p.parse_args()
    if args.auth:
        if not args.client_id:
            raise SystemExit("Bitte --client-id angeben.")
        run_interactive_auth(args.client_id, args.client_secret)
