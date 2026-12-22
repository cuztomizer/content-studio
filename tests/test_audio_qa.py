"""End-to-end tests for the audible-audio QA gate (audio_qa.py).

Each test builds a tiny clip with ffmpeg's lavfi sources in pytest's tmp_path
(no media is committed) and runs the gate the way Stations 3 and 4 do:
`audio_qa.py final.mp4 --json audio_qa.json`.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    REPO_ROOT / "skills" / "audio-and-lip-sync" / "studio-audible-audio-qa" / "scripts" / "audio_qa.py"
)
FFMPEG = shutil.which("ffmpeg")
sys.path.insert(0, str(SCRIPT.parent))

import audio_qa  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (FFMPEG and shutil.which("ffprobe")), reason="ffmpeg and ffprobe are not installed"
)

# A 10 s picture, kept small so the clips build in a fraction of a second.
PICTURE = "color=c=black:s=128x72:r=30:d=10"
# A steady 1 kHz tone at about -14 LUFS (true peak about -14 dBTP), so the
# loudness and silence checks pass and only the timing decides the result.
TONE_FILTER = "volume=4dB,pan=stereo|c0=c0|c1=c0"


def make_clip(path, audio_seconds=None, audio_delay=0, extra_args=()):
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", PICTURE]
    if audio_seconds is not None:
        if audio_delay:
            cmd += ["-itsoffset", str(audio_delay)]
        cmd += [
            "-f", "lavfi", "-i", f"sine=frequency=1000:sample_rate=48000:duration={audio_seconds}",
            "-af", TONE_FILTER, "-c:a", "aac", "-b:a", "128k",
        ]
    cmd += ["-c:v", "mpeg4", *extra_args, str(path)]
    made = subprocess.run(cmd, capture_output=True, text=True, check=False)
    assert made.returncode == 0, made.stderr
    return path


def run_gate(media, report_path):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(media), "--json", str(report_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None
    return result, report


def failures(report):
    return "\n".join(report["failures"])


def test_audio_as_long_as_the_picture_passes(tmp_path):
    result, report = run_gate(make_clip(tmp_path / "good.mp4", audio_seconds=10), tmp_path / "qa.json")

    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["failures"] == []


def test_audio_one_and_a_half_seconds_short_fails(tmp_path):
    # 8.5 s of audio under a 10 s picture: the last 1.5 s has no sound at all.
    result, report = run_gate(make_clip(tmp_path / "short.mp4", audio_seconds=8.5), tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["passed"] is False
    assert "AUDIO SHORTER THAN PICTURE" in failures(report)
    assert report["checks"]["audio_covers_picture"] is False
    assert report["video_duration_s"] == pytest.approx(10.0, abs=0.05)
    assert report["audio_decoded_s"] == pytest.approx(8.5, abs=0.05)


@pytest.mark.parametrize(
    "audio_seconds", [7, 10], ids=["audio-ends-with-picture", "audio-runs-past-picture"]
)
def test_audio_starting_three_seconds_late_fails(tmp_path, audio_seconds):
    # The first 3 s of the picture have no audio. With 10 s of audio the
    # track is as long as the picture, so only the start time shows the gap.
    clip = make_clip(tmp_path / "late.mp4", audio_seconds=audio_seconds, audio_delay=3)
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert "AUDIO STARTS LATE" in failures(report)
    assert report["audio_start_offset_s"] == pytest.approx(3.0, abs=0.05)


def test_file_cut_off_mid_stream_fails(tmp_path):
    # +faststart puts the header first, so a copy that stops part way still
    # claims 10 s; only about 4 s of audio can be decoded from it.
    whole = make_clip(
        tmp_path / "whole.mp4", audio_seconds=10, extra_args=("-movflags", "+faststart")
    )
    data = whole.read_bytes()
    cut = tmp_path / "cut.mp4"
    cut.write_bytes(data[: len(data) * 4 // 10])

    result, report = run_gate(cut, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert "AUDIO SHORTER THAN PICTURE" in failures(report)


def test_video_without_audio_stream_fails(tmp_path):
    result, report = run_gate(make_clip(tmp_path / "mute.mp4"), tmp_path / "qa.json")

    assert result.returncode == 1
    assert report["checks"]["audio_stream_present"] is False
    assert "NO AUDIO STREAM" in failures(report)


def test_audio_longer_than_the_picture_passes_with_a_warning(tmp_path):
    # No part of the picture is silent, so the gate passes. The extra 1.5 s
    # plays after the last frame, which can mean the picture was cut short,
    # so the report says so without failing.
    result, report = run_gate(make_clip(tmp_path / "long.mp4", audio_seconds=11.5), tmp_path / "qa.json")

    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["audio_covers_picture"] is True
    assert any("AUDIO LONGER THAN PICTURE" in warning for warning in report["warnings"])


def test_gate_fails_when_audio_samples_cannot_be_counted(monkeypatch):
    # An old ffmpeg or a changed log format must not turn into a silent PASS.
    monkeypatch.setattr(
        audio_qa, "run", lambda cmd: subprocess.CompletedProcess(cmd, 1, "", "Option not found")
    )
    report = {"checks": {}, "failures": [], "warnings": []}
    audio = {"start_time": "0.000000", "sample_rate": "48000"}
    video = {"start_time": "0.000000", "duration": "10.000000"}

    audio_qa.check_coverage(report, "final.mp4", audio, video, 10.0)

    assert report["checks"]["audio_covers_picture"] is False
    assert "COULD NOT COUNT AUDIO SAMPLES" in failures(report)


def test_unreadable_file_replaces_an_old_pass_report_with_a_failure(tmp_path):
    report_path = tmp_path / "qa.json"
    report_path.write_text(json.dumps({"passed": True}), encoding="utf-8")
    junk = tmp_path / "junk.mp4"
    junk.write_bytes(b"not a video file\n")

    result, report = run_gate(junk, report_path)

    assert result.returncode == 1
    assert report["passed"] is False
    assert "ffprobe" in report["error"]
