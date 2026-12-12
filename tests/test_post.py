import datetime as dt
import json
import pathlib
import sys
from zoneinfo import ZoneInfo

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import post  # noqa: E402

TZ = ZoneInfo("Europe/Berlin")
MB = 1024 * 1024


class FakeResponse:
    def __init__(self, status=200, data=None, headers=None, text=""):
        self.status_code = status
        self._data = data
        self.headers = headers or {}
        self.text = text or (json.dumps(data) if data is not None else "")
        self.content = self.text.encode()

    def json(self):
        if self._data is None:
            raise ValueError("no json")
        return self._data


class FakeHttp:
    """Antwortet je nach (Methode, URL-Teil) mit vorbereiteten Antworten."""

    def __init__(self, routes):
        self.routes = routes  # Liste von (method, url_substring, response | list[response])
        self.calls = []

    def _handle(self, method, url, **kw):
        if "data" in kw and hasattr(kw["data"], "read"):
            kw["data"] = kw["data"].read()
        self.calls.append((method, url, kw))
        for m, part, resp in self.routes:
            if m == method and part in url:
                if isinstance(resp, list):
                    return resp.pop(0) if len(resp) > 1 else resp[0]
                return resp
        raise AssertionError(f"unerwarteter Aufruf {method} {url}")

    def get(self, url, **kw):
        return self._handle("GET", url, **kw)

    def post(self, url, **kw):
        return self._handle("POST", url, **kw)

    def put(self, url, **kw):
        return self._handle("PUT", url, **kw)

    def head(self, url, **kw):
        return self._handle("HEAD", url, **kw)


@pytest.fixture(autouse=True)
def fresh_tiktok_cache(monkeypatch):
    monkeypatch.setattr(post, "_tiktok_access", {})


@pytest.fixture
def video(tmp_path):
    f = tmp_path / "v.mp4"
    f.write_bytes(b"x" * 1000)
    return f


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(post.time, "sleep", lambda s: None)


ACCOUNTS = {
    "a_ig": {"platform": "instagram"},
    "a_tt": {"platform": "tiktok"},
    "a_yt": {"platform": "youtube"},
    "b_yt": {"platform": "youtube"},
}


def make_post(**kw):
    p = {
        "id": "p1",
        "video": "https://example.com/v.mp4",
        "publish_at": "2026-12-15 18:00",
        "accounts": ["a_ig", "a_tt", "a_yt"],
        "caption": "Hallo Welt\n#test",
    }
    p.update(kw)
    return p


# ---------------- Plan & Fälligkeit ----------------

def test_validate_ok():
    assert post.validate([make_post()], TZ, ACCOUNTS) == []


def test_validate_errors():
    errs = post.validate([
        make_post(),
        make_post(accounts=["gibtsnicht"], publish_at="morgen"),
        {"id": "x", "video": "videos/fehlt.mp4", "publish_at": "2026-12-15 18:00", "accounts": ["a_yt", "a_yt"]},
    ], TZ, {**ACCOUNTS, "Böse-Name": {"platform": "myspace"}, "github_x": {"platform": "youtube"}})
    text = "\n".join(errs)
    assert "doppelt" in text
    assert "gibtsnicht" in text
    assert "Böse-Name" in text
    assert "github_x" in text
    assert "doppelt eingetragen" in text
    assert "publish_at" in text
    assert "nicht gefunden" in text


def test_due_jobs_respects_time_state_and_delay():
    posts = [make_post(), make_post(id="p2", publish_at="2026-12-20 10:00"), make_post(id="p3", enabled=False)]
    state = {"p1": {"a_ig": {"status": "done"}, "a_tt": {"status": "retry", "attempts": 3}}}
    now = dt.datetime(2026, 12, 15, 18, 5, tzinfo=TZ)
    jobs = post.due_jobs(posts, state, TZ, now, 12)
    assert [(p["id"], pl, late) for p, pl, late in jobs] == [("p1", "a_yt", False)]

    much_later = dt.datetime(2026, 12, 16, 9, 0, tzinfo=TZ)
    jobs = post.due_jobs(posts, state, TZ, much_later, 12)
    assert jobs[0][2] is True


