import base64
import contextlib
import hashlib
import io
import json
import os
import stat
import sys
import tempfile
import threading
import unittest
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_privacy
import studio_analytics as sa
import yt_analytics_oauth_setup


ET = ZoneInfo("America/New_York")
AS_OF = datetime(2026, 12, 27, 9, 0, tzinfo=ET)
ALPHA_ID = "UC" + "a" * 22
BETA_ID = "UC" + "b" * 22
GONE_ID = "UC" + "c" * 22
DELTA_GUESS = "UC" + "d" * 22
STRANGER_ID = "UC" + "z" * 22


def fake_refresh_token(tag: str = "one") -> str:
    return "fixture-" + "refresh-" + tag


def fake_access_token() -> str:
    return "fixture-" + "access-value"


def fake_client() -> sa.OAuthClient:
    return sa.OAuthClient("fixture-client-id", "fixture-" + "client-secret")


class MemoryStore:
    name = "memory store"

    def __init__(self):
        self.items = {}

    def get(self, service, account):
        return self.items.get((service, account))

    def has(self, service, account):
        return (service, account) in self.items

    def put(self, service, account, value, label):
        self.items[(service, account)] = value

    def delete(self, service, account):
        return self.items.pop((service, account), None) is not None


def write_registry_files(root: Path) -> tuple[Path, Path]:
    data_path = root / "data.json"
    data_path.write_text(
        json.dumps(
            {
                "channels": [
                    {"slug": "alpha", "name": "Alpha", "id": ALPHA_ID, "status": "Active"},
                    {"slug": "beta", "name": "Beta", "id": BETA_ID, "status": "On hold"},
                    {"slug": "gone", "name": "Gone", "id": GONE_ID, "status": "Terminated"},
                    {"slug": "instagram-only", "name": "IG", "id": None, "status": "Active"},
                ]
            }
        ),
        encoding="utf-8",
    )
    private_dir = root / "private"
    private_dir.mkdir(mode=0o700)
    (private_dir / sa.REGISTRY_NAME).write_text(
        json.dumps(
            {
                "channels": [
                    {"slug": "alpha", "account": "N"},
                    {"slug": "beta", "account": "A"},
                    {
                        "slug": "delta",
                        "name": "Delta",
                        "account": "C",
                        "channel_id": None,
                        "channel_id_guess": DELTA_GUESS,
                    },
                    {"slug": "Bad Slug!", "account": "C"},
                ]
            }
        ),
        encoding="utf-8",
    )
    return data_path, private_dir


class TempCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.data_path, self.private_dir = write_registry_files(self.root)
        self.data_patch = patch.object(sa, "DATA_PATH", self.data_path)
        self.data_patch.start()
        self.logs = io.StringIO()
        self.err_patch = patch("sys.stderr", self.logs)
        self.err_patch.start()

    def tearDown(self):
        self.err_patch.stop()
        self.data_patch.stop()
        self.tmp.cleanup()

    def channels(self):
        return sa.load_registry(self.data_path, self.private_dir / sa.REGISTRY_NAME)


class RegistryTests(TempCase):
    def test_registry_merges_public_and_private_channels(self):
        channels = self.channels()
        self.assertEqual([c.slug for c in channels], ["alpha", "beta", "delta"])
        alpha, beta, delta = channels
        self.assertEqual((alpha.channel_id, alpha.account, alpha.public), (ALPHA_ID, "N", True))
        self.assertEqual((beta.account, beta.public), ("A", True))
        self.assertEqual((delta.channel_id, delta.account, delta.public), (None, "C", False))
        self.assertEqual(delta.channel_id_guess, DELTA_GUESS)

    def test_public_registry_alone_skips_terminated_and_non_youtube(self):
        channels = sa.load_registry(self.data_path, None)
        self.assertEqual([c.slug for c in channels], ["alpha", "beta"])
        self.assertTrue(all(c.account is None for c in channels))

    def test_repo_data_json_channels_all_load(self):
        channels = sa.load_registry(REPO_ROOT / "docs" / "data.json", None)
        self.assertTrue(channels)
        for channel in channels:
            self.assertRegex(channel.channel_id, sa.CHANNEL_ID_RE)


