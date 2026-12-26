#!/usr/bin/env python3
"""Consistency checks for the Dec 22 and Dec 25, 2026 studio strategy locks."""
from __future__ import annotations

import json
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
LIVING_GLOBS = (
    "README.md",
    "docs/*.md",
    "channels/**/*.md",
    "personas/*.md",
    "skills/script-and-story/studio-shorts-script-brief/SKILL.md",
    "skills/assembly-and-qa/studio-final-assembly-qa/SKILL.md",
    "skills/visuals-and-animation/studio-character-consistency-and-thumbnails/SKILL.md",
)
REQUIRED_CLOSER_LINES = (
    'Every Short ends with **Doctor Doom himself** saying **"Subscribe... or face my displeasure."**',
    'Every Short ends with Doctor Doom speaking **"Subscribe... or face my displeasure."**',
    'End with **"Subscribe to Crossover Clash... for the next clash."**',
    'Doctor Doom speaks the Spanish equivalent of the English closer: **"Suscríbete... o enfrenta mi ira."**',
)
ACTIVE_CHANNELS = (
    "multiverse-what-ifs",
    "multiverso-que-pasaria-si",
    "comic-panel-recaps",
    "crossover-clash",
)


def living_files() -> list[Path]:
    files: list[Path] = []
    for pattern in LIVING_GLOBS:
        files.extend(sorted(REPO_ROOT.glob(pattern)))
    return files


class StudioStrategyLockTests(unittest.TestCase):
    def test_strategy_doc_locks_dec_22_rules(self):
        text = (REPO_ROOT / "docs" / "STUDIO_STRATEGY.md").read_text(encoding="utf-8")
        for phrase in (
            "December 22, 2026",
            "1 long-form video per day",
            "7:00 AM ET",
            "5:00 PM ET",
            "1,000 subscribers",
            "8,000 hours",
            "Feb 1, 2027",
            "Secret Wars (2015) #1",
            "marvelcomicsapp.com",
            "read.marvel.com",
            "Zero duplicate video generation",
            "explanation of the explanation",
            "NO burned-in captions",
            ".srt",
            "70–71%",
            "<= 40 characters",
            "18% margin",
            "Paired Shorts pump their own full episode",
            "X-Men '97",
            "Canon vs. Twist",
            "3 to 5 targeted, niche-relevant hashtags",
            "bottom of the video description",
            "Never stuff hashtags into the video title",
            "Comics",
            "Gaming",
            "Finance",
            "Shared 4-station production line",
            "Self-contained channel bot",
            "once** for the whole flywheel",
            "beats.json",
            "sync_qa_sheet.png",
            "sync_qa_verified: true",
            "Paragraph-weight splitting is banned",
            "frames_verified: true",
            "December 25, 2026",
            "issue-by-issue sequential order",
            "Never jump ahead to a later issue",
            "unmistakable What-If divergence",
            "straight canon comic recaps",
            "Avengers: Earth's Mightiest Heroes",
            "movie clips",
            "marvel_paired_pipeline.json",
            "100% real Marvel Comics / WEBTOON panels",
            "UC0sx8Nhw-RDfvFj2TK7yDmg",
            "UCRbYHjbJT5u35Bpfda4BSUA",
            "UCXJit2g4C45BTTIlIadGiVQ",
        ):
            self.assertIn(phrase, text)

    def test_marvel_channel_docs_lock_dec_25_workflow(self):
        comics = (REPO_ROOT / "channels" / "comic-panel-recaps" / "STYLE_GUIDE.md").read_text(
            encoding="utf-8"
        )
        what_if = (REPO_ROOT / "channels" / "multiverse-what-ifs" / "STYLE_GUIDE.md").read_text(
            encoding="utf-8"
        )
        spanish = (
            REPO_ROOT / "channels" / "multiverso-que-pasaria-si" / "STYLE_GUIDE.md"
        ).read_text(encoding="utf-8")
        self.assertIn("issue-by-issue sequential order", comics)
        self.assertIn("100% real Marvel Comics / WEBTOON panels", comics)
        self.assertIn("No cartoon/animated clips, no MCU clips", comics)
        self.assertNotIn("straight Marvel comics recaps and explanations first", what_if)
        self.assertIn("Never publish a straight canon comic recap", what_if)
        self.assertIn("Avengers: Earth's Mightiest Heroes", what_if)
        self.assertIn("movie clips", what_if)
        self.assertIn("unmistakable What-If divergence", spanish)

    def test_living_docs_do_not_require_dropped_subscribe_closers(self):
        for path in living_files():
            text = path.read_text(encoding="utf-8")
            for line in REQUIRED_CLOSER_LINES:
                self.assertNotIn(
                    line,
                    text,
                    f"{path.relative_to(REPO_ROOT)} still requires a dropped Subscribe CTA closer",
                )

    def test_active_channel_configs_drop_subscribe_cta(self):
        dropped = (
            "Subscribe... or face my displeasure.",
            "Suscríbete... o enfrenta mi ira.",
            "Subscribe to Crossover Clash... for the next clash.",
        )
        for slug in ACTIVE_CHANNELS:
            data = json.loads((REPO_ROOT / "channels" / slug / "channel.json").read_text(encoding="utf-8"))
            self.assertEqual(data["closer"]["type"], "story_specific")
            self.assertFalse(data["allow_cta"])
            self.assertFalse(data["closer"]["subscribe_cta"])
            closer_blob = json.dumps(data["closer"])
            for phrase in dropped:
                self.assertNotIn(phrase, closer_blob)
            self.assertEqual(data["approval"]["max_shorts_per_day"], 2)
            self.assertEqual(data["approval"]["min_hours_between_shorts"], 8)
            self.assertEqual(data["approval"]["target_longform_per_day"], 1)
            self.assertNotIn("max_posts_per_day", data["approval"])
            self.assertEqual(data["packaging"]["max_title_chars"], 40)
            self.assertEqual(data["packaging"]["shorts_thumbnail_desktop_safe_margin_pct"], 18)
            self.assertTrue(data["packaging"]["paired_shorts_pump_same_episode"])
            self.assertEqual(data["packaging"]["description_hashtags_min"], 3)
            self.assertEqual(data["packaging"]["description_hashtags_max"], 5)
            self.assertTrue(data["packaging"]["forbid_title_hashtags"])


if __name__ == "__main__":
    unittest.main()