def test_berlin_time_is_used():
    t = post.parse_time("2026-12-15 18:00", TZ)
    assert t.astimezone(dt.timezone.utc).hour == 17  # Winterzeit: UTC+1


def test_tiktok_chunks():
    assert post.tiktok_chunks(3 * MB) == (3 * MB, 1)
    assert post.tiktok_chunks(64 * MB) == (64 * MB, 1)
    size = 105 * MB + 123
    chunk, count = post.tiktok_chunks(size)
    assert chunk == 10 * MB and count == 10
    last = size - chunk * (count - 1)
    assert 5 * MB <= last <= 128 * MB


def test_youtube_title_defaults_to_first_caption_line():
    assert post.youtube_title(make_post()) == "Hallo Welt"
    assert post.youtube_title(make_post(youtube={"title": "Eigen"})) == "Eigen"


# ---------------- Plattformen ----------------

def test_instagram_flow(monkeypatch, video):
    fake = FakeHttp([
        ("HEAD", "example.com", FakeResponse(404)),  # kein öffentlicher Link -> direkter Upload
        ("POST", "/17841/media_publish", FakeResponse(data={"id": "m9"})),
        ("POST", "/17841/media", FakeResponse(data={"id": "c1", "uri": "https://rupload.facebook.com/ig-api-upload/v23.0/c1"})),
        ("POST", "rupload.facebook.com", FakeResponse(data={"success": True})),
        ("GET", "/c1", [FakeResponse(data={"status_code": "IN_PROGRESS"}), FakeResponse(data={"status_code": "FINISHED"})]),
        ("GET", "/m9", FakeResponse(data={"permalink": "https://instagram.com/reel/abc"})),
    ])
    monkeypatch.setattr(post, "http", fake)
    res = post.post_instagram(make_post(), video, {"user_id": "17841", "access_token": "tok"})
    assert res == {"id": "m9", "url": "https://instagram.com/reel/abc"}
    create = fake.calls[1][2]["data"]
    assert create["media_type"] == "REELS" and create["upload_type"] == "resumable"
    upload = fake.calls[2][2]
    assert upload["headers"]["file_size"] == "1000" and upload["data"] == b"x" * 1000


def test_instagram_error_message(monkeypatch, video):
    monkeypatch.setattr(post, "http", FakeHttp([
        ("HEAD", "example.com", FakeResponse(200)),
        ("POST", "/media", FakeResponse(400, data={"error": {"message": "Invalid token"}})),
    ]))
    with pytest.raises(post.PostError, match="Invalid token"):
        post.post_instagram(make_post(), video, {"user_id": "1", "access_token": "tok"})


TT = {"client_key": "k", "client_secret": "s", "refresh_token": "r"}


def test_tiktok_flow(monkeypatch, video):
    ok = {"code": "ok", "message": ""}
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
        ("POST", "creator_info", FakeResponse(data={"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": ok})),
        ("POST", "video/init", FakeResponse(data={"data": {"publish_id": "pub1", "upload_url": "https://up.tiktok/x"}, "error": ok})),
        ("PUT", "up.tiktok", FakeResponse(201)),
        ("POST", "status/fetch", [FakeResponse(data={"data": {"status": "PROCESSING_UPLOAD"}, "error": ok}),
                                  FakeResponse(data={"data": {"status": "PUBLISH_COMPLETE"}, "error": ok})]),
    ])
    monkeypatch.setattr(post, "http", fake)
    res = post.post_tiktok(make_post(), video, TT)
    assert res == {"id": "pub1", "status": "PUBLISH_COMPLETE", "privacy": "SELF_ONLY",
                   "thumbnail": "done", "cover_timestamp_ms": 0}
    init = next(c for c in fake.calls if "video/init" in c[1])[2]["json"]
    assert init["post_info"]["video_cover_timestamp_ms"] == 0  # Cover ist das erste Bild
    assert init["source_info"] == {"source": "FILE_UPLOAD", "video_size": 1000, "chunk_size": 1000, "total_chunk_count": 1}
    put = next(c for c in fake.calls if c[0] == "PUT")[2]
    assert put["headers"]["Content-Range"] == "bytes 0-999/1000"


