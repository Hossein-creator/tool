#!/usr/bin/env python3
"""Einmalig auf deinem eigenen PC ausführen: holt den TikTok-Refresh-Token.

    python scripts/setup_tiktok.py

Du brauchst vorher eine App im TikTok-Developer-Portal mit den Produkten
"Login Kit" und "Content Posting API" (Direct Post aktiviert) und den Scopes
user.info.basic, video.upload, video.publish. Als Redirect-URI trägst du dort
https://github.com/Hossein-creator/tool ein (oder eine andere https-Adresse).

Ablauf: Link öffnen, mit deinem TikTok-Konto erlauben, danach landest du auf
der Redirect-Seite. Die komplette Adresse aus der Adresszeile hier einfügen.
Nur Python-Standardbibliothek nötig.

Für mehrere TikTok-Konten einfach mehrmals ausführen. Vorher in TikTok (Browser)
jeweils mit dem anderen Konto anmelden bzw. abmelden.
"""
import json
import re
import secrets
import urllib.parse
import urllib.request

DEFAULT_REDIRECT = "https://github.com/Hossein-creator/tool"
SCOPES = "user.info.basic,video.upload,video.publish"


def ask_account(example):
    while True:
        name = input(f"Kontoname wie in accounts.yml (z. B. {example}): ").strip().lower()
        if re.fullmatch(r"[a-z][a-z0-9_]{0,40}", name):
            return name
        print("Nur a-z, 0-9 und _, mit Buchstabe am Anfang.")


def main():
    account = ask_account("bodyfromtheinside_tt")
    client_key = input("Client Key: ").strip()
    client_secret = input("Client Secret: ").strip()
    redirect = input(f"Redirect-URI [{DEFAULT_REDIRECT}]: ").strip() or DEFAULT_REDIRECT
    state = secrets.token_urlsafe(16)
    url = "https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
        "client_key": client_key,
        "scope": SCOPES,
        "response_type": "code",
        "redirect_uri": redirect,
        "state": state,
    })
    print("\nÖffne diesen Link im Browser und erlaube den Zugriff:\n" + url + "\n")
    back = input("Komplette Adresse, auf der du danach gelandet bist: ").strip()
    q = urllib.parse.parse_qs(urllib.parse.urlparse(back).query)
    if q.get("state", [""])[0] != state or "code" not in q:
        raise SystemExit(f"Kein gültiger Code in der Adresse gefunden: {q}")

    body = urllib.parse.urlencode({
        "client_key": client_key,
        "client_secret": client_secret,
        "code": q["code"][0],
        "grant_type": "authorization_code",
        "redirect_uri": redirect,
    }).encode()
    req = urllib.request.Request(
        "https://open.tiktokapis.com/v2/oauth/token/",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    with urllib.request.urlopen(req) as r:
        tokens = json.load(r)
    if "refresh_token" not in tokens:
        raise SystemExit(f"Kein Refresh-Token erhalten: {tokens}")

    print("\nTrage diese Werte als GitHub Secrets ein")
    print("(TIKTOK_CLIENT_KEY und TIKTOK_CLIENT_SECRET nur einmal, sie gelten für alle TikTok-Konten):\n")
    print(f"TIKTOK_CLIENT_KEY = {client_key}")
    print(f"TIKTOK_CLIENT_SECRET = {client_secret}")
    print(f"{account.upper()}_REFRESH_TOKEN = {tokens['refresh_token']}")
    print(f"\nUnd in accounts.yml:\n  {account}:\n    platform: tiktok")
    print(f"\nDer Refresh-Token gilt etwa {int(tokens.get('refresh_expires_in', 0)) // 86400} Tage.")


if __name__ == "__main__":
    main()
