#!/usr/bin/env python3
"""Locked Melodic Sessions channel config, docs, and preflight checks."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "preflight_check.py"
CHANNELS_DIR = REPO_ROOT / "channels"
VALID_DIR = REPO_ROOT / "tests" / "fixtures" / "valid"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import preflight_check  # noqa: E402


def run_cli(channel: str, manifest: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--channel", channel, "--manifest", str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )


class MelodicChannelTests(unittest.TestCase):
    def test_melodic_config_locks_instrumental_rules(self):
        path = CHANNELS_DIR / "melodic" / "channel.json"
        self.assertTrue(path.exists(), f"missing {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["channel_slug"], "melodic")
        self.assertEqual(data["channel_name"], "Melodic Sessions")
        self.assertEqual(data["handle"], "@melodic-session")
        self.assertEqual(data["former_handle"], "@melodic950")
        self.assertEqual(data["channel_id"], "UC33k1iLxb9SgtxaCc4vufpg")
        self.assertEqual(data["language"], "en")
        self.assertEqual(data["status"], "active")
        self.assertEqual(data["production"]["mode"], "self_contained")
        self.assertFalse(data["allow_cta"])
        self.assertFalse(data["closer"]["subscribe_cta"])
        self.assertFalse(data["closer"]["required"])
        self.assertEqual(data["audio"]["target_lufs"], -14.0)
        self.assertEqual(data["audio"]["aac_bitrate_kbps"], 256)
        self.assertEqual(data["audio"]["music_source"], "public_domain_or_cc0_only")
        self.assertTrue(data["audio"]["require_wikimedia_commons_pd_or_cc0_verification"])
        self.assertTrue(data["playlists"]["forbid_rain_ambience_beds"])
        self.assertTrue(data["playlists"]["forbid_fireplace_ambience_beds"])
        self.assertTrue(data["playlists"]["forbid_copyrighted_modern_song_flips"])
        self.assertEqual(data["long_form"]["resolution"], "1920x1080")
        self.assertEqual(data["long_form"]["fps"], 30)
        self.assertEqual(data["long_form"]["video_bitrate_mbps_min"], 4)
        self.assertEqual(data["long_form"]["video_bitrate_mbps_max"], 5)
        self.assertFalse(data["long_form"]["require_srt"])
        self.assertEqual(data["packaging"]["max_title_chars"], 40)
        self.assertEqual(data["packaging"]["description_hashtags_min"], 3)
        self.assertEqual(data["packaging"]["description_hashtags_max"], 5)
        self.assertTrue(data["packaging"]["forbid_title_hashtags"])
        self.assertTrue(data["packaging"]["require_instrumental_keyword"])
        self.assertEqual(data["packaging"]["instrumental_keyword"], "Instrumental")
        self.assertEqual(data["cadence"]["shorts_per_day"], 0)
        self.assertIn("no Shorts", data["cadence"]["notes"])
        self.assertEqual(data["long_form"]["three_hour_band"], "3:00:00-3:20:00")
        self.assertEqual(data["audio"]["piano_dynamics"], "full_expressive")
        self.assertFalse(data["voices"]["require_spoken_voices"])
        self.assertTrue(data["approval"]["require_owner_prepublish_approval"])

    def test_melodic_docs_exist(self):
        folder = CHANNELS_DIR / "melodic"
        for name in ("README.md", "STYLE_GUIDE.md", "RUNBOOK.md", "channel.json"):
            self.assertTrue((folder / name).exists(), f"missing {folder / name}")
        style = (folder / "STYLE_GUIDE.md").read_text(encoding="utf-8")
        for phrase in (
            "Wikimedia Commons",
            "Kimiko Ishizaka",
            "Open Goldberg Variations",
            "Stadtfeld",
            "brass lamp",
            "Zero Subscribe CTA",
            "Melodic Sessions",
            "@melodic-session",
            "Instrumental",
            "No Shorts",
        ):
            self.assertIn(phrase, style)

    def test_studio_learnings_and_stillwater_playbook_exist(self):
        learnings = (REPO_ROOT / "docs" / "STUDIO_LEARNINGS.md").read_text(encoding="utf-8")
        for phrase in (
            "Melodic Sessions",
            "@melodic-session",
            "4.7%–11.8%",
            "sBJW3l6D4-8",
            "054dTslzqt0",
            "KMhb_-0QJd8",
            "6eD2a4290ZE",
            "q8BsPm2faiE",
            "es-CU-ManuelNeural",
            "A Winter Prelude",
            "under 12 hours",
        ):
            self.assertIn(phrase, learnings)
        playbook = (
            CHANNELS_DIR / "stillwater-after-dark" / "LIVE_AND_MUSIC_PLAYBOOK.md"
        ).read_text(encoding="utf-8")
        self.assertIn("under 12 hours", playbook)
        self.assertIn("A Winter Prelude", playbook)
        self.assertIn("4.5 Mbps", playbook)
        self.assertIn("Melodic Sessions", playbook)
        self.assertIn("@melodic-session", playbook)
        self.assertIn("gentler sleep-safe loudness and EQ", playbook)
        self.assertIn("full expressive piano dynamics", playbook)

    def test_valid_melodic_manifests_pass_preflight(self):
        for name in ("melodic.json", "melodic-long-form.json"):
            manifest_path = VALID_DIR / name
            result = run_cli("melodic", manifest_path)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PREFLIGHT PASS", result.stdout)
            errors = preflight_check.run_checks(
                "melodic",
                json.loads(manifest_path.read_text(encoding="utf-8")),
                channels_dir=CHANNELS_DIR,
                manifest_path=manifest_path,
            )
            self.assertEqual(errors, [])

    def test_melodic_rejects_copyrighted_music_source(self):
        manifest = json.loads((VALID_DIR / "melodic-long-form.json").read_text(encoding="utf-8"))
        manifest["audio"]["music_source"] = "copyrighted_modern_flip"
        errors = preflight_check.run_checks(
            "melodic",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=VALID_DIR / "melodic-long-form.json",
        )
        self.assertTrue(
            any("public domain or CC0 only" in error for error in errors),
            errors,
        )


if __name__ == "__main__":
    unittest.main()