def test_tiktok_rejects_privacy_not_allowed(monkeypatch, video):
    monkeypatch.setattr(post, "http", FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
        ("POST", "creator_info", FakeResponse(data={"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": {"code": "ok"}})),
    ]))
    with pytest.raises(post.PostError, match="FOLLOWER_OF_CREATOR"):
        post.post_tiktok(make_post(tiktok={"privacy": "FOLLOWER_OF_CREATOR"}), video, TT)


def test_tiktok_public_after_audit_private_before(monkeypatch, video):
    ok = {"code": "ok", "message": ""}

    def fake(options):
        return FakeHttp([
            ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
            ("POST", "creator_info", FakeResponse(data={"data": {"privacy_level_options": options}, "error": ok})),
            ("POST", "video/init", FakeResponse(data={"data": {"publish_id": "p", "upload_url": "https://up.tiktok/x"}, "error": ok})),
            ("PUT", "up.tiktok", FakeResponse(201)),
            ("POST", "status/fetch", FakeResponse(data={"data": {"status": "PUBLISH_COMPLETE"}, "error": ok})),
        ])

    # Vor dem Audit: nur privat erlaubt -> privat statt Fehler
    monkeypatch.setattr(post, "http", fake(["SELF_ONLY"]))
    assert post.post_tiktok(make_post(), video, TT)["privacy"] == "SELF_ONLY"
    # Nach dem Audit: öffentlich, ohne etwas umzustellen
    monkeypatch.setattr(post, "http", fake(["PUBLIC_TO_EVERYONE", "SELF_ONLY"]))
    assert post.post_tiktok(make_post(), video, TT)["privacy"] == "PUBLIC_TO_EVERYONE"


def test_youtube_flow(monkeypatch, video):
    fake = FakeHttp([
        ("POST", "oauth2.googleapis.com", FakeResponse(data={"access_token": "at"})),
        ("POST", "upload/youtube/v3/videos", FakeResponse(200, data={}, headers={"Location": "https://upload.yt/session1"})),
        ("PUT", "upload.yt/session1", FakeResponse(200, data={"id": "vid1", "status": {"privacyStatus": "public"}})),
    ])
    monkeypatch.setattr(post, "http", fake)
    res = post.post_youtube(make_post(youtube={"tags": ["a"]}), video, {"client_id": "i", "client_secret": "s", "refresh_token": "r"})
    assert res == {"id": "vid1", "url": "https://youtube.com/shorts/vid1", "privacy": "public"}
    meta = fake.calls[1][2]["json"]
    assert meta["snippet"]["title"] == "Hallo Welt"
    assert meta["status"]["privacyStatus"] == "public"


# ---------------- Gesamtablauf ----------------

@pytest.fixture
def setup_files(monkeypatch, tmp_path, video):
    """Schreibt schedule.yml/accounts.yml in tmp und setzt Secrets wie in GitHub Actions."""
    state_file = tmp_path / "posted.json"

    def make(schedule_posts, accounts, secrets):
        sched = tmp_path / "schedule.yml"
        sched.write_text("timezone: Europe/Berlin\nposts:\n" + schedule_posts.format(video=video), encoding="utf-8")
        acc = tmp_path / "accounts.yml"
        acc.write_text("accounts:\n" + accounts, encoding="utf-8")
        monkeypatch.setattr(post.load_schedule, "__defaults__", (sched,))
        monkeypatch.setattr(post.load_accounts, "__defaults__", (acc,))
        monkeypatch.setattr(post.load_state, "__defaults__", (state_file,))
        monkeypatch.setattr(post.save_state, "__defaults__", (state_file,))
        for name, value in secrets.items():
            monkeypatch.setenv(name, value)
        return state_file

    return make


YT_SECRETS = {"YT_CLIENT_ID": "id", "YT_CLIENT_SECRET": "sec"}


