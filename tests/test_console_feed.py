"""Tests for scripts/console_feed.py, the content feed into the private console.

The payload is checked against tests/fixtures/console_content_payload.schema.json:
a byte-identical copy of the console's committed docs/bots/content-payload.schema.json,
its ContentPayload (zod) exported as JSON Schema. The console's own test fails when
that export drifts from its schema; copy it here again when it changes. A small
checker below covers the keywords the export uses, and counts string lengths in
UTF-16 units, as zod does.

tests/fixtures/console_feed_data.json is the 2026-12-22 7:39 PM ET docs/data.json,
trimmed to the keys the feed reads, so the mapping tests do not move with the data.
"""

import http.server
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import console_feed as feed


SCHEMA = json.loads((REPO_ROOT / "tests" / "fixtures" / "console_content_payload.schema.json").read_text(encoding="utf-8"))
DATA_FIXTURE = REPO_ROOT / "tests" / "fixtures" / "console_feed_data.json"
UTC = timezone.utc
URL = "https://console.example.com/api/ingest/domain/content"
T0 = datetime(2026, 12, 19, 1, 0, tzinfo=UTC)


# ---- a checker for the JSON Schema keywords the console's export uses ----

TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}
CHECKED = {
    "$schema", "type", "properties", "required", "additionalProperties", "items", "anyOf", "enum", "const",
    "pattern", "minLength", "maxLength", "minimum", "maximum", "maxItems", "minItems", "format",
}


