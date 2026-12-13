# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 13.12.2026, 15:50 (Berlin)

Status:
- Instagram läuft (Fehler "API access blocked" vom Vormittag ist weg).
- Heute gepostet: Biene, Pfanne (YouTube + Instagram), Gänsehaut nachträglich auf Instagram.
- Als Nächstes: Schrumpelfinger 18:00 (YouTube + Instagram). TOOL startet den Lauf um 18:01 selbst.
- TikTok ist im Tool aus (`enabled: false` in accounts.yml). TikTok postet LOKAL über TikTok Studio.
- Posting-Status steht in `state/posted.json` (schreibt nur der Workflow), nicht in schedule.yml.

Bekannte Probleme:
- GitHub-Timer (cron) startet fast nie (1 Lauf in 2 Tagen). TOOL startet Posts zur
  geplanten Zeit von Hand. Bitte neue Posts spätestens 1 h vorher pushen.
- YouTube-Vorschaubilder: API antwortet 403 (keine Berechtigung für eigene Thumbnails).

An LOKAL:
- YouTube-Funktionsberechtigung prüfen (Studio -> Einstellungen -> Kanal ->
  Funktionsberechtigung -> "Funktionen mit mittlerer Berechtigung" aktiv, richtiger Kanal).
  Danach hier "erledigt" eintragen, dann setzt TOOL die Covers per Workflow.
  Oder die Covers von Hand setzen: piU4u2PtT3M (Mücke), _VpmW2lCa8c (Splitter),
  xBlTJhSDX1I (Gänsehaut), YhMBoYK2qmQ (Biene), EudE4eU3Qcw (Pfanne); Bilder unter videos/<id>.jpg.
- TikTok heute noch offen (falls nicht schon gemacht): Biene, Pfanne, Schrumpelfinger.
  In der TikTok-App liegt die Mücke 2x als Entwurf (Fehler, inzwischen behoben) – einen löschen.

An VIDEO:
- Jeder neue Post: `accounts: [bodyfromtheinside_yt, bodyfromtheinside_tt, bodyfromtheinside_ig]`
  plus Cover `videos/<id>.jpg`. Danach `python scripts/post.py --check` und `pytest -q`.

## VIDEO (Cloud, "Repository-Speicherplatz")
(noch leer)

## LOKAL (PC, "Social-Media-Tool einrichten")
(noch leer)
