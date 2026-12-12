#!/usr/bin/env python3
"""Postet fällige Videos aus schedule.yml auf Instagram-, TikTok- und YouTube-Konten.

Aufrufe:
    python scripts/post.py --check        # nur schedule.yml prüfen
    python scripts/post.py --dry-run      # zeigen, was jetzt gepostet würde
    python scripts/post.py                # fällige Posts wirklich posten

Die Konten stehen in accounts.yml. Zugangsdaten kommen ausschließlich aus
GitHub Secrets (im Workflow einzeln als Umgebungsvariablen übergeben).
Der Status jedes Posts pro Konto steht in state/posted.json, damit nichts
doppelt gepostet wird.
"""
from __future__ import annotations

import argparse
import base64
import struct
import datetime as dt
import json
import os
import pathlib
import re
import sys
import tempfile
import time
import urllib.parse
from zoneinfo import ZoneInfo

import requests
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCHEDULE_FILE = ROOT / "schedule.yml"
ACCOUNTS_FILE = ROOT / "accounts.yml"
STATE_FILE = ROOT / "state" / "posted.json"

PLATFORMS = ("instagram", "tiktok", "youtube")
MAX_ATTEMPTS = 3
DEFAULT_MAX_DELAY_HOURS = 12
POLL_SECONDS = 10
COVER_EXTENSIONS = (".jpg", ".jpeg", ".png")
COVER_MAX_BYTES = 2 * 1024 * 1024  # YouTube-Grenze für Vorschaubilder
DEFAULT_REPO = "Hossein-creator/tool"  # für den öffentlichen raw-Link außerhalb von GitHub Actions
POLL_TIMEOUT = 15 * 60

ACCOUNT_ID = re.compile(r"^[a-z][a-z0-9_]{0,40}$")

# Zugangsdaten je Plattform: (Schlüssel, Secret-Name). "{A}" wird durch den
# Kontonamen in Großbuchstaben ersetzt, z. B. BODYFROMTHEINSIDE_IG_ACCESS_TOKEN (Konto bodyfromtheinside_ig).
# Secrets ohne "{A}" gelten für alle Konten der Plattform (die App-Daten).
SECRET_NAMES = {
    "instagram": {"user_id": "{A}_USER_ID", "access_token": "{A}_ACCESS_TOKEN"},
    "tiktok": {
        "client_key": "TIKTOK_CLIENT_KEY",
        "client_secret": "TIKTOK_CLIENT_SECRET",
        "refresh_token": "{A}_REFRESH_TOKEN",
        # TikTok ersetzt den Refresh-Token bei jeder Erneuerung. Mit diesem
        # GitHub-Token schreibt das Tool den neuen direkt in die GitHub Secrets.
        "secrets_token": "GH_SECRETS_TOKEN",
    },
    "youtube": {
        "client_id": "YT_CLIENT_ID",
        "client_secret": "YT_CLIENT_SECRET",
        "refresh_token": "{A}_REFRESH_TOKEN",
    },
}

http = requests.Session()


class PostError(Exception):
    """Fehler beim Posten auf einer Plattform."""


# --------------------------------------------------------------------------
# schedule.yml lesen und prüfen
# --------------------------------------------------------------------------

def load_schedule(path: pathlib.Path = SCHEDULE_FILE):
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    tz = ZoneInfo(data.get("timezone", "Europe/Berlin"))
    max_delay = float(data.get("max_delay_hours", DEFAULT_MAX_DELAY_HOURS))
    posts = data.get("posts") or []
    return tz, max_delay, posts


def load_accounts(path: pathlib.Path = ACCOUNTS_FILE) -> dict:
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    return data.get("accounts") or {}


def validate_accounts(accounts: dict) -> list[str]:
    errors = []
    for aid, acc in accounts.items():
        if not ACCOUNT_ID.match(str(aid)):
            errors.append(f"Konto '{aid}': Name nur aus a-z, 0-9 und _ (mit Buchstabe am Anfang)")
        elif str(aid).startswith("github"):
            errors.append(f"Konto '{aid}': darf nicht mit 'github' beginnen (GitHub verbietet solche Secret-Namen)")
        if not isinstance(acc, dict) or acc.get("platform") not in PLATFORMS:
            errors.append(f"Konto '{aid}': 'platform' muss instagram, tiktok oder youtube sein")
        elif acc.get("mode", "direct") not in ("direct", "draft", "auto"):
            errors.append(f"Konto '{aid}': 'mode' muss direct, draft oder auto sein")
        if isinstance(acc, dict) and not isinstance(acc.get("enabled", True), bool):
            errors.append(f"Konto '{aid}': 'enabled' muss true oder false sein")
    return errors


def account_enabled(acc) -> bool:
    """Konten mit `enabled: false` in accounts.yml werden vom Tool nicht bespielt."""
    return not (isinstance(acc, dict) and acc.get("enabled", True) is False)


