import json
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


def channel(**overrides):
    row = {
        "slug": "multiverse-what-ifs",
        "name": "Multiverse What Ifs",
        "handle": "@MultiverseWhatIfs",
        "id": "UCaaaaaaaaaaaaaaaaaaaaaa",
        "status": "Active",
        "url": "https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa",
    }
    row.update(overrides)
    return row


def video(**overrides):
    row = {
        "id": "vid1",
        "channel_slug": "multiverse-what-ifs",
        "type": "Short",
        "views": 1000,
        "duration": 34,
    }
    row.update(overrides)
    return row


class RevenueBenchmarkTests(unittest.TestCase):
    def test_seven_studio_sectors_are_defined(self):
        ids = [sector["id"] for sector in refresh.SECTOR_BENCHMARKS]
        self.assertEqual(
            ids,
            [
                "comics",
                "gaming",
                "quick-comedy",
                "politics",
                "celebrity-clips",
                "history",
                "finance",
            ],
        )
        names = [sector["name"] for sector in refresh.SECTOR_BENCHMARKS]
        self.assertEqual(
            names,
            [
                "Comics",
                "Gaming",
                "Quick Comedy",
                "Politics",
                "Celebrity/Streamer Clips",
                "History",
                "Finance",
            ],
        )

    def test_implied_shorts_cpm_uses_45_percent_creator_share(self):
        cpm = refresh.implied_shorts_cpm({"low": 0.07, "high": 0.20})
        self.assertEqual(cpm["low"], 0.16)
        self.assertEqual(cpm["high"], 0.44)

    def test_projected_revenue_uses_public_views_and_benchmark_rpm(self):
        projected = refresh.revenue_range(50_000, {"low": 0.07, "high": 0.20})
        self.assertEqual(projected["low"], 3.5)
        self.assertEqual(projected["high"], 10.0)
        missing = refresh.revenue_range(None, {"low": 0.07, "high": 0.20})
        self.assertIsNone(missing["low"])
        self.assertIsNone(missing["high"])

    def test_eight_minute_long_form_views_are_separated_from_shorts(self):
        split = refresh.split_public_views(
            [
                video(id="s1", views=40_000, duration=34),
                video(id="lf8", type="Video", views=80, duration=528),
                video(id="lfshort", type="Video", views=20, duration=120),
                video(id="lfnone", type="Video", views=10, duration=None),
            ]
        )
        self.assertEqual(split["shorts_views"], 40_000)
        self.assertEqual(split["long_form_views"], 110)
        self.assertEqual(split["long_form_8plus_views"], 80)
        self.assertEqual(split["long_form_under_8_views"], 20)
        self.assertEqual(split["payable_long_form_views"], 90)

    def test_channel_tracker_keeps_studio_actuals_null_and_pre_monetization(self):
        row = refresh.compute_channel_revenue(
            channel(),
            [
                video(views=49_943),
                video(id="lf1", type="Video", views=82, duration=528),
            ],
        )
        self.assertEqual(row["sector"], "comics")
        self.assertEqual(row["monetization_status"], "Pre-monetization")
        self.assertEqual(row["shorts_views"], 49_943)
        self.assertEqual(row["long_form_8plus_views"], 82)
        self.assertEqual(row["benchmark"]["label"], "Industry benchmark / projected")
        self.assertEqual(row["benchmark"]["shorts_rpm_usd"], {"low": 0.07, "high": 0.20})
        actual = row["actual_youtube_studio"]
        self.assertIsNone(actual["revenue_usd"])
        self.assertIsNone(actual["shorts_rpm_usd"])
        self.assertIsNone(actual["shorts_cpm_usd"])
        self.assertIsNone(actual["long_form_rpm_usd"])
        self.assertIsNone(actual["long_form_cpm_usd"])
        self.assertEqual(actual["display"], "null / Pre-monetization")
        projected = row["projected_revenue_usd"]["total"]
        self.assertGreater(projected["high"], projected["low"])
        self.assertGreater(projected["low"], 0)

    def test_spanish_channel_keeps_us_benchmarks_with_audience_note(self):
        row = refresh.compute_channel_revenue(
            channel(
                slug="multiverso-que-pasaria-si",
                name="Multiverso ¿Qué Pasaría Si?",
                handle="@MultiversoQuePasariaSi",
            ),
            [video(channel_slug="multiverso-que-pasaria-si", views=6_227)],
        )
        self.assertEqual(row["sector"], "comics")
        self.assertIn("Spanish-language", row["audience_note"])
        self.assertEqual(row["actual_youtube_studio"]["revenue_usd"], None)

    def test_revenue_board_tracks_youtube_channels_and_seven_sectors(self):
        channels = [
            channel(),
            channel(
                slug="history-after-dark",
                name="History After Dark with Scarlett",
                handle="@scarlettafterdk",
                id="UCbbbbbbbbbbbbbbbbbbbbbb",
            ),
            channel(
                slug="flipped-classics",
                name="Flipped Classics",
                handle="@FlippedClassics",
                id="UCcccccccccccccccccccccc",
                status="Terminated",
            ),
            {
                "slug": "instagram-only",
                "name": "Instagram Only",
                "id": None,
                "status": "Active",
            },
        ]
        videos = [
            video(views=1_000),
            video(id="h1", channel_slug="history-after-dark", views=218),
        ]
        board = refresh.compute_revenue(channels, videos, AS_OF)
        self.assertEqual(
            [row["slug"] for row in board["channels"]],
            ["multiverse-what-ifs", "history-after-dark", "flipped-classics"],
        )
        self.assertEqual(len(board["sectors"]), 7)
        self.assertEqual(board["summary"]["pre_monetization_channels"], 3)
        self.assertEqual(board["summary"]["monetized_channels"], 0)
        self.assertIsNone(board["summary"]["actual_studio_revenue_usd"])
        self.assertEqual(board["summary"]["actual_studio_display"], "null / Pre-monetization")
        history = next(row for row in board["channels"] if row["slug"] == "history-after-dark")
        self.assertEqual(history["sector"], "history")
        self.assertEqual(history["benchmark"]["long_form_rpm_usd"], {"low": 2.31, "high": 19.50})
        terminated = next(row for row in board["channels"] if row["slug"] == "flipped-classics")
        self.assertEqual(terminated["actual_youtube_studio"]["display"], "Terminated — no Studio data")
        self.assertIsNone(terminated["actual_youtube_studio"]["revenue_usd"])
        comics_sector = next(row for row in board["sectors"] if row["id"] == "comics")
        self.assertIn("Multiverse What Ifs", comics_sector["studio_channels"])
        gaming_sector = next(row for row in board["sectors"] if row["id"] == "gaming")
        self.assertEqual(gaming_sector["studio_channels"], [])
        self.assertEqual(gaming_sector["label"], "Industry benchmark")

    def test_refresh_recomputes_revenue_without_inventing_studio_actuals(self):
        original = json.loads((REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        snapshot = json.loads(json.dumps(original))
        videos_by_channel = {}
        for item in snapshot["videos"]:
            videos_by_channel.setdefault(item.get("channel_slug"), []).append(item)

        def fake_refresh_channel(channel_row):
            if channel_row.get("status") == "Terminated":
                return {"ok": True, "terminated": True, "videos": {}, "listing_ids": []}
            channel_videos = videos_by_channel.get(channel_row.get("slug")) or []
            listing_ids = [item["id"] for item in channel_videos]
            return {
                "ok": True,
                "videos": {
                    item["id"]: {
                        "id": item["id"],
                        "title": item.get("title"),
                        "views": item.get("views"),
                        "likes": item.get("likes"),
                        "type": item.get("type"),
                        "url": item.get("url"),
                    }
                    for item in channel_videos
                },
                "listing_ids": listing_ids,
                "subscribers": channel_row.get("subscribers"),
                "subscribers_text": channel_row.get("subscribers_text"),
                "total_views": channel_row.get("total_views"),
                "video_count": channel_row.get("video_count"),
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
        youtube_slugs = [row["slug"] for row in updated["channels"] if row.get("id")]
        board = updated["revenue"]
        self.assertEqual([row["slug"] for row in board["channels"]], youtube_slugs)
        self.assertEqual(len(board["sectors"]), 7)
        self.assertTrue(all(row["monetization_status"] == "Pre-monetization" for row in board["channels"]))
        self.assertTrue(
            all(row["actual_youtube_studio"]["revenue_usd"] is None for row in board["channels"])
        )
        flagship = next(row for row in board["channels"] if row["slug"] == "multiverse-what-ifs")
        self.assertEqual(flagship["sector"], "comics")
        self.assertGreater(flagship["shorts_views"], 0)
        stillwater = next(row for row in board["channels"] if row["slug"] == "stillwater-after-dark")
        self.assertEqual(stillwater["sector"], "other")
        self.assertEqual(stillwater["handle"], "@StillWaterAfterDark")
        self.assertEqual(updated["skills"], snapshot["skills"])
        self.assertEqual(updated["routines"], snapshot["routines"])

    def test_stillwater_after_dark_maps_to_other_music_fallback(self):
        self.assertEqual(refresh.CHANNEL_SECTORS["stillwater-after-dark"], "other")
        row = refresh.compute_channel_revenue(
            channel(
                slug="stillwater-after-dark",
                name="StillWaterAfterDark",
                handle="@StillWaterAfterDark",
                id="UCfhaFhBVjcTti-7Pk5tx9VQ",
            ),
            [],
        )
        self.assertEqual(row["sector"], "other")
        self.assertEqual(row["sector_name"], "Other")
        self.assertEqual(row["benchmark"]["air_niche"], "Music")


class DashboardRevenueMarkupTests(unittest.TestCase):
    def test_dashboard_has_revenue_panel_and_separates_benchmarks_from_actuals(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="revenue"', html)
        self.assertIn("Per-Channel RPM, CPM &amp; Revenue Tracker", html)
        self.assertIn("Sector RPM &amp; CPM Benchmarks", html)
        self.assertIn("Benchmark / projected", html)
        self.assertIn("Actual YouTube Studio", html)
        self.assertIn("null / Pre-monetization", html)
        self.assertIn("renderRevenue()", html)
        self.assertIn('href="#revenue"', html)


if __name__ == "__main__":
    unittest.main()
