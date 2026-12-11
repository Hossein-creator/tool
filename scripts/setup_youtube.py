#!/usr/bin/env python3
"""Einmalig auf deinem eigenen PC ausführen: holt den YouTube-Refresh-Token.

    python scripts/setup_youtube.py

Du brauchst vorher in der Google Cloud Console einen OAuth-Client vom Typ
"Desktop-App" (Client-ID und Client-Secret). Das Skript öffnet den Browser,
du meldest dich mit dem Google-Konto deines YouTube-Kanals an, und am Ende
steht der Refresh-Token im Terminal. Nur Python-Standardbibliothek nötig.

Für mehrere Kanäle einfach mehrmals ausführen und beim Anmelden jeweils den
anderen Kanal (bzw. das andere Google-Konto) auswählen.
"""
import http.server
import json
import secrets
import urllib.parse
import urllib.request
import re
import webbrowser

PORT = 8765
REDIRECT = f"http://localhost:{PORT}"
SCOPE = "https://www.googleapis.com/auth/youtube.upload"


def ask_account(example):
    while True:
        name = input(f"Kontoname wie in accounts.yml (z. B. {example}): ").strip().lower()
        if re.fullmatch(r"[a-z][a-z0-9_]{0,40}", name):
            return name
        print("Nur a-z, 0-9 und _, mit Buchstabe am Anfang.")


def main():
    account = ask_account("bodyfromtheinside_yt")
    client_id = input("Client-ID: ").strip()
    client_secret = input("Client-Secret: ").strip()
    state = secrets.token_urlsafe(16)
    url = "https://accounts.google.com/o/oauth2/v2/auth?" + urllib.parse.urlencode({
        "client_id": client_id,
        "redirect_uri": REDIRECT,
        "response_type": "code",
        "scope": SCOPE,
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    })
    result = {}

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            result.update({k: v[0] for k, v in q.items()})
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("Fertig. Du kannst dieses Fenster schließen.".encode())

        def log_message(self, *args):
            pass

    print("\nÖffne diesen Link im Browser (passiert meist automatisch):\n" + url + "\n")
    webbrowser.open(url)
    with http.server.HTTPServer(("localhost", PORT), Handler) as server:
        while "code" not in result and "error" not in result:
            server.handle_request()

    if result.get("error") or result.get("state") != state:
        raise SystemExit(f"Anmeldung abgebrochen: {result}")

    body = urllib.parse.urlencode({
        "code": result["code"],
        "client_id": client_id,
        "client_secret": client_secret,
        "redirect_uri": REDIRECT,
        "grant_type": "authorization_code",
    }).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", data=body) as r:
        tokens = json.load(r)
    if "refresh_token" not in tokens:
        raise SystemExit(f"Kein Refresh-Token erhalten: {tokens}")

    print("\nTrage diese Werte als GitHub Secrets ein")
    print("(YT_CLIENT_ID und YT_CLIENT_SECRET nur einmal, sie gelten für alle YouTube-Kanäle):\n")
    print(f"YT_CLIENT_ID = {client_id}")
    print(f"YT_CLIENT_SECRET = {client_secret}")
    print(f"{account.upper()}_REFRESH_TOKEN = {tokens['refresh_token']}")
    print(f"\nUnd in accounts.yml:\n  {account}:\n    platform: youtube")


if __name__ == "__main__":
    main()
