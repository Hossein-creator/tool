# Social Poster: Videos planen und automatisch posten

Ein kostenloser, selbst gehosteter Ersatz für Metricool, der komplett auf GitHub läuft.
Kein Server und keine monatlichen Kosten. Beliebig viele Instagram-, TikTok- und
YouTube-Konten.

```
Claude erstellt Video ──► schedule.yml (wann, wo, Caption) ──► GitHub Actions (alle 15 Min.)
                                                                  ├─► Instagram-Konten (Reels)
                                                                  ├─► TikTok-Konten
                                                                  └─► YouTube-Kanäle (Shorts)
```

## Wie kommt das Tool an meine Konten?

Genau wie bei Metricool: Du verbindest jedes Konto **einmal** über die offizielle
Anmeldung der Plattform („Zugriff erlauben“). Dabei entsteht ein Zugangs-Token, der nur das
Hochladen erlaubt. Den Token speicherst du verschlüsselt als GitHub Secret. Dein Passwort
gibst du nirgends ein außer bei der Plattform selbst, und du kannst den Zugriff jederzeit
in den Einstellungen von Instagram, TikTok oder Google wieder entziehen.

Claude plant danach nur über die Dateien in diesem Repo (welches Video, wann, auf welchem
Konto) und sieht die Tokens nie.

- **`accounts.yml`**: alle verbundenen Konten, z. B. `bodyfromtheinside_ig`, `bodyfromtheinside_tt`, `stickman_yt`.
- **`schedule.yml`**: der Posting-Plan mit Video, Uhrzeit (Europe/Berlin), Ziel-Konten und Caption.
- **`videos/`**: Videos, die direkt in diesem Repo liegen (max. 100 MB pro Datei).
  Videos aus anderen öffentlichen Repos (z. B. ein eigenes Video-Repo) gehen auch, per Link.
- **`state/posted.json`**: was auf welchem Konto schon gepostet wurde, inklusive Links.
  Wird automatisch gepflegt; dadurch wird **nie doppelt gepostet**.
- **`.github/workflows/post.yml`**: läuft alle 15 Minuten und postet Fälliges.
- **`.github/workflows/check.yml`**: prüft bei jeder Änderung, ob `schedule.yml` gültig ist.

Fehlgeschlagene Posts werden bis zu 3× neu versucht. Danach bekommst du von GitHub eine
E-Mail über den fehlgeschlagenen Lauf. Posts, die mehr als 12 Stunden überfällig sind,
werden übersprungen statt verspätet gepostet (`max_delay_hours` in `schedule.yml`).

---

## Einrichtung (einmalig)

Pro Plattform legst du **einmal** eine kostenlose Entwickler-App an. Danach verbindest du
damit beliebig viele Konten. Jedes Konto bekommt einen Namen (z. B. `bodyfromtheinside_yt`),
und seine Secrets beginnen mit diesem Namen in Großbuchstaben:

| Plattform | Secrets einmal pro App | Secrets pro Konto (Beispiel `bodyfromtheinside_yt`) |
|---|---|---|
| Instagram | – | `BODYFROMTHEINSIDE_IG_USER_ID`, `BODYFROMTHEINSIDE_IG_ACCESS_TOKEN` |
| TikTok | `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `GH_SECRETS_TOKEN` | `BODYFROMTHEINSIDE_TT_REFRESH_TOKEN` |
| YouTube | `YT_CLIENT_ID`, `YT_CLIENT_SECRET` | `BODYFROMTHEINSIDE_YT_REFRESH_TOKEN` |

Die Setup-Skripte geben dir die fertigen Namen und Werte aus. Danach kommt das Konto in
`accounts.yml` (das kann auch Claude für dich erledigen).

Secrets trägst du hier ein:
**Repo → Settings → Secrets and variables → Actions → New repository secret.**
Secrets sind verschlüsselt, auch in einem öffentlichen Repo sieht sie niemand,
und das Skript gibt sie nie im Log aus.

Die drei `scripts/setup_*.py`-Skripte führst du **auf deinem eigenen PC** aus
(Python 3 reicht, keine Zusatzpakete):

```bash
git clone https://github.com/Hossein-creator/tool.git
cd tool
```

Du kannst die Konten einzeln einrichten. Solange für ein Konto die Secrets fehlen,
wartet es einfach, und die anderen posten trotzdem.

### 1. YouTube

1. Auf <https://console.cloud.google.com> ein neues Projekt anlegen.
2. **APIs & Dienste → Bibliothek →** „YouTube Data API v3“ aktivieren.
3. **OAuth-Zustimmungsbildschirm:** Typ „Extern“, App-Name beliebig, deine E-Mail eintragen.
   Bei Scopes `.../auth/youtube.upload` hinzufügen.
   **Wichtig:** Danach auf **„App veröffentlichen“ / „In Produktion“** stellen.
   Im Modus „Test“ läuft der Token nach 7 Tagen ab. Die Warnung „App nicht überprüft“
   beim Anmelden kannst du für dein eigenes Konto mit „Erweitert → Weiter“ bestätigen.
4. **Anmeldedaten → Anmeldedaten erstellen → OAuth-Client-ID → Typ „Desktop-App“.**
   Client-ID und Client-Secret notieren.
5. Auf deinem PC: `python scripts/setup_youtube.py`, Kontonamen (z. B. `bodyfromtheinside_yt`),
   Client-ID und Client-Secret eingeben und im Browser den gewünschten Kanal wählen.
6. Die ausgegebenen Werte als Secrets eintragen.
7. **Weitere Kanäle:** Skript erneut ausführen, anderen Kontonamen eingeben und beim
   Anmelden den anderen Kanal wählen. Nur der neue `…_REFRESH_TOKEN` kommt dazu.

> **Hinweis:** Bei neuen, von Google nicht geprüften API-Projekten setzt YouTube hochgeladene
> Videos eventuell automatisch auf **privat**. Für öffentliche Uploads stellst du bei Google
> einen „YouTube API Services Audit“-Antrag (kostenlos). Bis dahin kannst du die Videos in
> YouTube Studio mit einem Klick auf öffentlich stellen.

### 2. Instagram (Business-/Creator-Konto)

Voraussetzung: Dein Instagram-Konto ist ein Business- oder Creator-Konto und mit einer
**Facebook-Seite** verbunden.

1. Auf <https://developers.facebook.com> → **Meine Apps → App erstellen**, Typ „Business“
   (bzw. Anwendungsfall „Andere“ → „Business“).
2. In der App das Produkt **„Instagram“ / „Instagram Graph API“** hinzufügen.
   Die App kann im **Entwicklungsmodus** bleiben, für deine eigenen Konten reicht das.
3. **App-Einstellungen → Allgemein:** App-ID und App-Geheimcode notieren.
4. Den **Graph-API-Explorer** öffnen (<https://developers.facebook.com/tools/explorer>),
   deine App wählen und einen Nutzer-Token mit diesen Berechtigungen erzeugen:
   `instagram_basic`, `instagram_content_publish`, `pages_show_list`,
   `pages_read_engagement`, `business_management`.
5. Auf deinem PC: `python scripts/setup_instagram.py`, App-ID, Geheimcode und Token eingeben.
6. Das Skript gibt die Secrets für **alle** Instagram-Konten aus, die mit deinen
   Facebook-Seiten verbunden sind. Für jedes Konto, das du nutzen willst, die beiden Werte
   als Secrets eintragen. Diese Seiten-Tokens laufen nicht ab, solange du dein Passwort nicht
   änderst und die App-Berechtigung nicht entziehst.
7. **Weitere Konten später:** Konto mit einer Facebook-Seite verbinden, Schritte 4–6 wiederholen.

Limit von Instagram: höchstens 50 API-Posts pro Konto und 24 Stunden.

### 3. TikTok

1. Auf <https://developers.tiktok.com> → **Manage apps → Connect an app** (App anlegen).
2. Produkte hinzufügen: **Login Kit** und **Content Posting API**.
   Bei der Content Posting API **„Direct Post“** aktivieren.
3. Scopes: `user.info.basic`, `video.upload`, `video.publish`.
4. Bei Login Kit als **Redirect URI** `https://github.com/Hossein-creator/tool` eintragen.
5. Client Key und Client Secret notieren.
6. Auf deinem PC: `python scripts/setup_tiktok.py`, Kontonamen (z. B. `bodyfromtheinside_tt`) und
   Werte eingeben, den Link öffnen, erlauben und danach die komplette Adresse aus der
   Browser-Adresszeile einfügen.
7. Ausgegebene Werte als Secrets eintragen. Der Refresh-Token gilt ca. 1 Jahr, danach
   Schritt 6 wiederholen.
8. **Weitere Konten:** Im Browser bei TikTok abmelden, mit dem anderen Konto anmelden und
   Schritt 6 mit anderem Kontonamen wiederholen. Solange die App im Sandbox-Modus ist,
   musst du jedes Konto im Developer-Portal als Testnutzer („Target users“) eintragen.