def schema_errors(value, schema, path="$"):
    unknown = set(schema) - CHECKED
    if unknown:
        return [f"{path}: the checker does not know {sorted(unknown)}; extend it"]
    if "anyOf" in schema:
        if all(schema_errors(value, option, path) for option in schema["anyOf"]):
            return [f"{path}: matches no option of anyOf"]
        return []
    errors = []
    kind = schema.get("type")
    if kind and not TYPES[kind](value):
        return [f"{path}: expected {kind}, got {type(value).__name__}"]
    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: {value!r} not in {schema['enum']}")
    if "const" in schema and value != schema["const"]:
        errors.append(f"{path}: {value!r} is not {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {value!r} does not match {schema['pattern']}")
        if feed.utf16_len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than {schema['minLength']}")
        if "maxLength" in schema and feed.utf16_len(value) > schema["maxLength"]:
            errors.append(f"{path}: longer than {schema['maxLength']}")
        if schema.get("format") == "uri" and not re.match(r"^[a-z][a-z0-9+.-]*:", value):
            errors.append(f"{path}: not a URI")
    if TYPES["number"](value):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: above {schema['maximum']}")
    if isinstance(value, list):
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: more than {schema['maxItems']} items")
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than {schema['minItems']} items")
        for i, item in enumerate(value):
            errors.extend(schema_errors(item, schema.get("items", {}), f"{path}[{i}]"))
    if isinstance(value, dict):
        props = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing {key}")
        for key, item in value.items():
            if key in props:
                errors.extend(schema_errors(item, props[key], f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unknown key {key}")
    return errors


# ---- synthetic data.json versions ----


def channel(slug="mwi", **overrides):
    row = {
        "slug": slug, "name": slug.upper(), "handle": f"@{slug}", "id": f"UC{slug}", "status": "Active",
        "subscribers": 10, "subscribers_text": "10 subscribers", "total_views": 1000,
    }
    row.update(overrides)
    return row


def video(vid, slug="mwi", kind="Short", views=100, **overrides):
    row = {"id": vid, "channel_slug": slug, "title": f"Video {vid}", "type": kind, "published": "2026-12-18", "views": views, "likes": 1, "comments": 0, "duration": 45, "url": f"https://www.youtube.com/shorts/{vid}"}
    row.update(overrides)
    return row


def data_at(at, channels=None, videos=None, **extra):
    data = {"refreshed": "Dec 19, 2026 ET", "refreshed_iso": at.isoformat(), "channels": channels or [channel()], "videos": videos or [video("v1")]}
    data.update(extra)
    return data


def version(at, **kwargs):
    return feed.Version(at=at, data=data_at(at, **kwargs), ref=at.isoformat())


class SchemaTests(unittest.TestCase):
    def assertValid(self, payload):
        self.assertEqual(schema_errors(payload, SCHEMA), [])

    def test_the_checker_catches_what_the_console_refuses(self):
        good = {"at": "2026-12-23T00:39:03.026Z", "source": "content-studio", "channels": [{"id": "a", "name": "A"}]}
        self.assertEqual(schema_errors(good, SCHEMA), [])
        self.assertTrue(schema_errors({**good, "projected": 1}, SCHEMA))
        self.assertTrue(schema_errors({**good, "at": "2026-12-23T00:39:03-05:00"}, SCHEMA))
        self.assertTrue(schema_errors({**good, "source": "Content Studio"}, SCHEMA))
        self.assertTrue(schema_errors({**good, "channels": [{"id": "a", "name": "A", "shortsShare": 1.5}]}, SCHEMA))

    def test_a_real_data_file_maps_to_its_active_channels(self):
        # The fixture, not the live file: its channel list and counts do not change with the next refresh.
        current = feed.load_current(DATA_FIXTURE)
        payload = feed.build_payload(current, [])
        self.assertValid(payload)
        self.assertEqual(payload["source"], "content-studio")
        self.assertEqual(payload["at"], "2026-12-23T00:39:03.026Z")
        self.assertEqual(
            [c["id"] for c in payload["channels"]],
            ["multiverse-what-ifs", "crossover-clash", "multiverso-que-pasaria-si", "comics-lane-truth", "history-after-dark", "stillwater-after-dark"],
        )
        self.assertEqual(len(payload["channels"]), current.data["kpis"]["active_channels"])
        by_id = {c["id"]: c for c in payload["channels"]}
        self.assertNotIn("totalViews", by_id["comics-lane-truth"])  # the About page lags its 747 video views
        self.assertTrue(by_id["stillwater-after-dark"]["subscribersHidden"])
        self.assertEqual(by_id["multiverse-what-ifs"]["totalViews"], 49_919)

    def test_the_live_data_file_maps_to_a_valid_payload(self):
        # Only validity: whatever the next refresh writes must still be a payload the console accepts.
        current = feed.load_current(feed.DATA_PATH)
        history = feed.distinct_versions([current, *feed.git_versions(REPO_ROOT)])
        self.assertValid(feed.build_payload(current, [v for v in history if v.at < current.at]))

    def test_every_historical_version_maps_to_a_valid_payload(self):
        versions = feed.distinct_versions(feed.git_versions(REPO_ROOT))
        if not versions:
            self.skipTest("no git history of docs/data.json in this checkout (shallow clone)")
        for i, v in enumerate(versions):
            with self.subTest(at=v.at.isoformat()):
                self.assertValid(feed.build_payload(v, versions[:i]))

    def test_no_dollar_figure_is_ever_sent(self):
        current = feed.load_current(DATA_FIXTURE)
        text = json.dumps(feed.build_payload(current, []))
        for word in ("Usd", "revenue", "projected", "rpm", "Rpm"):
            self.assertNotIn(word, text)


class MappingTests(unittest.TestCase):
    def test_at_is_the_refresh_time_in_utc_with_milliseconds(self):
        v = feed.load_current(DATA_FIXTURE)
        payload = feed.build_payload(v, [])
        self.assertRegex(payload["at"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$")
        self.assertEqual(feed.iso_z(datetime(2026, 12, 22, 19, 39, 3, 26308, tzinfo=timezone(timedelta(hours=-5)))), "2026-12-23T00:39:03.026Z")

    def test_only_active_youtube_channels_and_their_videos(self):
        v = version(T0, channels=[
            channel("mwi"), channel("hold", status="On hold"), channel("insta", id=None), channel("gone", status="Terminated"),
        ], videos=[video("v1", "mwi"), video("v2", "hold")])
        payload = feed.build_payload(v, [])
        self.assertEqual([c["id"] for c in payload["channels"]], ["mwi"])
        self.assertEqual([x["id"] for x in payload["videos"]], ["v1"])

    def test_shorts_share_comes_from_video_views(self):
        v = version(T0, videos=[video("s", views=300), video("l", kind="Video", views=100), video("x", kind="Live", views=999)])
        self.assertEqual(feed.build_payload(v, [])["channels"][0]["shortsShare"], 0.75)
        none = version(T0, videos=[video("s", views=0)])
        self.assertNotIn("shortsShare", feed.build_payload(none, [])["channels"][0])

    def test_hidden_subscribers_are_flagged_not_zeroed(self):
        v = version(T0, channels=[channel(subscribers=None, subscribers_text="Subscriber count not shown publicly")])
        ch = feed.build_payload(v, [])["channels"][0]
        self.assertTrue(ch["subscribersHidden"])
        self.assertNotIn("subscribers", ch)

    def test_shorts_views_90d_only_when_exact(self):
        row = {"slug": "mwi", "channel_age_days": 17, "rolling_90d_method": "lifetime_public_shorts_views", "rolling_90d_shorts_views": 52720}
        exact = version(T0, monetization={"channels": [row]})
        self.assertEqual(feed.build_payload(exact, [])["channels"][0]["shortsViews90d"], 52720)
        estimated = version(T0, monetization={"channels": [{**row, "channel_age_days": 120, "rolling_90d_method": "shorts_published_in_last_90_days"}]})
        self.assertNotIn("shortsViews90d", feed.build_payload(estimated, [])["channels"][0])
        unknown_age = version(T0, monetization={"channels": [{**row, "channel_age_days": None}]})
        self.assertNotIn("shortsViews90d", feed.build_payload(unknown_age, [])["channels"][0])

    def test_watch_hours_only_when_reported(self):
        def hours(slot):
            v = version(T0, monetization={"channels": [{"slug": "mwi", "watch_hours": slot}]})
            return feed.build_payload(v, [])["channels"][0].get("watchHours365")
        self.assertEqual(hours({"hours": 812.5, "basis": "youtube_analytics_365d_long_form"}), 812.5)
        self.assertEqual(hours({"hours": 0, "basis": "no_public_long_form_uploads"}), 0)
        self.assertIsNone(hours({"hours": None, "basis": "public_api_does_not_expose_watch_hours"}))

    def test_a_lagging_zero_total_is_not_sent_as_a_count(self):
        v = version(T0, channels=[channel(total_views=0)], videos=[video("v1", views=747)])
        self.assertNotIn("totalViews", feed.build_payload(v, [])["channels"][0])
        empty = version(T0, channels=[channel(total_views=0)], videos=[video("v1", views=0)])
        self.assertEqual(feed.build_payload(empty, [])["channels"][0]["totalViews"], 0)

    def test_long_text_is_cut_to_the_console_limits(self):
        v = version(T0, videos=[video("v1", title="x" * 300)], approval_queue=[{"title": "t" * 200, "channel": "MWI", "status": "Ready", "note": "n" * 500}])
        payload = feed.build_payload(v, [])
        self.assertEqual(len(payload["videos"][0]["title"]), 200)
        self.assertTrue(payload["videos"][0]["title"].endswith("…"))
        self.assertEqual(len(payload["approvalQueue"][0]["note"]), 400)
        self.assertEqual(schema_errors(payload, SCHEMA), [])

    def test_limits_count_utf16_units_as_the_console_does(self):
        # An emoji is 2 UTF-16 units: 400 characters of them would be 800 units, and zod would refuse the snapshot.
        note = "🎬" * 300 + "x" * 100
        v = version(T0, approval_queue=[{"title": "Ready 🎬", "note": note}])
        cut = feed.build_payload(v, [])["approvalQueue"][0]["note"]
        self.assertLessEqual(feed.utf16_len(cut), 400)
        self.assertTrue(cut.endswith("…"))
        self.assertNotIn("\ufffd", cut)  # never half an emoji
        self.assertEqual(feed.utf16_len("🎬a"), 3)
        self.assertEqual(feed.clip("🎬🎬", 4), "🎬🎬")
        self.assertEqual(feed.clip("🎬🎬🎬", 4), "🎬…")
        self.assertTrue(schema_errors({"at": "2026-12-23T00:39:03.026Z", "refreshedEt": "🎬" * 41}, SCHEMA))


class ViewsPerDayTests(unittest.TestCase):
    def vpd(self, current, earlier):
        return feed.build_payload(current, earlier)["channels"][0].get("viewsPerDay")

    def test_against_the_version_about_seven_days_older_over_the_exact_elapsed_days(self):
        base = version(T0, channels=[channel(total_views=1000)])
        newer_base = version(T0 + timedelta(days=1), channels=[channel(total_views=2000)])
        too_recent = version(T0 + timedelta(days=5), channels=[channel(total_views=9000)])
        now = version(T0 + timedelta(days=8, hours=12), channels=[channel(total_views=10_500)])
        # The newest version at least 7 days older is T0 + 1 day: 8,500 views over 7.5 days.
        self.assertEqual(self.vpd(now, [base, newer_base, too_recent]), round(8500 / 7.5, 1))

    def test_falls_back_to_the_oldest_version_with_less_history(self):
        oldest = version(T0, channels=[channel(total_views=1000)])
        middle = version(T0 + timedelta(days=2), channels=[channel(total_views=1500)])
        now = version(T0 + timedelta(days=3, hours=6), channels=[channel(total_views=4250)])
        self.assertEqual(self.vpd(now, [oldest, middle]), round(3250 / 3.25, 1))

    def test_omitted_without_history_without_a_day_between_or_when_the_count_falls(self):
        now = version(T0 + timedelta(days=3), channels=[channel(total_views=5000)])
        self.assertIsNone(self.vpd(now, []))
        self.assertIsNone(self.vpd(now, [version(T0 + timedelta(days=2, hours=12), channels=[channel(total_views=4000)])]))
        self.assertIsNone(self.vpd(now, [version(T0, channels=[channel(total_views=6000)])]))
        self.assertIsNone(self.vpd(now, [version(T0 + timedelta(days=3), channels=[channel(total_views=4000)])]))

    def test_a_channel_new_since_the_base_uses_its_own_first_version(self):
        before = version(T0, channels=[channel("other")])
        first = version(T0 + timedelta(days=1), channels=[channel(total_views=100)])
        now = version(T0 + timedelta(days=3), channels=[channel(total_views=500)])
        self.assertEqual(self.vpd(now, [before, first]), 200.0)


class HistoryTests(unittest.TestCase):
    def test_one_version_per_refresh_time_oldest_first_and_the_first_seen_wins(self):
        a = version(T0)
        b1 = feed.Version(at=T0 + timedelta(days=1), data=data_at(T0 + timedelta(days=1)), ref="newest commit")
        b2 = feed.Version(at=T0 + timedelta(days=1), data=data_at(T0 + timedelta(days=1)), ref="older commit")
        self.assertEqual([v.ref for v in feed.distinct_versions([b1, a, b2])], [a.ref, "newest commit"])

    def test_reads_only_history_since_the_window_start(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            (repo / "docs").mkdir()
            times = [T0 - timedelta(days=20), T0 - timedelta(days=10), T0]
            for i, at in enumerate(times):
                stamp = at.strftime("%Y-%m-%dT%H:%M:%SZ")
                env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t",
                       "GIT_COMMITTER_EMAIL": "t@example.com", "GIT_AUTHOR_DATE": stamp, "GIT_COMMITTER_DATE": stamp}
                (repo / "docs" / "data.json").write_text(json.dumps(data_at(at)), encoding="utf-8")
                subprocess.run(["git", "-C", str(repo), "add", "docs/data.json"], check=True, env=env)
                subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"v{i}"], check=True, env=env)
            since = T0 - feed.HISTORY_WINDOW
            self.assertEqual([v.at for v in feed.distinct_versions(feed.git_versions(repo, since=since))], times[1:])
            self.assertEqual(len(feed.git_versions(repo)), 3)

    def test_reads_every_committed_version_from_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
            subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
            (repo / "docs").mkdir()
            for i in range(3):
                (repo / "docs" / "data.json").write_text(json.dumps(data_at(T0 + timedelta(days=i))), encoding="utf-8")
                subprocess.run(["git", "-C", str(repo), "add", "docs/data.json"], check=True, env=env)
                subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"v{i}"], check=True, env=env)
            versions = feed.distinct_versions(feed.git_versions(repo))
            self.assertEqual([v.at for v in versions], [T0 + timedelta(days=i) for i in range(3)])
            self.assertEqual(feed.git_versions(repo / "missing"), [])