class PrivateFolderTests(TempCase):
    def test_folder_inside_a_git_work_tree_is_refused(self):
        with self.assertRaises(sa.StudioError):
            sa.resolve_private_dir(str(REPO_ROOT / "private-studio"))
        with self.assertRaises(sa.StudioError):
            sa.write_private_json(REPO_ROOT / "docs" / "studio-leak.json", {"x": 1})
        self.assertFalse((REPO_ROOT / "docs" / "studio-leak.json").exists())

    def test_relative_folder_is_refused(self):
        with self.assertRaises(sa.StudioError):
            sa.resolve_private_dir("relative/folder")

    def test_snapshot_files_are_owner_only(self):
        snapshot = {sa.PRIVATE_MARKER_KEY: True, "pulled_at": "2026-12-27T09:00:00-05:00", "channels": {}}
        history = sa.save_snapshot(self.private_dir, snapshot)
        for path in (self.private_dir / sa.LATEST_NAME, history):
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600, path)
        self.assertEqual(stat.S_IMODE(history.parent.stat().st_mode), 0o700)
        self.assertEqual(history.name, "2026-12-27.json")


def fetch_with(channels, transport, store=None, max_requests=sa.DEFAULT_MAX_REQUESTS):
    if store is None:
        store = MemoryStore()
        for channel in channels:
            store.put(sa.TOKEN_SERVICE, channel.slug, sa.DRY_TOKEN_PREFIX + channel.slug, "x")
    emitted = []
    snapshot = sa.run_fetch(
        channels, store, fake_client(), transport, AS_OF, max_requests, emit=emitted.append, sleep=lambda _: None
    )
    return snapshot, emitted