def test_run_two_youtube_channels_once_each(monkeypatch, setup_files):
    state_file = setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n"
        "    accounts: [kanal_a, kanal_b, tt_konto]\n",
        "  kanal_a: {{platform: youtube}}\n  kanal_b: {{platform: youtube}}\n"
        "  tt_konto: {{platform: tiktok, privacy: MUTUAL_FOLLOW_FRIENDS}}\n".replace("{{", "{").replace("}}", "}"),
        {**YT_SECRETS, "KANAL_A_REFRESH_TOKEN": "ra", "KANAL_B_REFRESH_TOKEN": "rb"},
    )
    calls = []
    monkeypatch.setitem(post.UPLOADERS, "youtube", lambda p, v, c: calls.append(c["refresh_token"]) or {"id": "v-" + c["refresh_token"]})
    now = dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ)

    assert post.run(dry_run=True, now=now) == 0
    assert calls == [] and not state_file.exists()

    assert post.run(dry_run=False, now=now) == 0
    assert post.run(dry_run=False, now=now) == 0  # zweiter Lauf postet nicht erneut
    assert calls == ["ra", "rb"]  # jeder Kanal mit seinem eigenen Token
    state = json.loads(state_file.read_text())
    assert state["p1"]["kanal_a"]["id"] == "v-ra"
    assert state["p1"]["kanal_b"]["status"] == "done"
    assert "tt_konto" not in state["p1"]  # ohne Secrets bleibt das Konto offen


def test_disabled_account_is_not_posted(monkeypatch, setup_files):
    state_file = setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n"
        "    accounts: [kanal_a, tt_konto]\n",
        "  kanal_a: {platform: youtube}\n  tt_konto: {platform: tiktok, enabled: false}\n",
        {**YT_SECRETS, "KANAL_A_REFRESH_TOKEN": "ra", "TIKTOK_CLIENT_KEY": "k",
         "TIKTOK_CLIENT_SECRET": "s", "TT_KONTO_REFRESH_TOKEN": "rt", "GH_SECRETS_TOKEN": "gh"},
    )
    posted = []
    monkeypatch.setitem(post.UPLOADERS, "youtube", lambda p, v, c: posted.append("yt") or {"id": "v1"})
    monkeypatch.setitem(post.UPLOADERS, "tiktok", lambda p, v, c: posted.append("tt") or {"id": "t1"})

    assert post.run(dry_run=False, now=dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ)) == 0
    assert posted == ["yt"]
    assert "tt_konto" not in json.loads(state_file.read_text())["p1"]


def test_enabled_must_be_true_or_false():
    errors = post.validate_accounts({"tt": {"platform": "tiktok", "enabled": "nein"}})
    assert any("enabled" in e for e in errors)
    assert post.validate_accounts({"tt": {"platform": "tiktok", "enabled": False}}) == []


def test_credentials_and_account_privacy(monkeypatch, setup_files):
    setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n    accounts: [tt]\n",
        "  tt: {platform: tiktok, privacy: MUTUAL_FOLLOW_FRIENDS}\n",
        {"TIKTOK_CLIENT_KEY": "k", "TIKTOK_CLIENT_SECRET": "s", "TT_REFRESH_TOKEN": "r", "GH_SECRETS_TOKEN": "gh"},
    )
    creds, missing = post.credentials("tt", "tiktok")
    assert missing == [] and creds == {"client_key": "k", "client_secret": "s", "refresh_token": "r", "secrets_token": "gh"}
    seen = {}
    monkeypatch.setitem(post.UPLOADERS, "tiktok", lambda p, v, c: seen.update(c) or {"id": "x"})
    post.run(dry_run=False, now=dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ))
    assert seen["privacy"] == "MUTUAL_FOLLOW_FRIENDS"


def test_run_retries_then_gives_up(monkeypatch, setup_files):
    state_file = setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n    accounts: [k]\n",
        "  k: {platform: youtube}\n",
        {**YT_SECRETS, "K_REFRESH_TOKEN": "r"},
    )

    def boom(p, v, c):
        raise post.PostError("kaputt")

    monkeypatch.setitem(post.UPLOADERS, "youtube", boom)
    now = dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ)
    for _ in range(5):
        post.run(dry_run=False, now=now)
    entry = json.loads(state_file.read_text())["p1"]["k"]
    assert entry["status"] == "failed" and entry["attempts"] == 3


