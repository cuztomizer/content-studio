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
            competition["per_channel"]["multiverse-what-ifs"]["public_uploads"],
            expected_uploads("multiverse-what-ifs"),
        )
        self.assertEqual(
            competition["public_uploads"],
            sum(expected_uploads(slug) for slug in competition["per_channel"]),
        )
        youtube_slugs = [row["slug"] for row in updated["channels"] if row.get("id")]
        board = updated["monetization"]
        self.assertEqual([row["slug"] for row in board["channels"]], youtube_slugs)
        self.assertTrue(all("rolling_90d_shorts_views" in row for row in board["channels"]))
        self.assertTrue(all("subscribers_pct" in row for row in board["channels"]))
        revenue = updated["revenue"]
        self.assertEqual([row["slug"] for row in revenue["channels"]], youtube_slugs)
        self.assertEqual(len(revenue["sectors"]), 7)


if __name__ == "__main__":
    unittest.main()
