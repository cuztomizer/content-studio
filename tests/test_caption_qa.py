"""Regression tests for the Shorts caption safe-margin QA gate."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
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


def write_ass(
    path: Path,
    text: str,
    margin_l: int = 90,
    margin_r: int = 90,
    size: int = 76,
    scale_x: int = 100,
    outline: int = 6,
    fontname: str = "DejaVu Sans",
    dialogue: bool = True,
    wrap_style: int | None = None,
) -> Path:
    lines = [
        "[Script Info]",
        "PlayResX: 1080",
        "PlayResY: 1920",
        *([f"WrapStyle: {wrap_style}"] if wrap_style is not None else []),
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{fontname},{size},&H0000FFFF,&H000000FF,&H00000000,"
        f"&H00000000,-1,0,0,0,{scale_x},100,0,0,1,{outline},0,2,{margin_l},{margin_r},80,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    if dialogue:
        lines.append(f"Dialogue: 0,0:00:00.00,0:00:02.00,Default,,0,0,0,,{text}")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")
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
    assert overflow[0]["max_allowed_px"] == 900
    assert "00:00:00,000" in overflow[0]["timestamp"]


def test_fit_caption_lines_makes_emperor_doom_beyonder_pass(tmp_path):
    lines, font_size = caption_qa.fit_caption_lines(
        FAILURE_LINE,
        font_path=BOLD_FONT,
        max_font_size=78,
        min_font_size=36,
        max_width_px=900,
        max_lines=2,
        stroke_width=6,
    )
    assert 1 <= len(lines) <= 2
    for line in lines:
        width = caption_qa.measure_line_width(
            line, BOLD_FONT, font_size=font_size, stroke_width=6
        )
        assert width <= 900, (line, width, font_size)

    srt = write_srt(tmp_path / "fitted.srt", "\n".join(lines))
    result = run_cli(
        ["--srt", str(srt), "--width", "1080", "--font-size", str(font_size), "--json"]
        + (["--font", str(BOLD_FONT)] if BOLD_FONT else [])
    )
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["failures"] == []


def test_fit_caption_lines_keeps_short_phrase_on_one_line():
    lines, font_size = caption_qa.fit_caption_lines(
        "¿Qué Pasaría?",
        font_path=BOLD_FONT,
        max_font_size=76,
        min_font_size=36,
        max_width_px=900,
        max_lines=2,
        stroke_width=6,
    )
    assert lines == ["¿Qué Pasaría?"]
    assert font_size == 76


def test_fit_caption_lines_raises_on_missing_font():
    with pytest.raises(FileNotFoundError):
        caption_qa.fit_caption_lines(
            "DOOM WINS",
            font_path="/no/such/caption-font.ttf",
        )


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


def test_ass_margins_below_90_fail(tmp_path):
    ass = write_ass(tmp_path / "tight.ass", "DOOM WINS", margin_l=40, margin_r=40, size=48)
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1
    kinds = {item["kind"] for item in report["failures"]}
    assert "margin_l" in kinds
    assert "margin_r" in kinds


def test_valid_ass_passes(tmp_path):
    ass = write_ass(
        tmp_path / "ok.ass",
        r"{\b1}EMPEROR DOOM'S\NBEYONDER",
        margin_l=90,
        margin_r=90,
        size=48,
    )
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["ass"]["play_res_x"] == 1080
    assert report["side_margin_px"] == 90
    assert report["max_safe_text_width_px"] == 900


def test_min_margin_px_108_tightens_safe_width(tmp_path):
    srt = write_srt(tmp_path / "ok.srt", "DOOM WINS")
    result = run_cli(
        ["--srt", str(srt), "--width", "1080", "--min-margin-px", "108", "--json"]
    )
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["side_margin_px"] == 108
    assert report["max_safe_text_width_px"] == 864


@pytest.mark.parametrize(
    "text, extra",
    [
        (r"{\fs220}DOOM WINS", {}),
        (r"{\fscx300}DOOM WINS", {}),
        ("DOOM WINS", {"scale_x": 220}),
        (r"{\t(0,200,\fscx250)}DOOM WINS", {}),
    ],
)
def test_ass_scale_and_size_overrides_fail(tmp_path, text, extra):
    ass = write_ass(tmp_path / "scaled.ass", text, size=76, wrap_style=2, **extra)
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    assert any(item["kind"] == "line_overflow" for item in report["failures"]), report


@pytest.mark.parametrize(
    "text",
    [r"{\fscx61}MULTIVERSE", r"{\fscx51}BATTLEWORLD"],
)
def test_ass_per_word_shrink_overrides_pass(tmp_path, text):
    ass = write_ass(tmp_path / "shrink.ass", text, size=76)
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True


def test_ass_pop_in_transform_tags_parse_cleanly(tmp_path):
    ass = write_ass(
        tmp_path / "pop.ass",
        r"{\t(0,80,\fscx108\fscy108)}DOOM WINS",
        size=76,
    )
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert not any(item["kind"] == "uninterpretable_override" for item in report["failures"])


def test_ass_transform_peak_is_not_overwritten_by_earlier_fscx(tmp_path):
    ass = write_ass(
        tmp_path / "peak.ass",
        r"{\fscx100\t(0,100,\fscx250)}DOOM WINS",
        size=76,
        wrap_style=2,
    )
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    overflow = [item for item in report["failures"] if item["kind"] == "line_overflow"]
    assert overflow, report
    assert overflow[0]["measured_px"] > 900


@pytest.mark.parametrize(
    "fontname, family, weight, slant, pattern",
    [
        (
            "Poppins Black Italic",
            "Poppins",
            "black",
            "italic",
            "Poppins:weight=black:slant=italic",
        ),
        (
            "Montserrat ExtraBold",
            "Montserrat",
            "extrabold",
            None,
            "Montserrat:weight=extrabold:slant=roman",
        ),
    ],
)
def test_ass_fontname_pattern_parsing(fontname, family, weight, slant, pattern):
    parsed = caption_qa.parse_ass_fontname(fontname)
    assert parsed["family"] == family
    assert parsed["weight"] == weight
    assert parsed["slant"] == slant
    assert caption_qa.fontconfig_pattern(fontname) == pattern
    _path, note = caption_qa.resolve_ass_font(fontname)
    if note:
        assert "unavailable" in note
    if fontname == "Montserrat ExtraBold":
        assert caption_qa.fontconfig_pattern(fontname).endswith("slant=roman")
        assert "italic" not in caption_qa.fontconfig_pattern(fontname)


@pytest.mark.skipif(not caption_qa.ffmpeg_ass_available(), reason="ffmpeg ass filter is not available")
@pytest.mark.parametrize(
    "text, wrap_style, expect_pass",
    [
        (r"{\t(0,80,\fscx108\fscy108)}DOOM WINS", None, True),
        (r"{\fscx61}MULTIVERSE", None, True),
        (r"{\fscx100\t(0,100,\fscx250)}DOOM WINS", 2, False),
        ("EMPEROR DOOM'S BEYONDER", 2, False),
    ],
)
def test_libass_blank_canvas_ass_bounds(tmp_path, text, wrap_style, expect_pass):
    ass = write_ass(tmp_path / "libass.ass", text, size=76, wrap_style=wrap_style)
    result = run_cli(["--ass", str(ass), "--width", "1080", "--ass-engine", "libass", "--json"])
    report = json.loads(result.stdout)
    assert report["checks"]["ass"]["ass_engine"] == "libass"
    if expect_pass:
        assert result.returncode == 0, result.stdout + result.stderr
        assert report["passed"] is True
    else:
        assert result.returncode == 1, result.stdout + result.stderr
        overflow = [item for item in report["failures"] if item["kind"] == "line_overflow"]
        assert overflow, report
        assert "min_x" in overflow[0] and "max_x" in overflow[0]


def test_gray_bbox_reads_thresholded_extents():
    width, height = 32, 8
    frame = bytearray(width * height)
    frame[3 * width + 4] = 9
    frame[5 * width + 27] = 200
    frame[5 * width + 3] = 8
    assert caption_qa.gray_bbox(bytes(frame), width, height) == (4, 3, 27, 5)
    assert caption_qa.gray_bbox(bytes(width * height), width, height) is None


def test_ass_uninterpretable_scale_fails_closed(tmp_path):
    ass = write_ass(tmp_path / "bad.ass", r"{\fscxwide}DOOM WINS", size=48)
    result = run_cli(["--ass", str(ass), "--width", "1080", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1
    assert any(item["kind"] == "uninterpretable_override" for item in report["failures"])


def test_overflowing_srt_fails(tmp_path):
    srt = write_srt(tmp_path / "wide.srt", FAILURE_LINE)
    result = run_cli(["--srt", str(srt), *font_args()])
    assert result.returncode == 1
    assert "FAIL" in result.stdout
    assert FAILURE_LINE in result.stdout
    assert "900" in result.stdout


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


@pytest.mark.parametrize(
    "writer",
    ["empty_srt", "srt_no_timestamps", "json_empty_list", "json_empty_captions", "ass_no_dialogue"],
)
def test_empty_sidecars_fail_by_default(tmp_path, writer):
    if writer == "empty_srt":
        path = tmp_path / "empty.srt"
        path.write_text("", encoding="utf-8")
        args = ["--srt", str(path), "--json"]
    elif writer == "srt_no_timestamps":
        path = tmp_path / "nostamp.srt"
        path.write_text("1\nDOOM WINS\n", encoding="utf-8")
        args = ["--srt", str(path), "--json"]
    elif writer == "json_empty_list":
        path = tmp_path / "empty.json"
        path.write_text("[]", encoding="utf-8")
        args = ["--captions-json", str(path), "--json"]
    elif writer == "json_empty_captions":
        path = tmp_path / "empty_obj.json"
        path.write_text(json.dumps({"captions": []}), encoding="utf-8")
        args = ["--captions-json", str(path), "--json"]
    else:
        path = write_ass(tmp_path / "empty.ass", "", dialogue=False)
        args = ["--ass", str(path), "--json"]

    failed = run_cli(args)
    report = json.loads(failed.stdout)
    assert failed.returncode == 1, failed.stdout + failed.stderr
    assert any(item["kind"] == "empty_captions" for item in report["failures"])

    allowed = run_cli(args + ["--allow-empty-captions"])
    allowed_report = json.loads(allowed.stdout)
    assert allowed.returncode == 0, allowed.stdout + allowed.stderr
    assert allowed_report["passed"] is True


def _render_video(path: Path, vf: str) -> Path:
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
            vf,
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


def _drawtext(text: str, x: str, color: str = "yellow", y: str = "1200", size: int = 72) -> str:
    assert BOLD_FONT
    return (
        f"drawtext=fontfile={BOLD_FONT}:text='{text}':fontsize={size}:"
        f"fontcolor={color}:borderw=6:bordercolor=black:x={x}:y={y}"
    )


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_edge_clipped_stroked_caption_fails(tmp_path):
    video = _render_video(tmp_path / "clipped.mp4", _drawtext("EMPEROR DOOM", "0"))
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False
    kinds = {item["kind"] for item in report["failures"]}
    assert kinds & {"danger_strip", "clipped_caption_edge"}


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_centered_stroked_caption_passes(tmp_path):
    video = _render_video(
        tmp_path / "safe.mp4", _drawtext("DOOM", "(w-text_w)/2")
    )
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["video"]["frames_sampled"] >= 1


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
@pytest.mark.parametrize(
    "name, vf",
    [
        (
            "comic_panel",
            "drawbox=x=0:y=960:w=1080:h=700:color=0x2244AA:t=fill,"
            "drawbox=x=0:y=1200:w=1080:h=80:color=yellow:t=fill",
        ),
        (
            "speech_bubble",
            "drawbox=x=0:y=1100:w=1080:h=180:color=white:t=fill",
        ),
        (
            "yellow_explosion",
            "drawbox=x=0:y=1000:w=520:h=420:color=yellow:t=fill,"
            "drawbox=x=560:y=1040:w=520:h=400:color=0xFFCC00:t=fill",
        ),
        (
            "unstroked_yellow_bar",
            "drawbox=x=0:y=1200:w=1080:h=48:color=yellow:t=fill",
        ),
    ],
)
def test_video_unstroked_artwork_extending_to_edges_passes(tmp_path, name, vf):
    video = _render_video(tmp_path / f"{name}.mp4", vf)
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_busy_comic_panel_with_centered_caption_passes(tmp_path):
    vf = ",".join(
        [
            "drawbox=x=0:y=960:w=1080:h=860:color=0x2244AA:t=fill",
            "drawbox=x=0:y=1040:w=80:h=70:color=yellow:t=fill",
            "drawbox=x=1000:y=1040:w=80:h=70:color=white:t=fill",
            _drawtext("HI", "8", size=14, y="1050"),
            _drawtext("OK", "1010", size=14, y="1050"),
            _drawtext("DOOM WINS", "294", y="1200"),
        ]
    )
    video = _render_video(tmp_path / "busy.mp4", vf)
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True


@pytest.mark.skipif(
    not caption_qa.ffmpeg_ass_available(), reason="ffmpeg ass filter is not available"
)
def test_video_libass_fscx300_doom_wins_fails_standalone(tmp_path):
    ass = write_ass(
        tmp_path / "fscx300.ass",
        r"{\fscx300}DOOM WINS",
        size=76,
        wrap_style=2,
    )
    video = tmp_path / "fscx300.mp4"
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
            f"ass={ass}",
            "-c:v",
            "mpeg4",
            str(video),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert made.returncode == 0, made.stderr
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_centered_sinister_with_right_comic_art_passes(tmp_path):
    # Centered SINISTER stays inside the margins. Stroked art on the same row
    # reaches the right edge, matching the Comics Lane join at x=240..1072.
    vf = ",".join(
        [
            _drawtext("SINISTER", "240", y="1200"),
            _drawtext("MMMM", "860", y="1200"),
        ]
    )
    video = _render_video(tmp_path / "sinister_art.mp4", vf)
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True


@pytest.mark.skipif(not caption_qa.ffmpeg_ass_available(), reason="ffmpeg ass filter is not available")
def test_libass_200_cues_finish_under_fifteen_seconds(tmp_path):
    ass = tmp_path / "many.ass"
    lines = [
        "[Script Info]",
        "PlayResX: 1080",
        "PlayResY: 1920",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, "
        "ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding",
        "Style: Default,DejaVu Sans,76,&H0000FFFF,&H000000FF,&H00000000,"
        "&H00000000,-1,0,0,0,100,100,0,0,1,6,0,2,90,90,80,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for index in range(200):
        start = index * 0.2
        end = start + 0.18
        lines.append(
            f"Dialogue: 0,{caption_qa._seconds_to_ass_time(start)},"
            f"{caption_qa._seconds_to_ass_time(end)},Default,,0,0,0,,DOOM WINS"
        )
    ass.write_text("\n".join(lines) + "\n", encoding="utf-8")
    started = time.perf_counter()
    result = run_cli(["--ass", str(ass), "--width", "1080", "--ass-engine", "auto", "--json"])
    elapsed = time.perf_counter() - started
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["ass"]["events_checked"] == 200
    assert elapsed < 15.0, f"200-cue libass check took {elapsed:.2f}s"


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_bottom_clipped_caption_fails_by_default(tmp_path):
    video = _render_video(
        tmp_path / "bottom.mp4",
        _drawtext("EMPEROR DOOM BEYONDER", "0", y="1775"),
    )
    result = run_cli(["--video", str(video), "--sample-fps", "2", "--json"])
    report = json.loads(result.stdout)
    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False
    assert report["checks"]["video"]["band_y"] == [0.50, 0.96]


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg is not installed")
def test_video_with_srt_samples_only_caption_windows(tmp_path):
    video = _render_video(tmp_path / "clip.mp4", _drawtext("DOOM", "(w-text_w)/2"))
    srt = write_srt(tmp_path / "late.srt", "DOOM WINS")
    # Cue covers the whole 1 s clip, so sampling still inspects frames.
    result = run_cli(
        ["--srt", str(srt), "--video", str(video), "--sample-fps", "2", "--json"]
    )
    report = json.loads(result.stdout)
    assert result.returncode == 0, result.stdout + result.stderr
    assert report["checks"]["video"]["caption_windows"]
    assert report["checks"]["video"]["frames_inspected"] >= 1
