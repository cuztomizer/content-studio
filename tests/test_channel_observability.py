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
AS_OF = datetime(2026, 12, 24, 12, 0, tzinfo=ET)


def analytics_env(slug: str = "multiverse-what-ifs") -> dict[str, str]:
    return {
        "YT_OAUTH_CLIENT_ID": "fixture-client-id",
        "YT_OAUTH_CLIENT_SECRET": "fixture-" + "client-secret",
        "YT_ANALYTICS_REFRESH_TOKENS_JSON": json.dumps({slug: "fixture-" + "refresh-token"}),
    }


def empty_analytics_env() -> dict[str, str]:
    return {
        "YT_OAUTH_CLIENT_ID": "",
        "YT_OAUTH_CLIENT_SECRET": "",
        "YT_ANALYTICS_REFRESH_TOKENS_JSON": "",
    }


class FakeAnalyticsHttp:
    def __init__(self, handler):
        self.handler = handler

    def __call__(self, url, data=None, headers=None, retries=3):
        return self.handler(url, data=data, headers=headers)


class StyleTypeClassificationTests(unittest.TestCase):
    def test_comedy_skit_vs_battle_and_sleep_ambience(self):
        comedy, source = refresh.classify_style_type(
            {
                "id": "c1",
                "title": "Doctor Doom Hosts an Open House?!",
                "channel_slug": "multiverse-what-ifs",
            },
            {},
        )
        battle, _ = refresh.classify_style_type(
            {
                "id": "v1",
                "title": "The Maker vs Doctor Doom (Part 1)",
                "channel_slug": "multiverse-what-ifs",
            },
            {},
        )
        sleep, _ = refresh.classify_style_type(
            {
                "id": "s1",
                "title": "Cozy Christmas Chalet Fireplace | 3 Hours",
                "channel_slug": "stillwater-after-dark",
            },
            {},
        )
        self.assertEqual((comedy, source), ("Comedy Skit", "auto"))
        self.assertEqual(battle, "VS Battle")
        self.assertEqual(sleep, "Sleep Ambience")

    def test_comic_breakdown_clip_comic_and_deadpan_loop(self):
        comic, _ = refresh.classify_style_type(
            {
                "id": "k1",
                "title": "Did Sinister Really Win?",
                "channel_slug": "comics-lane-truth",
            },
            {},
        )
        clip, _ = refresh.classify_style_type(
            {
                "id": "w1",
                "title": "What If Thanos Killed Doom? (Part 2)",
                "channel_slug": "multiverse-what-ifs",
            },
            {},
        )
        deadpan, _ = refresh.classify_style_type(
            {
                "id": "d1",
                "title": "Don't Blink. (Night 1) #Shorts",
                "channel_slug": "nuvo-cuts",
            },
            {},
        )
        self.assertEqual(comic, "Comic Breakdown")
        self.assertEqual(clip, "Clip + Comic")
        self.assertEqual(deadpan, "Deadpan Loop")

    def test_explicit_override_wins_over_automatic_classification(self):
        style, source = refresh.classify_style_type(
            {
                "id": "c1",
                "title": "Doctor Doom Hosts an Open House?!",
                "channel_slug": "multiverse-what-ifs",
            },
            {"c1": "Deadpan Loop"},
        )
        self.assertEqual(style, "Deadpan Loop")
        self.assertEqual(source, "override")

    def test_like_rate_is_likes_over_views(self):
        self.assertEqual(refresh.like_rate_pct(23, 1150), 2.0)
        self.assertIsNone(refresh.like_rate_pct(3, 0))
        self.assertIsNone(refresh.like_rate_pct(None, 100))


