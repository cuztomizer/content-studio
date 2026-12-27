#!/usr/bin/env python3
"""Validation checks for the Marvel paired Short-first pipeline ledger."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import validate_marvel_pipeline  # noqa: E402


LEDGER_PATH = REPO_ROOT / "docs" / "marvel_paired_pipeline.json"
SCHEMA_PATH = REPO_ROOT / "schemas" / "marvel_paired_pipeline.schema.json"
SCRIPT = REPO_ROOT / "scripts" / "validate_marvel_pipeline.py"


def load_ledger() -> dict:
    return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))


class MarvelPairedPipelineTests(unittest.TestCase):
    def test_live_ledger_validates(self):
        errors = validate_marvel_pipeline.validate_ledger(load_ledger())
        self.assertEqual(errors, [])

    def test_cli_accepts_live_ledger(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT)],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("validated", result.stdout)

    def test_schema_and_docs_exist(self):
        self.assertTrue(SCHEMA_PATH.exists())
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0.0")
        docs = (REPO_ROOT / "docs" / "MARVEL_PAIRED_PIPELINE.md").read_text(encoding="utf-8")
        self.assertIn("Short-first pipeline", docs)
        self.assertIn("movie clips", docs)
        self.assertIn("cartoon clips", docs)

    def test_secret_wars_sequence_and_current_status(self):
        ledger = load_ledger()
        parts = {row["part"]: row for row in ledger["comics_lane_truth"]}
        self.assertEqual(sorted(parts), list(range(1, 10)))
        for part in (1, 2, 3):
            self.assertEqual(parts[part]["status"], "published")
            self.assertTrue(parts[part]["youtube_id"])
            self.assertFalse(parts[part]["visual_mix"]["movie_clips"])
            self.assertFalse(parts[part]["visual_mix"]["cartoon_clips"])
            self.assertTrue(parts[part]["visual_mix"]["comic_panels"])
        self.assertEqual(parts[4]["status"], "in_production")
        for part in range(5, 10):
            self.assertEqual(parts[part]["status"], "queued")
        sources = {row["source_clt_episode"] for row in ledger["multiverse_what_ifs"]}
        self.assertEqual(sources, {row["id"] for row in ledger["comics_lane_truth"]})

    def test_part_written_as_text_fails_with_a_message_not_a_crash(self):
        ledger = load_ledger()
        for row in ledger["comics_lane_truth"]:
            row["part"] = str(row["part"])
            row["issue"] = row["part"]
        errors = validate_marvel_pipeline.validate_ledger(ledger)
        self.assertIn("comics_lane_truth[0] part must be a whole number, not '1'", errors)

    def test_missing_what_if_premise_fails(self):
        ledger = load_ledger()
        ledger["multiverse_what_ifs"][0]["what_if_premise"] = "   "
        errors = validate_marvel_pipeline.validate_ledger(ledger)
        self.assertTrue(any("missing what_if_premise" in error for error in errors), errors)

    def test_publish_before_paired_clt_short_fails(self):
        ledger = load_ledger()
        target = next(
            row for row in ledger["multiverse_what_ifs"] if row["source_clt_episode"] == "clt-sw2015-part-4"
        )
        target["status"] = "published"
        target["youtube_id"] = "abcdefghijk"
        errors = validate_marvel_pipeline.validate_ledger(ledger)
        self.assertTrue(
            any("before paired Comics Lane Truth" in error for error in errors),
            errors,
        )

    def test_comics_lane_truth_rejects_movie_or_cartoon_mix(self):
        ledger = load_ledger()
        ledger["comics_lane_truth"][0]["visual_mix"]["movie_clips"] = True
        errors = validate_marvel_pipeline.validate_ledger(ledger)
        self.assertTrue(any("100% real comic panels" in error for error in errors), errors)

    def test_canon_restatement_is_not_a_divergence(self):
        ledger = copy.deepcopy(load_ledger())
        source = ledger["comics_lane_truth"][0]
        ledger["multiverse_what_ifs"][0]["what_if_premise"] = source["canon_beat"]
        errors = validate_marvel_pipeline.validate_ledger(ledger)
        self.assertTrue(any("distinct from the canon beat" in error for error in errors), errors)


if __name__ == "__main__":
    unittest.main()
