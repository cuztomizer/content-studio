"""Undated uploads and held-back video lists in the dashboard refresh.

docs/index.html sorts the analytics charts by `published_at_et`. One upload
with a null there throws, and the page then shows "Could not load data.json"
in place of its top numbers. So the refresh keeps undated uploads out of
`analytics.uploads` (they stay in the video table), and `validate()` refuses a
snapshot that has one.

A channel row with `"list_videos": false` keeps its own public numbers on the
page but lists none of its videos.
"""
from __future__ import annotations

import json
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_observability as refresh  # noqa: E402


DATA_PATH = REPO_ROOT / "docs" / "data.json"


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def run_refresh_with_fake_fetches(data: dict) -> dict:
    """Run refresh() on `data`, with every public fetch answered from the stored snapshot."""
    videos_by_channel: dict[str, list[dict]] = {}
    for item in data["videos"]:
        videos_by_channel.setdefault(item.get("channel_slug"), []).append(dict(item))

    def fake_refresh_channel(row):
        if row.get("status") == "Terminated":
            return {"ok": True, "terminated": True, "videos": {}, "listing_ids": []}
        channel_videos = videos_by_channel.get(row.get("slug")) or []
        scraped = {
            "ok": True,
            "videos": {item["id"]: dict(item) for item in channel_videos},
            "listing_ids": [item["id"] for item in channel_videos],
            "subscribers": row.get("subscribers"),
            "subscribers_text": row.get("subscribers_text"),
            "total_views": row.get("total_views"),
            "video_count": row.get("video_count"),
            "joined": row.get("joined"),
        }
        if not channel_videos:
            scraped["no_content"] = True
        return scraped

    with patch.object(refresh, "refresh_channel", side_effect=fake_refresh_channel), patch.object(
        refresh, "refresh_video", side_effect=lambda video_id, known: dict(known)
    ):
        updated, _, _ = refresh.refresh(data)
    return updated


def a_channel_with_videos(data: dict) -> str:
    with_id = [row["slug"] for row in data["channels"] if row.get("id") and row.get("status") != "Terminated"]
    with_videos = {video.get("channel_slug") for video in data["videos"]}
    return next(slug for slug in with_id if slug in with_videos)


class LiveSnapshotTests(unittest.TestCase):
    def test_every_analytics_upload_has_a_publish_time(self):
        for upload in load_data()["analytics"]["uploads"]:
            with self.subTest(upload=upload.get("id")):
                self.assertTrue(upload.get("published_at_et"))
                datetime.fromisoformat(upload["published_at_et"])

    def test_all_channels_summary_has_dates_and_a_weekly_rate(self):
        summary = load_data()["analytics"]["all"]["summary"]
        self.assertIsNotNone(summary["first_upload_et"])
        self.assertIsNotNone(summary["active_span_days"])
        self.assertIsNotNone(summary["uploads_per_week"])

    def test_no_video_is_listed_for_a_held_back_channel(self):
        data = load_data()
        held_back = {row["slug"] for row in data["channels"] if row.get("list_videos") is False}
        for video in data["videos"]:
            self.assertNotIn(video.get("channel_slug"), held_back, video.get("id"))
        for upload in data["analytics"]["uploads"]:
            self.assertNotIn(upload.get("channel_slug"), held_back, upload.get("id"))

    def test_page_skips_undated_uploads_before_sorting(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        line = next(row for row in html.splitlines() if row.startswith("function chanUploads("))
        self.assertIn("u.published_at_et&&", line)


class RefreshTests(unittest.TestCase):
    def test_undated_video_stays_in_the_table_but_out_of_the_charts(self):
        data = load_data()
        target = data["videos"][0]["id"]
        data["videos"][0]["published"] = None
        data["videos"][0]["published_time"] = None
        data["analytics"]["uploads"] = [
            upload for upload in data["analytics"]["uploads"] if upload.get("id") != target
        ]
        snapshot = json.loads(json.dumps(data))

        updated = run_refresh_with_fake_fetches(data)

        refresh.validate(snapshot, updated)
        self.assertIn(target, [video["id"] for video in updated["videos"]])
        upload_ids = [upload["id"] for upload in updated["analytics"]["uploads"]]
        self.assertNotIn(target, upload_ids)
        self.assertEqual(len(upload_ids), len(snapshot["analytics"]["uploads"]))
        self.assertTrue(all(upload["published_at_et"] for upload in updated["analytics"]["uploads"]))
        self.assertIsNotNone(updated["analytics"]["all"]["summary"]["first_upload_et"])

    def test_held_back_channel_keeps_its_numbers_and_lists_no_videos(self):
        data = load_data()
        slug = a_channel_with_videos(data)
        row = next(item for item in data["channels"] if item["slug"] == slug)
        row["list_videos"] = False
        snapshot = json.loads(json.dumps(data))

        updated = run_refresh_with_fake_fetches(data)

        refresh.validate(snapshot, updated)
        after = next(item for item in updated["channels"] if item["slug"] == slug)
        self.assertIs(after["list_videos"], False)
        self.assertEqual(after["subscribers"], row["subscribers"])
        self.assertEqual(after["total_views"], row["total_views"])
        self.assertEqual(after["tracked_videos"], 0)
        self.assertNotIn(slug, {video.get("channel_slug") for video in updated["videos"]})
        self.assertNotIn(slug, {upload.get("channel_slug") for upload in updated["analytics"]["uploads"]})
        self.assertFalse(updated["analytics"]["channels"][slug]["has_data"])
        self.assertIn(slug, [item["slug"] for item in updated["monetization"]["channels"]])

    def test_validate_refuses_an_undated_upload(self):
        data = load_data()
        snapshot = json.loads(json.dumps(data))
        updated = run_refresh_with_fake_fetches(data)
        updated["analytics"]["uploads"][0]["published_at_et"] = None
        with self.assertRaisesRegex(RuntimeError, "no publish time"):
            refresh.validate(snapshot, updated)

    def test_validate_refuses_a_video_from_a_held_back_channel(self):
        data = load_data()
        slug = a_channel_with_videos(data)
        next(item for item in data["channels"] if item["slug"] == slug)["list_videos"] = False
        snapshot = json.loads(json.dumps(data))
        updated = run_refresh_with_fake_fetches(data)
        leaked = next(video for video in snapshot["videos"] if video.get("channel_slug") == slug)
        updated["videos"].append(leaked)
        with self.assertRaisesRegex(RuntimeError, "held back"):
            refresh.validate(snapshot, updated)

    def test_validate_refuses_flipping_list_videos(self):
        data = load_data()
        slug = a_channel_with_videos(data)
        next(item for item in data["channels"] if item["slug"] == slug)["list_videos"] = False
        snapshot = json.loads(json.dumps(data))
        updated = run_refresh_with_fake_fetches(data)
        next(item for item in updated["channels"] if item["slug"] == slug)["list_videos"] = True
        with self.assertRaisesRegex(RuntimeError, "list_videos"):
            refresh.validate(snapshot, updated)


if __name__ == "__main__":
    unittest.main()