9. **`GH_SECRETS_TOKEN` (einmalig):** TikTok ersetzt den Refresh-Token bei jeder Erneuerung
   und macht den alten ungültig. Das Tool schreibt den neuen deshalb selbst in die GitHub
   Secrets. Dafür: GitHub → Profilbild → **Settings → Developer settings → Personal access
   tokens → Fine-grained tokens → Generate new token**. Repository access: **Only select
   repositories → tool**. Permissions: **Secrets → Read and write**. Ablaufdatum möglichst
   lang. Den Token als Secret `GH_SECRETS_TOKEN` eintragen.

> **Entwurf oder direkt?** In `accounts.yml` steht beim TikTok-Konto `mode: auto`: Das Tool
> versucht, direkt mit Text und Hashtags zu posten. Solange TikTok die App nicht geprüft hat
> (Fehler `unaudited_client_can_only_post_to_private_accounts`), schickt es das Video stattdessen
> als Entwurf in deinen TikTok-Posteingang. TikTok nimmt bei Entwürfen keinen Text an; der Text
> zum Kopieren steht dann in der Zusammenfassung des Workflow-Laufs (Actions → Lauf öffnen).
> `mode: draft` = immer Entwurf, `mode: direct` = immer direkt.

### 4. Testen

**Actions → „Videos posten“ → Run workflow** mit Haken bei „Nur anzeigen“ zeigt für jedes
Konto, ob es bereit ist oder welche Secrets fehlen, und was gepostet würde, ohne etwas
zu posten.

---

## Einen Post planen

Einen Eintrag in `schedule.yml` unter `posts:` hinzufügen:

```yaml
posts:
  - id: 2026-12-15-herz
    video: https://raw.githubusercontent.com/Hossein-creator/<video-repo>/main/2026-12/2026-12-15-herz.mp4
    publish_at: "2026-12-15 18:00"
    accounts: [bodyfromtheinside_ig, bodyfromtheinside_tt, bodyfromtheinside_yt]   # Namen aus accounts.yml
    caption: |
      Was dein Herz an einem Tag leistet ...
      #körper #gesundheit #shorts
    youtube:
      title: "Was dein Herz an einem Tag leistet ... #shorts"
```

Alle Optionen stehen als Beispiel in `schedule.yml`. Einen geplanten Post kannst du vorher
jederzeit ändern, löschen oder mit `enabled: false` pausieren.

Für verschiedene Konten mit unterschiedlichen Captions (z. B. deutsch und englisch)
einfach zwei Einträge mit eigener `id` anlegen.

### Vorschaubild (Cover)

Liegt neben dem Video ein Bild `videos/<id>.jpg` (oder `.png`), wird es automatisch als
Vorschaubild benutzt. Ein anderes Bild gibst du mit `cover: videos/bild.jpg` an.
Format: JPG oder PNG, 9:16 (1080x1920), unter 2 MB. `--check` prüft das.

| Plattform | Was passiert |
|---|---|
| YouTube | Bild wird nach dem Upload als Vorschaubild gesetzt. Der Kanal muss dafür unter [youtube.com/verify](https://www.youtube.com/verify) per Telefon bestätigt sein. |
| Instagram | Bild wird als Reel-Cover mitgeschickt (öffentlicher Link aus diesem Repo). Ohne Bild: Bild aus dem Video bei `instagram.thumb_offset` (Standard 0 ms). |
| TikTok | Eigene Bilder erlaubt TikTok nicht. Es nimmt das Bild aus dem Video bei `tiktok.cover_timestamp_ms` (Standard 0 ms, dort ist unser Cover). |

Klappt das Vorschaubild nicht, bleibt der Post trotzdem gepostet. In `state/posted.json`
steht dann `"thumbnail": "failed"` mit `"thumbnail_error"`.

**Für schon gepostete YouTube-Videos:** Actions → **YouTube-Vorschaubild setzen** →
**Run workflow** → Video-ID (z. B. `piU4u2PtT3M`) und Bilddatei (z. B.
`videos/2026-12-12-mosquito-bite.jpg`) eintragen. Instagram und TikTok erlauben kein
nachträgliches Ändern über die Schnittstelle.

Lokal prüfen:

```bash
pip install -r requirements.txt
python scripts/post.py --check
python scripts/post.py --accounts
python scripts/post.py --dry-run --now "2026-12-15 18:05"
```

## Gut zu wissen

- GitHubs Zeitplan kann sich um einige Minuten verspäten. Ein Post für 18:00 erscheint
  meist zwischen 18:00 und 18:20.
- Videos, auf die ein geplanter Post per Link zeigt, erst löschen, wenn sie in
  `state/posted.json` auf allen Konten als `done` stehen.
- Videos in diesem öffentlichen Repo sind für jeden sichtbar, auch vor dem Posten.
