import json
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_observability as refresh


class HistorySnapshotTests(unittest.TestCase):
    def test_snapshot_keeps_public_channel_totals_only(self):
        data = {
            "refreshed_iso": "2026-12-29T20:24:00-05:00",
            "kpis": {
                "combined_subscribers": 10,
                "combined_views": 100,
                "live_videos": 2,
            },
            "channels": [
                {
                    "slug": "alpha",
                    "id": "UCaaaaaaaaaaaaaaaaaaaaaa",
                    "subscribers": 10,
                    "total_views": 100,
                    "video_count": 2,
                },
                {"slug": "instagram-only", "id": None, "subscribers": None},
            ],
            "videos": [
                {"channel_slug": "alpha", "type": "Short", "views": 80},
                {"channel_slug": "alpha", "type": "Video", "views": 20},
            ],
            "monetization": {
                "channels": [
                    {"slug": "alpha", "watch_hours": {"hours": 1.5}},
                ]
            },
        }
        snapshot = refresh.build_history_snapshot(data)
        self.assertEqual(snapshot["date"], "2026-12-29")
        self.assertEqual(snapshot["channels"]["alpha"]["shorts_views"], 80)
        self.assertEqual(snapshot["channels"]["alpha"]["long_form_views"], 20)
        self.assertEqual(snapshot["channels"]["alpha"]["watch_hours"], 1.5)
        self.assertNotIn("instagram-only", snapshot["channels"])
        self.assertNotIn("videos", snapshot)

    def test_same_day_refresh_replaces_the_daily_snapshot(self):
        history = refresh.empty_history()
        first = {
            "date": "2026-12-29",
            "refreshed_iso": "2026-12-29T08:00:00-05:00",
            "channels": {},
        }
        second = {
            "date": "2026-12-29",
            "refreshed_iso": "2026-12-29T20:00:00-05:00",
            "channels": {},
        }
        history = refresh.upsert_history_snapshot(history, first)
        history = refresh.upsert_history_snapshot(history, second)
        self.assertEqual(len(history["snapshots"]), 1)
        self.assertEqual(history["snapshots"][0]["refreshed_iso"], second["refreshed_iso"])

    def test_append_writes_history_file(self):
        data = json.loads((REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "history.json"
            history = refresh.append_history_snapshot(data, path)
            self.assertTrue(path.exists())
            self.assertGreaterEqual(len(history["snapshots"]), 1)
            loaded = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(loaded["snapshots"][-1]["date"], refresh.history_day(data))


class DashboardHistoryMarkupTests(unittest.TestCase):
    def test_dashboard_loads_history_and_ypp_toggle(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "docs" / "dashboard.js").read_text(encoding="utf-8")
        monetization = (REPO_ROOT / "docs" / "monetization.html").read_text(encoding="utf-8")
        self.assertIn("fetch('history.json'", script)
        self.assertIn("cs-ypp-threshold", script)
        self.assertIn("yppToggle", monetization)
        self.assertIn("About the data", html)
        self.assertIn("SHORTS_CURRENT=10000000", script)
        self.assertIn("SHORTS_FEB=20000000", script)
        self.assertIn("todayBoard", html)
        self.assertIn("Content Studio Dashboard", html)
        self.assertIn("mythic-sanctums", (REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        self.assertIn("channelIsActive", script)
        self.assertIn("Inactive channels", script)


if __name__ == "__main__":
    unittest.main()