def test_workflow_must_pass_every_account_secret(tmp_path):
    wf = tmp_path / "post.yml"
    wf.write_text("env:\n  YT_CLIENT_ID: ${{ secrets.YT_CLIENT_ID }}\n"
                  "  YT_CLIENT_SECRET: ${{ secrets.YT_CLIENT_SECRET }}\n", encoding="utf-8")
    accounts = {"a_yt": {"platform": "youtube"}}
    assert post.workflow_missing_secrets(accounts, wf) == ["A_YT_REFRESH_TOKEN"]


def test_real_workflow_covers_real_accounts():
    assert post.workflow_missing_secrets(post.load_accounts()) == []
    assert post.workflow_missing_secrets(post.load_accounts(), post.THUMBNAIL_WORKFLOW_FILE, ("youtube",)) == []


# ---------------- Cover / Vorschaubild ----------------

def png(path, w, h, extra=0):
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big")
                     + b"\x08\x02\x00\x00\x00" + b"\x00" * extra)
    return path


def jpg(path, w, h):
    app0 = b"\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00"
    sof = b"\xff\xc0\x00\x11\x08" + h.to_bytes(2, "big") + w.to_bytes(2, "big") + b"\x03" + b"\x00" * 9
    path.write_bytes(b"\xff\xd8" + app0 + sof + b"\xff\xd9")
    return path


def test_image_size(tmp_path):
    assert post.image_size(jpg(tmp_path / "a.jpg", 1080, 1920)) == (1080, 1920)
    assert post.image_size(png(tmp_path / "a.png", 720, 1280)) == (720, 1280)


def test_check_cover_file(tmp_path):
    assert post.check_cover_file(jpg(tmp_path / "ok.jpg", 1080, 1920)) == []
    assert "9:16" in post.check_cover_file(jpg(tmp_path / "quer.jpg", 1920, 1080))[0]
    assert "2 MB" in post.check_cover_file(png(tmp_path / "gross.png", 1080, 1920, extra=3 * MB))[0]
    assert "nicht gefunden" in post.check_cover_file(tmp_path / "fehlt.jpg")[0]
    assert ".jpg oder .png" in post.check_cover_file(tmp_path / "x.gif")[0]


def test_cover_path_explicit_and_automatic(monkeypatch, tmp_path):
    monkeypatch.setattr(post, "ROOT", tmp_path)
    (tmp_path / "videos").mkdir()
    assert post.cover_path({"id": "p1"}) is None
    jpg(tmp_path / "videos" / "p1.jpg", 1080, 1920)
    assert post.cover_path({"id": "p1"}) == "videos/p1.jpg"
    assert post.cover_path({"id": "p1", "cover": "videos/anders.png"}) == "videos/anders.png"
    monkeypatch.setenv("GITHUB_REPOSITORY", "Hossein-creator/tool")
    monkeypatch.setenv("GITHUB_SHA", "abc123")
    assert post.cover_public_url({"id": "p1"}) == "https://raw.githubusercontent.com/Hossein-creator/tool/abc123/videos/p1.jpg"


def test_validate_reports_bad_cover(monkeypatch, tmp_path):
    monkeypatch.setattr(post, "ROOT", tmp_path)
    jpg(tmp_path / "quer.jpg", 1920, 1080)
    errors = post.validate([make_post(cover="quer.jpg")], TZ, {"a_ig": {"platform": "instagram"},
                                                             "a_tt": {"platform": "tiktok"}, "a_yt": {"platform": "youtube"}})
    assert any("9:16" in e for e in errors)


IG_ROUTES = [
    ("HEAD", "example.com", FakeResponse(200)),
    ("POST", "/17841/media_publish", FakeResponse(data={"id": "m9"})),
    ("POST", "/17841/media", FakeResponse(data={"id": "c1", "uri": "https://rupload.facebook.com/x/c1"})),
    ("POST", "rupload.facebook.com", FakeResponse(data={"success": True})),
    ("GET", "/c1", FakeResponse(data={"status_code": "FINISHED"})),
    ("GET", "/m9", FakeResponse(data={"permalink": "https://instagram.com/reel/abc"})),
]