def parse_time(value, tz) -> dt.datetime:
    if isinstance(value, dt.datetime):
        t = value
    else:
        t = dt.datetime.fromisoformat(str(value).strip().replace(" ", "T", 1))
    if t.tzinfo is None:
        t = t.replace(tzinfo=tz)
    return t


def is_url(video: str) -> bool:
    return video.startswith(("http://", "https://"))


# --------------------------------------------------------------------------
# Cover / Vorschaubild
# --------------------------------------------------------------------------

def image_size(path: pathlib.Path) -> tuple[int, int] | None:
    """(Breite, Höhe) einer JPG- oder PNG-Datei, ohne Zusatzbibliothek."""
    with open(path, "rb") as f:
        head = f.read(26)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            byte = f.read(1)
            while byte and byte != b"\xff":
                byte = f.read(1)
            while byte == b"\xff":
                byte = f.read(1)
            if not byte:
                return None
            marker = byte[0]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                continue
            length = struct.unpack(">H", f.read(2))[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">xHH", f.read(5))
                return width, height
            f.seek(length - 2, 1)


def cover_path(post) -> str | None:
    """Cover aus dem Feld 'cover', sonst automatisch videos/<id>.jpg|.jpeg|.png."""
    if post.get("cover"):
        return str(post["cover"])
    for ext in COVER_EXTENSIONS:
        candidate = f"videos/{post.get('id')}{ext}"
        if (ROOT / candidate).is_file():
            return candidate
    return None


def check_cover_file(path: pathlib.Path) -> list[str]:
    """Fehler für eine lokale Cover-Datei (Format, Größe, 9:16)."""
    if path.suffix.lower() not in COVER_EXTENSIONS:
        return [f"Cover '{path.name}' muss .jpg oder .png sein"]
    if not path.is_file():
        return [f"Cover '{path}' nicht gefunden"]
    errors = []
    if path.stat().st_size > COVER_MAX_BYTES:
        errors.append(f"Cover '{path.name}' ist größer als 2 MB (YouTube-Grenze)")
    size = image_size(path)
    if size is None:
        errors.append(f"Cover '{path.name}' ist kein lesbares JPG/PNG")
    else:
        w, h = size
        if abs(w * 16 - h * 9) > max(w, h) // 100:
            errors.append(f"Cover '{path.name}' ist {w}x{h}, erwartet 9:16 (1080x1920)")
    return errors


def cover_bytes(post) -> tuple[bytes, str] | None:
    """(Bilddaten, MIME-Typ) des Covers oder None."""
    src = cover_path(post)
    if not src:
        return None
    if is_url(src):
        r = http.get(src, timeout=120)
        if r.status_code != 200:
            raise PostError(f"Cover konnte nicht geladen werden ({r.status_code}): {src}")
        data = r.content
    else:
        data = (ROOT / src).read_bytes()
    ext = pathlib.Path(urllib.parse.urlparse(src).path).suffix.lower()
    return data, "image/png" if ext == ".png" else "image/jpeg"


def public_url(src: str | None) -> str | None:
    """Öffentlicher raw-Link für eine Datei aus diesem (öffentlichen) Repo."""
    if not src:
        return None
    if is_url(src):
        return src
    repo = os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO
    ref = os.environ.get("GITHUB_SHA") or "main"
    return f"https://raw.githubusercontent.com/{repo}/{ref}/{urllib.parse.quote(src)}"


def cover_public_url(post) -> str | None:
    """Öffentlicher Link aufs Cover (Instagram lädt es selbst herunter)."""
    return public_url(cover_path(post))


def url_status(url: str):
    try:
        return http.head(url, allow_redirects=True, timeout=30).status_code
    except requests.RequestException as e:
        return str(e)[:100]


