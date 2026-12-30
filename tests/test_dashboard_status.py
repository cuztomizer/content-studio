import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = REPO_ROOT / "docs" / "data.json"
SCRIPT_PATH = REPO_ROOT / "docs" / "dashboard.js"
INDEX_PATH = REPO_ROOT / "docs" / "index.html"

ACTIVE_SLUGS = {
    "multiverse-what-ifs",
    "multiverso-que-pasaria-si",
    "comics-lane-truth",
    "nuvo-cuts",
    "stillwater-after-dark",
    "mythic-sanctums",
}


class DashboardStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        cls.script = SCRIPT_PATH.read_text(encoding="utf-8")
        cls.html = INDEX_PATH.read_text(encoding="utf-8")

    def test_every_channel_has_an_explicit_active_flag(self):
        channels = self.data["channels"]
        self.assertTrue(channels)
        for channel in channels:
            with self.subTest(slug=channel["slug"]):
                self.assertIn(channel.get("active"), (True, False))
                self.assertIsInstance(channel.get("status_note"), str)
                self.assertTrue(channel["status_note"])

    def test_initial_active_set_matches_the_working_channels(self):
        active = {channel["slug"] for channel in self.data["channels"] if channel.get("active") is True}
        inactive = {channel["slug"] for channel in self.data["channels"] if channel.get("active") is False}
        self.assertEqual(active, ACTIVE_SLUGS)
        for slug in (
            "crossover-clash",
            "history-after-dark",
            "melodic",
            "serene-serenity-sounds",
            "timeless-nocturne",
            "synapse",
            "mystic-retreat",
        ):
            self.assertIn(slug, inactive)
        mythic = next(channel for channel in self.data["channels"] if channel["slug"] == "mythic-sanctums")
        self.assertEqual(mythic["id"], "UC4zyA8S7wMrKRcPCIY2ljsA")
        self.assertEqual(mythic["handle"], "@MythicSanctums")
        self.assertEqual(self.data["kpis"]["active_channels"], len(ACTIVE_SLUGS))

    def test_today_tracker_uses_active_flag_and_public_uploads(self):
        self.assertIn("c.active===true", self.script)
        self.assertIn("Inactive channels", self.script)
        self.assertIn("liveUploadWins", self.script)
        self.assertIn("postingBadge", self.script)
        self.assertIn("todayBoard", self.html)
        self.assertIn("active channels", self.html)

    def test_mwi_doom_short_is_public_and_no_longer_scheduled(self):
        video = next(item for item in self.data["videos"] if item["id"] == "eH525JpcIMM")
        self.assertEqual(video["channel_slug"], "multiverse-what-ifs")
        self.assertEqual(video["published"], "2026-12-29")
        self.assertEqual(video["type"], "Short")
        work = self.data["active_work"]["items"][0]
        self.assertEqual(work["calendar"]["status"], "published")
        scheduled_ids = {
            item.get("id")
            for item in ((self.data.get("scheduled_uploads") or {}).get("items") or [])
        }
        self.assertNotIn("eH525JpcIMM", scheduled_ids)
        day_videos = [
            item
            for item in self.data["videos"]
            if item.get("channel_slug") == "multiverse-what-ifs" and item.get("published") == "2026-12-29"
        ]
        shorts = [item for item in day_videos if item.get("type") != "Video"]
        longs = [item for item in day_videos if item.get("type") == "Video"]
        self.assertGreaterEqual(len(shorts), 2)
        self.assertGreaterEqual(len(longs), 1)


if __name__ == "__main__":
    unittest.main()
