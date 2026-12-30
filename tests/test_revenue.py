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
        "joined": "Dec 5, 2026",
        "url": "https://www.youtube.com/channel/UCaaaaaaaaaaaaaaaaaaaaaa",
    }
    row.update(overrides)
    return row


def video(**overrides):
    row = {
        "id": "vid1",
        "channel_slug": "multiverse-what-ifs",
        "type": "Short",
        "published": "2026-12-10",
        "published_time": "07:00",
        "published_at_et": "2026-12-10T07:00:00-05:00",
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
        self.assertEqual(row["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertEqual(row["projected_daily_revenue_usd"]["label"], "Per day (projected)")
        self.assertEqual(row["projected_monthly_revenue_usd"]["label"], "30-day run-rate (projected)")
        self.assertIsNone(row["actual_youtube_studio"]["revenue_usd"])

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
        self.assertEqual(board["summary"]["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertEqual(board["summary"]["projected_daily_revenue_usd"]["label"], "Per day (projected)")
        self.assertEqual(board["summary"]["projected_monthly_revenue_usd"]["label"], "30-day run-rate (projected)")
        self.assertIsNotNone(board["summary"]["projected_daily_revenue_usd"]["low"])
        self.assertAlmostEqual(
            board["summary"]["projected_monthly_revenue_usd"]["low"],
            round(board["summary"]["projected_daily_revenue_usd"]["low"] * 30, 4),
        )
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
        self.assertEqual(flagship["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertEqual(flagship["projected_daily_revenue_usd"]["label"], "Per day (projected)")
        self.assertIsNotNone(flagship["projected_daily_revenue_usd"]["window_days"])
        stillwater = next(row for row in board["channels"] if row["slug"] == "stillwater-after-dark")
        self.assertEqual(stillwater["sector"], "other")
        self.assertEqual(stillwater["handle"], "@StillWaterAfterDark")
        self.assertEqual(stillwater["projected_daily_revenue_usd"]["label"], "Per day (projected)")
        self.assertEqual(stillwater["projected_monthly_revenue_usd"]["label"], "30-day run-rate (projected)")
        self.assertIsNone(stillwater["actual_youtube_studio"]["revenue_usd"])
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
        self.assertEqual(row["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertEqual(row["projected_daily_revenue_usd"]["label"], "Per day (projected)")
        self.assertEqual(row["projected_monthly_revenue_usd"]["label"], "30-day run-rate (projected)")
        self.assertEqual(row["projected_daily_revenue_usd"]["low"], 0.0)
        self.assertEqual(row["projected_monthly_revenue_usd"]["low"], 0.0)
        self.assertIsNone(row["actual_youtube_studio"]["revenue_usd"])
        self.assertEqual(row["monetization_status"], "Pre-monetization")


class DailyProjectedRevenueTests(unittest.TestCase):
    def test_young_channel_divides_lifetime_views_by_days_since_first_upload(self):
        videos = [
            video(
                id="s1",
                views=17_000,
                published="2026-12-05",
                published_at_et="2026-12-05T07:00:00-05:00",
            ),
            video(
                id="lf1",
                type="Video",
                views=170,
                duration=528,
                published="2026-12-12",
                published_at_et="2026-12-12T07:00:00-05:00",
            ),
        ]
        velocity = refresh.compute_daily_view_velocity(channel(), videos, AS_OF)
        self.assertEqual(velocity["catalog_days"], 17)
        self.assertEqual(velocity["window_days"], 17)
        self.assertEqual(velocity["method"], "lifetime_public_views_over_days_since_first_upload")
        self.assertEqual(velocity["daily_views_shorts"], 1000.0)
        self.assertEqual(velocity["daily_views_long_form"], 10.0)
        self.assertIn("days since first upload", velocity["note"])
        self.assertIn("28-day trailing window", velocity["note"])

        row = refresh.compute_channel_revenue(channel(), videos, AS_OF)
        daily = row["projected_daily_revenue_usd"]
        self.assertEqual(daily["window_days"], 17)
        self.assertEqual(daily["daily_views_shorts"], 1000.0)
        self.assertEqual(daily["daily_views_long_form"], 10.0)
        self.assertEqual(daily["shorts"]["low"], 0.07)
        self.assertEqual(daily["shorts"]["high"], 0.2)
        self.assertEqual(daily["long_form"]["low"], 0.0088)
        self.assertEqual(daily["long_form"]["high"], 0.0502)
        self.assertEqual(daily["low"], 0.0788)
        self.assertEqual(daily["high"], 0.2502)
        monthly = row["projected_monthly_revenue_usd"]
        self.assertEqual(monthly["low"], 2.364)
        self.assertEqual(monthly["high"], 7.506)
        self.assertEqual(row["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertGreater(row["projected_revenue_usd"]["total"]["low"], daily["low"])

    def test_brand_new_channel_uses_one_day_instead_of_the_28_day_window(self):
        videos = [
            video(
                views=2_800,
                published="2026-12-22",
                published_time="07:00",
                published_at_et="2026-12-22T07:00:00-05:00",
            )
        ]
        velocity = refresh.compute_daily_view_velocity(
            channel(joined="Dec 22, 2026"),
            videos,
            AS_OF,
        )
        self.assertEqual(velocity["catalog_days"], 1)
        self.assertEqual(velocity["window_days"], 1)
        self.assertEqual(velocity["daily_views_shorts"], 2800.0)
        # Spreading the same views over 28 days would understate the brand-new rate.
        self.assertGreater(velocity["daily_views_shorts"], 2800 / 28)

        row = refresh.compute_channel_revenue(channel(joined="Dec 22, 2026"), videos, AS_OF)
        daily = row["projected_daily_revenue_usd"]
        self.assertEqual(daily["low"], 0.196)
        self.assertEqual(daily["high"], 0.56)
        self.assertEqual(row["projected_monthly_revenue_usd"]["low"], 5.88)

    def test_zero_views_project_zero_daily_and_monthly_revenue(self):
        videos = [video(views=0), video(id="lf1", type="Video", views=0, duration=600)]
        row = refresh.compute_channel_revenue(channel(), videos, AS_OF)
        daily = row["projected_daily_revenue_usd"]
        monthly = row["projected_monthly_revenue_usd"]
        self.assertEqual(daily["daily_views_shorts"], 0.0)
        self.assertEqual(daily["daily_views_long_form"], 0.0)
        self.assertEqual(daily["low"], 0.0)
        self.assertEqual(daily["high"], 0.0)
        self.assertEqual(monthly["low"], 0.0)
        self.assertEqual(monthly["high"], 0.0)
        self.assertEqual(row["projected_revenue_usd"]["total"]["low"], 0.0)
        self.assertIsNone(row["actual_youtube_studio"]["revenue_usd"])
        self.assertEqual(row["actual_youtube_studio"]["display"], "null / Pre-monetization")

    def test_shorts_only_channel_has_zero_long_form_daily_revenue(self):
        videos = [
            video(
                views=8_500,
                published="2026-12-05",
                published_at_et="2026-12-05T07:00:00-05:00",
            )
        ]
        row = refresh.compute_channel_revenue(channel(), videos, AS_OF)
        daily = row["projected_daily_revenue_usd"]
        self.assertEqual(row["long_form_uploads"], 0)
        self.assertEqual(daily["daily_views_long_form"], 0.0)
        self.assertEqual(daily["long_form"]["low"], 0.0)
        self.assertEqual(daily["long_form"]["high"], 0.0)
        self.assertEqual(daily["daily_views_shorts"], 500.0)
        self.assertEqual(daily["low"], daily["shorts"]["low"])
        self.assertEqual(daily["high"], daily["shorts"]["high"])
        self.assertGreater(daily["low"], 0)

    def test_channel_older_than_28_days_uses_uploads_published_in_the_trailing_window(self):
        videos = [
            video(
                id="old",
                views=28_000,
                published="2026-11-01",
                published_at_et="2026-11-01T07:00:00-04:00",
            ),
            video(
                id="recent",
                views=2_800,
                published="2026-12-10",
                published_at_et="2026-12-10T07:00:00-05:00",
            ),
            video(
                id="oldlf",
                type="Video",
                views=560,
                duration=600,
                published="2026-11-02",
                published_at_et="2026-11-02T07:00:00-04:00",
            ),
            video(
                id="newlf",
                type="Video",
                views=280,
                duration=600,
                published="2026-12-15",
                published_at_et="2026-12-15T07:00:00-05:00",
            ),
        ]
        old_channel = channel(joined="Oct 1, 2026")
        velocity = refresh.compute_daily_view_velocity(old_channel, videos, AS_OF)
        self.assertGreater(velocity["catalog_days"], 28)
        self.assertEqual(velocity["window_days"], 28)
        self.assertEqual(velocity["method"], "uploads_published_in_trailing_28_days")
        self.assertEqual(velocity["window_shorts_views"], 2800)
        self.assertEqual(velocity["window_long_form_views"], 280)
        self.assertEqual(velocity["daily_views_shorts"], 100.0)
        self.assertEqual(velocity["daily_views_long_form"], 10.0)
        self.assertIn("trailing 28-day window", velocity["note"])
        self.assertIn("Public pages do not expose views gained", velocity["note"])

    def test_missing_dates_do_not_invent_an_inflated_daily_rate(self):
        undated = {
            "id": "vid1",
            "channel_slug": "multiverse-what-ifs",
            "type": "Short",
            "views": 50_000,
            "duration": 34,
        }
        velocity = refresh.compute_daily_view_velocity(
            channel(joined=None),
            [undated],
            AS_OF,
        )
        self.assertIsNone(velocity["window_days"])
        self.assertIsNone(velocity["daily_views_shorts"])
        self.assertEqual(velocity["method"], "catalog_age_unknown")
        row = refresh.compute_channel_revenue(channel(joined=None), [undated], AS_OF)
        self.assertIsNone(row["projected_daily_revenue_usd"]["low"])
        self.assertIsNone(row["projected_monthly_revenue_usd"]["low"])
        self.assertGreater(row["projected_revenue_usd"]["total"]["low"], 0)

    def test_summary_rolls_up_daily_and_monthly_rates_across_channels(self):
        channels = [
            channel(),
            channel(
                slug="history-after-dark",
                name="History After Dark with Scarlett",
                handle="@scarlettafterdk",
                id="UCbbbbbbbbbbbbbbbbbbbbbb",
                joined="Dec 5, 2026",
            ),
        ]
        videos = [
            video(
                views=17_000,
                published="2026-12-05",
                published_at_et="2026-12-05T07:00:00-05:00",
            ),
            video(
                id="h1",
                channel_slug="history-after-dark",
                views=1_700,
                published="2026-12-05",
                published_at_et="2026-12-05T07:00:00-05:00",
            ),
        ]
        board = refresh.compute_revenue(channels, videos, AS_OF)
        comics = next(row for row in board["channels"] if row["slug"] == "multiverse-what-ifs")
        history = next(row for row in board["channels"] if row["slug"] == "history-after-dark")
        summary_daily = board["summary"]["projected_daily_revenue_usd"]
        self.assertEqual(
            summary_daily["low"],
            round(comics["projected_daily_revenue_usd"]["low"] + history["projected_daily_revenue_usd"]["low"], 4),
        )
        self.assertEqual(
            summary_daily["daily_views_shorts"],
            comics["daily_views_shorts"] + history["daily_views_shorts"],
        )
        self.assertEqual(summary_daily["window_days"], 17)
        self.assertEqual(
            board["summary"]["projected_monthly_revenue_usd"]["high"],
            round(summary_daily["high"] * 30, 4),
        )
        self.assertEqual(board["summary"]["projected_revenue_usd"]["label"], "Lifetime cumulative (benchmark)")
        self.assertIsNone(board["summary"]["actual_studio_revenue_usd"])
        self.assertIn("28-day", board["basis_note"])
        self.assertIn("days since first upload", board["basis_note"])


class DashboardRevenueMarkupTests(unittest.TestCase):
    def test_dashboard_has_revenue_panel_and_separates_benchmarks_from_actuals(self):
        html = (REPO_ROOT / "docs" / "revenue.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "docs" / "dashboard.js").read_text(encoding="utf-8")
        index = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="revenue"', html)
        self.assertIn("Per-Channel RPM, CPM &amp; Revenue Tracker", html)
        self.assertIn("Sector RPM &amp; CPM Benchmarks", html)
        self.assertIn("Benchmark / projected", script)
        self.assertIn("Actual YouTube Studio", script)
        self.assertIn("null / Pre-monetization", script)
        self.assertIn("Projected Revenue / Day", script)
        self.assertIn("30-Day Run-Rate", script)
        self.assertIn("Lifetime Projected (Cumulative)", script)
        self.assertIn("Per day (projected)", script)
        self.assertIn("Lifetime cumulative (benchmark)", script)
        self.assertIn("projected_daily_revenue_usd", script)
        self.assertIn("projected_monthly_revenue_usd", script)
        self.assertIn("renderRevenue()", script)
        self.assertIn('href="revenue.html"', index)


if __name__ == "__main__":
    unittest.main()