class SubscriberMetricTests(unittest.TestCase):
    def setUp(self):
        refresh.reset_analytics_state()

    def tearDown(self):
        refresh.reset_analytics_state()

    def test_missing_oauth_leaves_nulls_and_oauth_pending(self):
        video = {"id": "vid1", "views": 100, "likes": 4}
        with patch.dict(os.environ, empty_analytics_env()), patch.object(
            refresh, "analytics_http", side_effect=AssertionError("network should not be used")
        ):
            fetched = refresh.fetch_channel_video_subscriber_metrics(
                {"slug": "multiverse-what-ifs", "id": "UCaaaaaaaaaaaaaaaaaaaaaa"},
                [video],
                AS_OF,
            )
        refresh.apply_subscriber_metrics(video, fetched)
        self.assertEqual(fetched["status"], "oauth_pending")
        self.assertIsNone(video["subscribers_gained"])
        self.assertIsNone(video["subscribers_lost"])
        self.assertIsNone(video["net_subscribers"])
        self.assertEqual(video["subscriber_metrics_status"], "oauth_pending")

    def test_oauth_report_fills_gained_lost_and_discards_watch_minutes(self):
        def handler(url, data=None, headers=None):
            if url == refresh.YT_OAUTH_TOKEN_URL:
                return 200, json.dumps({"access_token": "fixture-access"}).encode()
            self.assertIn("subscribersGained", url)
            self.assertIn("subscribersLost", url)
            self.assertIn("estimatedMinutesWatched", url)
            self.assertIn("dimensions=video", url)
            payload = {
                "columnHeaders": [
                    {"name": "video"},
                    {"name": "subscribersGained"},
                    {"name": "subscribersLost"},
                    {"name": "estimatedMinutesWatched"},
                ],
                "rows": [["vid1", 12, 2, 852]],
            }
            return 200, json.dumps(payload).encode()

        videos = [{"id": "vid1"}, {"id": "vid2"}]
        with patch.dict(os.environ, analytics_env()), patch.object(
            refresh, "analytics_http", FakeAnalyticsHttp(handler)
        ):
            fetched = refresh.fetch_channel_video_subscriber_metrics(
                {"slug": "multiverse-what-ifs", "id": "UCaaaaaaaaaaaaaaaaaaaaaa"},
                videos,
                AS_OF,
            )
        self.assertEqual(fetched["status"], "youtube_analytics")
        self.assertEqual(fetched["videos"]["vid1"]["subscribers_gained"], 12)
        self.assertEqual(fetched["videos"]["vid1"]["subscribers_lost"], 2)
        self.assertNotIn("estimatedMinutesWatched", fetched["videos"]["vid1"])
        self.assertEqual(fetched["videos"]["vid2"]["subscribers_gained"], 0)
        video = {"id": "vid1"}
        refresh.apply_subscriber_metrics(video, fetched)
        self.assertEqual(video["net_subscribers"], 10)
        self.assertNotIn("estimatedMinutesWatched", video)

    def test_style_breakdown_averages_views_and_like_rate(self):
        rows = refresh.summarize_style_types(
            [
                {
                    "style_type": "Comedy Skit",
                    "views": 100,
                    "like_rate_pct": 4.0,
                    "subscriber_metrics_status": "oauth_pending",
                },
                {
                    "style_type": "Comedy Skit",
                    "views": 300,
                    "like_rate_pct": 6.0,
                    "subscriber_metrics_status": "oauth_pending",
                },
                {
                    "style_type": "VS Battle",
                    "views": 1000,
                    "like_rate_pct": 2.0,
                    "net_subscribers": 5,
                    "subscriber_metrics_status": "youtube_analytics",
                },
            ]
        )
        comedy = next(row for row in rows if row["style_type"] == "Comedy Skit")
        battle = next(row for row in rows if row["style_type"] == "VS Battle")
        self.assertEqual(comedy["video_count"], 2)
        self.assertEqual(comedy["avg_views"], 200.0)
        self.assertEqual(comedy["avg_like_rate_pct"], 5.0)
        self.assertIsNone(comedy["avg_net_subscribers"])
        self.assertEqual(comedy["subscriber_metrics_status"], "oauth_pending")
        self.assertEqual(battle["avg_net_subscribers"], 5.0)


class DashboardChannelPageTests(unittest.TestCase):
    def test_overview_links_to_dedicated_channel_pages(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("channel.html?slug=", html)
        self.assertIn('id="channelNav"', html)
        self.assertIn('id="styles"', html)
        self.assertIn("Style Type", html)
        self.assertIn("Like Rate %", html)
        self.assertIn("OAuth pending", html)
        self.assertIn("like_rate_pct", html)
        self.assertIn("net_subscribers", html)

    def test_channel_page_has_overview_nav_and_required_metrics(self):
        html = (REPO_ROOT / "docs" / "channel.html").read_text(encoding="utf-8")
        self.assertIn("Studio Observability", html)
        self.assertIn("channel.html?slug=", html)
        self.assertIn("Style Type Comparison", html)
        self.assertIn("Like Rate %", html)
        self.assertIn("Subs gained", html)
        self.assertIn("Subs lost", html)
        self.assertIn("Net subs", html)
        self.assertIn("Watch hours", html)
        self.assertIn("Projected revenue / day", html)
        self.assertIn("Lifetime projected revenue", html)
        self.assertIn("OAuth pending", html)
        self.assertIn("fetch('data.json'", html)
        self.assertNotIn("estimatedMinutesWatched", html)

    def test_live_snapshot_has_style_and_like_rate_without_fake_subscriber_zeros(self):
        data = json.loads((REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        self.assertTrue(data["videos"])
        for video in data["videos"]:
            self.assertIn(video.get("style_type"), refresh.STYLE_TYPES)
            if video.get("views"):
                self.assertIsNotNone(video.get("like_rate_pct"))
            if video.get("subscriber_metrics_status") == "oauth_pending":
                self.assertIsNone(video.get("subscribers_gained"))
                self.assertIsNone(video.get("subscribers_lost"))
                self.assertIsNone(video.get("net_subscribers"))
            self.assertNotIn("estimatedMinutesWatched", video)
        breakdown = data["analytics"]["all"]["style_breakdown"]
        styles = {row["style_type"] for row in breakdown}
        self.assertIn("Comedy Skit", styles)
        self.assertIn("VS Battle", styles)
        overrides = json.loads((REPO_ROOT / "docs" / "style_type_overrides.json").read_text(encoding="utf-8"))
        self.assertIn("overrides", overrides)


if __name__ == "__main__":
    unittest.main()
