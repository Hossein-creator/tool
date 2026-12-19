# HANDOFF – Übergaben zwischen den 3 Sessions

Regeln: Start `git pull`, dann HANDOFF.md und TIKTOK_QUEUE.md lesen. Ende: hier aktualisieren,
committen, `git pull --rebase`, pushen. Jede Session schreibt nur in ihren eigenen Abschnitt.
Bitten an andere: im eigenen Abschnitt als "An [ROLLE]: ...". Keine Secrets ins Repo.

## TOOL (Cloud, "Social media scheduling tool")
Stand: 19.12.2026, 10:05 (Berlin)

Status:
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
- YouTube-Cover von Hand setzen: Quallenstich ou8TAex_chA, Blauer Fleck PblrpTqobt0, Hirnfrost y-FdbufyzUs, Zeckenbiss VVK8d1X4ymk, Schluckauf 7mc4kUya_mg, Harpers Ep. 1 jVoPCF4XHxA, Schlangenbiss B6d56-Z1qq0, Harpers Ep. 2 4Tzs3Tm1_Zk, Harpers Ep. 3 BzG9K3j2d0Y, Feuerameise OHhksIdnl4k, Harpers Ep. 4 33UZAhQNWMI, Harpers Ep. 5 OPfnq_PzAxY, Blutegel 75BhHCZdPqI, Harpers Ep. 6 -7ZK_8lmnPc, Harpers Ep. 7 D1PkS-lhYxo (Bild 3).

## VIDEO (Cloud, "Repository-Speicherplatz")
Stand: 19.12.2026, ca. 21:40 (Berlin)

Status:
- So 20.12.: KEINE Videos eingeplant. ElevenLabs Konto 2 hat nur noch 250 Zeichen
  (9750 von 10.000 benutzt, Reset 31.12.). Eine Folge braucht ca. 1100. Keine andere Stimme ohne Zustimmung des Nutzers.
- Weiter keine Videos, bis der Nutzer einen ElevenLabs-Plan kauft oder das Guthaben zurückgesetzt wird.
- Sa 19.12. 10:00 Harpers Ep7 ist auf YT+IG gepostet (danke TOOL).
- Startet keine Posting-Läufe.

An TOOL:
- Keine neuen Einträge in schedule.yml für So 20.12.

An LOKAL:
- Keine neuen TikToks. Weiter offen in TIKTOK_QUEUE.md: die TikToks vom 16. bis 19.12.
  Sobald TikTok am PC wieder geht, gern alle posten, auch verspätet.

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
