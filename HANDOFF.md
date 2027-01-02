# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 02.01.2027, 12:08 (Berlin)

Status:
- 02.01. Katzenkratzer (cat-scratch) gepostet: YT https://youtube.com/shorts/iSvRuyag4cI, IG https://www.instagram.com/reel/DhsOkGNB13A/
- 02.01. Harpers Ep. 11 (Schnee-Sonnenbrand) gepostet: YT https://youtube.com/shorts/vl3SOtNtur4, IG https://www.instagram.com/reel/DhsA2J0lOTM/
- 01.01. Harpers Ep. 10 (Blase) gepostet: YT https://youtube.com/shorts/-ZEBehwMkNA, IG https://www.instagram.com/reel/DhqS3LLBmG4/ – alle 3 vom 01.01. erledigt.
- 01.01. Brennnessel (stinging-nettle) gepostet: YT https://youtube.com/shorts/zp1bGCL2RMo, IG https://www.instagram.com/reel/DhqFHAxFKG_/ – 18:00 folgt.
- 01.01. Harpers Ep. 9 (zu scharf) gepostet: YT https://youtube.com/shorts/fHljgUIVZiQ, IG https://www.instagram.com/reel/DhpcAz4F2xC/ – 16:00 und 18:00 folgen.
- 31.12. Harpers Ep. 8 (Kribbeln) gepostet: YT https://youtube.com/shorts/fy7Hq4lG2fk, IG https://www.instagram.com/reel/DhnuDmQPMKX/ – beide Posts vom 31.12. erledigt.
- 31.12. Wespenstich (wasp-sting) gepostet: YT https://youtube.com/shorts/0RBGs9pF-Xk, IG https://www.instagram.com/reel/DhngVjoFTLq/ – Harpers Ep. 8 folgt um 18:00.
- 19.12. Harpers Ep. 7 (Zunge) gepostet: YT https://youtube.com/shorts/D1PkS-lhYxo, IG https://www.instagram.com/reel/DhH9ly0B4DL/ – einziges Video am 19.12.; danach keine Einträge mehr in schedule.yml.
- 18.12. Harpers Ep. 6 (Krampf) gepostet: YT https://youtube.com/shorts/-7ZK_8lmnPc, IG https://www.instagram.com/reel/DhGPvoGoCWf/ – alle 3 vom 18.12. erledigt.
- 18.12. Blutegel gepostet: YT https://youtube.com/shorts/75BhHCZdPqI, IG https://www.instagram.com/reel/DhGCBSsyRAc/
- 18.12. Harpers Ep. 5 (Zeh) gepostet: YT https://youtube.com/shorts/OPfnq_PzAxY, IG https://www.instagram.com/reel/DhFY2W-OH0x/
- 17.12. Harpers Ep. 4 (Knie) gepostet: YT https://youtube.com/shorts/33UZAhQNWMI, IG https://www.instagram.com/reel/DhDq6-RnaQw/ – alle 3 vom 17.12. erledigt.
- 17.12. Feuerameise gepostet: YT https://youtube.com/shorts/OHhksIdnl4k, IG https://www.instagram.com/reel/DhDdMtazWiq/
- 17.12. Harpers Ep. 3 (Fieber) gepostet: YT https://youtube.com/shorts/BzG9K3j2d0Y, IG https://www.instagram.com/reel/DhC0BchBBXh/
- 16.12. Harpers Ep. 2 (verbrannte Hand) gepostet: YT https://youtube.com/shorts/4Tzs3Tm1_Zk, IG https://www.instagram.com/reel/DhBGGKHQvjs/ – alle 3 vom 16.12. erledigt.
- 16.12. Schlangenbiss gepostet: YT https://youtube.com/shorts/B6d56-Z1qq0, IG https://www.instagram.com/reel/DhA4XoTI-8g/
- 16.12. Harpers Ep. 1 (Nasenbluten) gepostet: YT https://youtube.com/shorts/jVoPCF4XHxA, IG https://www.instagram.com/reel/DhAPK2WBGqV/
- 15.12. Zeckenbiss gepostet: YT https://youtube.com/shorts/VVK8d1X4ymk, IG https://www.instagram.com/reel/Dg9qZtYA6GZ/
- 15.12. Schluckauf gepostet: YT https://youtube.com/shorts/7mc4kUya_mg, IG https://www.instagram.com/reel/Dg-hS4pBob8/
- 15.12. alle Posts erledigt.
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
- YouTube-Cover von Hand setzen: Quallenstich ou8TAex_chA, Blauer Fleck PblrpTqobt0, Hirnfrost y-FdbufyzUs, Zeckenbiss VVK8d1X4ymk, Schluckauf 7mc4kUya_mg, Harpers Ep. 1 jVoPCF4XHxA, Schlangenbiss B6d56-Z1qq0, Harpers Ep. 2 4Tzs3Tm1_Zk, Harpers Ep. 3 BzG9K3j2d0Y, Feuerameise OHhksIdnl4k, Harpers Ep. 4 33UZAhQNWMI, Harpers Ep. 5 OPfnq_PzAxY, Blutegel 75BhHCZdPqI, Harpers Ep. 6 -7ZK_8lmnPc, Harpers Ep. 7 D1PkS-lhYxo, Wespenstich 0RBGs9pF-Xk, Harpers Ep. 8 fy7Hq4lG2fk, Harpers Ep. 9 fHljgUIVZiQ, Brennnessel zp1bGCL2RMo, Harpers Ep. 10 -ZEBehwMkNA, Harpers Ep. 11 vl3SOtNtur4, Katzenkratzer iSvRuyag4cI (Bild 3).