def test_instagram_sends_cover_url(monkeypatch, video):
    cover = "https://raw.githubusercontent.com/Hossein-creator/tool/main/videos/p1.jpg"
    fake = FakeHttp([("HEAD", "raw.githubusercontent.com", FakeResponse(200))] + IG_ROUTES)
    monkeypatch.setattr(post, "http", fake)
    res = post.post_instagram(make_post(cover=cover), video, {"user_id": "17841", "access_token": "tok"})
    create = next(c for c in fake.calls if c[1].endswith("/17841/media"))[2]["data"]
    assert create["cover_url"] == cover and "thumb_offset" not in create
    assert res["thumbnail"] == "done"


def test_instagram_unreachable_cover_falls_back_to_frame(monkeypatch, video):
    cover = "https://raw.githubusercontent.com/Hossein-creator/tool/main/videos/p1.jpg"
    fake = FakeHttp([("HEAD", "raw.githubusercontent.com", FakeResponse(404))] + IG_ROUTES)
    monkeypatch.setattr(post, "http", fake)
    res = post.post_instagram(make_post(cover=cover), video, {"user_id": "17841", "access_token": "tok"})
    create = next(c for c in fake.calls if c[1].endswith("/17841/media"))[2]["data"]
    assert "cover_url" not in create and create["thumb_offset"] == "0"
    assert res["thumbnail"] == "failed" and "404" in res["thumbnail_error"]
    assert res["id"] == "m9"  # Post selbst ist trotzdem durch


YT = {"client_id": "i", "client_secret": "s", "refresh_token": "r"}


def yt_routes(thumb_response):
    return [
        ("POST", "oauth2.googleapis.com", FakeResponse(data={"access_token": "at"})),
        ("POST", "youtube/v3/thumbnails/set", thumb_response),
        ("POST", "upload/youtube/v3/videos", FakeResponse(200, data={}, headers={"Location": "https://upload.yt/s1"})),
        ("PUT", "upload.yt/s1", FakeResponse(200, data={"id": "vid1", "status": {"privacyStatus": "public"}})),
    ]


def test_youtube_uploads_cover_as_thumbnail(monkeypatch, video, tmp_path):
    cover = jpg(tmp_path / "c.jpg", 1080, 1920)
    fake = FakeHttp(yt_routes(FakeResponse(200, data={})))
    monkeypatch.setattr(post, "http", fake)
    res = post.post_youtube(make_post(cover=str(cover)), video, YT)
    assert res["thumbnail"] == "done"
    call = next(c for c in fake.calls if "thumbnails/set" in c[1])
    assert call[2]["params"]["videoId"] == "vid1"
    assert call[2]["headers"]["Content-Type"] == "image/jpeg" and call[2]["data"] == cover.read_bytes()


def test_youtube_thumbnail_error_keeps_post_done(monkeypatch, video, tmp_path):
    cover = jpg(tmp_path / "c.jpg", 1080, 1920)
    monkeypatch.setattr(post, "http", FakeHttp(yt_routes(FakeResponse(403, data={"error": {"message": "forbidden"}}))))
    res = post.post_youtube(make_post(cover=str(cover)), video, YT)
    assert res["id"] == "vid1" and res["thumbnail"] == "failed"
    assert "403" in res["thumbnail_error"] and "youtube.com/verify" in res["thumbnail_error"]


def test_youtube_without_cover_sets_no_thumbnail(monkeypatch, video):
    fake = FakeHttp(yt_routes(FakeResponse(200, data={})))
    monkeypatch.setattr(post, "http", fake)
    res = post.post_youtube(make_post(), video, YT)
    assert "thumbnail" not in res and not any("thumbnails/set" in c[1] for c in fake.calls)


def test_run_records_thumbnail_status(monkeypatch, setup_files, tmp_path):
    cover = jpg(tmp_path / "c.jpg", 1080, 1920)
    state_file = setup_files(
        f"  - id: p1\n    video: {{video}}\n    cover: {cover}\n    publish_at: '2026-12-15 18:00'\n    accounts: [yt]\n",
        "  yt: {platform: youtube}\n",
        dict(YT_SECRETS, YT_REFRESH_TOKEN="r"),
    )
    monkeypatch.setattr(post, "http", FakeHttp(yt_routes(FakeResponse(403, data={}))))
    assert post.run(dry_run=False, now=dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ)) == 0
    entry = json.loads(state_file.read_text())["p1"]["yt"]
    assert entry["status"] == "done" and entry["thumbnail"] == "failed" and "thumbnail_error" in entry


