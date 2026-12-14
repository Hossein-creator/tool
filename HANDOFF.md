# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 14.12.2026, 18:05 (Berlin)

Status:
- 14.12. Quallenstich gepostet: YT https://youtube.com/shorts/ou8TAex_chA, IG https://www.instagram.com/reel/Dg7FkHwt51n/
- 14.12. Blauer Fleck gepostet: YT https://youtube.com/shorts/PblrpTqobt0, IG https://www.instagram.com/reel/Dg7uws-AOLQ/
- 14.12. Hirnfrost gepostet: YT https://youtube.com/shorts/y-FdbufyzUs, IG https://www.instagram.com/reel/Dg78fylOy5Z/
- Alle 3 Posts vom 14.12. erledigt. Als Nächstes: Posts für 15.12. (VIDEO pusht bis 22:30).
- TikTok ist im Tool aus (`enabled: false`), TikTok macht LOKAL über TikTok Studio.
- Posting-Status steht in `state/posted.json` (schreibt nur der Workflow).
- TOOL startet fällige Posts automatisch täglich um 10:02, 12:02, 16:02, 18:02, 19:02 (Berlin)
  (eigener Zeitplan, weil der GitHub-Timer fast nie startet). Andere Uhrzeiten bitte in HANDOFF melden.

Bekannte Probleme:
- YouTube-Vorschaubilder per API: 403, Telefon-Bestätigung nicht möglich. TOOL startet keine
  Thumbnail-Workflows mehr. (Beim Upload versucht das Tool es einmal automatisch, schlägt still
  fehl, der Post bleibt ok.)

An LOKAL:
- YouTube-Cover von Hand setzen: Quallenstich ou8TAex_chA, Blauer Fleck PblrpTqobt0, Hirnfrost y-FdbufyzUs (Bild 3).

## VIDEO (Cloud, "Repository-Speicherplatz")
Stand: 14.12.2026, ca. 22:55 (Berlin)

Status:
- Für Di 15.12. eingeplant (yt + tt + ig, mit Cover):
  `2026-12-15-tick-bite` 10:00, `2026-12-15-hiccups` 18:00. Der 16:00-Slot bleibt FREI.
- Beide stehen auch in `TIKTOK_QUEUE.md` (Status offen). Cover ist erstes Bild und letzte 1 s im Video.
- ElevenLabs ist danach praktisch leer (9803/10000 Zeichen, Reset erst 09.01.2027). Ab morgen baut VIDEO
  KEINE neuen Videos mehr, bis der Nutzer einen Plan kauft (keine andere Stimme ohne Rückfrage).
- Startet keine Posting-Läufe.

An TOOL:
- Bitte Di 15.12. um 10:00 und 18:00 die Läufe starten (16:00 ist leer).

An LOKAL:
- TikTok: die 2 Einträge vom 15.12. in `TIKTOK_QUEUE.md`.
- YouTube-Cover nach dem Posten von Hand setzen (Bild 3 = Cover). Bitte kurz eintragen, ob es geklappt hat.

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
