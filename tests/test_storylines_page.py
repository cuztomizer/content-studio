#!/usr/bin/env python3
"""Checks for the storyline bank page on the observability site (docs/storylines.html)."""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "storylines.html"
DASHBOARD_PATH = REPO_ROOT / "docs" / "index.html"
FEED_PATH = REPO_ROOT / "docs" / "storylines.json"
WIKI_INDEX_PATH = REPO_ROOT / "wiki" / "index.md"

# Ways a page can turn text into markup or code. The page builds every node with
# textContent, so none of these may appear in its script. (Split so that code
# scanners don't mistake the list itself for a use.)
HTML_SINKS = ("inner" "HTML", "outer" "HTML", "insertAdjacent" "HTML", "document" ".write", "new " "Function", "ev" "al(")


class StorylinesPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE_PATH.read_text(encoding="utf-8")
        cls.script = cls.html.split("<script>", 1)[1].split("</script>", 1)[0]

    def test_page_loads_both_feeds(self):
        self.assertIn("fetch('storylines.json'", self.script)
        self.assertIn("fetch('data.json'", self.script)

    def test_page_has_no_external_scripts_and_never_parses_feed_text_as_html(self):
        # The page needs no chart library, so it loads nothing from a CDN.
        self.assertIsNone(re.search(r"<script[^>]+src=", self.html))
        for sink in HTML_SINKS:
            self.assertNotIn(sink, self.script, sink)

    def test_page_embeds_no_comic_images(self):
        self.assertIsNone(re.search(r"(?i)<img\b|data:image/|\.(?:png|jpe?g|gif|webp)\b", self.html))

    def test_page_has_the_sections_writers_use(self):
        for section in ('id="search"', 'id="storylines"', 'id="detail"', 'id="ideas"', 'id="nuvo"'):
            self.assertIn(section, self.html)
        for control in ('id="q"', 'id="fPub"', 'id="fCh"', 'id="fFr"', 'id="fChar"', 'id="fV"'):
            self.assertIn(control, self.html)

    def test_nuvo_watch_pass_lines(self):
        self.assertIn("id: 'LDEqDmSlBOw'", self.script)
        self.assertIn("early: {views: 2309", self.script)
        self.assertIsNotNone(re.search(r"key:'24h', hours:24,[^}]*pass:7000", self.script))
        self.assertIsNotNone(re.search(r"key:'72h', hours:72,[^}]*pass:10000, ratio:4", self.script))
        self.assertIsNotNone(re.search(r"key:'7d', hours:168,[^}]*pass:15000", self.script))
        # data.json may not list the Short yet; the panel says so instead of breaking.
        self.assertIn("is not in docs/data.json right now", self.script)

    def test_dashboard_links_to_the_page_once(self):
        html = DASHBOARD_PATH.read_text(encoding="utf-8")
        self.assertEqual(html.count('href="storylines.html"'), 1)

    def test_wiki_index_links_the_storyline_pages(self):
        self.assertIn("(storylines/index.md)", WIKI_INDEX_PATH.read_text(encoding="utf-8"))

    def test_feed_has_the_fields_the_page_reads(self):
        feed = json.loads(FEED_PATH.read_text(encoding="utf-8"))
        for key in ("schema_version", "counts", "labels", "storylines", "ideas"):
            self.assertIn(key, feed)
        for key in ("channels", "frames", "verification"):
            self.assertIn(key, feed["labels"])
        for rec in feed["storylines"]:
            for key in ("id", "title", "publisher", "logline", "issues", "story_beats", "cast", "counts", "channels", "wiki_page"):
                self.assertIn(key, rec, f"{rec.get('id')}: {key}")
            for issue in rec["issues"]:
                self.assertIn("label", issue)
            for beat in rec["story_beats"]:
                self.assertIn("issue_label", beat)
        ids = {rec["id"] for rec in feed["storylines"]}
        for idea in feed["ideas"]:
            self.assertIn(idea["storyline_id"], ids)
            self.assertIn("mirrors_to", idea)
            self.assertIn("pass_views", idea["success"])


if __name__ == "__main__":
    unittest.main()