def validate(posts, tz, accounts: dict) -> list[str]:
    errors = validate_accounts(accounts)
    seen = set()
    for i, p in enumerate(posts):
        where = f"Post #{i + 1}"
        if not isinstance(p, dict):
            errors.append(f"{where}: muss ein Eintrag mit Feldern sein")
            continue
        pid = p.get("id")
        if not pid or not isinstance(pid, str):
            errors.append(f"{where}: 'id' fehlt")
        elif pid in seen:
            errors.append(f"{where}: id '{pid}' kommt doppelt vor")
        else:
            seen.add(pid)
            where = f"Post '{pid}'"
        video = p.get("video")
        if not video:
            errors.append(f"{where}: 'video' fehlt")
        elif not is_url(str(video)) and not (ROOT / str(video)).is_file():
            errors.append(f"{where}: Videodatei '{video}' nicht gefunden")
        cover = cover_path(p)
        if cover and not is_url(cover):
            errors += [f"{where}: {e}" for e in check_cover_file(ROOT / cover)]
        elif cover and pathlib.Path(urllib.parse.urlparse(cover).path).suffix.lower() not in COVER_EXTENSIONS:
            errors.append(f"{where}: Cover muss .jpg oder .png sein")
        try:
            parse_time(p.get("publish_at"), tz)
        except (TypeError, ValueError):
            errors.append(f"{where}: 'publish_at' fehlt oder ist ungültig (Format: 2026-12-15 18:00)")
        targets = p.get("accounts")
        if not targets or not isinstance(targets, list):
            errors.append(f"{where}: 'accounts' fehlt (Konten aus accounts.yml, z. B. [bodyfromtheinside_ig])")
        else:
            for aid in targets:
                if aid not in accounts:
                    errors.append(f"{where}: Konto '{aid}' steht nicht in accounts.yml")
            if len(set(targets)) != len(targets):
                errors.append(f"{where}: ein Konto ist doppelt eingetragen")
        caption = str(p.get("caption") or "")
        if len(caption) > 2200:
            errors.append(f"{where}: 'caption' ist länger als 2200 Zeichen")
        if caption.count("#") > 30:
            errors.append(f"{where}: Instagram erlaubt höchstens 30 Hashtags")
        yt = p.get("youtube") or {}
        if len(youtube_title(p)) > 100:
            errors.append(f"{where}: YouTube-Titel ist länger als 100 Zeichen")
        if yt.get("privacy", "public") not in ("public", "unlisted", "private"):
            errors.append(f"{where}: youtube.privacy muss public, unlisted oder private sein")
    return errors


def youtube_title(post) -> str:
    yt = post.get("youtube") or {}
    if yt.get("title"):
        return str(yt["title"])
    first_line = str(post.get("caption") or post.get("id") or "").strip().splitlines()
    return (first_line[0] if first_line else str(post.get("id")))[:100]


# --------------------------------------------------------------------------
# Status (state/posted.json)
# --------------------------------------------------------------------------

def load_state(path: pathlib.Path = STATE_FILE) -> dict:
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8") or "{}")
    return {}


