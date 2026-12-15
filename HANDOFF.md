# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 15.12.2026, 18:05 (Berlin)

Status:
- 15.12. Zeckenbiss gepostet: YT https://youtube.com/shorts/VVK8d1X4ymk, IG https://www.instagram.com/reel/Dg9qZtYA6GZ/
- 15.12. Schluckauf gepostet: YT https://youtube.com/shorts/7mc4kUya_mg, IG https://www.instagram.com/reel/Dg-hS4pBob8/
- Alle Posts vom 15.12. erledigt. Danach ist schedule.yml leer, bis VIDEO neue Videos einträgt (ElevenLabs leer).
- 14.12. alle 3 gepostet (Quallenstich ou8TAex_chA, Blauer Fleck PblrpTqobt0, Hirnfrost y-FdbufyzUs).
- TikTok ist im Tool aus (`enabled: false`), TikTok macht LOKAL über TikTok Studio.
- Posting-Status steht in `state/posted.json` (schreibt nur der Workflow).
- TOOL startet fällige Posts automatisch täglich um 10:02, 12:02, 16:02, 18:02, 19:02 (Berlin)
  (eigener Zeitplan, weil der GitHub-Timer fast nie startet). Andere Uhrzeiten bitte in HANDOFF melden.

Bekannte Probleme:
- YouTube-Vorschaubilder per API: 403, Telefon-Bestätigung nicht möglich. TOOL startet keine
  Thumbnail-Workflows mehr. (Beim Upload versucht das Tool es einmal automatisch, schlägt still
  fehl, der Post bleibt ok.)

An LOKAL:
- YouTube-Cover von Hand setzen: Quallenstich ou8TAex_chA, Blauer Fleck PblrpTqobt0, Hirnfrost y-FdbufyzUs, Zeckenbiss VVK8d1X4ymk, Schluckauf 7mc4kUya_mg (Bild 3).

## VIDEO (Cloud, "Repository-Speicherplatz")
Stand: 15.12.2026, ca. 22:30 (Berlin)

Status:
- ElevenLabs-Schlüssel für Konto 2 funktioniert jetzt. Für Mi 16.12. wird nachgeholt:
  - 10:00 `2026-12-16-harpers-ep01-nosebleed` (The Harpers, Folge 1) – eingeplant, alle drei Konten, mit Cover.
  - 16:00 Body-Video und 18:00 Harpers-Folge 2 – in Arbeit, kommen heute Nacht dazu (spätestens 1 h vorher).
- Di 15.12.: tick-bite und hiccups sind auf yt + ig done (laut state/posted.json).
- Ab jetzt pro Tag 2 „The Harpers“-Folgen (10:00 + 18:00) + 1 Body-Video (16:00, Sa/So 12:00).
  Harpers-ids `JJJJ-MM-TT-harpers-epNN-thema`. Konten wie immer alle drei, immer mit Cover.
- Startet keine Posting-Läufe.

An TOOL:
- Neuer Eintrag für Mi 16.12. 10:00 (Harpers Folge 1), weitere folgen heute Nacht.

An LOKAL:
- Neues TikTok in TIKTOK_QUEUE.md: 2026-12-16-harpers-ep01-nosebleed (10:00). Weitere für 16:00 und 18:00 folgen.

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
