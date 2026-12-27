"""Dashboard channel rows: the channels from Gabriel's Dec 27, 2026 list, and Nuvo Cuts' status.

docs/data.json's `channels` array is both what the page draws and what the
refresh bot reads. These tests pin the added rows and prove that a refresh run
(with network fetches faked) keeps them. How to add a channel:
docs/DASHBOARD_CHANNELS.md.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_observability as refresh  # noqa: E402


DATA_PATH = REPO_ROOT / "docs" / "data.json"
# Labels docs/index.html already draws: Active (green), On hold and Terminated
# (grey), anything else (amber). Onboarding is the existing "not started" label.
DASHBOARD_STATUSES = {"Active", "On hold", "Onboarding", "Terminated"}
CHANNEL_ID_RE = re.compile(r"^UC[0-9A-Za-z_-]{22}$")

# Gabriel, Dec 27, 2026: "There are quite a few other channels to add; their
# names will follow." These ten come from the channel list Gabriel then sent
# from the YouTube app. slug: (name, handle, channel id, status)
ADDED_DEC_27 = {
    "melodic": ("Melodic Sessions", "@melodic-session", "UC33k1iLxb9SgtxaCc4vufpg", "Active"),
    "zibylline-game-on": ("Zibylline - Game On", "@zibylline", "UCgcRSJiBb-HPG3OGvXhqDXg", "On hold"),
    "synapse": ("Synapse", "@synapse_1", "UCq3h7jtzo8FeDXzmdZPF8Ig", "Onboarding"),
    "abuelita-cuenta-cuentos": (
        "Abuelita Cuenta Cuentos",
        "@abuelitacuentacuentos",
        "UCBI0pWDu9wBLiIaKzPo0fng",
        "Onboarding",
    ),
    "serene-serenity-sounds": (
        "Serene Serenity Sounds",
        "@serene-serenity-sounds",
        "UCTpvhG_0KG55cy7-erDbXxA",
        "Active",
    ),
    "xybersphere": ("xybersphere", "@xybersphere", "UCaFIbBJXb1LyXU9pQ1tOZ5w", "Onboarding"),
    "mysitc-retreat": ("mysitc-retreat", "@mysitc-retreat", "UC8csURRICC67CIRKvf953Gw", "Onboarding"),
    "timeless-nocturne": ("timeless-nocturne", "@timeless-nocturne", "UCbNPq5cSmRKWTwhdOkpBPcA", "Onboarding"),
    "strategiz-ai": ("Strategiz AI", "@Strategizai", "UCijPDGj_IaOaUx9qOD6BPVQ", "On hold"),
    "smart-investing": ("Smart Investing", None, None, "Onboarding"),
}
# (inferred) The two personal channels on that list stay off this public page.
# They are matched by the SHA-256 of their casefolded names so that this public
# file doesn't name them.
LEFT_OUT_NAME_SHA256 = {
    "37c2970b4cabd4bd1534c21c0144753d5a1684ac0970900652571fcd77a97bb8",
    "2f9f8175289e92625ec46c76204184cf09e37d46c2b5619b7d24a45b0e8d3814",
}
# (inferred) Zibylline's uploads look personal. The row shows the channel's own
# numbers, but its videos stay off the page ("list_videos": false) until Gabriel
# says to show them.
VIDEOS_HELD_BACK = {"zibylline-game-on"}


def load_data() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


class DashboardChannelRowsTests(unittest.TestCase):
    def setUp(self):
        self.data = load_data()
        self.by_slug = {row["slug"]: row for row in self.data["channels"]}

    def test_nuvo_cuts_is_active(self):
        nuvo = self.by_slug["nuvo-cuts"]
        self.assertEqual(nuvo["status"], "Active")
        self.assertNotIn("on hold", nuvo["schedule"].lower())
        self.assertNotIn("when restarted", nuvo["approval"].lower())

    def test_the_ten_added_channels_are_listed_with_ids_handles_and_statuses(self):
        for slug, (name, handle, channel_id, status) in ADDED_DEC_27.items():
            with self.subTest(slug=slug):
                row = self.by_slug.get(slug)
                self.assertIsNotNone(row, f"{slug} is missing from docs/data.json")
                self.assertEqual(row["name"], name)
                self.assertEqual(row["handle"], handle)
                self.assertEqual(row["id"], channel_id)
                self.assertEqual(row["status"], status)
                self.assertTrue(row["approval"].startswith("Mandatory"))
                if channel_id:
                    self.assertRegex(channel_id, CHANNEL_ID_RE)
                    self.assertEqual(row["url"], f"https://www.youtube.com/channel/{channel_id}")
                else:
                    self.assertIsNone(row["url"])
                    self.assertIn("Channel id not found", row["note"])

    def test_personal_channels_stay_off_the_dashboard(self):
        for row in self.data["channels"]:
            digest = hashlib.sha256(row["name"].casefold().encode("utf-8")).hexdigest()
            self.assertNotIn(digest, LEFT_OUT_NAME_SHA256, row["slug"])

    def test_held_back_channels_show_numbers_but_no_videos(self):
        for slug in VIDEOS_HELD_BACK:
            with self.subTest(slug=slug):
                row = self.by_slug[slug]
                self.assertIs(row.get("list_videos"), False)
                self.assertIsInstance(row["subscribers"], int)
                self.assertEqual(row["tracked_videos"], 0)
                self.assertNotIn(slug, {video.get("channel_slug") for video in self.data["videos"]})
                uploads = self.data["analytics"]["uploads"]
                self.assertNotIn(slug, {upload.get("channel_slug") for upload in uploads})
                self.assertFalse(self.data["analytics"]["channels"][slug]["has_data"])
        listed = [row["slug"] for row in self.data["channels"] if row.get("list_videos") is False]
        self.assertEqual(sorted(listed), sorted(VIDEOS_HELD_BACK))

    def test_every_status_is_a_label_the_page_already_draws(self):
        html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        self.assertIn("status==='On hold'", html)
        self.assertIn("status==='Active'", html)
        for row in self.data["channels"]:
            with self.subTest(slug=row["slug"]):
                self.assertIn(row["status"], DASHBOARD_STATUSES)

    def test_every_youtube_channel_has_an_explicit_niche(self):
        for row in self.data["channels"]:
            if row.get("id"):
                with self.subTest(slug=row["slug"]):
                    self.assertIn(row["slug"], refresh.CHANNEL_SECTORS)
        self.assertEqual(refresh.CHANNEL_SECTORS["zibylline-game-on"], "gaming")
        self.assertEqual(refresh.CHANNEL_SECTORS["strategiz-ai"], "finance")

    def test_slugs_are_unique(self):
        slugs = [row["slug"] for row in self.data["channels"]]
        self.assertEqual(len(slugs), len(set(slugs)))


class RefreshKeepsChannelRowsTests(unittest.TestCase):
    """A bot run rewrites numbers only: the rows and statuses come through."""

    def test_refresh_keeps_new_rows_and_nuvo_status_and_scores_every_youtube_channel(self):
        original = load_data()
        snapshot = json.loads(json.dumps(original))
        videos_by_channel: dict[str, list[dict]] = {}
        for item in snapshot["videos"]:
            videos_by_channel.setdefault(item.get("channel_slug"), []).append(item)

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
            updated, channels_ok, _ = refresh.refresh(original)

        refresh.validate(snapshot, updated)
        self.assertGreater(channels_ok, 0)
        before = [(row["slug"], row["status"]) for row in snapshot["channels"]]
        after = [(row["slug"], row["status"]) for row in updated["channels"]]
        self.assertEqual(after, before)
        by_slug = {row["slug"]: row for row in updated["channels"]}
        self.assertEqual(by_slug["nuvo-cuts"]["status"], "Active")
        for slug in ADDED_DEC_27:
            self.assertIn(slug, by_slug)
        for slug in VIDEOS_HELD_BACK:
            self.assertIs(by_slug[slug]["list_videos"], False)
            self.assertNotIn(slug, {video.get("channel_slug") for video in updated["videos"]})

        youtube_slugs = [row["slug"] for row in updated["channels"] if row.get("id")]
        added_with_id = [slug for slug, spec in ADDED_DEC_27.items() if spec[2]]
        for slug in added_with_id + ["nuvo-cuts"]:
            self.assertIn(slug, youtube_slugs)
        self.assertNotIn("smart-investing", youtube_slugs)
        self.assertEqual([row["slug"] for row in updated["monetization"]["channels"]], youtube_slugs)
        self.assertEqual([row["slug"] for row in updated["revenue"]["channels"]], youtube_slugs)
        for slug in added_with_id:
            self.assertIn(slug, updated["analytics"]["channels"])

        active_with_id = [
            row["slug"] for row in updated["channels"] if row.get("id") and row["status"] == "Active"
        ]
        self.assertEqual(updated["kpis"]["active_channels"], len(active_with_id))
        for slug in ("nuvo-cuts", "melodic", "serene-serenity-sounds"):
            self.assertIn(slug, active_with_id)
        sectors = {row["id"]: row["studio_channels"] for row in updated["revenue"]["sectors"]}
        self.assertIn("Zibylline - Game On", sectors["gaming"])
        self.assertIn("Strategiz AI", sectors["finance"])


if __name__ == "__main__":
    unittest.main()
