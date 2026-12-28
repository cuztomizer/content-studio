import io
import json
import os
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_observability as refresh


ET = ZoneInfo("America/New_York")
AS_OF = datetime(2026, 12, 22, 12, 0, tzinfo=ET)
ANALYTICS_ENV_KEYS = (
    "YT_OAUTH_CLIENT_ID",
    "YT_OAUTH_CLIENT_SECRET",
    "YT_ANALYTICS_REFRESH_TOKENS_JSON",
    "YT_ANALYTICS_PUBLIC_WATCH_HOURS",
)


def fixture_client_id() -> str:
    return "fixture-client-id"


def fixture_client_secret() -> str:
    return "fixture-" + "client-secret"


def fixture_refresh_token() -> str:
    return "fixture-" + "refresh-token"


def fixture_access_token() -> str:
    return "fixture-" + "access-token-value"


def analytics_env(slug: str = "alpha") -> dict[str, str]:
    return {
        "YT_OAUTH_CLIENT_ID": fixture_client_id(),
        "YT_OAUTH_CLIENT_SECRET": fixture_client_secret(),
        "YT_ANALYTICS_REFRESH_TOKENS_JSON": json.dumps({slug: fixture_refresh_token()}),
        "YT_ANALYTICS_PUBLIC_WATCH_HOURS": "true",
    }


def empty_analytics_env() -> dict[str, str]:
    return {key: "" for key in ANALYTICS_ENV_KEYS}


def channel(**overrides):
    row = {
        "slug": "alpha",
        "name": "Alpha Channel",
        "handle": "@alpha",
        "id": "UCaaaaaaaaaaaaaaaaaaaaaa",
        "status": "Active",
        "joined": "Dec 5, 2026",
        "subscribers": 90,
        "url": "https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa",
    }
    row.update(overrides)
    return row


def video(**overrides):
    row = {
        "id": "vid1",
        "channel_slug": "alpha",
        "type": "Short",
        "published": "2026-12-10",
        "published_time": "07:00",
        "published_at_et": "2026-12-10T07:00:00-05:00",
        "views": 1000,
    }
    row.update(overrides)
    return row


