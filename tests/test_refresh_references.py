import json
import sys
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import refresh_references as rr  # noqa: E402


def entry(**kw):
    base = {
        "id": "ref-x",
        "url": "https://youtube.com/shorts/abc",
        "sector": "comics",
        "sent_on": "2026-12-21",
        "logged_in": "chat",
        "platform": "youtube",
    }
    base.update(kw)
    return base


class PerDayTests(unittest.TestCase):
    def test_divides_by_age(self):
        self.assertEqual(rr.per_day(1000, 2.0), 500)

    def test_young_video_uses_six_hour_floor(self):
        # 100 views at one hour old is rated as 100 views in six hours, not 2,400 a day
        self.assertEqual(rr.per_day(100, 1 / 24), 400)

    def test_missing_number_gives_none(self):
        self.assertIsNone(rr.per_day(None, 3.0))
        self.assertIsNone(rr.per_day(10, None))

    def test_hidden_like_count_is_not_rated(self):
        e = entry(platform="instagram", likes=3, age_days=4.0, like_count_hidden=True)
        rr.apply_rates(e)
        self.assertIsNone(e["likes_per_day"])


class RankTests(unittest.TestCase):
    def test_platforms_are_ranked_separately(self):
        refs = [
            entry(id="a", views_per_day=10),
            entry(id="b", views_per_day=500),
            entry(id="c", platform="instagram", likes_per_day=9000),
            entry(id="d", platform="instagram", likes_per_day=20),
        ]
        rr.rank(refs)
        by_id = {e["id"]: e for e in refs}
        self.assertEqual(by_id["b"]["rank_youtube_views_per_day"], 1)
        self.assertEqual(by_id["a"]["rank_youtube_views_per_day"], 2)
        self.assertEqual(by_id["c"]["rank_instagram_likes_per_day"], 1)
        self.assertIsNone(by_id["c"]["rank_youtube_views_per_day"])

    def test_sectors_are_ranked_separately(self):
        refs = [
            entry(id="a", views_per_day=10),
            entry(id="b", sector="history", views_per_day=5),
        ]
        rr.rank(refs)
        self.assertEqual(refs[0]["rank_youtube_views_per_day"], 1)
        self.assertEqual(refs[1]["rank_youtube_views_per_day"], 1)

    def test_entry_without_a_number_is_unranked(self):
        refs = [entry(id="a", views_per_day=None), entry(id="b", views_per_day=3)]
        rr.rank(refs)
        self.assertIsNone(refs[0]["rank_youtube_views_per_day"])
        self.assertEqual(refs[1]["rank_youtube_views_per_day"], 1)


class ValidateTests(unittest.TestCase):
    def test_good_catalog_has_no_problems(self):
        self.assertEqual(rr.validate({"references": [entry(tags={"format": "matchup"})]}), [])

    def test_missing_field_duplicate_and_bad_sector_are_reported(self):
        bad = {"references": [entry(sent_on=""), entry(sector="sports")]}
        problems = "\n".join(rr.validate(bad))
        self.assertIn("missing 'sent_on'", problems)
        self.assertIn("duplicate id", problems)
        self.assertIn("unknown sector 'sports'", problems)

    def test_tag_outside_the_vocabulary_is_reported(self):
        problems = rr.validate({"references": [entry(tags={"format": "vlog"})]})
        self.assertEqual(len(problems), 1)
        self.assertIn("format='vlog'", problems[0])

    def test_two_coder_disagreement_is_allowed(self):
        tags = {"hook_type": "title-card or event-anchor"}
        self.assertEqual(rr.validate({"references": [entry(tags=tags)]}), [])


class ApplyNumbersTests(unittest.TestCase):
    def test_copies_public_numbers_and_works_out_age(self):
        e = entry()
        info = {"view_count": 900, "like_count": 30, "comment_count": 2, "duration": 31.2,
                "channel": "Someone", "channel_follower_count": 50, "title": "A title #tag",
                "timestamp": 1_000_000}
        rr.apply_numbers(e, info, now=1_000_000 + 3 * 86400)
        self.assertEqual((e["views"], e["likes"], e["comments"]), (900, 30, 2))
        self.assertEqual(e["age_days"], 3.0)
        self.assertEqual(e["title"], "A title")
        rr.apply_rates(e)
        self.assertEqual(e["views_per_day"], 300)

    def test_platform_is_read_from_the_url(self):
        self.assertEqual(rr.platform_of("https://www.instagram.com/reel/abc/"), "instagram")
        self.assertEqual(rr.platform_of("https://youtu.be/abc"), "youtube")


class RenderTests(unittest.TestCase):
    def test_table_keeps_a_pipe_in_a_title_from_breaking_the_row(self):
        refs = [entry(id="a", title="One | Two", views=10, age_days=1.0, views_per_day=10,
                      creator="C", tags={"format": "matchup", "visual_source": "comic-panels"})]
        rr.rank(refs)
        text = rr.render_ranked({"references": refs})
        row = [line for line in text.splitlines() if line.startswith("| 1 |")][0]
        self.assertEqual(row.count("|"), 10)
        self.assertIn("One / Two", row)


class CommittedCatalogTests(unittest.TestCase):
    def test_committed_catalog_is_valid(self):
        catalog = json.loads((REPO_ROOT / "references" / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(rr.validate(catalog), [])
        self.assertGreater(len(catalog["references"]), 0)

    def test_ranked_file_matches_the_catalog(self):
        catalog = json.loads((REPO_ROOT / "references" / "catalog.json").read_text(encoding="utf-8"))
        ranked = (REPO_ROOT / "references" / "RANKED.md").read_text(encoding="utf-8")
        self.assertEqual(ranked, rr.render_ranked(catalog))


if __name__ == "__main__":
    unittest.main()