def test_set_thumbnail_command(monkeypatch, setup_files, tmp_path):
    cover = jpg(tmp_path / "c.jpg", 1080, 1920)
    setup_files("  []\n", "  yt: {platform: youtube}\n", dict(YT_SECRETS, YT_REFRESH_TOKEN="r"))
    fake = FakeHttp(yt_routes(FakeResponse(200, data={})))
    monkeypatch.setattr(post, "http", fake)
    assert post.main(["--set-thumbnail", "piU4u2PtT3M", str(cover)]) == 0
    call = next(c for c in fake.calls if "thumbnails/set" in c[1])
    assert call[2]["params"]["videoId"] == "piU4u2PtT3M"
    quer = jpg(tmp_path / "q.jpg", 1920, 1080)
    assert post.main(["--set-thumbnail", "piU4u2PtT3M", str(quer)]) == 1


def test_instagram_uses_public_video_url(monkeypatch, video):
    fake = FakeHttp(IG_ROUTES)
    monkeypatch.setattr(post, "http", fake)
    res = post.post_instagram(make_post(), video, {"user_id": "17841", "access_token": "tok"})
    create = next(c for c in fake.calls if c[1].endswith("/17841/media"))[2]["data"]
    assert create["video_url"] == "https://example.com/v.mp4" and "upload_type" not in create
    assert not any("rupload" in c[1] for c in fake.calls)
    assert res["id"] == "m9"


def test_public_url_for_repo_file(monkeypatch):
    monkeypatch.setenv("GITHUB_REPOSITORY", "Hossein-creator/tool")
    monkeypatch.setenv("GITHUB_SHA", "abc")
    assert post.public_url("videos/a b.mp4") == "https://raw.githubusercontent.com/Hossein-creator/tool/abc/videos/a%20b.mp4"


# ---------------- TikTok: Entwurf und Token-Erneuerung ----------------

def test_tiktok_draft_goes_to_inbox(monkeypatch, video):
    ok = {"code": "ok", "message": ""}
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
        ("POST", "inbox/video/init", FakeResponse(data={"data": {"publish_id": "d1", "upload_url": "https://up.tiktok/x"}, "error": ok})),
        ("PUT", "up.tiktok", FakeResponse(201)),
        ("POST", "status/fetch", FakeResponse(data={"data": {"status": "SEND_TO_USER_INBOX"}, "error": ok})),
    ])
    monkeypatch.setattr(post, "http", fake)
    res = post.post_tiktok(make_post(), video, dict(TT, mode="draft"))
    assert res["id"] == "d1" and res["status"] == "SEND_TO_USER_INBOX" and res["mode"] == "draft"
    init = next(c for c in fake.calls if "inbox/video/init" in c[1])[2]["json"]
    assert "post_info" not in init and init["source_info"]["source"] == "FILE_UPLOAD"
    assert not any("creator_info" in c[1] for c in fake.calls)


def test_tiktok_auto_falls_back_to_draft_when_unaudited(monkeypatch, video, tmp_path):
    ok = {"code": "ok", "message": ""}
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
        ("POST", "creator_info", FakeResponse(data={"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": ok})),
        ("POST", "/publish/video/init", FakeResponse(403, data={"error": {"code": "unaudited_client_can_only_post_to_private_accounts", "message": "x"}})),
        ("POST", "inbox/video/init", FakeResponse(data={"data": {"publish_id": "d1", "upload_url": "https://up.tiktok/x"}, "error": ok})),
        ("PUT", "up.tiktok", FakeResponse(201)),
        ("POST", "status/fetch", FakeResponse(data={"data": {"status": "SEND_TO_USER_INBOX"}, "error": ok})),
    ])
    monkeypatch.setattr(post, "http", fake)
    p = make_post()
    res = post.post_tiktok(p, video, dict(TT, mode="auto"))
    assert res["mode"] == "draft" and res["status"] == "SEND_TO_USER_INBOX"
    assert p["caption"] in summary.read_text()


