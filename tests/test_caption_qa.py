"""Regression tests for the Shorts caption safe-margin QA gate."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "caption_qa.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import caption_qa  # noqa: E402

FFMPEG = shutil.which("ffmpeg")
FAILURE_LINE = "EMPEROR DOOM'S BEYONDER"
BOLD_FONT = caption_qa.find_font()


def run_cli(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def write_ass(path: Path, text: str, margin_l: int = 108, margin_r: int = 108, size: int = 78) -> Path:
    path.write_text(
        "\n".join(
            [
                "[Script Info]",
                "PlayResX: 1080",
                "PlayResY: 1920",
                "",
                "[V4+ Styles]",
                "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
                "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
                "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
                "MarginL, MarginR, MarginV, Encoding",
                f"Style: Default,DejaVu Sans,{size},&H0000FFFF,&H000000FF,&H00000000,"
                f"&H00000000,-1,0,0,0,100,100,0,0,1,6,0,2,{margin_l},{margin_r},80,1",
                "",
                "[Events]",
                "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
                f"Dialogue: 0,0:00:00.00,0:00:02.00,Default,,0,0,0,,{text}",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return path


def write_srt(path: Path, text: str) -> Path:
    path.write_text(
        f"1\n00:00:00,000 --> 00:00:02,000\n{text}\n",
        encoding="utf-8",
    )
    return path


def font_args() -> list[str]:
    args = ["--width", "1080", "--font-size", "78", "--stroke-width", "6"]
    if BOLD_FONT:
        args.extend(["--font", str(BOLD_FONT)])
    return args


def test_unwrapped_emperor_doom_beyonder_fails_caption_qa(tmp_path):
    srt = write_srt(tmp_path / "overflow.srt", FAILURE_LINE)
    measured = caption_qa.measure_line_width(
        FAILURE_LINE, BOLD_FONT, font_size=78, stroke_width=6
    )
    assert measured > caption_qa.MAX_SAFE_TEXT_WIDTH_PX

    result = run_cli(["--srt", str(srt), *font_args(), "--json"])
    report = json.loads(result.stdout)

    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False
    overflow = [item for item in report["failures"] if item["kind"] == "line_overflow"]
    assert overflow, report
    assert overflow[0]["line"] == FAILURE_LINE
    assert overflow[0]["measured_px"] == measured
    assert overflow[0]["max_allowed_px"] == 864
    assert "00:00:00,000" in overflow[0]["timestamp"]


def test_fit_caption_lines_makes_emperor_doom_beyonder_pass(tmp_path):
    lines, font_size = caption_qa.fit_caption_lines(
        FAILURE_LINE,
        font_path=BOLD_FONT,
        max_font_size=78,
        min_font_size=36,
        max_width_px=864,
        max_lines=2,
        stroke_width=6,
    )
    assert 1 <= len(lines) <= 2
    for line in lines:
        width = caption_qa.measure_line_width(
            line, BOLD_FONT, font_size=font_size, stroke_width=6
        )
        assert width <= 864, (line, width, font_size)

    srt = write_srt(tmp_path / "fitted.srt", "\n".join(lines))
    result = run_cli(
        ["--srt", str(srt), "--width", "1080", "--font-size", str(font_size), "--json"]
        + (["--font", str(BOLD_FONT)] if BOLD_FONT else [])
    )
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["failures"] == []


def test_fit_caption_lines_raises_on_unbreakable_token():
    with pytest.raises(ValueError, match="unbreakable token"):
        caption_qa.fit_caption_lines(
            "SUPERCALIFRAGILISTICEXPIALIDOCIOUS",
            font_path=BOLD_FONT,
            max_font_size=76,
            min_font_size=36,
            max_width_px=120,
            max_lines=2,
            stroke_width=6,
        )


def test_ass_margins_below_108_fail(tmp_path):
    ass = write_ass(tmp_path / "tight.ass", "DOOM WINS", margin_l=40, margin_r=40, size=48)
    result = run_cli(["--ass", str(ass), *font_args(), "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1
    kinds = {item["kind"] for item in report["failures"]}
    assert "margin_l" in kinds
    assert "margin_r" in kinds


def test_valid_ass_passes(tmp_path):
    ass = write_ass(
        tmp_path / "ok.ass",
        r"{\b1}EMPEROR DOOM'S\NBEYONDER",
        margin_l=108,
        margin_r=108,
        size=48,
    )
    result = run_cli(["--ass", str(ass), "--width", "1080", "--font-size", "48", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["ass"]["play_res_x"] == 1080


def test_overflowing_srt_fails(tmp_path):
    srt = write_srt(tmp_path / "wide.srt", FAILURE_LINE)
    result = run_cli(["--srt", str(srt), *font_args()])
    assert result.returncode == 1
    assert "FAIL" in result.stdout
    assert FAILURE_LINE in result.stdout
    assert "864" in result.stdout


def test_valid_srt_passes(tmp_path):
    srt = write_srt(tmp_path / "ok.srt", "DOOM WINS")
    result = run_cli(["--srt", str(srt), "--width", "1080", "--font-size", "64", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True


def test_captions_json_overflow_fails(tmp_path):
    path = tmp_path / "captions.json"
    path.write_text(
        json.dumps([{"text": FAILURE_LINE, "startMs": 0, "endMs": 1500}]),
        encoding="utf-8",
    )
    result = run_cli(["--captions-json", str(path), *font_args(), "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1
    assert report["passed"] is False


def _render_caption_video(path: Path, box: str) -> Path:
    assert FFMPEG
    made = subprocess.run(
        [
            FFMPEG,
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=1080x1920:d=1:r=2",
            "-vf",
            box,
            "-c:v",
            "mpeg4",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert made.returncode == 0, made.stderr
    return path


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_edge_clipped_yellow_caption_fails(tmp_path):
    video = _render_caption_video(
        tmp_path / "clipped.mp4",
        "drawbox=x=0:y=1200:w=1080:h=48:color=yellow:t=fill",
    )
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False
    kinds = {item["kind"] for item in report["failures"]}
    assert kinds & {"danger_strip", "clipped_caption_edge"}


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_centered_yellow_caption_passes(tmp_path):
    video = _render_caption_video(
        tmp_path / "safe.mp4",
        "drawbox=x=200:y=1200:w=680:h=48:color=yellow:t=fill",
    )
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["video"]["frames_sampled"] >= 1