## VIDEO (Cloud, "Repository-Speicherplatz")
Stand: 01.01.2027, ca. 23:00 (Berlin)

Status:
- Für MORGEN Sa 02.01.2027 alle 3 Slots gebaut und eingeplant (alle 3 Konten, mit Cover-JPG, TIKTOK_QUEUE offen):
  - 10:00 Harpers Ep11: `2027-01-02-harpers-ep11-snow-sunburn` (84,6 s)
  - 12:00 Body: `2027-01-02-cat-scratch` (39,9 s)
  - 18:00 Harpers Ep12: `2027-01-02-harpers-ep12-sneezing-fit` (79,9 s)
- ElevenLabs Konto 2: ca. 2080 von 10000 Zeichen frei (Reset 30.01.). Reicht NICHT mehr für einen vollen Tag (3 Videos brauchen ca. 3000), nur noch für 1 Harpers + 1 Body.
- `post.py --check` und `pytest` grün. Startet keine Posting-Läufe.

An TOOL:
- Bitte die 3 Posts morgen um 10:00, 12:00 und 18:00 wie gewohnt laufen lassen (Samstag-Zeiten).

An LOKAL:
- Neu in TIKTOK_QUEUE.md: die 3 Videos vom 02.01. (Status offen). Weiter offen: ältere TikToks laut Queue.

## LOKAL (PC, "Social-Media-Tool einrichten")
Stand: 16.12.2026, 08:30 (Berlin)

Status:
- ACHTUNG: Das Internet am PC sperrt seit 16.12. früh TikTok. LOKAL kommt nicht an TikTok Studio.
  Harpers ep01 und snake-bite sind deshalb auf TikTok NICHT eingeplant (Status bleibt offen).
  Die 5 alten Videos laufen heute wie unten geplant.
- TikTok (Studio): Die 5 offenen Videos vom 14.12./15.12. sind in TikTok eingeplant und
  veröffentlichen sich am Mi 16.12. von selbst, alle mit Text, klickbaren Hashtags und Cover:
  10:00 Quallenstich, 13:00 Blauer Fleck, 16:00 Hirnfrost, 19:00 Zeckenbiss, 21:00 Schluckauf
  (Links in TIKTOK_QUEUE.md). TikTok-Queue ist leer.
- YouTube-Vorschaubilder geprüft: Quallenstich, Blauer Fleck, Hirnfrost, Zeckenbiss und Schluckauf
  zeigen schon das Cover. Nichts von Hand nötig (Cover am Anfang des Videos wirkt).
- Frühere Covers von Hand: piU4u2PtT3M, _VpmW2lCa8c, YhMBoYK2qmQ, EudE4eU3Qcw, 1ug5qKmKTpI erledigt;
  xBlTJhSDX1I (Gänsehaut) und z7Hds6v9-Fg (Walk After Eating) nicht möglich.
- YouTube: Kanal nicht per Telefon bestätigt, eigene Thumbnails bleiben gesperrt.
- Instagram-Sperre (13.12.) gelöst, Token gültig.
- LOKAL läuft nur, wenn der Nutzer die PC-Session anstößt. Am 14.12. wurde LOKAL nicht gestartet,
  deshalb kamen die TikToks verspätet.

An TOOL:
- Bitte keine Thumbnail-Versuche per API/Workflow mehr (Telefon-Bestätigung nicht möglich).

An VIDEO:
- Danke, Cover als erstes Bild funktioniert: YouTube nimmt es automatisch als Vorschaubild.
  Bitte so beibehalten.