def test_tiktok_direct_does_not_fall_back(monkeypatch, video):
    ok = {"code": "ok", "message": ""}
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at"})),
        ("POST", "creator_info", FakeResponse(data={"data": {"privacy_level_options": ["SELF_ONLY"]}, "error": ok})),
        ("POST", "/publish/video/init", FakeResponse(403, data={"error": {"code": "unaudited_client_can_only_post_to_private_accounts", "message": "x"}})),
    ])
    monkeypatch.setattr(post, "http", fake)
    with pytest.raises(post.PostError, match="unaudited"):
        post.post_tiktok(make_post(), video, dict(TT, mode="direct"))


def test_tiktok_new_refresh_token_is_written_to_github_secret(monkeypatch):
    from nacl import encoding, public
    key = public.PrivateKey.generate()
    pub = key.public_key.encode(encoding.Base64Encoder()).decode()
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at", "refresh_token": "neu"})),
        ("GET", "/actions/secrets/public-key", FakeResponse(data={"key": pub, "key_id": "k1"})),
        ("PUT", "/actions/secrets/A_TT_REFRESH_TOKEN", FakeResponse(204)),
    ])
    monkeypatch.setattr(post, "http", fake)
    creds = dict(TT, token_name="A_TT_REFRESH_TOKEN", secrets_token="gh")
    assert post.tiktok_access_token(creds) == "at"
    put = next(c for c in fake.calls if c[0] == "PUT")[2]
    assert put["headers"]["Authorization"] == "Bearer gh" and put["json"]["key_id"] == "k1"
    import base64
    assert public.SealedBox(key).decrypt(base64.b64decode(put["json"]["encrypted_value"])) == b"neu"
    # Im selben Lauf wird nicht noch einmal erneuert (der alte Token ist jetzt ungültig)
    assert post.tiktok_access_token(creds) == "at"
    assert sum("/oauth/token/" in c[1] for c in fake.calls) == 1


def test_tiktok_secret_update_failure_does_not_stop_post(monkeypatch, capsys):
    fake = FakeHttp([
        ("POST", "/v2/oauth/token/", FakeResponse(data={"access_token": "at", "refresh_token": "neu"})),
        ("GET", "/actions/secrets/public-key", FakeResponse(403, data={"message": "no"})),
    ])
    monkeypatch.setattr(post, "http", fake)
    assert post.tiktok_access_token(dict(TT, secrets_token="gh")) == "at"
    assert "WARNUNG" in capsys.readouterr().out


def test_account_mode_is_validated():
    assert post.validate_accounts({"a_tt": {"platform": "tiktok", "mode": "draft"}}) == []
    assert "mode" in post.validate_accounts({"a_tt": {"platform": "tiktok", "mode": "egal"}})[0]
    assert post.validate_accounts({"a_tt": {"platform": "tiktok", "mode": "auto"}}) == []


def test_platform_status_does_not_overwrite_done():
    assert not post.is_open({"status": "SEND_TO_USER_INBOX", "attempts": 1})
    assert post.is_open({"status": "retry", "attempts": 1})


def test_run_keeps_done_when_uploader_returns_status(monkeypatch, setup_files):
    state_file = setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n    accounts: [yt]\n",
        "  yt: {platform: youtube}\n",
        dict(YT_SECRETS, YT_REFRESH_TOKEN="r"),
    )
    monkeypatch.setitem(post.UPLOADERS, "youtube", lambda p, v, c: {"id": "x", "status": "SEND_TO_USER_INBOX"})
    assert post.run(dry_run=False, now=dt.datetime(2026, 12, 15, 18, 10, tzinfo=TZ)) == 0
    entry = json.loads(state_file.read_text())["p1"]["yt"]
    assert entry["status"] == "done" and entry["platform_status"] == "SEND_TO_USER_INBOX"
    assert post.run(dry_run=False, now=dt.datetime(2026, 12, 15, 18, 25, tzinfo=TZ)) == 0
    assert json.loads(state_file.read_text())["p1"]["yt"]["attempts"] == 1
