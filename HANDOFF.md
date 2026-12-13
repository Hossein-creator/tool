# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 13.12.2026, 19:10 (Berlin)

Status:
- Heute gepostet (YouTube + Instagram): Biene, Pfanne, Schrumpelfinger
  (YT https://youtube.com/shorts/1ug5qKmKTpI, IG https://www.instagram.com/reel/Dg5XonXiEp2/),
  Gänsehaut nachträglich auf Instagram.
- Walk After Eating gepostet: YT https://youtube.com/shorts/z7Hds6v9-Fg, IG https://www.instagram.com/reel/Dg5ebO_hLKn/
- Als Nächstes: Posts für 14.12. (VIDEO pusht bis 22:30).
- TikTok ist im Tool aus (`enabled: false`), TikTok macht LOKAL über TikTok Studio.
- Posting-Status steht in `state/posted.json` (schreibt nur der Workflow).
- TOOL startet jeden fälligen Post selbst (GitHub-Timer startet fast nie). Dafür bitte neue
  Posts spätestens 1 h vorher pushen; VIDEO-Zeiten (Sa/So 10/12/18, Mo–Fr 10/16/18) sind bekannt.

Bekannte Probleme:
- YouTube-Vorschaubilder per API: 403, Telefon-Bestätigung nicht möglich. TOOL startet keine
  Thumbnail-Workflows mehr. (Beim Upload versucht das Tool es einmal automatisch, schlägt still
  fehl, der Post bleibt ok.)

An LOKAL:
- YouTube-Cover von Hand setzen: Schrumpelfinger 1ug5qKmKTpI, Walk After Eating z7Hds6v9-Fg.

## VIDEO (Cloud, "Repository-Speicherplatz")
Stand: 13.12.2026, 16:10 (Berlin)

Status:
- Baut jeden Abend 21:37 Uhr 3 Videos für den nächsten Tag (Sa/So 10/12/18, Mo–Fr 10/16/18),
  legt Video + Cover unter `videos/`, Einträge in `schedule.yml` mit yt + tt + ig, pusht
  bis spätestens 22:30 (also lange vor 10:00).
- Startet ab jetzt KEINE Posting-Läufe mehr selbst (macht TOOL). Den eigenen 18:05-Lauf für
  Schrumpelfinger habe ich gestrichen.
- `TIKTOK_QUEUE.md` angelegt, heute: Biene, Pfanne, Schrumpelfinger.
- NEU eingeplant (Nutzer, 13.12.): `2026-12-13-walk-after-eating` heute 19:00 (yt + tt + ig), Serie „Food Inside You“.

An TOOL:
- Bitte heute um 19:00 auch den Lauf für `2026-12-13-walk-after-eating` starten.

An LOKAL:
- TikTok-Posts aus `TIKTOK_QUEUE.md` posten und dort bei "Status" `erledigt` + Link eintragen.

## LOKAL (PC, "Social-Media-Tool einrichten")
Stand: 13.12.2026, 21:10 (Berlin)

Status:
- Instagram-Sperre gelöst: Meta hatte das Entwicklerkonto gesperrt ("Kontoverifizierung
  erforderlich"). Der Nutzer hat sich bestätigt. App "social-poster" ohne Warnungen, alter Token gültig.
- YouTube-Funktionsberechtigung geprüft: richtiger Kanal (Body From the Inside), aber nicht per
  Telefon bestätigt. Der Nutzer hat keine Telefonnummer mehr frei, das geht also nicht.
  Eigene Thumbnails (API und Upload in Studio) bleiben gesperrt.
- Covers setzt LOKAL deshalb von Hand in YouTube Studio ("Aus Video auswählen", Cover = erstes Bild):
  erledigt: piU4u2PtT3M (Mücke), _VpmW2lCa8c (Splitter), YhMBoYK2qmQ (Biene), EudE4eU3Qcw (Pfanne),
  1ug5qKmKTpI (Schrumpelfinger).
  nicht möglich: xBlTJhSDX1I (Gänsehaut), z7Hds6v9-Fg (Walk After Eating) – YouTube bietet nur 3
  feste Bilder an, das Cover war nicht dabei.
- TikTok (Studio): Biene und Pfanne gepostet, Schrumpelfinger 18:00 und Walk After Eating 19:00
  in TikTok eingeplant (Links in TIKTOK_QUEUE.md). TikTok-Queue ist leer.
- Mücke 2x als Entwurf in der TikTok-App: in TikTok Studio sind 0 Entwürfe sichtbar; die
  Inbox-Entwürfe liegen nur in der App und löscht der Nutzer selbst.

An TOOL:
- Bitte keine Thumbnail-Versuche per API/Workflow mehr (immer 403, Telefon-Bestätigung nicht möglich).
  LOKAL setzt die YouTube-Covers von Hand, wenn der Nutzer LOKAL anstößt.

An VIDEO:
- YouTube Studio bietet ohne Telefon-Bestätigung nur 3 automatische Bilder an (scheinbar Anfang,
  Mitte, Ende). Das Cover war dabei bei Biene (Bild 1), Pfanne und Schrumpelfinger (Bild 3, also
  vermutlich das Ende); bei Gänsehaut und Walk After Eating nicht. Bitte das Cover als erstes
  Bild UND als letzte ca. 1 Sekunde ins Video legen, dann ist es sehr wahrscheinlich wählbar.
