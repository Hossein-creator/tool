#!/usr/bin/env python3
"""Einmalig auf deinem eigenen PC ausführen: holt einen dauerhaften
Instagram-Token und deine Instagram-Konto-ID.

    python scripts/setup_instagram.py

Du brauchst vorher:
  1. eine App auf developers.facebook.com (App-ID und App-Geheimcode),
  2. einen kurzlebigen Token aus dem Graph-API-Explorer mit den Rechten
     instagram_basic, instagram_content_publish, pages_show_list,
     pages_read_engagement, business_management.

Das Skript tauscht ihn gegen Seiten-Tokens, die nicht ablaufen, und gibt die
Werte für ALLE Instagram-Konten aus, die mit deinen Facebook-Seiten verbunden
sind. So richtest du mehrere Instagram-Konten auf einmal ein.
Nur Python-Standardbibliothek nötig.
"""
import json
import re
import urllib.parse
import urllib.request

API = "https://graph.facebook.com/v23.0"


def get(path, **params):
    with urllib.request.urlopen(f"{API}/{path}?{urllib.parse.urlencode(params)}") as r:
        return json.load(r)


def main():
    app_id = input("App-ID: ").strip()
    app_secret = input("App-Geheimcode: ").strip()
    short_token = input("Token aus dem Graph-API-Explorer: ").strip()

    long_user = get(
        "oauth/access_token",
        grant_type="fb_exchange_token",
        client_id=app_id,
        client_secret=app_secret,
        fb_exchange_token=short_token,
    )["access_token"]

    pages = get(
        "me/accounts",
        fields="name,access_token,instagram_business_account{id,username}",
        access_token=long_user,
    ).get("data", [])
    linked = [p for p in pages if p.get("instagram_business_account")]
    if not linked:
        raise SystemExit("Keine Facebook-Seite mit verbundenem Instagram-Business-/Creator-Konto gefunden.")

    print("\nGefundene Instagram-Konten. Trage die Werte als GitHub Secrets ein")
    print("(der Kontoname ist ein Vorschlag, du kannst ihn ändern; dann auch die Secret-Namen):\n")
    for p in linked:
        ig = p["instagram_business_account"]
        username = ig.get("username") or ig["id"]
        account = re.sub(r"[^a-z0-9_]", "_", username.lower()).strip("_")
        if not account or not account[0].isalpha():
            account = "ig_" + account
        account = account[:37] + "_ig"
        print(f"# @{username} (Facebook-Seite '{p['name']}')")
        print(f"{account.upper()}_USER_ID = {ig['id']}")
        print(f"{account.upper()}_ACCESS_TOKEN = {p['access_token']}")
        print(f"# accounts.yml:\n#   {account}:\n#     platform: instagram\n#     name: \"@{username}\"\n")


if __name__ == "__main__":
    main()