class FetchTests(TempCase):
    def test_fetch_reads_every_report_from_recorded_answers(self):
        channels = self.channels()
        fake = sa.FakeGoogle(channels)
        snapshot, emitted = fetch_with(channels, fake)

        self.assertIs(snapshot[sa.PRIVATE_MARKER_KEY], True)
        self.assertEqual(snapshot["windows"]["28d"], {"start": "2026-11-27", "end": "2026-12-24"})
        self.assertEqual(snapshot["windows"]["365d"], {"start": "2025-12-25", "end": "2026-12-24"})
        self.assertEqual(snapshot["requests_used"], 3 * sa.REQUESTS_PER_CHANNEL)
        alpha = snapshot["channels"]["alpha"]
        self.assertEqual(alpha["status"], "ok")
        self.assertEqual(set(alpha["reports"]), set(sa.REPORT_NAMES))
        self.assertEqual(alpha["reports"]["totals_28d"]["subscribersGained"], 10)
        self.assertEqual(alpha["reports"]["content_type_365d"]["SHORTS"]["views"], 900)
        self.assertEqual(alpha["reports"]["top_videos_28d"][0]["video"], "fakeVideo01")
        # (540 on-demand + 360 live minutes) / 60; Shorts kept apart.
        self.assertEqual(alpha["long_form_watch_hours_365d_estimate"], 15.0)
        self.assertEqual(alpha["shorts_watch_hours_365d"], 10.0)
        self.assertEqual(snapshot["channels"]["delta"]["channel_id"], fake.channel_ids["delta"])
        self.assertEqual(emitted, ["alpha: ok", "beta: ok", "delta: ok"])

        report_urls = [url for _, url in fake.calls if url.startswith(sa.REPORTS_URL)]
        self.assertTrue(all("ids=channel%3D%3DMINE" in url for url in report_urls))
        self.assertTrue(any("dimensions=creatorContentType" in url for url in report_urls))
        self.assertTrue(any("sort=-views" in url and "maxResults=50" in url for url in report_urls))

    def test_one_channel_failure_never_stops_the_others(self):
        channels = self.channels()
        fake = sa.FakeGoogle(channels)
        invalid_grant = (REPO_ROOT / "tests" / "fixtures" / "yt_analytics" / "error_invalid_grant.json").read_bytes()

        def transport(method, url, data, headers):
            if url == sa.TOKEN_URL and b"refresh-alpha" in (data or b""):
                return 400, invalid_grant
            if url.startswith(sa.REPORTS_URL) and "creatorContentType" in url and "beta" in headers.get("Authorization", ""):
                return 500, b""
            return fake(method, url, data, headers)

        snapshot, emitted = fetch_with(channels, transport)
        self.assertEqual(snapshot["channels"]["alpha"]["status"], "token_revoked_or_expired")
        self.assertNotIn("reports", snapshot["channels"]["alpha"])
        beta = snapshot["channels"]["beta"]
        self.assertEqual(beta["status"], "partial")
        self.assertEqual(beta["report_errors"], {"content_type_365d": "http_500"})
        self.assertNotIn("long_form_watch_hours_365d_estimate", beta)
        self.assertEqual(snapshot["channels"]["delta"]["status"], "ok")

    def test_token_for_another_channel_is_never_used(self):
        channels = self.channels()
        fake = sa.FakeGoogle(channels)
        fake.channel_ids["alpha"] = STRANGER_ID
        snapshot, _ = fetch_with(channels, fake)
        alpha = snapshot["channels"]["alpha"]
        self.assertEqual(alpha["status"], "wrong_channel")
        self.assertNotIn("reports", alpha)
        alpha_reports = [
            url for _, url in fake.calls if url.startswith(sa.REPORTS_URL)
        ]
        self.assertEqual(len(alpha_reports), 2 * len(sa.REPORT_NAMES))

    def test_quota_error_stops_every_later_request(self):
        channels = self.channels()
        fake = sa.FakeGoogle(channels)
        quota = (REPO_ROOT / "tests" / "fixtures" / "yt_analytics" / "error_quota.json").read_bytes()
        calls = []

        def transport(method, url, data, headers):
            calls.append(url)
            if url.startswith(sa.REPORTS_URL):
                return 403, quota
            return fake(method, url, data, headers)

        snapshot, emitted = fetch_with(channels, transport)
        self.assertEqual(
            [row["status"] for row in snapshot["channels"].values()],
            ["skipped_quota", "skipped_quota", "skipped_quota"],
        )
        self.assertEqual(len(calls), 3)  # token, channel check, first report; then nothing
        self.assertEqual(snapshot["stopped"], "quota")

    def test_request_budget_caps_the_run(self):
        channels = self.channels()
        fake = sa.FakeGoogle(channels)
        snapshot, _ = fetch_with(channels, fake, max_requests=sa.REQUESTS_PER_CHANNEL + 2)
        statuses = [row["status"] for row in snapshot["channels"].values()]
        self.assertEqual(statuses, ["ok", "skipped_request_budget", "skipped_request_budget"])
        self.assertEqual(len(fake.calls), sa.REQUESTS_PER_CHANNEL + 2)

    def test_server_errors_are_retried(self):
        channels = self.channels()[:1]
        fake = sa.FakeGoogle(channels)
        failures = {"left": 2}

        def transport(method, url, data, headers):
            if url == sa.TOKEN_URL and failures["left"]:
                failures["left"] -= 1
                return 503, b""
            return fake(method, url, data, headers)

        snapshot, _ = fetch_with(channels, transport)
        self.assertEqual(snapshot["channels"]["alpha"]["status"], "ok")

    def test_logs_and_snapshot_never_hold_tokens_or_secrets(self):
        channels = self.channels()
        store = MemoryStore()
        for channel in channels:
            store.put(sa.TOKEN_SERVICE, channel.slug, sa.DRY_TOKEN_PREFIX + channel.slug, "x")
        snapshot, emitted = fetch_with(channels, sa.FakeGoogle(channels), store=store)
        text = json.dumps(snapshot) + "\n".join(emitted) + self.logs.getvalue()
        self.assertNotIn(sa.DRY_TOKEN_PREFIX, text)
        self.assertNotIn(sa.DRY_ACCESS_PREFIX, text)
        self.assertNotIn(fake_client().client_secret, text)
        for line in emitted:
            self.assertRegex(line, r"^[a-z0-9-]+: [a-z_]+$")

    def test_private_snapshot_is_caught_by_the_privacy_scan(self):
        channels = self.channels()
        snapshot, _ = fetch_with(channels, sa.FakeGoogle(channels))
        sa.save_snapshot(self.private_dir, snapshot)
        text = (self.private_dir / sa.LATEST_NAME).read_text(encoding="utf-8")
        kinds = {finding.kind for finding in check_privacy.scan_text("docs/studio.json", text)}
        self.assertIn("studio_metric", kinds)


