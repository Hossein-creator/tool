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
        ("POST", "/17841/media_publish", FakeResponse(data={"id": "m9"})),
        ("POST", "/17841/media", FakeResponse(data={"id": "c1", "uri": "https://rupload.facebook.com/ig-api-upload/v23.0/c1"})),
        ("POST", "rupload.facebook.com", FakeResponse(data={"success": True})),
        ("GET", "/c1", [FakeResponse(data={"status_code": "IN_PROGRESS"}), FakeResponse(data={"status_code": "FINISHED"})]),
        ("GET", "/m9", FakeResponse(data={"permalink": "https://instagram.com/reel/abc"})),
    ])
    monkeypatch.setattr(post, "http", fake)
    res = post.post_instagram(make_post(), video, {"user_id": "17841", "access_token": "tok"})
    assert res == {"id": "m9", "url": "https://instagram.com/reel/abc"}
    create = fake.calls[0][2]["data"]
    assert create["media_type"] == "REELS" and create["upload_type"] == "resumable"
    upload = fake.calls[1][2]
    assert upload["headers"]["file_size"] == "1000" and upload["data"] == b"x" * 1000


def test_instagram_error_message(monkeypatch, video):
    monkeypatch.setattr(post, "http", FakeHttp([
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
    assert res == {"id": "pub1", "status": "PUBLISH_COMPLETE", "privacy": "SELF_ONLY"}
    init = next(c for c in fake.calls if "video/init" in c[1])[2]["json"]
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


def test_credentials_and_account_privacy(monkeypatch, setup_files):
    setup_files(
        "  - id: p1\n    video: {video}\n    publish_at: '2026-12-15 18:00'\n    accounts: [tt]\n",
        "  tt: {platform: tiktok, privacy: MUTUAL_FOLLOW_FRIENDS}\n",
        {"TIKTOK_CLIENT_KEY": "k", "TIKTOK_CLIENT_SECRET": "s", "TT_REFRESH_TOKEN": "r"},
    )
    creds, missing = post.credentials("tt", "tiktok")
    assert missing == [] and creds == {"client_key": "k", "client_secret": "s", "refresh_token": "r"}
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