class FakeResponse:
    def __init__(self, status, body="{}"):
        self.status = status
        self._body = body.encode("utf-8")

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class MainTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.data = Path(self.tmp.name) / "data.json"
        self.now = T0 + timedelta(days=4)
        self.data.write_text(json.dumps(data_at(T0 + timedelta(days=3, hours=23))), encoding="utf-8")
        self.calls = []

    def opener(self, status=202):
        def open_(request, timeout):
            self.calls.append(request)
            return FakeResponse(status)
        return open_

    def run_main(self, *argv, env=None, status=202):
        out, err = io.StringIO(), io.StringIO()
        env = {feed.URL_ENV: URL, **(env or {})}
        with patch.dict(os.environ, env, clear=False), redirect_stdout(out), redirect_stderr(err):
            for name in (feed.TOKEN_ENV, feed.URL_ENV):
                if not env.get(name):
                    os.environ.pop(name, None)
            code = feed.main([*argv, "--data", str(self.data), "--repo", self.tmp.name], opener=self.opener(status), now=self.now)
        return code, out.getvalue(), err.getvalue()

    def test_dry_run_prints_the_payload_and_posts_nothing(self):
        code, out, err = self.run_main("--dry-run")
        self.assertEqual(code, 0)
        self.assertEqual(self.calls, [])
        self.assertEqual(json.loads(out)["source"], "content-studio")
        self.assertIn("not posted", err)

    def test_posts_with_the_bearer_token_from_the_environment(self):
        code, _, err = self.run_main(env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual(code, 0)
        self.assertEqual(len(self.calls), 1)
        request = self.calls[0]
        self.assertEqual(request.full_url, URL)
        self.assertEqual(request.get_header("Authorization"), "Bearer t0k3n")
        self.assertEqual(json.loads(request.data)["at"], "2026-12-23T00:00:00.000Z")
        self.assertNotIn("t0k3n", err)

    def test_without_a_token_nothing_is_posted(self):
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertEqual(self.calls, [])
        self.assertIn(feed.TOKEN_ENV, err)

    def test_without_the_url_nothing_is_posted(self):
        code, _, err = self.run_main(env={feed.TOKEN_ENV: "t0k3n", feed.URL_ENV: ""})
        self.assertEqual((code, self.calls), (2, []))
        self.assertIn(feed.URL_ENV, err)

    def test_refuses_to_send_the_token_over_plain_http_except_to_localhost(self):
        code, _, _ = self.run_main("--url", "http://example.com/api/ingest/domain/content", env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual((code, self.calls), (2, []))
        code, _, _ = self.run_main("--url", "http://localhost:8788/api/ingest/domain/content", env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual(code, 0)

    def test_a_refusal_from_the_console_fails_the_run(self):
        code, _, err = self.run_main(env={feed.TOKEN_ENV: "t0k3n"}, status=409)
        self.assertEqual(code, 1)
        self.assertIn("409", err)

    def test_logs_the_status_and_error_code_never_the_reply_body(self):
        body = json.dumps({"error": {"code": "conflict", "message": "Content comes from the content-studio feed; private detail"}})

        def refuse(request, timeout):
            self.calls.append(request)
            raise urllib.error.HTTPError(request.full_url, 409, "Conflict", {}, io.BytesIO(body.encode("utf-8")))

        out, err = io.StringIO(), io.StringIO()
        with patch.dict(os.environ, {feed.URL_ENV: URL, feed.TOKEN_ENV: "t0k3n"}), redirect_stdout(out), redirect_stderr(err):
            code = feed.main(["--data", str(self.data), "--repo", self.tmp.name], opener=refuse, now=self.now)
        self.assertEqual(code, 1)
        self.assertIn("-> 409 conflict", err.getvalue())
        self.assertNotIn("private detail", err.getvalue())
        self.assertNotIn("content-studio feed", err.getvalue())

    def test_a_network_error_logs_its_kind_only(self):
        def fail(request, timeout):
            raise urllib.error.URLError("console.example.com unreachable")

        err = io.StringIO()
        with patch.dict(os.environ, {feed.URL_ENV: URL, feed.TOKEN_ENV: "t0k3n"}), redirect_stdout(io.StringIO()), redirect_stderr(err):
            code = feed.main(["--data", str(self.data), "--repo", self.tmp.name], opener=fail, now=self.now)
        self.assertEqual(code, 1)
        self.assertIn("-> 0 network error (URLError)", err.getvalue())
        self.assertNotIn("console.example.com", err.getvalue())

    def test_an_oversized_payload_is_skipped_in_every_mode_without_a_traceback(self):
        with patch.object(feed, "MAX_BODY_CHARS", 100):
            code, out, err = self.run_main("--dry-run")
            self.assertEqual((code, json.loads(out), self.calls), (1, None, []))
            self.assertIn("the console takes at most 100", err)
            code, _, err = self.run_main(env={feed.TOKEN_ENV: "t0k3n"})
            self.assertEqual((code, self.calls), (1, []))
            self.assertNotIn("Traceback", err)

    def test_a_version_too_old_for_the_console_is_not_even_built(self):
        self.now = T0 + timedelta(days=11)
        with patch.object(feed, "build_payload", wraps=feed.build_payload) as build:
            code, _, _ = self.run_main(env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual((code, build.call_count), (1, 0))

    def test_data_older_than_the_console_window_is_not_sent(self):
        self.now = T0 + timedelta(days=11)
        code, _, err = self.run_main(env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual((code, self.calls), (1, []))
        self.assertIn("7-day window", err)

    def test_backfill_posts_each_version_oldest_first_with_its_own_time(self):
        repo = Path(self.tmp.name)
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        subprocess.run(["git", "init", "-q", str(repo)], check=True, env=env)
        (repo / "docs").mkdir()
        target = repo / "docs" / "data.json"
        times = [T0 - timedelta(days=5), T0 + timedelta(days=1), T0 + timedelta(days=3)]
        for i, at in enumerate(times):
            target.write_text(json.dumps(data_at(at, channels=[channel(total_views=1000 * (i + 1))])), encoding="utf-8")
            subprocess.run(["git", "-C", str(repo), "add", "docs/data.json"], check=True, env=env)
            subprocess.run(["git", "-C", str(repo), "-c", "commit.gpgsign=false", "commit", "-q", "-m", f"v{i}"], check=True, env=env)
        self.data = target
        code, _, err = self.run_main("--backfill", env={feed.TOKEN_ENV: "t0k3n"})
        self.assertEqual(code, 0)
        sent = [json.loads(r.data) for r in self.calls]
        # The first version is more than 7 days before `now`: skipped, but still the base for views/day.
        self.assertEqual([p["at"] for p in sent], [feed.iso_z(t) for t in times[1:]])
        self.assertEqual([p["channels"][0].get("viewsPerDay") for p in sent], [round(1000 / 6, 1), round(2000 / 8, 1)])
        self.assertIn("skip", err)


class RedirectTests(unittest.TestCase):
    """A real local server answers the POST with a 302 to another path and records what reaches it."""

    def setUp(self):
        received = self.received = []

        class Handler(http.server.BaseHTTPRequestHandler):
            def _record(self):
                received.append((self.command, self.path, self.headers.get("Authorization")))

            def do_POST(self):
                self._record()
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                self.send_response(302)
                self.send_header("Location", "/elsewhere")
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_GET(self):
                self._record()
                self.send_response(200)
                self.send_header("Content-Length", "2")
                self.end_headers()
                self.wfile.write(b"ok")

            def log_message(self, *args):
                pass

        self.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/api/ingest/domain/content"

    def test_urllib_by_default_would_resend_the_token_to_the_redirect_target(self):
        request = urllib.request.Request(self.url, data=b"{}", method="POST", headers={"Authorization": "Bearer t0k3n"})
        with urllib.request.urlopen(request, timeout=10) as response:
            self.assertEqual(response.status, 200)
        self.assertEqual(self.received[-1], ("GET", "/elsewhere", "Bearer t0k3n"))

    def test_the_feed_never_follows_a_redirect_and_fails_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp) / "data.json"
            data.write_text(json.dumps(data_at(T0)), encoding="utf-8")
            err = io.StringIO()
            with patch.dict(os.environ, {feed.TOKEN_ENV: "t0k3n"}), redirect_stdout(io.StringIO()), redirect_stderr(err):
                code = feed.main(["--data", str(data), "--repo", tmp, "--url", self.url], now=T0 + timedelta(hours=1))
        self.assertEqual(code, 1)
        self.assertEqual([r[:2] for r in self.received], [("POST", "/api/ingest/domain/content")])
        self.assertIn("-> 302", err.getvalue())


if __name__ == "__main__":
    unittest.main()
