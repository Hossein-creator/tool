# Anleitung für Claude: Videos einplanen

Dieses Repo postet Videos automatisch auf mehrere Instagram-, TikTok- und YouTube-Konten.
Die Konten stehen in `accounts.yml`; `python scripts/post.py --accounts` zeigt, welche
bereit sind (Secrets vorhanden). Lokal fehlen die Secrets immer, dort ist das normal.
GitHub Actions liest alle 15 Minuten `schedule.yml` und postet alles, was fällig ist.
Mit dem Nutzer auf Deutsch sprechen.

## Einen Post einplanen

1. Das Video muss öffentlich erreichbar sein, also eins von beiden:
   - als Datei unter `videos/` in diesem Repo (Name `JJJJ-MM-TT-thema.mp4`, unter 100 MB), oder
   - als `https://raw.githubusercontent.com/...`-Link auf ein öffentliches Repo,
     z. B. ein eigenes Video-Repo von Hossein-creator.
   Format: MP4 (H.264/AAC), 9:16; 3–90 Sekunden Länge funktioniert auf allen drei Plattformen sicher.
2. Einen Eintrag unter `posts:` in `schedule.yml` ergänzen (Beispiel und alle Optionen
   stehen als Kommentar in der Datei). Pflichtfelder: `id`, `video`, `publish_at`,
   `accounts` (Namen aus `accounts.yml`), `caption`.
   - **Feste Regel:** Jedes Video geht auf alle drei Plattformen:
     `accounts: [bodyfromtheinside_yt, bodyfromtheinside_tt, bodyfromtheinside_ig]`
     (nie Instagram oder eine andere Plattform weglassen, außer der Nutzer sagt es ausdrücklich).
   - Andere Sprache oder Caption pro Konto: eigener Eintrag mit eigener `id`.
   - `id` muss eindeutig sein und darf nie wiederverwendet werden, auch nicht nach dem Löschen.
   - `publish_at` ist Ortszeit Europe/Berlin, Format `"2026-12-15 18:00"`, und muss in der
     Zukunft liegen (mehr als 12 h überfällige Posts werden übersprungen).
   - `caption`: max. 2200 Zeichen und max. 30 Hashtags.
   - `youtube.title`: max. 100 Zeichen, für Shorts `#shorts` anhängen.
   - Vorschaubild: `videos/<id>.jpg` (9:16, 1080x1920, unter 2 MB) neben das Video legen,
     dann wird es automatisch benutzt (oder `cover: <pfad>`). Das Cover sollte auch das
     erste Bild im Video sein (TikTok nimmt das Bild bei `tiktok.cover_timestamp_ms`, Standard 0).
3. Prüfen: `python scripts/post.py --check` und `python -m pytest -q`.
4. Committen und auf `main` pushen. Nur `main` wird vom Zeitplan gelesen.

## Ein Konto hinzufügen

1. Eintrag in `accounts.yml` mit `platform` (instagram | tiktok | youtube) und `name`.
   Kontoname nur a-z, 0-9, _; Konvention `<marke>_ig`, `<marke>_tt`, `<marke>_yt`.
2. Die Secrets des Kontos in `.github/workflows/post.yml` zwischen `secrets:start` und
   `secrets:end` ergänzen (je Zeile `NAME: ${{ secrets.NAME }}`), bei YouTube-Konten auch in
   `.github/workflows/thumbnail.yml`. `--check` meldet fehlende.
3. Dem Nutzer sagen, welche Secrets anzulegen sind (`--accounts` zeigt die Namen) und
   welches `scripts/setup_*.py` dafür auf dem eigenen PC auszuführen ist (Details im README).

## Regeln

- `state/posted.json` nie von Hand ändern; das macht der Workflow.
- Einen bereits geposteten Eintrag nicht umbenennen, sonst wird er erneut gepostet.
- Vor dem Löschen eines Videos prüfen, dass es in `state/posted.json` auf allen
  Konten `done` (oder `skipped`/`failed`) ist.
- Keine Zugangsdaten in Dateien schreiben; sie liegen nur als GitHub Secrets vor.
- Ein Konto mit `enabled: false` in `accounts.yml` wird vom Tool nicht bespielt; seine
  Einträge in `schedule.yml` bleiben trotzdem gültig. `bodyfromtheinside_tt` ist so
  ausgeschaltet: TikTok-Posts macht Claude über TikTok Studio im Browser (mit Beschreibung,
  Hashtags und Cover). Nur wieder einschalten, wenn der Nutzer es ausdrücklich will.
- Vorschaubild für ein schon gepostetes YouTube-Video: Workflow „YouTube-Vorschaubild setzen“
  (führt `python scripts/post.py --set-thumbnail <video_id> <bild>` mit den Secrets aus).
- Wenn der Nutzer fragt, was geplant oder gepostet ist: `schedule.yml` und
  `state/posted.json` lesen (dort stehen auch die Links und Fehlermeldungen).

## Zusammenarbeit der 3 Sessions

- Start: `git pull`, dann `HANDOFF.md` und `TIKTOK_QUEUE.md` lesen.
- Ende: eigenen Abschnitt in `HANDOFF.md` aktualisieren, committen, `git pull --rebase`, pushen.
- Rollen: VIDEO baut Videos, fügt neue Einträge in `schedule.yml` hinzu und schreibt TikTok-Posts
  in `TIKTOK_QUEUE.md`. TOOL besitzt den Code und den Posting-Status (`state/posted.json`), startet
  und prüft Posts. LOKAL postet TikToks über TikTok Studio und hilft bei Konten, Secrets, Sperren.
- Nie Dateien oder Abschnitte einer anderen Session überschreiben. Bitten an andere in
  `HANDOFF.md` als "An [ROLLE]: ...". Keine Secrets ins Repo.
