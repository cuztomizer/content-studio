#!/usr/bin/env python3
"""Locked production-path assignment for the four active YouTube channels."""
from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import preflight_check  # noqa: E402

FOUR_STATION = (
    "multiverse-what-ifs",
    "multiverso-que-pasaria-si",
    "comic-panel-recaps",
)
CHANNEL_JSON_MODES = {
    "multiverse-what-ifs": "four_station_production_line",
    "multiverso-que-pasaria-si": "four_station_production_line",
    "comic-panel-recaps": "four_station_production_line",
    "crossover-clash": "self_contained",
}
DASHBOARD_MODES = {
    "multiverse-what-ifs": "four_station_production_line",
    "multiverso-que-pasaria-si": "four_station_production_line",
    "comics-lane-truth": "four_station_production_line",
    "crossover-clash": "self_contained",
}


class ProductionAssignmentTests(unittest.TestCase):
    def test_channel_configs_lock_production_modes(self):
        for slug, mode in CHANNEL_JSON_MODES.items():
            data = json.loads((REPO_ROOT / "channels" / slug / "channel.json").read_text(encoding="utf-8"))
            self.assertEqual(data["production"]["mode"], mode, slug)
            self.assertIn("publishing", data["production"]["channel_bot_owns"])

        comics = json.loads(
            (REPO_ROOT / "channels" / "comic-panel-recaps" / "channel.json").read_text(encoding="utf-8")
        )
        self.assertEqual(comics["closer"]["type"], "story_specific")
        self.assertFalse(comics["closer"]["subscribe_cta"])
        self.assertFalse(comics["allow_cta"])
        self.assertEqual(comics["comic_source"]["required_host"], "marvelcomicsapp.com")
        self.assertTrue(comics["comic_source"]["capture_untouched_real_panels"])
        self.assertFalse(comics["comic_source"]["allow_ai_generated_comic_art"])
        self.assertTrue(comics["face_safe_comic_panels"])
        self.assertEqual(comics["packaging"]["max_title_chars"], 40)
        self.assertEqual(comics["packaging"]["shorts_thumbnail_desktop_safe_margin_pct"], 18)
        self.assertEqual(comics["packaging"]["description_hashtags_min"], 3)
        self.assertEqual(comics["packaging"]["description_hashtags_max"], 5)
        self.assertTrue(comics["packaging"]["forbid_title_hashtags"])
        self.assertEqual(comics["cadence"]["shorts_per_day"], 2)
        self.assertEqual(comics["cadence"]["long_form_per_day_min"], 1)
        self.assertIn("Subscribe... or face my displeasure", comics["forbidden_phrases"])
        self.assertIn("zero Doctor Doom closer", comics["production"]["notes"])
        self.assertIn("zero Subscribe CTA", comics["production"]["notes"])

    def test_dashboard_competition_is_three_vs_one(self):
        data = json.loads((REPO_ROOT / "docs" / "data.json").read_text(encoding="utf-8"))
        competition = data["production_competition"]
        self.assertEqual(
            competition["four_station_production_line"]["channels"],
            ["multiverse-what-ifs", "multiverso-que-pasaria-si", "comics-lane-truth"],
        )
        self.assertEqual(competition["self_contained_bots"]["channels"], ["crossover-clash"])
        self.assertIn("3-vs-1", competition["description"])
        self.assertNotIn("2-vs-2", competition["description"])
        modes = {row["slug"]: row.get("production_mode") for row in data["channels"]}
        for slug, mode in DASHBOARD_MODES.items():
            self.assertEqual(modes[slug], mode, slug)

        html = (REPO_ROOT / "docs" / "studio.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "docs" / "dashboard.js").read_text(encoding="utf-8")
        channels = (REPO_ROOT / "docs" / "channels.html").read_text(encoding="utf-8")
        self.assertIn("3-vs-1", html)
        self.assertIn("4-station line", script)
        self.assertIn("Self-contained", script)
        self.assertIn("channelCards", channels)
        self.assertIn("comics-lane-truth", json.dumps(competition["four_station_production_line"]))

    def test_personas_and_strategy_keep_comics_lane_rules_on_the_line(self):
        comics = (REPO_ROOT / "personas" / "comics-lane-truth.md").read_text(encoding="utf-8")
        for phrase in (
            "4-station production line",
            "straight-canon",
            "issue-by-issue sequential order",
            "marvelcomicsapp.com",
            "100% real Marvel Comics / WEBTOON panels",
            "Face-safe framing",
            "<= 40 characters",
            "18%",
            "Zero Doom closer",
            "Zero CTA",
            "1 long-form video per day",
        ):
            self.assertIn(phrase, comics)
        strategy = (REPO_ROOT / "docs" / "STUDIO_STRATEGY.md").read_text(encoding="utf-8")
        self.assertIn("Crossover Clash stays self-contained", strategy)
        self.assertIn("Comics Lane Truth bot owns channel strategy, final QC, metadata, and publishing", strategy)

    def test_check_production_rejects_wrong_mode_missing_publishing_and_manifest_mismatch(self):
        comics = json.loads(
            (REPO_ROOT / "channels" / "comic-panel-recaps" / "channel.json").read_text(encoding="utf-8")
        )
        wrong_mode = json.loads(json.dumps(comics))
        wrong_mode["production"]["mode"] = "self_contained"
        mode_errors = preflight_check.check_production(wrong_mode, {}, "comic-panel-recaps")
        self.assertTrue(any("must use production.mode" in error for error in mode_errors), mode_errors)

        missing_owns = json.loads(json.dumps(comics))
        missing_owns["production"]["channel_bot_owns"] = ["channel_strategy", "final_qc"]
        owns_errors = preflight_check.check_production(missing_owns, {}, "comics-lane-truth")
        self.assertTrue(any("must own publishing" in error for error in owns_errors), owns_errors)

        mismatch_errors = preflight_check.check_production(
            comics,
            {"production_mode": "self_contained"},
            "comic-panel-recaps",
        )
        self.assertTrue(any("does not match channel production.mode" in error for error in mismatch_errors), mismatch_errors)

        clash = json.loads(
            (REPO_ROOT / "channels" / "crossover-clash" / "channel.json").read_text(encoding="utf-8")
        )
        clash_wrong = json.loads(json.dumps(clash))
        clash_wrong["production"]["mode"] = "four_station_production_line"
        clash_errors = preflight_check.check_production(clash_wrong, {}, "crossover-clash")
        self.assertTrue(any("must use production.mode" in error for error in clash_errors), clash_errors)


if __name__ == "__main__":
    unittest.main()