def save_state(state: dict, path: pathlib.Path = STATE_FILE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")


def account_status(state, pid, account) -> dict:
    return state.get(pid, {}).get(account, {})


def is_open(entry: dict) -> bool:
    """True, wenn diese Plattform für diesen Post noch gepostet werden soll."""
    status = entry.get("status")
    # SEND_TO_USER_INBOX/PUBLISH_COMPLETE: ältere TikTok-Einträge, bei denen der
    # Plattform-Status "done" überschrieben hatte. Sie sind gepostet.
    if status in ("done", "skipped", "failed", "SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
        return False
    return entry.get("attempts", 0) < MAX_ATTEMPTS


WORKFLOW_FILE = ROOT / ".github" / "workflows" / "post.yml"


def secret(name: str) -> str | None:
    """Liest ein Secret aus der Umgebung (im Workflow aus GitHub Secrets gesetzt)."""
    return os.environ.get(name) or None


THUMBNAIL_WORKFLOW_FILE = ROOT / ".github" / "workflows" / "thumbnail.yml"


def workflow_missing_secrets(accounts: dict, path=WORKFLOW_FILE, platforms=PLATFORMS) -> list[str]:
    """Secret-Namen, die ein Konto braucht, die der Workflow aber nicht übergibt."""
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    passed = set(re.findall(r"^\s*([A-Z0-9_]+):\s*\$\{\{\s*secrets\.\1\s*\}\}", text, re.M))
    needed = []
    for aid, acc in accounts.items():
        if isinstance(acc, dict) and acc.get("platform") in platforms:
            for name in secret_names(aid, acc["platform"]).values():
                if name not in passed and name not in needed:
                    needed.append(name)
    return needed


def secret_names(account_id: str, platform: str) -> dict:
    prefix = account_id.upper()
    return {k: v.replace("{A}", prefix) for k, v in SECRET_NAMES[platform].items()}


def credentials(account_id: str, platform: str) -> tuple[dict, list[str]]:
    """(Zugangsdaten, fehlende Secret-Namen) für ein Konto."""
    creds, missing = {}, []
    for key, name in secret_names(account_id, platform).items():
        value = secret(name)
        if value:
            creds[key] = value
        else:
            missing.append(name)
    return creds, missing


def due_jobs(posts, state, tz, now, max_delay_hours):
    """Liefert (post, konto, zu_spät) für alle fälligen offenen Jobs."""
    jobs = []
    for p in posts:
        if p.get("enabled", True) is False:
            continue
        when = parse_time(p["publish_at"], tz)
        if when > now:
            continue
        too_late = now - when > dt.timedelta(hours=max_delay_hours)
        for aid in p["accounts"]:
            if is_open(account_status(state, p["id"], aid)):
                jobs.append((p, aid, too_late))
    return jobs


# --------------------------------------------------------------------------
# Videodatei bereitstellen
# --------------------------------------------------------------------------

def local_video(post, tmpdir: pathlib.Path) -> pathlib.Path:
    video = str(post["video"])
    if not is_url(video):
        return ROOT / video
    name = pathlib.Path(urllib.parse.urlparse(video).path).name or "video.mp4"
    target = tmpdir / f"{post['id']}-{name}"
    if not target.exists():
        with http.get(video, stream=True, timeout=120) as r:
            if r.status_code != 200:
                raise PostError(f"Video konnte nicht geladen werden ({r.status_code}): {video}")
            with open(target, "wb") as f:
                for chunk in r.iter_content(1024 * 1024):
                    f.write(chunk)
    return target


# --------------------------------------------------------------------------
# Instagram (Graph API, Reels per Resumable Upload)
# --------------------------------------------------------------------------

def _graph_json(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        raise PostError(f"Instagram: unerwartete Antwort ({r.status_code}): {r.text[:300]}")
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", data)
        raise PostError(f"Instagram: {err.get('message', err)}")
    return data


def post_instagram(post, video_path: pathlib.Path, creds: dict) -> dict:
    host = os.environ.get("IG_GRAPH_HOST", "graph.facebook.com")
    ver = os.environ.get("IG_API_VERSION", "v23.0")
    base = f"https://{host}/{ver}"
    token = creds["access_token"]
    uid = creds["user_id"]
    opts = post.get("instagram") or {}

    # Bevorzugt holt Instagram das Video selbst über den öffentlichen Link
    # (Standardweg der API); nur ohne erreichbaren Link wird direkt hochgeladen.
    video_url = public_url(str(post["video"]))
    if video_url and url_status(video_url) != 200:
        video_url = None
    params = {
        "media_type": "REELS",
        "caption": str(opts.get("caption") or post.get("caption") or ""),
        "share_to_feed": "true" if opts.get("share_to_feed", True) else "false",
        "access_token": token,
    }
    if video_url:
        params["video_url"] = video_url
    else:
        params["upload_type"] = "resumable"
    thumb = {}
    cover = cover_public_url(post)
    if cover:
        code = url_status(cover)
        if code == 200:
            params["cover_url"] = cover
            thumb = {"thumbnail": "done", "cover_url": cover}
        else:
            thumb = {"thumbnail": "failed", "thumbnail_error": f"Cover-Link nicht erreichbar ({code}): {cover}"}
            print(f"  Hinweis: {thumb['thumbnail_error']}, nehme Bild aus dem Video")
    if "cover_url" not in params:
        params["thumb_offset"] = str(int(opts.get("thumb_offset", 0)))
    container = _graph_json(http.post(f"{base}/{uid}/media", data=params, timeout=60))
    cid = container["id"]
    if not video_url:
        upload_uri = container.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{ver}/{cid}"
        size = video_path.stat().st_size
        with open(video_path, "rb") as f:
            r = http.post(
                upload_uri,
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)},
                data=f,
                timeout=600,
            )
        up = _graph_json(r)
        if up.get("success") is False:
            raise PostError(f"Instagram: Upload fehlgeschlagen: {up}")

    deadline = time.monotonic() + POLL_TIMEOUT
    while True:
        st = _graph_json(http.get(f"{base}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60))
        code = st.get("status_code")
        if code == "FINISHED":
            break
        if code in ("ERROR", "EXPIRED"):
            raise PostError(f"Instagram: Verarbeitung fehlgeschlagen: {st.get('status')}")
        if time.monotonic() > deadline:
            raise PostError("Instagram: Verarbeitung dauert zu lange (Timeout)")
        time.sleep(POLL_SECONDS)

    pub = _graph_json(http.post(f"{base}/{uid}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=60))
    media_id = pub["id"]
    link = None
    try:
        link = _graph_json(http.get(f"{base}/{media_id}", params={"fields": "permalink", "access_token": token}, timeout=60)).get("permalink")
    except PostError:
        pass
    return {"id": media_id, "url": link, **thumb}


# --------------------------------------------------------------------------
# TikTok (Content Posting API, Direct Post)
# --------------------------------------------------------------------------

TIKTOK_API = "https://open.tiktokapis.com"


def _tiktok_json(r: requests.Response) -> dict:
    try:
        data = r.json()
    except ValueError:
        raise PostError(f"TikTok: unerwartete Antwort ({r.status_code}): {r.text[:300]}")
    err = data.get("error") or {}
    if r.status_code >= 400 or (err and err.get("code") not in (None, "ok")):
        raise PostError(f"TikTok: {err.get('code')}: {err.get('message') or data}")
    return data.get("data") or {}


def tiktok_chunks(size: int) -> tuple[int, int]:
    """(chunk_size, total_chunk_count) nach TikTok-Regeln: Stücke 5–64 MB,
    das letzte Stück nimmt den Rest auf; kleine Videos in einem Stück."""
    single_max = 64 * 1024 * 1024
    if size <= single_max:
        return size, 1
    chunk = 10 * 1024 * 1024
    return chunk, size // chunk


_tiktok_access = {}  # Secret-Name des Refresh-Tokens -> Access-Token (gilt für diesen Lauf)


def update_github_secret(name: str, value: str, token: str | None) -> None:
    """Schreibt ein Secret verschlüsselt in die GitHub Secrets dieses Repos."""
    if not token:
        raise PostError("GH_SECRETS_TOKEN fehlt")
    from nacl import encoding, public

    repo = os.environ.get("GITHUB_REPOSITORY") or DEFAULT_REPO
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
               "X-GitHub-Api-Version": "2022-11-28"}
    r = http.get(f"https://api.github.com/repos/{repo}/actions/secrets/public-key", headers=headers, timeout=30)
    if r.status_code != 200:
        raise PostError(f"Schlüssel für GitHub Secrets nicht lesbar ({r.status_code}): {r.text[:200]}")
    key = r.json()
    box = public.SealedBox(public.PublicKey(key["key"].encode(), encoding.Base64Encoder()))
    encrypted = base64.b64encode(box.encrypt(value.encode())).decode()
    r = http.put(f"https://api.github.com/repos/{repo}/actions/secrets/{name}", headers=headers,
                 json={"encrypted_value": encrypted, "key_id": key["key_id"]}, timeout=30)
    if r.status_code not in (201, 204):
        raise PostError(f"GitHub Secret {name} nicht gespeichert ({r.status_code}): {r.text[:200]}")


def tiktok_access_token(creds: dict) -> str:
    """Erneuert das Access-Token und speichert den neuen Refresh-Token in GitHub."""
    name = creds.get("token_name") or "TIKTOK_REFRESH_TOKEN"
    if name in _tiktok_access:
        return _tiktok_access[name]
    r = http.post(
        f"{TIKTOK_API}/v2/oauth/token/",
        data={
            "client_key": creds["client_key"],
            "client_secret": creds["client_secret"],
            "grant_type": "refresh_token",
            "refresh_token": creds["refresh_token"],
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=60,
    )
    data = r.json() if r.content else {}
    if "access_token" not in data:
        raise PostError(f"TikTok: Token konnte nicht erneuert werden: {data.get('error_description') or data}. "
                        "TikTok neu verbinden: scripts/setup_tiktok.py ausführen und das Secret ersetzen.")
    new = data.get("refresh_token")
    if new and new != creds["refresh_token"]:
        try:
            update_github_secret(name, new, creds.get("secrets_token"))
        except Exception as e:  # noqa: BLE001
            print(f"  WARNUNG: neuer TikTok-Refresh-Token nicht gespeichert ({e}). "
                  "Beim nächsten Lauf muss TikTok eventuell neu verbunden werden.")
    _tiktok_access[name] = data["access_token"]
    return data["access_token"]


def _tiktok_upload(headers: dict, init_url: str, body: dict, video_path: pathlib.Path, done: tuple) -> dict:
    """Video bei TikTok anmelden, in Teilen hochladen und auf den Status warten."""
    size = video_path.stat().st_size
    chunk_size, count = tiktok_chunks(size)
    body = dict(body, source_info={"source": "FILE_UPLOAD", "video_size": size,
                                   "chunk_size": chunk_size, "total_chunk_count": count})
    init = _tiktok_json(http.post(f"{TIKTOK_API}{init_url}", headers=headers, json=body, timeout=60))
    publish_id, upload_url = init["publish_id"], init["upload_url"]

    with open(video_path, "rb") as f:
        for i in range(count):
            start = i * chunk_size
            end = size - 1 if i == count - 1 else start + chunk_size - 1
            f.seek(start)
            part = f.read(end - start + 1)
            r = http.put(
                upload_url,
                headers={
                    "Content-Type": "video/mp4",
                    "Content-Length": str(len(part)),
                    "Content-Range": f"bytes {start}-{end}/{size}",
                },
                data=part,
                timeout=600,
            )
            if r.status_code not in (200, 201, 206):
                raise PostError(f"TikTok: Upload von Teil {i + 1}/{count} fehlgeschlagen ({r.status_code}): {r.text[:300]}")

    # Ab hier ist das Video bei TikTok eingereicht. Ein erneuter Versuch würde es
    # doppelt posten, deshalb gilt der Post auch bei Timeout als erledigt.
    deadline = time.monotonic() + POLL_TIMEOUT
    status = "PROCESSING_UPLOAD"
    while time.monotonic() < deadline:
        st = _tiktok_json(http.post(f"{TIKTOK_API}/v2/post/publish/status/fetch/", headers=headers,
                                    json={"publish_id": publish_id}, timeout=60))
        status = st.get("status", status)
        if status in done:
            break
        if status == "FAILED":
            raise PostError(f"TikTok: Veröffentlichung fehlgeschlagen: {st.get('fail_reason')}")
        time.sleep(POLL_SECONDS)
    return {"id": publish_id, "status": status}


def post_tiktok(post, video_path: pathlib.Path, creds: dict) -> dict:
    token = tiktok_access_token(creds)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"}
    opts = post.get("tiktok") or {}

    mode = opts.get("mode") or creds.get("mode") or "direct"
    if mode == "draft":
        return _tiktok_draft(post, headers, video_path)
    try:
        return _tiktok_direct(post, video_path, headers, opts, creds)
    except PostError as e:
        # "auto": solange TikTok die App nicht geprüft hat, lehnt es Direkt-Posts
        # auf öffentliche Konten ab; dann als Entwurf schicken.
        if mode == "auto" and "unaudited" in str(e):
            print("  Hinweis: TikTok-App noch nicht geprüft, Text/Hashtags gehen nicht mit, schicke als Entwurf.")
            return _tiktok_draft(post, headers, video_path)
        raise


def _tiktok_draft(post, headers: dict, video_path: pathlib.Path) -> dict:
    """Entwurf: landet im TikTok-Posteingang, dort von Hand veröffentlichen.
    TikTok nimmt dabei keinen Text an, daher die Caption ins Protokoll schreiben."""
    res = _tiktok_upload(headers, "/v2/post/publish/inbox/video/init/", {}, video_path,
                         done=("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"))
    caption = str((post.get("tiktok") or {}).get("caption") or post.get("caption") or "")
    print("  Text zum Einfügen in TikTok:\n" + caption)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as f:
            f.write(f"### TikTok-Entwurf {post.get('id')}: Text zum Kopieren\n\n```\n{caption}\n```\n\n")
    return {**res, "mode": "draft", "thumbnail": "in der App wählen (erstes Bild)"}


def _tiktok_direct(post, video_path: pathlib.Path, headers: dict, opts: dict, creds: dict) -> dict:
    info = _tiktok_json(http.post(f"{TIKTOK_API}/v2/post/publish/creator_info/query/", headers=headers, timeout=60))
    privacy = opts.get("privacy") or creds.get("privacy") or os.environ.get("TIKTOK_PRIVACY") or "PUBLIC_TO_EVERYONE"
    allowed = info.get("privacy_level_options") or []
    if allowed and privacy not in allowed:
        if privacy == "PUBLIC_TO_EVERYONE" and "SELF_ONLY" in allowed:
            # Solange TikTok die App nicht geprüft hat, ist nur "privat" erlaubt.
            print("  Hinweis: TikTok erlaubt noch keine öffentlichen Posts (App-Audit fehlt), poste privat.")
            privacy = "SELF_ONLY"
        else:
            raise PostError(f"TikTok: Sichtbarkeit '{privacy}' nicht erlaubt, möglich: {', '.join(allowed)}")

    cover_ms = int(opts.get("cover_timestamp_ms", 0))
    body = {
        "post_info": {
            "title": str(opts.get("caption") or post.get("caption") or "")[:2200],
            "privacy_level": privacy,
            "disable_duet": bool(opts.get("disable_duet", False)),
            "disable_stitch": bool(opts.get("disable_stitch", False)),
            "disable_comment": bool(opts.get("disable_comment", False)),
            # Eigenes Bild erlaubt TikTok nicht, nur ein Bild aus dem Video.
            # Unsere Videos zeigen das Cover bei 0 ms.
            "video_cover_timestamp_ms": cover_ms,
        },
    }
    res = _tiktok_upload(headers, "/v2/post/publish/video/init/", body, video_path, done=("PUBLISH_COMPLETE",))
    return {**res, "privacy": privacy, "thumbnail": "done", "cover_timestamp_ms": cover_ms}


# --------------------------------------------------------------------------
# YouTube (Data API v3, Resumable Upload)
# --------------------------------------------------------------------------

def youtube_access_token(creds: dict) -> str:
    r = http.post(
        "https://oauth2.googleapis.com/token",
        data={
            "client_id": creds["client_id"],
            "client_secret": creds["client_secret"],
            "refresh_token": creds["refresh_token"],
            "grant_type": "refresh_token",
        },
        timeout=60,
    )
    data = r.json() if r.content else {}
    if "access_token" not in data:
        raise PostError(f"YouTube: Token konnte nicht erneuert werden: {data.get('error_description') or data}")
    return data["access_token"]


def post_youtube(post, video_path: pathlib.Path, creds: dict) -> dict:
    token = youtube_access_token(creds)
    opts = post.get("youtube") or {}
    size = video_path.stat().st_size
    meta = {
        "snippet": {
            "title": youtube_title(post),
            "description": str(opts.get("description") or post.get("caption") or ""),
            "tags": [str(t) for t in opts.get("tags", [])],
            "categoryId": str(opts.get("category_id", "27")),  # 27 = Bildung
        },
        "status": {
            "privacyStatus": opts.get("privacy", "public"),
            "selfDeclaredMadeForKids": bool(opts.get("made_for_kids", False)),
        },
    }
    r = http.post(
        "https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json; charset=UTF-8",
            "X-Upload-Content-Type": "video/mp4",
            "X-Upload-Content-Length": str(size),
        },
        json=meta,
        timeout=60,
    )
    if r.status_code != 200 or "Location" not in r.headers:
        raise PostError(f"YouTube: Upload konnte nicht gestartet werden ({r.status_code}): {r.text[:300]}")
    with open(video_path, "rb") as f:
        r = http.put(
            r.headers["Location"],
            headers={"Authorization": f"Bearer {token}", "Content-Type": "video/mp4", "Content-Length": str(size)},
            data=f,
            timeout=900,
        )
    if r.status_code not in (200, 201):
        raise PostError(f"YouTube: Upload fehlgeschlagen ({r.status_code}): {r.text[:300]}")
    vid = r.json()["id"]
    result = {"id": vid, "url": f"https://youtube.com/shorts/{vid}", "privacy": r.json().get("status", {}).get("privacyStatus")}
    # Das Video ist oben. Ein Fehler beim Vorschaubild darf den Post nicht
    # scheitern lassen, sonst würde es beim nächsten Lauf doppelt hochgeladen.
    try:
        cover = cover_bytes(post)
        if cover:
            youtube_set_thumbnail(token, vid, *cover)
            result["thumbnail"] = "done"
    except Exception as e:  # noqa: BLE001
        result.update(thumbnail="failed", thumbnail_error=str(e)[:500])
        print(f"  Hinweis: YouTube-Vorschaubild nicht gesetzt: {e}")
    return result


def youtube_set_thumbnail(token: str, video_id: str, data: bytes, mime: str) -> None:
    r = http.post(
        "https://www.googleapis.com/upload/youtube/v3/thumbnails/set",
        params={"videoId": video_id, "uploadType": "media"},
        headers={"Authorization": f"Bearer {token}", "Content-Type": mime, "Content-Length": str(len(data))},
        data=data,
        timeout=120,
    )
    if r.status_code != 200:
        hint = ""
        if r.status_code == 403:
            hint = " (Kanal unter youtube.com/verify per Telefon bestätigen)"
        raise PostError(f"YouTube-Vorschaubild ({r.status_code}){hint}: {r.text[:300]}")


UPLOADERS = {"instagram": post_instagram, "tiktok": post_tiktok, "youtube": post_youtube}


# --------------------------------------------------------------------------
# Ablauf
# --------------------------------------------------------------------------

def now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def run(dry_run: bool, now: dt.datetime | None = None) -> int:
    tz, max_delay, posts = load_schedule()
    accounts = load_accounts()
    errors = validate(posts, tz, accounts)
    if errors:
        print("schedule.yml / accounts.yml enthalten Fehler:")
        for e in errors:
            print(f"  - {e}")
        return 1

    state = load_state()
    now = now or now_utc()
    jobs = due_jobs(posts, state, tz, now, max_delay)
    jobs = [j for j in jobs if account_enabled(accounts[j[1]])]  # ausgeschaltete Konten bleiben offen
    if not jobs:
        print("Nichts fällig.")
        return 0

    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = pathlib.Path(tmp)
        for post, aid, too_late in jobs:
            pid = post["id"]
            platform = accounts[aid]["platform"]
            label = f"{pid} → {aid} ({platform})"
            entry = dict(account_status(state, pid, aid))
            stamp = now_utc().isoformat(timespec="seconds")

            if too_late:
                print(f"[übersprungen] {label}: mehr als {max_delay:g} h überfällig")
                if not dry_run:
                    entry.update(status="skipped", at=stamp, error=f"mehr als {max_delay:g} h überfällig")
                    state.setdefault(pid, {})[aid] = entry
                    save_state(state)
                continue
            creds, missing = credentials(aid, platform)
            if accounts[aid].get("privacy"):
                creds["privacy"] = accounts[aid]["privacy"]
            if platform == "tiktok":
                creds["token_name"] = secret_names(aid, platform)["refresh_token"]
                if accounts[aid].get("mode"):
                    creds["mode"] = accounts[aid]["mode"]
            if missing:
                print(f"[wartet] {label}: Secrets fehlen ({', '.join(missing)})")
                continue
            if dry_run:
                print(f"[dry-run] {label}: würde jetzt gepostet")
                continue

            print(f"[postet] {label} …", flush=True)
            try:
                video = local_video(post, tmpdir)
                result = UPLOADERS[platform](post, video, creds)
            except Exception as e:  # noqa: BLE001 – Fehler pro Konto protokollieren, weitermachen
                failures += 1
                attempts = entry.get("attempts", 0) + 1
                entry.update(attempts=attempts, at=stamp, error=str(e)[:500])
                entry["status"] = "failed" if attempts >= MAX_ATTEMPTS else "retry"
                print(f"[fehler] {label} (Versuch {attempts}/{MAX_ATTEMPTS}): {e}")
            else:
                # "status" der Plattform (z. B. TikTok SEND_TO_USER_INBOX) darf "done" nicht überschreiben.
                if "status" in result:
                    result = {k: v for k, v in result.items() if k != "status"} | {"platform_status": result["status"]}
                entry = {"status": "done", "at": stamp, "attempts": entry.get("attempts", 0) + 1, **result}
                print(f"[fertig] {label}: {result.get('url') or result.get('id')}")
            state.setdefault(pid, {})[aid] = entry
            save_state(state)
    return 1 if failures else 0


def show_accounts() -> int:
    accounts = load_accounts()
    errors = validate_accounts(accounts)
    if not accounts:
        print("Noch keine Konten in accounts.yml.")
    for aid, acc in accounts.items():
        if not isinstance(acc, dict) or acc.get("platform") not in PLATFORMS:
            continue
        _, missing = credentials(aid, acc["platform"])
        status = "bereit" if not missing else "Secrets fehlen: " + ", ".join(missing)
        if not account_enabled(acc):
            status = "ausgeschaltet (enabled: false)"
        label = f" ({acc['name']})" if acc.get("name") else ""
        print(f"{aid}{label} [{acc['platform']}]: {status}")
    for e in errors:
        print(f"Fehler: {e}")
    return 1 if errors else 0


def set_thumbnail(video_id: str, image: str, account: str | None = None) -> int:
    """Vorschaubild eines schon hochgeladenen YouTube-Videos setzen."""
    accounts = load_accounts()
    yt = [a for a, acc in accounts.items() if isinstance(acc, dict) and acc.get("platform") == "youtube"]
    if account is None and len(yt) == 1:
        account = yt[0]
    if account not in yt:
        print(f"YouTube-Konto angeben mit --account, möglich: {', '.join(yt) or '(keins)'}")
        return 1
    path = pathlib.Path(image)
    if not path.is_absolute():
        path = ROOT / path
    errors = check_cover_file(path)
    if errors:
        print("\n".join(f"Fehler: {e}" for e in errors))
        return 1
    creds, missing = credentials(account, "youtube")
    if missing:
        print(f"Secrets fehlen: {', '.join(missing)} (läuft nur in GitHub Actions)")
        return 1
    data = path.read_bytes()
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    try:
        youtube_set_thumbnail(youtube_access_token(creds), video_id, data, mime)
    except PostError as e:
        print(f"[fehler] {video_id}: {e}")
        return 1
    print(f"[fertig] Vorschaubild gesetzt: https://youtube.com/shorts/{video_id} ← {image}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="nur schedule.yml und accounts.yml prüfen")
    ap.add_argument("--accounts", action="store_true", help="Konten und fehlende Secrets anzeigen")
    ap.add_argument("--dry-run", action="store_true", help="nichts posten, nur anzeigen")
    ap.add_argument("--set-thumbnail", nargs=2, metavar=("VIDEO_ID", "BILD"),
                    help="Vorschaubild eines schon geposteten YouTube-Videos setzen")
    ap.add_argument("--account", help="YouTube-Konto für --set-thumbnail (bei nur einem Konto unnötig)")
    ap.add_argument("--now", help="Zeitpunkt simulieren, z. B. '2026-12-15 18:05' (Zeitzone aus schedule.yml)")
    args = ap.parse_args(argv)

    if args.accounts:
        return show_accounts()

    if args.set_thumbnail:
        return set_thumbnail(*args.set_thumbnail, account=args.account)

    if args.check:
        tz, _, posts = load_schedule()
        accounts = load_accounts()
        errors = validate(posts, tz, accounts)
        if not errors:
            for wf, platforms in ((WORKFLOW_FILE, PLATFORMS), (THUMBNAIL_WORKFLOW_FILE, ("youtube",))):
                errors += [f"Secret {n} fehlt in .github/workflows/{wf.name} (Zeile '{n}: ${{{{ secrets.{n} }}}}' ergänzen)"
                           for n in workflow_missing_secrets(accounts, wf, platforms)]
        for e in errors:
            print(f"Fehler: {e}")
        if not errors:
            print(f"Alles in Ordnung ({len(accounts)} Konten, {len(posts)} Posts).")
        return 1 if errors else 0

    now = None
    if args.now:
        tz, _, _ = load_schedule()
        now = parse_time(args.now, tz)
    return run(dry_run=args.dry_run, now=now)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except yaml.YAMLError as e:
        print(f"Eine YAML-Datei (schedule.yml oder accounts.yml) ist ungültig:\n{e}")
        sys.exit(1)
