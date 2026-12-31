#!/usr/bin/env python3
"""Unit tests for 1-to-1 beat-to-visual sync guardrails."""
from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import zlib
from pathlib import Path
from unittest import mock


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "scripts"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "beats"
VALIDATE = SCRIPTS / "validate_beats.py"
SHEET = SCRIPTS / "sync_qa_sheet.py"
GATE = SCRIPTS / "shippable_gate.py"

sys.path.insert(0, str(SCRIPTS))
import beat_sync  # noqa: E402


FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def sheet_tools_problem() -> str | None:
    """Why this machine cannot draw sync_qa_sheet.png, or None when it can."""
    if not FFMPEG_AVAILABLE:
        return "ffmpeg and ffprobe are required"
    if not beat_sync.ffmpeg_has_drawtext():
        return beat_sync.DRAWTEXT_MISSING
    try:
        beat_sync.find_font()
    except beat_sync.BeatSyncError as exc:
        return str(exc)
    return None


SHEET_TOOLS_PROBLEM = sheet_tools_problem()
# CI must always draw the sheet. Only a local machine without the tools
# (for example a Mac with Homebrew's ffmpeg 8.1) skips these tests, with the reason.
requires_sheet_tools = unittest.skipIf(
    SHEET_TOOLS_PROBLEM is not None and os.environ.get("CI", "").lower() != "true",
    f"cannot draw sync_qa_sheet.png here: {SHEET_TOOLS_PROBLEM}",
)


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


def make_color_video(path: Path, colors: list[str], *, seconds_each: float = 1.0, size: str = "240x426") -> None:
    """One solid colour per segment, so each beat's frame is easy to tell apart."""
    path.parent.mkdir(parents=True, exist_ok=True)
    inputs: list[str] = []
    for color in colors:
        inputs.extend(["-f", "lavfi", "-i", f"color=c={color}:s={size}:d={seconds_each}:r=30"])
    labels = "".join(f"[{index}:v]" for index in range(len(colors)))
    result = subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            f"{labels}concat=n={len(colors)}:v=1:a=0",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode != 0 or not path.exists():
        raise AssertionError(f"ffmpeg could not build colour test video: {result.stderr}")


def decode_rgb(path: Path) -> tuple[int, int, bytes]:
    """Width, height and raw RGB bytes of an image, read with ffmpeg."""
    width, height = beat_sync.video_size(path)
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True,
        check=True,
    )
    return width, height, result.stdout


def pixel(image: tuple[int, int, bytes], x: int, y: int) -> tuple[int, int, int]:
    width, _height, raw = image
    offset = (y * width + x) * 3
    return raw[offset], raw[offset + 1], raw[offset + 2]


def timed_beats(count: int, seconds_each: float = 1.0) -> dict:
    """The comic fixture stretched to `count` beats, back to back on the timeline."""
    data = load_json(FIXTURES / "valid_comic_beats.json")
    template = data["beats"][0]
    beats = []
    for index in range(count):
        beat = json.loads(json.dumps(template))
        beat["beat_id"] = f"b{index + 1:02d}"
        beat["spoken"] = f"Beat number {index + 1} is on screen now."
        beat["tts_audio"] = f"tts/b{index + 1:02d}.wav"
        beat["start_sec"] = round(index * seconds_each, 3)
        beat["end_sec"] = round((index + 1) * seconds_each, 3)
        beat["visual"]["page"] = index + 1
        beats.append(beat)
    beats[-1]["is_closer"] = True
    data["beats"] = beats
    data["closer"] = {"text": beats[-1]["spoken"], "speaker": "Narrator"}
    return data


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


def timing_errors(data: dict) -> list[str]:
    return [
        error
        for error in beat_sync.validate_beats_document(data)
        if error.startswith("BEAT TIMING CHECK FAILED")
    ]