class CliTests(TempCase):
    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = sa.main(list(args))
        return code, out.getvalue()

    def test_dry_run_uses_no_network_and_writes_nothing(self):
        before = sorted(p.name for p in self.private_dir.iterdir())
        with patch.object(sa, "urllib_transport", side_effect=AssertionError("network")), patch.object(
            urllib.request, "urlopen", side_effect=AssertionError("network")
        ):
            code, _ = self.run_main("fetch", "--dry-run", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        self.assertEqual(sorted(p.name for p in self.private_dir.iterdir()), before)
        self.assertIn("Dry run finished: 3 of 3 channels ok", self.logs.getvalue())

    def test_fetch_writes_the_private_snapshot_with_file_store(self):
        store = sa.FileStore(self.private_dir / sa.TOKEN_FILE_NAME)
        store.put(sa.CLIENT_SERVICE, sa.CLIENT_ID_ACCOUNT, fake_client().client_id, "x")
        store.put(sa.CLIENT_SERVICE, sa.CLIENT_SECRET_ACCOUNT, fake_client().client_secret, "x")
        for slug in ("alpha", "delta"):
            store.put(sa.TOKEN_SERVICE, slug, sa.DRY_TOKEN_PREFIX + slug, "x")
        self.assertEqual(stat.S_IMODE((self.private_dir / sa.TOKEN_FILE_NAME).stat().st_mode), 0o600)
        fake = sa.FakeGoogle(self.channels())
        with patch.object(sa, "urllib_transport", fake), patch.dict(os.environ, {sa.ENV_TOKENS_JSON: ""}):
            code, _ = self.run_main("fetch", "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        latest = json.loads((self.private_dir / sa.LATEST_NAME).read_text(encoding="utf-8"))
        self.assertEqual(sorted(latest["channels"]), ["alpha", "delta"])
        self.assertEqual(stat.S_IMODE((self.private_dir / sa.LATEST_NAME).stat().st_mode), 0o600)

        code, out = self.run_main("status", "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        self.assertIn("OAuth client: stored", out)
        self.assertRegex(out, r"alpha\s+account N\s+signed in\s+last fetch: ok")
        self.assertRegex(out, r"beta\s+account A\s+not signed in")
        self.assertIn("Signed in per account: A: 0/1, C: 1/1, N: 1/1", out)
        self.assertNotIn(sa.DRY_TOKEN_PREFIX, out + self.logs.getvalue())

    def test_import_client_takes_desktop_json_and_refuses_web(self):
        desktop = self.root / "client_desktop.json"
        desktop.write_text(
            json.dumps({"installed": {"client_id": fake_client().client_id, "client_secret": fake_client().client_secret}}),
            encoding="utf-8",
        )
        code, out = self.run_main("import-client", str(desktop), "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        store = sa.FileStore(self.private_dir / sa.TOKEN_FILE_NAME)
        self.assertEqual(sa.load_client(store), fake_client())
        self.assertNotIn(fake_client().client_secret, out + self.logs.getvalue())
        self.assertEqual(repr(sa.load_client(store)), "OAuthClient(<hidden>)")

        web = self.root / "client_web.json"
        web.write_text(json.dumps({"web": {"client_id": "x", "client_secret": "y"}}), encoding="utf-8")
        code, _ = self.run_main("import-client", str(web), "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 1)
        self.assertIn("Desktop app", self.logs.getvalue())

    def test_export_refuses_a_terminal_and_sends_only_public_channels(self):
        store = sa.FileStore(self.private_dir / sa.TOKEN_FILE_NAME)
        for slug in ("alpha", "delta"):
            store.put(sa.TOKEN_SERVICE, slug, fake_refresh_token(slug), "x")

        class Tty(io.StringIO):
            def isatty(self):
                return True

        with contextlib.redirect_stdout(Tty()) as tty:
            code = sa.main(["export-secret-json", "--store", "file", "--private-dir", str(self.private_dir)])
        self.assertEqual(code, 1)
        self.assertEqual(tty.getvalue(), "")

        code, out = self.run_main("export-secret-json", "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out), {"alpha": fake_refresh_token("alpha")})

    def test_forget_revokes_deletes_the_token_and_removes_the_numbers(self):
        store = sa.FileStore(self.private_dir / sa.TOKEN_FILE_NAME)
        store.put(sa.TOKEN_SERVICE, "alpha", fake_refresh_token(), "x")
        snapshot = {sa.PRIVATE_MARKER_KEY: True, "pulled_at": "2026-12-27T09:00:00-05:00", "channels": {"alpha": {}, "beta": {}}}
        sa.save_snapshot(self.private_dir, snapshot)
        calls = []

        def transport(method, url, data, headers):
            calls.append((url, data))
            return 200, b""

        with patch.object(sa, "urllib_transport", transport):
            code, _ = self.run_main("forget", "--slug", "alpha", "--store", "file", "--private-dir", str(self.private_dir))
        self.assertEqual(code, 0)
        self.assertEqual(calls[0][0], sa.REVOKE_URL)
        self.assertIsNone(store.get(sa.TOKEN_SERVICE, "alpha"))
        for path in (self.private_dir / sa.LATEST_NAME, self.private_dir / "history" / "2026-12-27.json"):
            self.assertEqual(sorted(json.loads(path.read_text())["channels"]), ["beta"])

    def test_launchd_plist_runs_the_fetch_in_isolated_mode(self):
        plist = sa.launchd_plist(self.private_dir, 9, Path("/x/scripts/studio_analytics.py"), "/usr/bin/python3", "keychain")
        self.assertEqual(plist["ProgramArguments"][:4], ["/usr/bin/python3", "-I", "/x/scripts/studio_analytics.py", "fetch"])
        self.assertEqual(plist["StartCalendarInterval"], {"Hour": 9, "Minute": 15})
        self.assertFalse(plist["RunAtLoad"])
        self.assertTrue(plist["StandardOutPath"].startswith(str(self.private_dir)))

    def test_old_helper_name_runs_sign_in(self):
        with patch.object(sa, "main", return_value=0) as fake_main:
            self.assertEqual(yt_analytics_oauth_setup.main(["--slug", "alpha", "--no-browser"]), 0)
        fake_main.assert_called_once_with(["sign-in", "--slug", "alpha", "--no-browser"])


class FakeReceiver:
    def __init__(self, state, result=None):
        self.state = state
        self.redirect_uri = "http://127.0.0.1:54321"
        self.result = result or {"code": "fixture-auth-code"}

    def wait(self, timeout):
        return self.result


class SignInTests(TempCase):
    def setUp(self):
        super().setUp()
        self.store = MemoryStore()
        self.urls = []
        self.answers = []
        self.emitted = []
        self.calls = []
        self.picked = {"alpha": ALPHA_ID}
        self.granted = " ".join(sa.SCOPES)

    def transport(self, method, url, data, headers):
        self.calls.append((url, data))
        if url == sa.TOKEN_URL:
            fields = urllib.parse.parse_qs((data or b"").decode())
            self.assertEqual(fields["grant_type"], ["authorization_code"])
            challenge = urllib.parse.parse_qs(urllib.parse.urlparse(self.urls[-1]).query)["code_challenge"][0]
            digest = hashlib.sha256(fields["code_verifier"][0].encode()).digest()
            self.assertEqual(base64.urlsafe_b64encode(digest).rstrip(b"=").decode(), challenge)
            self.assertEqual(fields["redirect_uri"], ["http://127.0.0.1:54321"])
            return 200, json.dumps(
                {
                    "access_token": fake_access_token(),
                    "refresh_token": fake_refresh_token(),
                    "scope": self.granted,
                    "token_type": "Bearer",
                }
            ).encode()
        if url.startswith(sa.CHANNELS_URL):
            self.assertEqual(headers["Authorization"], "Bearer " + fake_access_token())
            return 200, json.dumps(
                {"items": [{"id": self.picked["alpha"], "snippet": {"title": "Picked Channel"}}]}
            ).encode()
        if url == sa.REVOKE_URL:
            return 200, b""
        raise AssertionError(url)

    def deps(self, answers=()):
        self.answers = list(answers)
        return sa.SignInDeps(
            transport=self.transport,
            open_url=lambda url: self.urls.append(url) or True,
            receiver_factory=FakeReceiver,
            ask=lambda prompt: self.answers.pop(0) if self.answers else "",
            emit=self.emitted.append,
            timeout=5,
            now=lambda: AS_OF,
        )

    def sign_in(self, slug, answers=()):
        channels = self.channels()
        channel = next(c for c in channels if c.slug == slug)
        return sa.sign_in_channel(channel, channels, fake_client(), self.store, self.private_dir, self.deps(answers))

    def assert_no_secret_shown(self):
        shown = "\n".join(self.emitted) + self.logs.getvalue()
        self.assertNotIn(fake_refresh_token(), shown)
        self.assertNotIn(fake_access_token(), shown)
        self.assertNotIn(fake_client().client_secret, shown)

    def revoked(self):
        return [data for url, data in self.calls if url == sa.REVOKE_URL]

    def test_checked_channel_is_saved_with_pkce_and_account_chooser(self):
        outcome, target = self.sign_in("alpha")
        self.assertEqual((outcome, target.slug), ("saved", "alpha"))
        query = urllib.parse.parse_qs(urllib.parse.urlparse(self.urls[0]).query)
        self.assertEqual(query["prompt"], ["consent select_account"])
        self.assertEqual(query["code_challenge_method"], ["S256"])
        self.assertEqual(query["access_type"], ["offline"])
        self.assertEqual(query["scope"], [" ".join(sa.SCOPES)])
        self.assertEqual(self.store.get(sa.TOKEN_SERVICE, "alpha"), fake_refresh_token())
        signins = json.loads((self.private_dir / sa.SIGNINS_NAME).read_text())
        self.assertEqual(signins["alpha"]["channel_id"], ALPHA_ID)
        self.assertNotIn(fake_refresh_token(), json.dumps(signins))
        self.assertEqual(self.revoked(), [])
        self.assert_no_secret_shown()

    def test_unticked_permission_saves_nothing(self):
        self.granted = sa.SCOPE_ANALYTICS
        outcome, target = self.sign_in("alpha")
        self.assertIsNone(target)
        self.assertIn("youtube.readonly", outcome)
        self.assertEqual(self.store.items, {})
        self.assertEqual(self.revoked(), [])

    def test_unknown_channel_is_refused_and_revoked(self):
        self.picked["alpha"] = STRANGER_ID
        outcome, target = self.sign_in("alpha")
        self.assertIsNone(target)
        self.assertEqual(self.store.items, {})
        self.assertEqual(len(self.revoked()), 1)
        self.assert_no_secret_shown()

    def test_another_registered_channel_can_be_saved_where_it_belongs(self):
        self.picked["alpha"] = BETA_ID
        outcome, target = self.sign_in("alpha", answers=["y"])
        self.assertEqual(target.slug, "beta")
        self.assertIsNone(self.store.get(sa.TOKEN_SERVICE, "alpha"))
        self.assertEqual(self.store.get(sa.TOKEN_SERVICE, "beta"), fake_refresh_token())
        self.assertEqual(self.revoked(), [])

    def test_another_registered_channel_declined_is_not_revoked(self):
        self.picked["alpha"] = BETA_ID
        outcome, target = self.sign_in("alpha", answers=["n"])
        self.assertIsNone(target)
        self.assertEqual(self.store.items, {})
        self.assertEqual(self.revoked(), [])  # revoking could kill beta's saved grant

    def test_channel_without_an_id_is_confirmed_and_recorded(self):
        self.picked["alpha"] = DELTA_GUESS
        outcome, target = self.sign_in("delta", answers=["y"])
        self.assertEqual((outcome, target.slug), ("saved", "delta"))
        registry = json.loads((self.private_dir / sa.REGISTRY_NAME).read_text())
        delta = next(row for row in registry["channels"] if row["slug"] == "delta")
        self.assertEqual(delta["channel_id"], DELTA_GUESS)
        self.assertNotIn("channel_id_guess", delta)
        self.assertTrue(any("Picked Channel" in line for line in self.emitted))

    def test_channel_without_an_id_declined_is_revoked(self):
        self.picked["alpha"] = STRANGER_ID
        outcome, target = self.sign_in("delta", answers=["n"])
        self.assertIsNone(target)
        self.assertEqual(len(self.revoked()), 1)

    def test_browser_error_saves_nothing(self):
        channels = self.channels()
        deps = self.deps()
        deps.receiver_factory = lambda state: FakeReceiver(state, {"error": "access_denied"})
        outcome, target = sa.sign_in_channel(channels[0], channels, fake_client(), self.store, self.private_dir, deps)
        self.assertIsNone(target)
        self.assertIn("access_denied", outcome)
        self.assertEqual(self.calls, [])

    def test_cli_signs_in_one_channel_per_slug_and_skips_on_request(self):
        store = sa.FileStore(self.private_dir / sa.TOKEN_FILE_NAME)
        store.put(sa.CLIENT_SERVICE, sa.CLIENT_ID_ACCOUNT, fake_client().client_id, "x")
        store.put(sa.CLIENT_SERVICE, sa.CLIENT_SECRET_ACCOUNT, fake_client().client_secret, "x")
        args = sa.build_parser().parse_args(
            ["sign-in", "--slug", "alpha,beta", "--store", "file", "--private-dir", str(self.private_dir)]
        )
        code = sa.cmd_sign_in(args, self.deps(answers=["", "s"]))
        self.assertEqual(code, 1)
        self.assertEqual(store.get(sa.TOKEN_SERVICE, "alpha"), fake_refresh_token())
        self.assertIsNone(store.get(sa.TOKEN_SERVICE, "beta"))
        self.assertIn("Saved 1 of 2.", self.emitted)
        self.assertTrue(any("beta (skipped)" in line for line in self.emitted))
        self.assert_no_secret_shown()

    def test_cli_selects_by_account_and_missing(self):
        store = MemoryStore()
        store.put(sa.TOKEN_SERVICE, "alpha", fake_refresh_token(), "x")
        parser = sa.build_parser()
        channels = self.channels()
        args = parser.parse_args(["sign-in", "--account", "n"])
        self.assertEqual([c.slug for c in sa.select_channels(args, channels, store)], ["alpha"])
        args = parser.parse_args(["sign-in", "--missing"])
        self.assertEqual([c.slug for c in sa.select_channels(args, channels, store)], ["beta", "delta"])
        with self.assertRaises(sa.StudioError):
            sa.select_channels(parser.parse_args(["sign-in"]), channels, store)
        with self.assertRaises(sa.StudioError):
            sa.select_channels(parser.parse_args(["sign-in", "--slug", "nope"]), channels, store)


class LoopbackTests(unittest.TestCase):
    def hit(self, url):
        with urllib.request.urlopen(url, timeout=5) as response:
            return response.read()

    def test_receiver_takes_the_matching_redirect_and_ignores_stray_requests(self):
        receiver = sa.LoopbackReceiver("fixture-state")
        base = receiver.redirect_uri
        self.assertRegex(base, r"^http://127\.0\.0\.1:\d+$")

        def browser():
            try:
                self.hit(base + "/favicon.ico")
            except Exception:  # noqa: BLE001 - a 404 is expected
                pass
            self.hit(base + "/?state=fixture-state&code=fixture-code&scope=x")

        thread = threading.Thread(target=browser)
        thread.start()
        result = receiver.wait(10)
        thread.join(5)
        self.assertEqual(result, {"code": "fixture-code"})

    def test_receiver_rejects_a_wrong_state(self):
        receiver = sa.LoopbackReceiver("fixture-state")
        thread = threading.Thread(target=lambda: self.hit(receiver.redirect_uri + "/?state=other&code=x"))
        thread.start()
        result = receiver.wait(10)
        thread.join(5)
        self.assertEqual(result, {"error": "state_mismatch"})


class KeychainStoreTests(unittest.TestCase):
    def test_values_go_in_on_stdin_and_never_in_argv(self):
        stored = {}
        calls = []

        class Result:
            def __init__(self, code, out=""):
                self.returncode = code
                self.stdout = out

        def runner(argv, input=None, **kwargs):
            calls.append((argv, input))
            if argv[1] == "-i":
                line = input.strip()
                account = line.split('-a "', 1)[1].split('"', 1)[0]
                stored[account] = line.split('-w "', 1)[1].split('"', 1)[0]
                return Result(0)
            if argv[1] == "find-generic-password":
                account = argv[argv.index("-a") + 1]
                if account not in stored:
                    return Result(44)
                return Result(0, stored[account] + "\n" if "-w" in argv else "")
            if argv[1] == "delete-generic-password":
                return Result(0 if stored.pop(argv[argv.index("-a") + 1], None) else 44)
            raise AssertionError(argv)

        store = sa.KeychainStore(runner=runner)
        token = fake_refresh_token("1//0abc/def")
        store.put(sa.TOKEN_SERVICE, "alpha", token, "content-studio YouTube Analytics alpha")
        self.assertEqual(store.get(sa.TOKEN_SERVICE, "alpha"), token)
        self.assertTrue(store.has(sa.TOKEN_SERVICE, "alpha"))
        for argv, _ in calls:
            self.assertNotIn(token, " ".join(argv))
        self.assertIn(token, calls[0][1])
        self.assertTrue(store.delete(sa.TOKEN_SERVICE, "alpha"))
        self.assertIsNone(store.get(sa.TOKEN_SERVICE, "alpha"))
        with self.assertRaises(sa.StudioError):
            store.put(sa.TOKEN_SERVICE, "alpha", 'bad"value', "label")
        with self.assertRaises(sa.StudioError):
            store.put(sa.TOKEN_SERVICE, "alpha; rm", "value", "label")

    def test_a_locked_keychain_never_hangs_the_run(self):
        def runner(argv, **kwargs):
            self.assertEqual(kwargs.get("timeout"), sa.KEYCHAIN_TIMEOUT)
            raise sa.subprocess.TimeoutExpired(argv, kwargs["timeout"])

        store = sa.KeychainStore(runner=runner)
        with self.assertRaises(sa.StudioError):
            store.get(sa.TOKEN_SERVICE, "alpha")

    def test_env_store_reads_the_actions_secrets_only(self):
        env = {
            sa.ENV_CLIENT_ID: fake_client().client_id,
            sa.ENV_CLIENT_SECRET: fake_client().client_secret,
            sa.ENV_TOKENS_JSON: json.dumps({"alpha": fake_refresh_token()}),
        }
        store = sa.EnvStore(env)
        self.assertEqual(sa.load_client(store), fake_client())
        self.assertEqual(store.get(sa.TOKEN_SERVICE, "alpha"), fake_refresh_token())
        self.assertFalse(store.has(sa.TOKEN_SERVICE, "beta"))
        with self.assertRaises(sa.StudioError):
            store.put(sa.TOKEN_SERVICE, "beta", "x", "y")


if __name__ == "__main__":
    unittest.main()
