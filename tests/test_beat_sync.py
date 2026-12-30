#!/usr/bin/env python3
"""Unit tests for 1-to-1 beat-to-visual sync guardrails."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "scripts"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "beats"
VALIDATE = SCRIPTS / "validate_beats.py"
SHEET = SCRIPTS / "sync_qa_sheet.py"
GATE = SCRIPTS / "shippable_gate.py"

sys.path.insert(0, str(SCRIPTS))
import beat_sync  # noqa: E402


FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def run_cli(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        text=True,
        check=False,
        cwd=REPO_ROOT,
    )


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def make_video(path: Path, *, seconds: float = 3.0, size: str = "240x426") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=navy:s={size}:d={seconds}:r=30",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=440:duration={seconds}",
            "-shortest",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not path.exists():
        raise AssertionError(f"ffmpeg could not build test video: {result.stderr}")


def make_wav(path: Path, seconds: float = 0.4) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"sine=frequency=660:duration={seconds}",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not path.exists():
        raise AssertionError(f"ffmpeg could not build test wav: {result.stderr}")


class BeatsSchemaValidatorTests(unittest.TestCase):
    def test_valid_comic_and_clip_fixtures_pass(self):
        for name in ("valid_comic_beats.json", "valid_clip_beats.json"):
            path = FIXTURES / name
            result = run_cli(VALIDATE, "--beats", str(path))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("BEATS PASS", result.stdout)
            errors = beat_sync.validate_beats_document(load_json(path), beats_path=path)
            self.assertEqual(errors, [])

    def test_missing_beats_json_fails_the_build(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(VALIDATE, "--build-dir", tmp)
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("lacks a valid beats.json", output)

    def test_invalid_json_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "beats.json"
            path.write_text("{not json", encoding="utf-8")
            result = run_cli(VALIDATE, "--beats", str(path))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("Invalid JSON", result.stdout + result.stderr)

    def test_spoken_beat_missing_visual_mapping_fails(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0].pop("visual")
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("missing an explicit visual mapping" in error for error in errors))

    def test_comic_beat_missing_page_or_panel_fails(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["visual"].pop("page")
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("missing page" in error for error in errors))

        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["visual"].pop("panel")
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("missing panel/region" in error for error in errors))

    def test_clip_beat_missing_required_fields_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        visual = data["beats"][0]["visual"]
        visual.pop("clip_path")
        visual.pop("start_sec")
        visual.pop("visual_subject")
        errors = beat_sync.validate_beats_document(data)
        joined = "\n".join(errors)
        self.assertIn("missing clip_path", joined)
        self.assertIn("missing start_sec/end_sec", joined)
        self.assertIn("missing visual_subject", joined)

    def test_paragraph_weight_splitting_is_banned(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["split_mode"] = "paragraph_weight"
        data["paragraph_weights"] = [0.4, 0.6]
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("paragraph-weight splitting is banned" in error for error in errors))

        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["spoken"] = (
            "One sentence here. Two sentences here. Three sentences here. Four sentences here."
        )
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("1-3 sentences" in error for error in errors))

    def test_shared_paragraph_tts_is_banned(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][1]["tts_audio"] = data["beats"][0]["tts_audio"]
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("reuses TTS audio" in error for error in errors))

        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0].pop("tts_audio")
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("missing per-beat TTS audio" in error for error in errors))

    def test_cli_returns_nonzero_on_schema_violation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "beats.json"
            data = load_json(FIXTURES / "valid_comic_beats.json")
            data["beats"][0].pop("visual")
            write_json(path, data)
            result = run_cli(VALIDATE, "--beats", str(path))
            self.assertEqual(result.returncode, 1)
            self.assertIn("BEATS FAIL", result.stdout)


class BannedFailureModeTests(unittest.TestCase):
    def test_blind_trailer_slice_without_frames_verified_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][0]["visual"]["frames_verified"] = False
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(
            any("blind MCU trailer timestamp slicing" in error for error in errors)
        )

        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][0]["visual"].pop("frames_verified")
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(
            any("frames_verified: true" in error for error in errors)
        )

    def test_unnarrated_blank_or_memorial_page_fails(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["visual"] = {
            "kind": "memorial_page",
            "page": 1,
            "panel": 1,
        }
        data["beats"][0]["explicitly_narrated"] = False
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("unnarrated blank/text-only comic page" in error for error in errors))

        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["visual"] = {"kind": "void_card"}
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("void" in error.lower() or "blank/text-only" in error for error in errors))

    def test_explicitly_narrated_section_title_card_can_pass(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][0]["spoken"] = "This memorial page names the fallen heroes."
        data["beats"][0]["explicitly_narrated"] = True
        data["beats"][0]["visual"] = {
            "kind": "memorial_page",
            "page": 1,
            "explicitly_narrated": True,
        }
        errors = beat_sync.validate_beats_document(data)
        self.assertEqual(errors, [])

    def test_audio_only_closer_tack_on_fails(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["closer"] = {
            "text": "A brand new closer that is not in any beat.",
            "audio_only": True,
        }
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("audio-only closer tack-on" in error for error in errors))

    def test_freeze_hold_last_frame_through_closer_fails(self):
        data = load_json(FIXTURES / "valid_comic_beats.json")
        data["beats"][1]["visual"]["freeze_hold"] = True
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("freeze-hold" in error for error in errors))

    def test_narration_visual_mismatch_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][0]["narration_visual_match"] = False
        errors = beat_sync.validate_beats_document(data)
        self.assertTrue(any("narration and visuals do not match" in error for error in errors))


@unittest.skipUnless(FFMPEG_AVAILABLE, "ffmpeg and ffprobe are required")
class SyncQaSheetAndShippableGateTests(unittest.TestCase):
    def _build_dir(self, tmp: str, fixture: str = "valid_comic_beats.json") -> Path:
        build = Path(tmp)
        beats = load_json(FIXTURES / fixture)
        write_json(build / "beats.json", beats)
        make_video(build / "final.mp4", seconds=3.0 if fixture.endswith("clip_beats.json") else 2.0)
        for beat in beats["beats"]:
            make_wav(build / beat["tts_audio"])
        return build

    def test_contact_sheet_renders_exact_spoken_sentences(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            result = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            sheet = build / "sync_qa_sheet.png"
            self.assertTrue(sheet.exists())
            self.assertGreater(sheet.stat().st_size, 100)
            spoken = beat_sync.read_png_text(sheet, beat_sync.PNG_TEXT_KEYWORD)
            expected = "\n".join(
                beat["spoken"] for beat in load_json(build / "beats.json")["beats"]
            )
            self.assertEqual(spoken, expected)
            sidecar = load_json(build / "sync_qa_sheet.json")
            self.assertEqual(
                [row["spoken"] for row in sidecar["beats"]],
                [beat["spoken"] for beat in load_json(FIXTURES / "valid_comic_beats.json")["beats"]],
            )

    def test_shippable_gate_passes_when_all_three_gates_pass(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp, "valid_clip_beats.json")
            subprocess.run(
                ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
                 "-i", "color=c=red:s=1080x1920", "-frames:v", "1",
                 str(build / "thumbnail.png")],
                check=True,
            )
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            result = run_cli(
                GATE,
                "--build-dir",
                str(build),
                "--require-audio-files",
                "--write-status",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("SHIPPABLE PASS", result.stdout)
            status = load_json(build / "shippable.json")
            self.assertTrue(status["shippable"])

    def test_missing_contact_sheet_blocks_shippable(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            result = run_cli(GATE, "--build-dir", str(build))
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("sync_qa_sheet.png is missing", output)
            self.assertIn("Refusing to finalize", output)

    def test_outdated_contact_sheet_blocks_shippable(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            beats_path = build / "beats.json"
            data = load_json(beats_path)
            data["beats"][0]["spoken"] = "A rewritten first sentence changes the sheet."
            write_json(beats_path, data)
            later = time.time() + 2
            os.utime(beats_path, (later, later))
            result = run_cli(GATE, "--build-dir", str(build))
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("out of date", output)

    def test_missing_qa_signoff_blocks_shippable(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            data = load_json(build / "beats.json")
            data["sync_qa_verified"] = False
            write_json(build / "beats.json", data)
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            result = run_cli(GATE, "--build-dir", str(build))
            output = result.stdout + result.stderr
            self.assertNotEqual(result.returncode, 0, output)
            self.assertIn("sync_qa_verified: true", output)

    def test_gate_refuses_blind_slice_blank_page_and_audio_only_closer(self):
        cases = []

        blind = load_json(FIXTURES / "valid_clip_beats.json")
        blind["beats"][0]["visual"]["frames_verified"] = False
        cases.append((blind, "blind MCU trailer timestamp slicing", "valid_clip_beats.json"))

        blank = load_json(FIXTURES / "valid_comic_beats.json")
        blank["beats"][0]["visual"] = {"kind": "white_card", "page_type": "section_title"}
        cases.append((blank, "unnarrated blank/text-only comic page", "valid_comic_beats.json"))

        closer = load_json(FIXTURES / "valid_comic_beats.json")
        closer["closer"] = {"text": "Tacked-on closer with no picture.", "audio_only": True}
        cases.append((closer, "audio-only closer tack-on", "valid_comic_beats.json"))

        for payload, needle, fixture in cases:
            with self.subTest(needle=needle):
                with tempfile.TemporaryDirectory() as tmp:
                    build = self._build_dir(tmp, fixture)
                    write_json(build / "beats.json", payload)
                    result = run_cli(GATE, "--build-dir", str(build))
                    output = result.stdout + result.stderr
                    self.assertNotEqual(result.returncode, 0, output)
                    self.assertIn(needle, output)
                    self.assertFalse((build / "shippable.json").exists())

    def test_sheet_generation_fails_when_beats_are_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            data = load_json(build / "beats.json")
            data["beats"][0].pop("visual")
            write_json(build / "beats.json", data)
            result = run_cli(SHEET, "--build-dir", str(build))
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("SYNC QA SHEET FAIL", result.stdout + result.stderr)


class SchemaFileTests(unittest.TestCase):
    def test_beats_schema_file_parses_and_locks_required_fields(self):
        schema = load_json(REPO_ROOT / "schemas" / "beats.schema.json")
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0.0")
        beat_required = schema["$defs"]["beat"]["required"]
        for field in ("beat_id", "spoken", "tts_audio", "visual"):
            self.assertIn(field, beat_required)


if __name__ == "__main__":
    unittest.main()