class BeatTimingTests(unittest.TestCase):
    """Beat-level start_sec/end_sec place each beat on the final video's timeline."""

    def test_fixtures_are_in_order(self):
        for name in ("valid_comic_beats.json", "valid_clip_beats.json"):
            with self.subTest(fixture=name):
                self.assertEqual(timing_errors(load_json(FIXTURES / name)), [])

    def test_overlapping_beats_fail(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][1]["start_sec"] = 0.5  # b01 runs to 1.0
        errors = timing_errors(data)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("b02 starts at 0.50 s, before b01 ends at 1.00 s", errors[0])

    def test_beats_out_of_order_fail(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][2]["start_sec"] = 0.2
        data["beats"][2]["end_sec"] = 0.8
        errors = timing_errors(data)
        self.assertTrue(any("b03 starts at 0.20 s, before b02 ends" in e for e in errors), errors)

    def test_touching_beats_pass(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        self.assertEqual(data["beats"][1]["start_sec"], data["beats"][0]["end_sec"])
        self.assertEqual(timing_errors(data), [])

    def test_any_overlap_fails_as_in_audio_qa_timeline(self):
        # PR #34's audio_qa.py --timeline fails any overlap on the same beat times.
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][1]["start_sec"] = 0.97  # b01 runs to 1.0
        errors = timing_errors(data)
        self.assertTrue(any("b02 starts at 0.97 s, before b01 ends at 1.00 s" in e for e in errors), errors)

    def test_beat_without_length_fails(self):
        for start, end in ((1.0, 1.0), (1.5, 1.2)):
            with self.subTest(start=start, end=end):
                data = load_json(FIXTURES / "valid_clip_beats.json")
                data["beats"][1]["start_sec"] = start
                data["beats"][1]["end_sec"] = end
                errors = timing_errors(data)
                self.assertTrue(any("b02 ends at" in e and "Every beat needs a length" in e for e in errors), errors)

    def test_half_timed_beat_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][1].pop("end_sec")
        errors = timing_errors(data)
        self.assertTrue(any("b02 has only one of start_sec/end_sec" in e for e in errors), errors)

    def test_untimed_beat_among_timed_beats_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][1].pop("start_sec")
        data["beats"][1].pop("end_sec")
        errors = timing_errors(data)
        self.assertTrue(any("b02 has no start_sec/end_sec while other beats do" in e for e in errors), errors)

    def test_untimed_build_has_no_timing_errors(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        for beat in data["beats"]:
            beat.pop("start_sec")
            beat.pop("end_sec")
        self.assertEqual(beat_sync.validate_beats_document(data), [])

    def test_negative_start_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        data["beats"][0]["start_sec"] = -0.5
        errors = timing_errors(data)
        self.assertTrue(any("b01 starts before 0 s" in e for e in errors), errors)

    def test_flattened_clip_times_are_clip_times_not_the_timeline(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        beat = data["beats"][0]
        beat.update(beat.pop("visual"))  # clip_path, start_sec 12.0, end_sec 13.4 on the beat
        self.assertIsNone(beat_sync.timeline_window(beat))
        self.assertEqual(beat_sync.validate_beats_document(data), [])
        self.assertEqual(beat_sync.beat_timestamp(beat, 3.0, 0, 3), 0.5)

    def test_beat_past_the_end_of_the_video_fails(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        self.assertEqual(beat_sync.beats_fit_video_errors(data, 3.0), [])
        self.assertEqual(beat_sync.beats_fit_video_errors(data, 2.9), [])  # within 0.15 s
        data["beats"][2]["start_sec"] = 8.0
        data["beats"][2]["end_sec"] = 9.0
        errors = beat_sync.beats_fit_video_errors(data, 3.0)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("b03 runs 8.00-9.00 s, past the end of the 3.00 s video", errors[0])

    @unittest.skipIf(os.name == "nt", "needs a POSIX PATH")
    def test_tts_length_check_needs_ffprobe(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            write_json(build / "beats.json", load_json(FIXTURES / "valid_clip_beats.json"))
            for name in ("b01", "b02", "b03"):
                (build / "tts").mkdir(exist_ok=True)
                (build / "tts" / f"{name}.wav").write_bytes(b"RIFF")
            empty_bin = build / "empty-bin"
            empty_bin.mkdir()
            result = subprocess.run(
                [sys.executable, str(VALIDATE), "--build-dir", str(build), "--require-audio-files"],
                capture_output=True,
                text=True,
                check=False,
                cwd=REPO_ROOT,
                env={**os.environ, "PATH": str(empty_bin)},
            )
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("ffprobe is required", result.stdout)


@unittest.skipUnless(FFMPEG_AVAILABLE, "ffmpeg and ffprobe are required")
class BeatTimingMediaTests(unittest.TestCase):
    def _build(self, tmp: str, tts_seconds: float) -> Path:
        build = Path(tmp)
        write_json(build / "beats.json", load_json(FIXTURES / "valid_clip_beats.json"))
        make_video(build / "final.mp4", seconds=3.0)
        for name in ("b01", "b02", "b03"):
            make_wav(build / "tts" / f"{name}.wav", seconds=tts_seconds)
        return build

    def test_tts_longer_than_its_beat_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build(tmp, tts_seconds=2.5)
            result = run_cli(VALIDATE, "--build-dir", str(build), "--require-audio-files")
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("b01 TTS audio tts/b01.wav runs 2.50 s, longer than its 1.00 s beat", result.stdout)

    def test_tts_that_fits_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build(tmp, tts_seconds=1.1)  # 0.1 s over, inside the tolerance
            result = run_cli(VALIDATE, "--build-dir", str(build), "--require-audio-files")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @requires_sheet_tools
    def test_sheet_refuses_a_beat_past_the_end_of_the_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build(tmp, tts_seconds=0.4)
            data = load_json(build / "beats.json")
            data["beats"][2]["start_sec"] = 8.0
            data["beats"][2]["end_sec"] = 9.0
            write_json(build / "beats.json", data)
            result = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("past the end of the", result.stderr)
            self.assertFalse((build / "sync_qa_sheet.png").exists())

    def test_gate_refuses_a_beat_past_the_end_of_the_video(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build(tmp, tts_seconds=0.4)
            data = load_json(build / "beats.json")
            data["beats"][2]["start_sec"] = 8.0
            data["beats"][2]["end_sec"] = 9.0
            write_json(build / "beats.json", data)
            errors = beat_sync.validate_build(build, require_shippable=True)
            self.assertTrue(any("past the end of the" in e for e in errors), errors)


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

    @requires_sheet_tools
    def test_contact_sheet_renders_exact_spoken_sentences(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp)
            result = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            sheet = build / "sync_qa_sheet.png"
            self.assertTrue(sheet.exists())
            self.assertGreater(sheet.stat().st_size, 100)
            spoken = beat_sync.sheet_spoken_lines(sheet)
            expected = [beat["spoken"] for beat in load_json(build / "beats.json")["beats"]]
            self.assertEqual(spoken, expected)
            sidecar = load_json(build / "sync_qa_sheet.json")
            self.assertEqual(
                [row["spoken"] for row in sidecar["beats"]],
                [beat["spoken"] for beat in load_json(FIXTURES / "valid_comic_beats.json")["beats"]],
            )

    @requires_sheet_tools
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

    @requires_sheet_tools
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

    @requires_sheet_tools
    def test_qa_can_sign_off_after_looking_at_the_sheet(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp, "valid_clip_beats.json")
            beats_path = build / "beats.json"
            data = load_json(beats_path)
            data["sync_qa_verified"] = False
            write_json(beats_path, data)
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)

            blocked = run_cli(GATE, "--build-dir", str(build))
            self.assertNotEqual(blocked.returncode, 0, blocked.stdout)
            self.assertIn("sync_qa_verified: true", blocked.stdout)

            # QA looks at the sheet, then signs off in beats.json (re-indented, too).
            data["sync_qa_verified"] = True
            data["sync_qa_signed_by"] = "Assembly & QA"
            data["sync_qa_signed_at"] = "2026-12-27T15:00:00Z"
            beats_path.write_text(json.dumps(data, indent=4) + "\n", encoding="utf-8")
            later = time.time() + 5
            os.utime(beats_path, (later, later))
            os.utime(build / "final.mp4", (later, later))  # e.g. the build folder was copied

            result = run_cli(GATE, "--build-dir", str(build), "--require-audio-files")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("SHIPPABLE PASS", result.stdout)

    @requires_sheet_tools
    def test_signing_off_does_not_hide_a_changed_beat(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp, "valid_clip_beats.json")
            beats_path = build / "beats.json"
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            data = load_json(beats_path)
            data["beats"][1]["visual"]["page"] = 9  # picture changed after the sheet
            write_json(beats_path, data)
            result = run_cli(GATE, "--build-dir", str(build))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("out of date versus beats.json", result.stdout)

    @requires_sheet_tools
    def test_line_break_inside_a_spoken_line_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp, "valid_clip_beats.json")
            data = load_json(build / "beats.json")
            data["beats"][1]["spoken"] = "Take a number.\nDoom does not wait."
            write_json(build / "beats.json", data)
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            result = run_cli(GATE, "--build-dir", str(build))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @requires_sheet_tools
    def test_sheet_from_before_the_content_hash_still_checks_the_file_hash(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = self._build_dir(tmp, "valid_clip_beats.json")
            sheet = run_cli(SHEET, "--build-dir", str(build))
            self.assertEqual(sheet.returncode, 0, sheet.stdout + sheet.stderr)
            sidecar_path = build / "sync_qa_sheet.json"
            sidecar = load_json(sidecar_path)
            sidecar.pop("beats_content_sha256")
            write_json(sidecar_path, sidecar)
            self.assertEqual(run_cli(GATE, "--build-dir", str(build)).returncode, 0)
            data = load_json(build / "beats.json")
            data["sync_qa_signed_by"] = "Assembly & QA"
            write_json(build / "beats.json", data)
            result = run_cli(GATE, "--build-dir", str(build))
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("out of date versus beats.json", result.stdout)

    @requires_sheet_tools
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


def write_fake_ffmpeg(bin_dir: Path, filters_listing: str) -> None:
    """Put stand-in ffmpeg and ffprobe scripts in bin_dir that print filters_listing."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    for name in ("ffmpeg", "ffprobe"):
        script = bin_dir / name
        # Only shell builtins: the tests run these with PATH set to bin_dir alone.
        quoted = " ".join("'" + line + "'" for line in filters_listing.splitlines())
        script.write_text(f"#!/bin/sh\nprintf '%s\\n' {quoted}\n", encoding="utf-8")
        script.chmod(0o755)


@unittest.skipIf(os.name == "nt", "stand-in ffmpeg scripts need a POSIX shell")
@requires_sheet_tools
class ContactSheetLayoutTests(unittest.TestCase):
    """Every beat must have its own tile on the sheet, laid out in a grid."""

    TILE_W = 240  # portrait tile width in beat_sync.generate_sync_qa_sheet
    FRAME_H = 426  # portrait frame height inside a tile

    def _sheet(self, build: Path, data: dict) -> tuple[int, int, bytes]:
        write_json(build / "beats.json", data)
        result = run_cli(SHEET, "--build-dir", str(build))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return decode_rgb(build / "sync_qa_sheet.png")

    def test_three_beats_show_three_different_frames_side_by_side(self):
        colors = ["red", "lime", "blue"]
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            make_color_video(build / "final.mp4", colors)
            image = self._sheet(build, timed_beats(3))
            width, height, _raw = image
            self.assertEqual(width, 3 * self.TILE_W)
            self.assertGreater(height, self.FRAME_H)
            for col, channel in enumerate((0, 1, 2)):
                with self.subTest(beat=col + 1):
                    rgb = pixel(image, col * self.TILE_W + self.TILE_W // 2, self.FRAME_H // 2)
                    self.assertGreater(rgb[channel], 150, rgb)
                    for other in {0, 1, 2} - {channel}:
                        self.assertLess(rgb[other], 90, rgb)

    def test_five_beats_wrap_to_a_second_row_without_repeating_the_last_beat(self):
        colors = ["red", "lime", "blue", "yellow", "magenta"]
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            make_color_video(build / "final.mp4", colors, seconds_each=0.6)
            image = self._sheet(build, timed_beats(5, seconds_each=0.6))
            width, height, _raw = image
            self.assertEqual(width, 4 * self.TILE_W)
            self.assertEqual(height % 2, 0)
            row_h = height // 2
            self.assertGreater(row_h, self.FRAME_H)
            fifth = pixel(image, self.TILE_W // 2, row_h + self.FRAME_H // 2)
            self.assertGreater(fifth[0], 150, fifth)  # magenta: red and blue high
            self.assertGreater(fifth[2], 150, fifth)
            self.assertLess(fifth[1], 90, fifth)
            for col in (1, 2, 3):
                with self.subTest(empty_slot=col):
                    rgb = pixel(image, col * self.TILE_W + self.TILE_W // 2, row_h + self.FRAME_H // 2)
                    self.assertEqual(rgb, (0, 0, 0))

    def test_one_beat_sheet_is_one_tile(self):
        with tempfile.TemporaryDirectory() as tmp:
            build = Path(tmp)
            make_color_video(build / "final.mp4", ["red"])
            image = self._sheet(build, timed_beats(1))
            self.assertEqual(image[0], self.TILE_W)
            rgb = pixel(image, self.TILE_W // 2, self.FRAME_H // 2)
            self.assertGreater(rgb[0], 150, rgb)


def decode_gray(path: Path) -> tuple[int, int, bytes]:
    width, height = beat_sync.video_size(path)
    result = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        capture_output=True,
        check=True,
    )
    return width, height, result.stdout


def bright_in(image: tuple[int, int, bytes], x0: int, x1: int, y0: int, y1: int) -> int:
    """Count near-white pixels in the box [x0, x1) x [y0, y1) of a grey image."""
    width, _height, raw = image
    return sum(
        1
        for y in range(y0, y1)
        for value in raw[y * width + x0 : y * width + x1]
        if value > 200
    )


@requires_sheet_tools
class CaptionRenderingTests(unittest.TestCase):
    """The spoken line must be drawn, exactly, in the caption strip under the frame."""

    TRICKY = "What if Doom's DMV ran Thor's license? 100% Doom: the end, [sic]; ok"
    TILE_W, TILE_H = 240, 426

    def _frame(self, folder: Path) -> Path:
        frame = folder / "frame.png"
        result = subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                "-f", "lavfi", "-i", f"color=c=navy:s={self.TILE_W}x{self.TILE_H}",
                "-frames:v", "1", str(frame),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return frame

    def test_apostrophes_and_filter_characters_land_in_the_caption_strip(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            tile = folder / "tile.png"
            beat_sync.render_tile(
                self._frame(folder),
                tile,
                timestamp=1.5,
                spoken=self.TRICKY,
                tile_w=self.TILE_W,
                tile_h=self.TILE_H,
                font=beat_sync.find_font(),
            )
            lines = beat_sync.wrap_caption(self.TRICKY, beat_sync.caption_chars(self.TILE_W))
            self.assertGreaterEqual(len(lines), 3)
            gray = decode_gray(tile)
            self.assertEqual(gray[0], self.TILE_W)
            for index in range(len(lines)):
                top = self.TILE_H + 6 + 20 * index
                with self.subTest(caption_line=index + 1):
                    self.assertGreater(bright_in(gray, 0, self.TILE_W, top, top + 18), 20)
            strip = (self.TILE_H, gray[1])
            # Nothing reaches the tile's right edge.
            self.assertEqual(bright_in(gray, self.TILE_W - 4, self.TILE_W, *strip), 0)
            # The frame below the timestamp is untouched navy: no text drawn over it.
            rgb = decode_rgb(tile)
            navy = pixel(rgb, self.TILE_W // 2, self.TILE_H // 2)
            for y in range(40, self.TILE_H, 7):
                for x in range(0, self.TILE_W, 5):
                    got = pixel(rgb, x, y)
                    self.assertTrue(
                        all(abs(a - b) <= 6 for a, b in zip(got, navy)),
                        f"pixel {x},{y} is {got}, frame is {navy}",
                    )

    def test_sheet_builds_in_a_folder_with_filter_characters_in_its_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            font_dir = root / "fonts, 'odd' [dir]; a:b"
            font_dir.mkdir()
            font = font_dir / "Studio Sans.ttf"
            shutil.copyfile(beat_sync.find_font(), font)
            build = root / "Doom's build, v2: [final]; ok"
            build.mkdir()
            data = load_json(FIXTURES / "valid_comic_beats.json")
            data["beats"][0]["spoken"] = self.TRICKY
            write_json(build / "beats.json", data)
            make_video(build / "final.mp4", seconds=2.0)
            result = subprocess.run(
                [sys.executable, str(SHEET), "--build-dir", str(build)],
                capture_output=True,
                text=True,
                check=False,
                cwd=REPO_ROOT,
                env={**os.environ, beat_sync.FONT_ENV: str(font)},
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((build / "sync_qa_sheet.png").exists())


class SheetToolsTests(unittest.TestCase):
    """The sheet must explain a missing font or drawtext filter in plain words."""

    NO_DRAWTEXT = "Filters:\n .S xstack            N->V       Stack video inputs into custom layout."
    WITH_DRAWTEXT = NO_DRAWTEXT + (
        "\n T. drawtext          V->V       Draw text on top of video frames using libfreetype library."
    )

    def test_font_override_wins(self):
        with tempfile.TemporaryDirectory() as tmp:
            font = Path(tmp) / "Studio Sans.ttf"
            font.write_bytes(b"not really a font")
            with mock.patch.dict(os.environ, {beat_sync.FONT_ENV: str(font)}):
                self.assertEqual(beat_sync.find_font(), font)

    def test_missing_override_font_fails_plainly(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = str(Path(tmp) / "nope.ttf")
            with mock.patch.dict(os.environ, {beat_sync.FONT_ENV: missing}):
                with self.assertRaises(beat_sync.BeatSyncError) as ctx:
                    beat_sync.find_font()
            self.assertIn(beat_sync.FONT_ENV, str(ctx.exception))
            self.assertIn(missing, str(ctx.exception))

    def test_no_font_found_names_the_override(self):
        env = {key: value for key, value in os.environ.items() if key != beat_sync.FONT_ENV}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(
            beat_sync, "FONT_CANDIDATES", (Path("/no/such/font.ttf"),)
        ):
            with self.assertRaises(beat_sync.BeatSyncError) as ctx:
                beat_sync.find_font()
        self.assertIn("No TrueType font found", str(ctx.exception))
        self.assertIn(beat_sync.FONT_ENV, str(ctx.exception))

    def test_macos_fonts_are_candidates(self):
        self.assertIn(
            Path("/System/Library/Fonts/Supplemental/Arial.ttf"), beat_sync.FONT_CANDIDATES
        )

    def test_drawtext_detection_reads_the_filter_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir = Path(tmp) / "bin"
            write_fake_ffmpeg(bin_dir, self.NO_DRAWTEXT)
            with mock.patch.dict(os.environ, {"PATH": str(bin_dir)}):
                self.assertFalse(beat_sync.ffmpeg_has_drawtext())
            write_fake_ffmpeg(bin_dir, self.WITH_DRAWTEXT)
            with mock.patch.dict(os.environ, {"PATH": str(bin_dir)}):
                self.assertTrue(beat_sync.ffmpeg_has_drawtext())

    def test_sheet_without_drawtext_fails_with_a_plain_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bin_dir = root / "bin"
            write_fake_ffmpeg(bin_dir, self.NO_DRAWTEXT)
            build = root / "build"
            build.mkdir()
            write_json(build / "beats.json", load_json(FIXTURES / "valid_comic_beats.json"))
            (build / "final.mp4").write_bytes(b"placeholder")
            result = subprocess.run(
                [sys.executable, str(SHEET), "--build-dir", str(build)],
                capture_output=True,
                text=True,
                check=False,
                cwd=REPO_ROOT,
                env={**os.environ, "PATH": str(bin_dir)},
            )
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 1, output)
            self.assertIn("has no drawtext filter", output)
            self.assertFalse((build / "sync_qa_sheet.png").exists())


def tiny_png(path: Path) -> None:
    """A valid 1x1 grey PNG, built without ffmpeg."""
    header = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    pixels = zlib.compress(b"\x00\x80")
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + beat_sync.png_chunk(b"IHDR", header)
        + beat_sync.png_chunk(b"IDAT", pixels)
        + beat_sync.png_chunk(b"IEND", b"")
    )


class SheetTextTests(unittest.TestCase):
    def test_spoken_lines_round_trip_with_line_breaks_and_accents(self):
        lines = ["Take a number.\nDoom does not wait.", "¿Qué pasaría si Doom ganara?"]
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "sheet.png"
            tiny_png(png)
            beat_sync.embed_png_text(png, beat_sync.PNG_TEXT_KEYWORD, json.dumps(lines))
            self.assertEqual(beat_sync.sheet_spoken_lines(png), lines)

    def test_older_newline_joined_sheets_still_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            png = Path(tmp) / "sheet.png"
            tiny_png(png)
            beat_sync.embed_png_text(png, beat_sync.PNG_TEXT_KEYWORD, "One line.\nTwo line.")
            self.assertEqual(beat_sync.sheet_spoken_lines(png), ["One line.", "Two line."])

    def test_content_hash_ignores_signoff_and_formatting_only(self):
        data = load_json(FIXTURES / "valid_clip_beats.json")
        base = beat_sync.beats_content_sha256(data)
        signed = dict(data, sync_qa_verified=False, sync_qa_signed_by="QA")
        self.assertEqual(beat_sync.beats_content_sha256(signed), base)
        self.assertEqual(
            beat_sync.beats_content_sha256(json.loads(json.dumps(data, indent=7))), base
        )
        changed = json.loads(json.dumps(data))
        changed["beats"][0]["spoken"] = "What if Doctor Doom ran the DMV tonight?"
        self.assertNotEqual(beat_sync.beats_content_sha256(changed), base)


class SchemaFileTests(unittest.TestCase):
    def test_beats_schema_file_parses_and_locks_required_fields(self):
        schema = load_json(REPO_ROOT / "schemas" / "beats.schema.json")
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0.0")
        beat_required = schema["$defs"]["beat"]["required"]
        for field in ("beat_id", "spoken", "tts_audio", "visual"):
            self.assertIn(field, beat_required)

    def test_visual_kind_enum_matches_the_kinds_the_validator_accepts(self):
        schema = load_json(REPO_ROOT / "schemas" / "beats.schema.json")
        enum = set(schema["$defs"]["visual"]["properties"]["kind"]["enum"])
        accepted = beat_sync.CLIP_KINDS | beat_sync.COMIC_KINDS | beat_sync.BLANK_KINDS
        # visual_kind() turns "text-only" into "text_only", so hyphenated spellings
        # are aliases, not separate kinds.
        self.assertEqual(enum, {kind for kind in accepted if "-" not in kind})


if __name__ == "__main__":
    unittest.main()
