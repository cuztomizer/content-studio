#!/usr/bin/env python3
"""Schema, seed, dashboard, and privacy checks for Tests & Evals."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import validate_evals  # noqa: E402


REGISTRY_PATH = REPO_ROOT / "docs" / "evals.json"
DASHBOARD_PATH = REPO_ROOT / "docs" / "index.html"
DOCS_PATH = REPO_ROOT / "docs" / "tests-and-evals.md"
SCHEMA_PATH = REPO_ROOT / "schemas" / "evals.schema.json"


def load_registry() -> dict:
    return json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))


class EvalRegistryTests(unittest.TestCase):
    def test_live_registry_validates(self):
        errors = validate_evals.validate_registry(load_registry())
        self.assertEqual(errors, [])

    def test_cli_accepts_live_registry(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "validate_evals.py")],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("validated", result.stdout)

    def test_schema_file_is_present(self):
        schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0.0")
        self.assertIn("eval_test", schema["$defs"])

    def test_eval_001_seed(self):
        registry = load_registry()
        tests = {row["id"]: row for row in registry["tests"]}
        self.assertIn("EVAL-001", tests)
        seed = tests["EVAL-001"]
        self.assertEqual(seed["title"], "ComicsThe1ne-Style Rapid Real-Panel Short")
        self.assertEqual(seed["channel"], "Comics Lane Truth")
        self.assertEqual(seed["handle"], "@comicslanetruth")
        self.assertEqual(seed["status"], "in_progress")
        self.assertIn("awaiting Gabriel's review to publish", seed["status_note"])
        self.assertEqual(seed["test_video"]["title"], "Did Sinister Really Win?")
        self.assertIsNone(seed["verdict"])
        self.assertEqual(seed["reference"]["url"], "https://youtube.com/shorts/R-6-TmepkIs")
        self.assertEqual(seed["reference"]["channel"], "@ComicsThe1ne")
        self.assertEqual(seed["reference"]["title"], "Black Cat Kills The Punisher's Dog")
        self.assertEqual(seed["reference"]["views"], 24300)
        self.assertEqual(seed["reference"]["duration_s"], 47.7)
        self.assertEqual(seed["reference"]["channel_median_views"], 13000)
        self.assertEqual(seed["reference"]["channel_shorts_count"], 898)
        self.assertIn("0.0s cold open", seed["hypothesis"])
        self.assertIn("220–235 WPM", seed["hypothesis"])
        self.assertGreaterEqual(len(seed["variables_tested"]), 6)
        baseline_urls = [video["url"] for video in seed["baseline"]["videos"]]
        self.assertIn("https://youtube.com/shorts/pTj6FBYPHDQ", baseline_urls)
        self.assertTrue(any(video["label"] == "Part 1" for video in seed["baseline"]["videos"]))
        self.assertTrue(any(video["label"] == "Part 2" for video in seed["baseline"]["videos"]))
        self.assertIsNone(seed["test_video"]["url"])
        for window in ("24h", "72h", "7d"):
            for side in ("test", "baseline"):
                snapshot = seed["metrics"][window][side]
                for field in (
                    "captured_at_et",
                    "views",
                    "likes",
                    "stayed_to_watch_pct",
                    "avg_pct_viewed",
                    "subs_gained",
                ):
                    self.assertIsNone(snapshot[field], f"{window}.{side}.{field}")

    def test_docs_explain_the_eval_workflow(self):
        text = DOCS_PATH.read_text(encoding="utf-8")
        for phrase in (
            "hypothesis",
            "control / baseline",
            "variables tested",
            "24 hours",
            "72 hours",
            "7 days",
            "Stayed-to-watch %",
            "Avg % viewed",
            "adopt",
            "iterate",
            "drop",
            "EVAL-001",
            "Studio-only",
        ):
            self.assertIn(phrase, text)

    def test_duplicate_id_is_rejected(self):
        data = load_registry()
        data["tests"].append(copy.deepcopy(data["tests"][0]))
        errors = validate_evals.validate_registry(data)
        self.assertTrue(any("duplicate test id" in error for error in errors), errors)

    def test_complete_test_requires_verdict(self):
        data = load_registry()
        data["tests"][0]["status"] = "complete"
        data["tests"][0]["verdict"] = None
        errors = validate_evals.validate_registry(data)
        self.assertTrue(any("needs a final verdict" in error for error in errors), errors)

    def test_open_test_rejects_verdict(self):
        data = load_registry()
        data["tests"][0]["verdict"] = "adopt"
        errors = validate_evals.validate_registry(data)
        self.assertTrue(any("verdict must stay null" in error for error in errors), errors)

    def test_studio_only_metrics_must_stay_null(self):
        data = load_registry()
        data["tests"][0]["metrics"]["24h"]["test"]["stayed_to_watch_pct"] = 71.2
        errors = validate_evals.validate_registry(data)
        self.assertTrue(any("Studio-only" in error for error in errors), errors)

    def test_missing_metric_window_is_rejected(self):
        data = load_registry()
        del data["tests"][0]["metrics"]["7d"]
        errors = validate_evals.validate_registry(data)
        self.assertTrue(any("metrics.7d" in error for error in errors), errors)

    def test_public_views_may_be_filled_after_publish(self):
        data = load_registry()
        data["tests"][0]["status"] = "published"
        data["tests"][0]["test_video"]["title"] = "Test Short"
        data["tests"][0]["test_video"]["url"] = "https://youtube.com/shorts/R-6-TmepkIs"
        data["tests"][0]["metrics"]["24h"]["test"]["views"] = 120
        data["tests"][0]["metrics"]["24h"]["test"]["likes"] = 4
        data["tests"][0]["metrics"]["24h"]["test"]["captured_at_et"] = "2026-12-24T12:00:00-05:00"
        errors = validate_evals.validate_registry(data)
        self.assertEqual(errors, [])


class EvalDashboardTests(unittest.TestCase):
    def test_dashboard_has_tests_and_evals_section(self):
        html = (REPO_ROOT / "docs" / "studio.html").read_text(encoding="utf-8")
        script = (REPO_ROOT / "docs" / "dashboard.js").read_text(encoding="utf-8")
        self.assertIn('id="evals"', html)
        self.assertIn("Tests &amp; Evals", html)
        self.assertIn('href="studio.html"', html)
        self.assertIn("evals.json", script)
        self.assertIn("renderEvals()", script)
        self.assertIn("24h", script)
        self.assertIn("72h", script)
        self.assertIn("7d", script)
        self.assertIn("adopt", script)
        self.assertIn("iterate", script)
        self.assertIn("drop", script)
        self.assertIn("Stayed-to-watch %", script)
        self.assertIn("Avg % viewed", script)

    def test_dashboard_keeps_static_json_pattern(self):
        html = DASHBOARD_PATH.read_text(encoding="utf-8")
        script = (REPO_ROOT / "docs" / "dashboard.js").read_text(encoding="utf-8")
        self.assertIn("dashboard.js", html)
        self.assertIn("fetch('data.json'", script)
        self.assertIn("fetch('evals.json'", script)
        self.assertNotIn("openai", html.lower())
        self.assertNotIn("api_key", html.lower())
        self.assertNotIn("openai", script.lower())
        self.assertNotIn("api_key", script.lower())


class EvalPrivacyTests(unittest.TestCase):
    def test_registry_and_docs_pass_privacy_scan(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import check_privacy

        for relative in ("docs/evals.json", "docs/tests-and-evals.md", "docs/index.html"):
            text = (REPO_ROOT / relative).read_text(encoding="utf-8")
            findings = check_privacy.scan_text(relative, text)
            self.assertEqual(findings, [], [finding.render() for finding in findings])


if __name__ == "__main__":
    unittest.main()