class MonetizationMathTests(unittest.TestCase):
    def setUp(self):
        self.env_patch = patch.dict(os.environ, empty_analytics_env())
        self.env_patch.start()
        refresh.reset_analytics_state()

    def tearDown(self):
        refresh.reset_analytics_state()
        self.env_patch.stop()

    def test_required_daily_pace_is_20m_over_90_days(self):
        self.assertAlmostEqual(refresh.REQUIRED_DAILY_PACE, 20_000_000 / 90)
        self.assertEqual(round(refresh.REQUIRED_DAILY_PACE), 222_222)

    def test_subscriber_progress_remaining_and_percent(self):
        progress = refresh.goal_progress(90, 1000)
        self.assertEqual(progress["pct"], 9.0)
        self.assertEqual(progress["remaining"], 910)
        complete = refresh.goal_progress(1200, 1000)
        self.assertEqual(complete["pct"], 100.0)
        self.assertEqual(complete["remaining"], 0)
        hidden = refresh.goal_progress(None, 1000)
        self.assertIsNone(hidden["pct"])
        self.assertIsNone(hidden["remaining"])

    def test_young_channel_uses_lifetime_shorts_views(self):
        videos = [
            video(id="s1", views=40_000),
            video(id="s2", views=8_942, published="2026-12-21", published_at_et="2026-12-21T07:00:00-05:00"),
            video(id="lf1", type="Video", views=80, published="2026-12-18"),
        ]
        views, method, note = refresh.rolling_90d_shorts_views(videos, AS_OF, 17)
        self.assertEqual(views, 48_942)
        self.assertEqual(method, "lifetime_public_shorts_views")
        self.assertIn("90 days old or younger", note)
        unknown_views, unknown_method, unknown_note = refresh.rolling_90d_shorts_views(videos, AS_OF, None)
        self.assertEqual(unknown_views, 48_942)
        self.assertEqual(unknown_method, "lifetime_public_shorts_views")
        self.assertIn("not publicly available", unknown_note)

    def test_channel_older_than_90_days_counts_only_shorts_published_in_window(self):
        videos = [
            video(
                id="old",
                views=5_000_000,
                published="2026-08-01",
                published_time="07:00",
                published_at_et="2026-08-01T07:00:00-04:00",
            ),
            video(
                id="recent",
                views=250_000,
                published="2026-11-01",
                published_time="07:00",
                published_at_et="2026-11-01T07:00:00-04:00",
            ),
            video(
                id="edge",
                views=10_000,
                published="2026-09-23",
                published_time="12:00",
                published_at_et="2026-09-23T12:00:00-04:00",
            ),
        ]
        views, method, _note = refresh.rolling_90d_shorts_views(videos, AS_OF, 140)
        self.assertEqual(views, 260_000)
        self.assertEqual(method, "shorts_published_in_last_90_days")

    def test_active_window_is_channel_age_capped_at_90_days(self):
        young = refresh.compute_channel_monetization(
            channel(joined="Dec 5, 2026"),
            [video(views=17_000)],
            AS_OF,
        )
        self.assertEqual(young["channel_age_days"], 17)
        self.assertEqual(young["active_window_days"], 17)
        self.assertEqual(young["avg_views_per_day"], 1000.0)

        old = refresh.compute_channel_monetization(
            channel(joined="Jan 1, 2026"),
            [
                video(
                    views=9_000,
                    published="2026-12-01",
                    published_at_et="2026-12-01T07:00:00-05:00",
                )
            ],
            AS_OF,
        )
        self.assertGreater(old["channel_age_days"], 90)
        self.assertEqual(old["active_window_days"], 90)
        self.assertEqual(old["avg_views_per_day"], 100.0)

    def test_pace_status_compares_velocity_to_required_pace(self):
        behind = refresh.compute_channel_monetization(
            channel(),
            [video(views=17_000)],
            AS_OF,
        )
        self.assertEqual(behind["pace_status"], "behind")
        self.assertLess(behind["avg_views_per_day"], refresh.REQUIRED_DAILY_PACE)

        ahead = refresh.compute_channel_monetization(
            channel(joined="Dec 21, 2026"),
            [video(views=300_000, published="2026-12-21", published_at_et="2026-12-21T07:00:00-05:00")],
            AS_OF,
        )
        self.assertEqual(ahead["active_window_days"], 1)
        self.assertEqual(ahead["pace_status"], "ahead")
        self.assertGreaterEqual(ahead["avg_views_per_day"], refresh.REQUIRED_DAILY_PACE)

    def test_watch_hours_are_zero_without_long_form_and_unavailable_with_long_form(self):
        shorts_only = refresh.watch_hours_slot(channel(), [video()])
        self.assertEqual(shorts_only["hours"], 0)
        self.assertEqual(shorts_only["display"], "0h")
        self.assertEqual(shorts_only["pct_4000"], 0.0)
        self.assertEqual(shorts_only["pct_8000"], 0.0)

        with_long_form = refresh.watch_hours_slot(
            channel(),
            [video(), video(id="lf1", type="Video", views=80)],
        )
        self.assertIsNone(with_long_form["hours"])
        self.assertEqual(with_long_form["display"], "N/A — public API")
        self.assertIsNone(with_long_form["pct_4000"])
        self.assertEqual(with_long_form["long_form_uploads"], 1)
        self.assertEqual(with_long_form["source"], "public API")

    def test_scoreboard_tracks_each_youtube_channel_and_picks_closest(self):
        channels = [
            channel(slug="alpha", name="Alpha Channel", subscribers=90),
            channel(
                slug="beta",
                name="Beta Channel",
                handle="@beta",
                id="UCbbbbbbbbbbbbbbbbbbbbbb",
                joined="Dec 12, 2026",
                subscribers=13,
            ),
            channel(
                slug="hidden",
                name="Hidden Subs",
                handle="@hidden",
                id="UCcccccccccccccccccccccc",
                joined="Dec 19, 2026",
                subscribers=None,
            ),
            {
                "slug": "instagram-only",
                "name": "Instagram Only",
                "id": None,
                "status": "Active",
                "subscribers": None,
            },
        ]
        videos = [
            video(channel_slug="alpha", views=48_942),
            video(id="b1", channel_slug="beta", views=6_081, published="2026-12-14"),
        ]
        board = refresh.compute_monetization(channels, videos, AS_OF)
        slugs = [row["slug"] for row in board["channels"]]
        self.assertEqual(slugs, ["alpha", "beta", "hidden"])
        self.assertEqual(board["closest_to_subscribers"]["slug"], "alpha")
        self.assertEqual(board["closest_to_subscribers"]["subscribers"], 90)
        self.assertEqual(board["closest_to_shorts_views"]["slug"], "alpha")
        self.assertEqual(board["closest_to_shorts_views"]["rolling_90d_shorts_views"], 48_942)
        hidden = next(row for row in board["channels"] if row["slug"] == "hidden")
        self.assertTrue(hidden["subscribers_hidden"])
        self.assertIsNone(hidden["subscribers_pct"])
        self.assertEqual(hidden["rolling_90d_shorts_views"], 0)
        self.assertEqual(hidden["watch_hours"]["display"], "0h")

    def test_countdown_to_february_1_2027(self):
        countdown = refresh.countdown_to_threshold(AS_OF)
        self.assertEqual(countdown["target_date"], "2027-02-01")
        self.assertEqual(countdown["days"], 40)
        self.assertGreater(countdown["seconds_remaining"], 0)

    def test_partial_scrape_cannot_lower_video_count_below_tracked_videos(self):
        self.assertEqual(refresh.resolve_video_count(1, 24, 24), 24)
        self.assertEqual(refresh.resolve_video_count(1, 24, 23), 24)
        self.assertEqual(refresh.resolve_video_count(30, 24, 24), 30)
        self.assertEqual(refresh.resolve_video_count(None, 24, 24), 24)
        self.assertEqual(refresh.resolve_video_count(5, None, 5), 5)

    def test_refresh_preserves_editorial_sections_when_recomputing_monetization(self):
        original = json.loads((REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        snapshot = json.loads(json.dumps(original))
        videos_by_channel = {}
        for video in snapshot["videos"]:
            videos_by_channel.setdefault(video.get("channel_slug"), []).append(video)

        def fake_refresh_channel(channel_row):
            if channel_row.get("status") == "Terminated":
                return {"ok": True, "terminated": True, "videos": {}, "listing_ids": []}
            channel_videos = videos_by_channel.get(channel_row.get("slug")) or []
            listing_ids = [video["id"] for video in channel_videos]
            # Simulate the partial listing that previously dropped Multiverse
            # What Ifs from 24 public uploads to 1.
            if channel_row.get("slug") == "multiverse-what-ifs":
                listing_ids = listing_ids[:1]
            return {
                "ok": True,
                "videos": {
                    video["id"]: {
                        "id": video["id"],
                        "title": video.get("title"),
                        "views": video.get("views"),
                        "likes": video.get("likes"),
                        "type": video.get("type"),
                        "url": video.get("url"),
                    }
                    for video in channel_videos
                },
                "listing_ids": listing_ids,
                "subscribers": channel_row.get("subscribers"),
                "subscribers_text": channel_row.get("subscribers_text"),
                "total_views": channel_row.get("total_views"),
                "video_count": 1 if channel_row.get("slug") == "multiverse-what-ifs" else channel_row.get("video_count"),
                "joined": channel_row.get("joined"),
            }

        def fake_refresh_video(video_id, known):
            return dict(known)

        with patch.object(refresh, "refresh_channel", side_effect=fake_refresh_channel), patch.object(
            refresh, "refresh_video", side_effect=fake_refresh_video
        ):
            updated, channels_ok, videos_ok = refresh.refresh(original)

        refresh.validate(snapshot, updated)
        self.assertGreater(channels_ok, 0)
        self.assertGreater(videos_ok, 0)
        self.assertEqual(updated["goals"]["shorts_views_target"], snapshot["goals"]["shorts_views_target"])
        self.assertEqual(updated["goals"]["monetization_target"], snapshot["goals"]["monetization_target"])
        self.assertEqual(updated["weekly_schedule"], snapshot["weekly_schedule"])
        self.assertEqual(updated["skills"], snapshot["skills"])
        self.assertEqual(updated["routines"], snapshot["routines"])
        self.assertEqual(updated["pipeline"], snapshot["pipeline"])
        snapshot_channels = {row["slug"]: row for row in snapshot["channels"]}

        def expected_uploads(slug):
            # The refresh never lets a partial listing drop a channel's count
            # below its last known count or its tracked uploads. Both come from
            # the live data.json, which grows with every upload, so the expected
            # counts are read from the same snapshot, not written as constants.
            tracked = len(videos_by_channel.get(slug) or [])
            previous = snapshot_channels.get(slug, {}).get("video_count")
            return max(previous, tracked) if isinstance(previous, int) else tracked

        flagship = next(row for row in updated["channels"] if row["slug"] == "multiverse-what-ifs")
        self.assertEqual(flagship["tracked_videos"], len(videos_by_channel["multiverse-what-ifs"]))
        self.assertEqual(flagship["video_count"], expected_uploads("multiverse-what-ifs"))
        competition = updated["production_competition"]["four_station_production_line"]
        self.assertEqual(
            competition["channels"],
            ["multiverse-what-ifs", "multiverso-que-pasaria-si", "comics-lane-truth"],
        )
        self.assertEqual(
            updated["production_competition"]["self_contained_bots"]["channels"],
            ["crossover-clash"],
        )
        self.assertEqual(
            competition["per_channel"]["multiverse-what-ifs"]["public_uploads"],
            expected_uploads("multiverse-what-ifs"),
        )
        self.assertEqual(
            competition["public_uploads"],
            sum(expected_uploads(slug) for slug in competition["channels"]),
        )
        comics = next(row for row in updated["channels"] if row["slug"] == "comics-lane-truth")
        self.assertEqual(comics["production_mode"], "four_station_production_line")
        stillwater = next(row for row in updated["channels"] if row["slug"] == "stillwater-after-dark")
        self.assertEqual(stillwater["id"], "UCfhaFhBVjcTti-7Pk5tx9VQ")
        self.assertEqual(stillwater["handle"], "@StillWaterAfterDark")
        youtube_slugs = [row["slug"] for row in updated["channels"] if row.get("id")]
        board = updated["monetization"]
        self.assertEqual([row["slug"] for row in board["channels"]], youtube_slugs)
        self.assertTrue(all("rolling_90d_shorts_views" in row for row in board["channels"]))
        self.assertTrue(all("subscribers_pct" in row for row in board["channels"]))
        revenue = updated["revenue"]
        self.assertEqual([row["slug"] for row in revenue["channels"]], youtube_slugs)
        self.assertEqual(len(revenue["sectors"]), 7)


def analytics_report_payload(minutes: float, video_id: str | None = None) -> dict:
    headers = [{"name": "estimatedMinutesWatched", "columnType": "METRIC", "dataType": "INTEGER"}]
    row: list = [minutes]
    if video_id is not None:
        headers = [
            {"name": "video", "columnType": "DIMENSION", "dataType": "STRING"},
            {"name": "estimatedMinutesWatched", "columnType": "METRIC", "dataType": "INTEGER"},
        ]
        row = [video_id, minutes]
    return {
        "kind": "youtubeAnalytics#resultTable",
        "columnHeaders": headers,
        "rows": [row],
    }


class FakeAnalyticsHttp:
    def __init__(self, handler):
        self.handler = handler
        self.calls: list[tuple[str, bytes | None, dict[str, str] | None]] = []

    def __call__(self, url, *, data=None, headers=None, retries=3):
        self.calls.append((url, data, headers))
        return self.handler(url, data=data, headers=headers)


class WatchHoursAnalyticsTests(unittest.TestCase):
    def setUp(self):
        refresh.reset_analytics_state()

    def tearDown(self):
        refresh.reset_analytics_state()

    def test_successful_oauth_and_analytics_fill_watch_hour_progress(self):
        captured = io.StringIO()

        def handler(url, data=None, headers=None):
            if url == refresh.YT_OAUTH_TOKEN_URL:
                self.assertIn(b"grant_type=refresh_token", data or b"")
                return 200, json.dumps({"access_token": fixture_access_token(), "token_type": "Bearer"}).encode()
            self.assertTrue(url.startswith(refresh.YT_ANALYTICS_REPORTS_URL))
            self.assertIn("ids=channel%3D%3DMINE", url)
            self.assertIn("metrics=estimatedMinutesWatched", url)
            self.assertIn("creatorContentType%3D%3DVIDEO_ON_DEMAND", url)
            self.assertIn("startDate=2025-12-22", url)
            self.assertIn("endDate=2026-12-22", url)
            self.assertEqual((headers or {}).get("Authorization"), "Bearer " + fixture_access_token())
            return 200, json.dumps(analytics_report_payload(852)).encode()

        fake = FakeAnalyticsHttp(handler)
        videos = [video(), video(id="lf1", type="Video", views=80)]
        with patch.dict(os.environ, analytics_env()), patch.object(refresh, "analytics_http", fake), patch(
            "sys.stderr", captured
        ):
            slot = refresh.watch_hours_slot(
                channel(),
                videos,
                refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF),
            )
            row = refresh.compute_channel_monetization(channel(), videos, AS_OF)

        self.assertEqual(slot["hours"], 14.2)
        self.assertEqual(slot["display"], "14.2h")
        self.assertEqual(slot["pct_4000"], 0.355)
        self.assertEqual(slot["pct_8000"], 0.1775)
        self.assertEqual(slot["remaining_4000"], 3985.8)
        self.assertEqual(slot["remaining_8000"], 7985.8)
        self.assertEqual(slot["basis"], "youtube_analytics_365d_long_form")
        self.assertEqual(slot["source"], "YouTube Analytics API")
        self.assertEqual(row["watch_hours"]["hours"], 14.2)
        logs = captured.getvalue()
        self.assertNotIn(fixture_refresh_token(), logs)
        self.assertNotIn(fixture_client_secret(), logs)
        self.assertNotIn(fixture_access_token(), logs)

    def test_content_type_filter_rejection_falls_back_to_public_long_form_video_ids(self):
        def handler(url, data=None, headers=None):
            if url == refresh.YT_OAUTH_TOKEN_URL:
                return 200, json.dumps({"access_token": fixture_access_token()}).encode()
            if "creatorContentType" in url:
                return 400, json.dumps({"error": {"message": "Invalid value"}}).encode()
            self.assertIn("dimensions=video", url)
            self.assertIn("video%3D%3Dlf1", url)
            self.assertNotIn("vid1", url)
            return 200, json.dumps(analytics_report_payload(90, video_id="lf1")).encode()

        videos = [video(), video(id="lf1", type="Video", views=80)]
        with patch.dict(os.environ, analytics_env()), patch.object(
            refresh, "analytics_http", FakeAnalyticsHttp(handler)
        ):
            analytics = refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF)
            slot = refresh.watch_hours_slot(channel(), videos, analytics)

        self.assertEqual(slot["hours"], 1.5)
        self.assertEqual(slot["display"], "1.5h")
        self.assertEqual(slot["basis"], "youtube_analytics_365d_long_form_per_video")
        self.assertEqual(slot["source"], "YouTube Analytics API")
        self.assertEqual(slot["pct_4000"], 0.0375)
        self.assertEqual(slot["remaining_4000"], 3998.5)

    def test_missing_secrets_keep_public_fallback_without_http(self):
        videos = [video(), video(id="lf1", type="Video", views=80)]
        with patch.dict(os.environ, empty_analytics_env()), patch.object(
            refresh, "analytics_http", side_effect=AssertionError("network should not be used")
        ):
            self.assertIsNone(refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF))
            slot = refresh.compute_channel_monetization(channel(), videos, AS_OF)["watch_hours"]
        self.assertIsNone(slot["hours"])
        self.assertEqual(slot["display"], "N/A — public API")
        self.assertEqual(slot["basis"], "public_api_does_not_expose_watch_hours")

    def test_public_switch_off_keeps_studio_numbers_out_without_http(self):
        videos = [video(), video(id="lf1", type="Video", views=80)]
        captured = io.StringIO()
        env = dict(analytics_env(), YT_ANALYTICS_PUBLIC_WATCH_HOURS="")
        with patch.dict(os.environ, env), patch.object(
            refresh, "analytics_http", side_effect=AssertionError("network should not be used")
        ), patch("sys.stderr", captured):
            self.assertIsNone(refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF))
            slot = refresh.compute_channel_monetization(channel(), videos, AS_OF)["watch_hours"]
        self.assertEqual(slot["source"], "public API")
        self.assertEqual(slot["display"], "N/A — public API")
        logs = captured.getvalue()
        self.assertIn("switched off", logs)
        self.assertNotIn(fixture_refresh_token(), logs)
        self.assertNotIn(fixture_client_secret(), logs)

    def test_missing_channel_slug_falls_back_without_leaking_secrets(self):
        captured = io.StringIO()
        videos = [video(), video(id="lf1", type="Video", views=80)]
        env = analytics_env("other-channel")
        with patch.dict(os.environ, env), patch.object(
            refresh, "analytics_http", side_effect=AssertionError("network should not be used")
        ), patch("sys.stderr", captured):
            self.assertIsNone(refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF))
            slot = refresh.watch_hours_slot(channel(), videos)
        self.assertEqual(slot["display"], "N/A — public API")
        logs = captured.getvalue()
        self.assertIn("no refresh token configured", logs)
        self.assertNotIn(fixture_refresh_token(), logs)
        self.assertNotIn(fixture_client_secret(), logs)

    def test_invalid_grant_falls_back_without_raising_or_leaking_secrets(self):
        captured = io.StringIO()

        def handler(url, data=None, headers=None):
            return 400, json.dumps({"error": "invalid_grant"}).encode()

        videos = [video(), video(id="lf1", type="Video", views=80)]
        with patch.dict(os.environ, analytics_env()), patch.object(
            refresh, "analytics_http", FakeAnalyticsHttp(handler)
        ), patch("sys.stderr", captured):
            self.assertIsNone(refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF))
            slot = refresh.compute_channel_monetization(channel(), videos, AS_OF)["watch_hours"]
        self.assertIsNone(slot["hours"])
        self.assertEqual(slot["display"], "N/A — public API")
        logs = captured.getvalue()
        self.assertIn("invalid_grant", logs)
        self.assertNotIn(fixture_refresh_token(), logs)
        self.assertNotIn(fixture_client_secret(), logs)
        self.assertNotIn(fixture_access_token(), logs)

    def test_api_error_falls_back_without_raising(self):
        def handler(url, data=None, headers=None):
            if url == refresh.YT_OAUTH_TOKEN_URL:
                return 200, json.dumps({"access_token": fixture_access_token()}).encode()
            return 500, b"{}"

        videos = [video(), video(id="lf1", type="Video", views=80)]
        with patch.dict(os.environ, analytics_env()), patch.object(
            refresh, "analytics_http", FakeAnalyticsHttp(handler)
        ):
            self.assertIsNone(refresh.fetch_channel_analytics_watch_hours(channel(), videos, AS_OF))
            slot = refresh.compute_channel_monetization(channel(), videos, AS_OF)["watch_hours"]
        self.assertEqual(slot["display"], "N/A — public API")

    def test_zero_long_form_uploads_still_return_zero_hours_without_secrets(self):
        with patch.dict(os.environ, empty_analytics_env()):
            slot = refresh.compute_channel_monetization(channel(), [video()], AS_OF)["watch_hours"]
        self.assertEqual(slot["hours"], 0)
        self.assertEqual(slot["display"], "0h")
        self.assertEqual(slot["pct_4000"], 0.0)
        self.assertEqual(slot["pct_8000"], 0.0)
        self.assertEqual(slot["basis"], "no_public_long_form_uploads")

    def test_zero_long_form_uploads_can_still_use_analytics_zero(self):
        def handler(url, data=None, headers=None):
            if url == refresh.YT_OAUTH_TOKEN_URL:
                return 200, json.dumps({"access_token": fixture_access_token()}).encode()
            return 200, json.dumps({"kind": "youtubeAnalytics#resultTable", "columnHeaders": []}).encode()

        with patch.dict(os.environ, analytics_env()), patch.object(
            refresh, "analytics_http", FakeAnalyticsHttp(handler)
        ):
            slot = refresh.compute_channel_monetization(channel(), [video()], AS_OF)["watch_hours"]
        self.assertEqual(slot["hours"], 0.0)
        self.assertEqual(slot["display"], "0h")
        self.assertEqual(slot["source"], "YouTube Analytics API")
        self.assertEqual(slot["basis"], "youtube_analytics_365d_long_form")


class DashboardWatchHoursMarkupTests(unittest.TestCase):
    def test_dashboard_renders_analytics_source_and_both_watch_hour_paths(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("YouTube Analytics API · rolling 365-day long-form", html)
        self.assertIn("N/A — public API", html)
        self.assertIn("Current 4,000h path", html)
        self.assertIn("Feb 1, 2027 · 8,000h path", html)
        self.assertIn("wh.pct_4000", html)
        self.assertIn("wh.pct_8000", html)
        self.assertIn("wh-source", html)


class YoutubeAnalyticsOauthHelperTests(unittest.TestCase):
    def test_authorization_url_requests_offline_analytics_consent(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import yt_analytics_oauth_setup as oauth

        # The old command name now runs studio_analytics.py sign-in (PKCE, account chooser, any loopback port).
        url = oauth.studio_analytics.authorization_url(
            "fixture-client-id", "http://127.0.0.1:54321", "fixture-state", "fixture-challenge"
        )
        self.assertIn("access_type=offline", url)
        self.assertIn("prompt=consent+select_account", url)
        self.assertIn("127.0.0.1%3A54321", url)
        self.assertIn("yt-analytics.readonly", url)
        self.assertIn("youtube.readonly", url)
        self.assertIn("code_challenge_method=S256", url)


if __name__ == "__main__":
    unittest.main()
