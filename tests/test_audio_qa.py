"""End-to-end tests for the audible-audio QA gate (audio_qa.py).

Each test builds a tiny clip with ffmpeg's lavfi sources in pytest's tmp_path
(no media is committed) and runs the gate the way Stations 3 and 4 do:
`audio_qa.py final.mp4 --json audio_qa.json`.
"""
import json
import os
import shlex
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

# A black picture, kept small so the clips build in a fraction of a second.
PICTURE = "color=c=black:s=128x72:r=30:d={seconds}"
# A steady 1 kHz tone at about -14 LUFS (true peak about -14 dBTP), so the
# loudness and silence checks pass and only the timing decides the result.
TONE_FILTER = "volume=4dB,pan=stereo|c0=c0|c1=c0"
# The same tone as a single channel, raised 3 dB to stay near -14 LUFS.
MONO_TONE_FILTER = "volume=7dB"


def make_clip(path, audio_seconds=None, audio_delay=0, picture_seconds=10, picture_delay=0,
              extra_args=(), to_pipe=False, sample_rate=48000, mono=False):
    cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-y"]
    if picture_delay:
        cmd += ["-itsoffset", str(picture_delay)]
    cmd += ["-f", "lavfi", "-i", PICTURE.format(seconds=picture_seconds)]
    if audio_seconds is not None:
        if audio_delay:
            cmd += ["-itsoffset", str(audio_delay)]
        cmd += [
            "-f", "lavfi", "-i",
            f"sine=frequency=1000:sample_rate={sample_rate}:duration={audio_seconds}",
            "-af", MONO_TONE_FILTER if mono else TONE_FILTER, "-c:a", "aac", "-b:a", "128k",
        ]
    cmd += ["-c:v", "mpeg4", *extra_args]
    if to_pipe:
        # A muxer writing to a pipe cannot go back to fill in the durations.
        with open(path, "wb") as out:
            made = subprocess.run(cmd + ["pipe:1"], stdout=out, stderr=subprocess.PIPE, text=True,
                                  check=False)
    else:
        made = subprocess.run(cmd + [str(path)], capture_output=True, text=True, check=False)
    assert made.returncode == 0, made.stderr
    return path


def join_clips(path, *clips):
    # The studio's stream-copy join (ffmpeg/SKILL.md, media-use operations.md).
    listing = path.with_suffix(".txt")
    listing.write_text("".join(f"file '{clip}'\n" for clip in clips), encoding="utf-8")
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", str(listing), "-c", "copy", str(path)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr
    return path


def make_mkv(path, picture_seconds, audio_tracks, cue=None):
    """An MKV with a picture, one tone track per length in audio_tracks and,
    when cue is given ("00:00:14,000 --> 00:00:15,000"), one subtitle line."""
    inputs = ["-f", "lavfi", "-i", PICTURE.format(seconds=picture_seconds)]
    maps = ["-map", "0:v"]
    for n, seconds in enumerate(audio_tracks, start=1):
        inputs += ["-f", "lavfi", "-i", f"sine=frequency=1000:sample_rate=48000:duration={seconds}"]
        maps += ["-map", f"{n}:a"]
    codecs = ["-filter:a", TONE_FILTER, "-c:a", "aac", "-b:a", "128k", "-c:v", "mpeg4"]
    if cue:
        subtitles = path.with_suffix(".srt")
        subtitles.write_text(f"1\n{cue}\nA line after the last frame\n", encoding="utf-8")
        inputs += ["-i", str(subtitles)]
        maps += ["-map", f"{len(audio_tracks) + 1}:s"]
        codecs += ["-c:s", "srt"]
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", *inputs, *maps, *codecs, str(path)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr
    return path


def run_gate(media, report_path, env=None, extra_args=()):
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(media), "--json", str(report_path), *extra_args],
        capture_output=True,
        text=True,
        check=False,
        env=env,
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
    assert report["audio_under_picture_s"] == pytest.approx(8.5, abs=0.05)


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


@pytest.mark.parametrize(
    "movflags, failure",
    [("+faststart", "AUDIO SHORTER THAN PICTURE"), (None, "COULD NOT READ THE FILE")],
    ids=["header-first", "header-last"],
)
def test_file_cut_off_mid_stream_fails(tmp_path, movflags, failure):
    # +faststart puts the header first, so a copy that stops part way still
    # claims 10 s; only about 4 s of audio can be decoded from it. With the
    # header last (the default), the cut loses the header and ffprobe cannot
    # read the file. Either way a cut MP4 fails, as SKILL.md check 6 says.
    extra_args = ("-movflags", movflags) if movflags else ()
    whole = make_clip(tmp_path / "whole.mp4", audio_seconds=10, extra_args=extra_args)
    data = whole.read_bytes()
    cut = tmp_path / "cut.mp4"
    cut.write_bytes(data[: len(data) * 4 // 10])

    result, report = run_gate(cut, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert failure in failures(report)


def test_video_without_audio_stream_fails(tmp_path):
    result, report = run_gate(make_clip(tmp_path / "mute.mp4"), tmp_path / "qa.json")

    assert result.returncode == 1
    assert report["checks"]["audio_stream_present"] is False
    assert "NO AUDIO STREAM" in failures(report)


@pytest.mark.parametrize(
    "name, warns", [("long.mp4", True), ("long.mov", True), ("long.mkv", False)]
)
def test_audio_longer_than_the_picture_fails_duration_match(tmp_path, name, warns):
    # Coverage still passes: every picture frame has audio under it. The extra
    # 1.5 s is a duration mismatch, so the hard 0.15 s gate fails the file.
    # MP4/MOV still warn that audio is longer than the picture. MKV gives no
    # recorded audio length, so it gets no warning.
    result, report = run_gate(make_clip(tmp_path / name, audio_seconds=11.5), tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout + result.stderr
    assert report["passed"] is False
    assert report["checks"]["audio_covers_picture"] is True
    assert report["checks"]["duration_match"] is False
    assert "VIDEO/AUDIO DURATION MISMATCH" in failures(report)
    assert report["video_duration_s"] == pytest.approx(10.0, abs=0.05)
    assert any("AUDIO LONGER THAN PICTURE" in warning for warning in report["warnings"]) is warns


def test_gate_fails_when_audio_samples_cannot_be_counted(monkeypatch):
    # An old ffmpeg or a changed log format must not turn into a silent PASS.
    monkeypatch.setattr(
        audio_qa, "run", lambda cmd: subprocess.CompletedProcess(cmd, 1, "", "Option not found")
    )
    report = {"checks": {}, "failures": [], "warnings": []}
    audio = {"start_time": "0.000000", "sample_rate": "48000"}
    video = {"start_time": "0.000000", "duration": "10.000000"}

    audio_qa.check_coverage(report, "final.mp4", audio, video)

    assert report["checks"]["audio_covers_picture"] is False
    assert "COULD NOT COUNT AUDIO SAMPLES" in failures(report)


@pytest.mark.parametrize("picture_delay", [1, 3])
def test_picture_starting_after_the_audio_fails(tmp_path, picture_delay):
    # Audio at 0-10 s under a picture at 1-11 s or 3-13 s. The track is as
    # long as the picture, but the picture's last 1 or 3 s have no audio.
    clip = make_clip(tmp_path / "late_picture.mp4", audio_seconds=10, picture_delay=picture_delay)
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert "AUDIO SHORTER THAN PICTURE" in failures(report)
    assert report["checks"]["audio_covers_picture"] is False
    assert report["audio_under_picture_s"] == pytest.approx(10 - picture_delay, abs=0.05)


def test_gap_hidden_by_audio_running_past_the_picture_fails(tmp_path):
    # Clip A is 5 s of picture over 2 s of audio, clip B 5 s of picture over
    # 8 s of audio. Joined, the track adds up to the picture's 10 s, but
    # 2-5 s has no audio and the last 3 s play after the last frame.
    first = make_clip(tmp_path / "a.mp4", audio_seconds=2, picture_seconds=5)
    second = make_clip(tmp_path / "b.mp4", audio_seconds=8, picture_seconds=5)
    joined = join_clips(tmp_path / "joined.mp4", first, second)

    result, report = run_gate(joined, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert "AUDIO SHORTER THAN PICTURE" in failures(report)
    assert report["audio_under_picture_s"] == pytest.approx(7.0, abs=0.1)


@pytest.mark.parametrize("audio_seconds, passed", [(5, False), (10, True)], ids=["short", "full"])
def test_file_without_any_duration_is_measured_from_its_frames(tmp_path, audio_seconds, passed):
    # An MKV written to a pipe gives no duration for the file or its
    # streams, so the picture's length comes from its frame times.
    clip = make_clip(tmp_path / "piped.mkv", audio_seconds=audio_seconds,
                     extra_args=("-f", "matroska"), to_pipe=True)
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert report["video_duration_s"] == pytest.approx(10.0, abs=0.05)
    assert report["passed"] is passed, report["failures"]
    assert result.returncode == (0 if passed else 1)
    if not passed:
        assert "AUDIO SHORTER THAN PICTURE" in failures(report)


@pytest.mark.parametrize(
    "name, picture_seconds, picture_delay, audio_seconds, extra_args",
    [
        # MKV gives no stream durations, only the file's.
        ("good.mkv", 10, 0, 10, ()),
        # MPEG-TS starts its clock near 1.4 s, not 0.
        ("good.ts", 10, 0, 10, ("-f", "mpegts")),
        # Audio at 0-11 s covers a picture at 1-10 s. The MKV file lasts
        # 11 s, which must not be read as 11 s of picture starting at 1 s.
        # Duration match still fails: 9 s of picture vs 11 s of audio.
        ("covered.mkv", 9, 1, 11, ()),
    ],
    ids=["mkv", "mpegts", "mkv-picture-inside-audio"],
)
def test_covered_picture_passes_in_other_containers(
    tmp_path, name, picture_seconds, picture_delay, audio_seconds, extra_args
):
    clip = make_clip(tmp_path / name, audio_seconds=audio_seconds, picture_seconds=picture_seconds,
                     picture_delay=picture_delay, extra_args=extra_args)
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert report["checks"]["audio_covers_picture"] is True
    if name == "covered.mkv":
        assert result.returncode == 1, report["failures"]
        assert "VIDEO/AUDIO DURATION MISMATCH" in failures(report)
        return
    assert result.returncode == 0, report["failures"]


def test_gate_fails_closed_when_the_picture_length_cannot_be_read(monkeypatch):
    # No duration for the video stream, and no frame times either.
    monkeypatch.setattr(audio_qa, "run", lambda cmd: subprocess.CompletedProcess(cmd, 0, "", ""))
    report = {"checks": {}, "failures": [], "warnings": []}
    audio = {"start_time": "0.000000", "sample_rate": "48000"}
    video = {"index": 0, "start_time": "0.000000"}

    audio_qa.check_coverage(report, "final.mkv", audio, video)

    assert report["checks"]["audio_covers_picture"] is False
    assert "COULD NOT READ THE PICTURE LENGTH" in failures(report)


def test_gate_that_stops_part_way_leaves_a_failing_report(tmp_path):
    # With ffprobe but no ffmpeg on PATH the gate stops at its first ffmpeg
    # call. The report must not keep an older PASS that preflight accepts.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    (bin_dir / "ffprobe").symlink_to(shutil.which("ffprobe"))
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    report_path = tmp_path / "qa.json"
    report_path.write_text(json.dumps({"passed": True}), encoding="utf-8")

    result, report = run_gate(clip, report_path, env={**os.environ, "PATH": str(bin_dir)})

    assert result.returncode != 0
    assert report["passed"] is False


def test_unreadable_file_replaces_an_old_pass_report_with_a_failure(tmp_path):
    report_path = tmp_path / "qa.json"
    report_path.write_text(json.dumps({"passed": True}), encoding="utf-8")
    junk = tmp_path / "junk.mp4"
    junk.write_bytes(b"not a video file\n")

    result, report = run_gate(junk, report_path)

    assert result.returncode == 1
    assert report["passed"] is False
    assert "ffprobe" in report["error"]


@pytest.mark.parametrize(
    "first, second, passed",
    [
        # 1 s of 8 kHz audio under the first 5 s of picture, then 5 s of
        # 48 kHz audio under the next 5 s: 4 s of the picture have no audio.
        ({"audio_seconds": 1, "sample_rate": 8000}, {"audio_seconds": 5}, False),
        # 48 kHz stereo, then 44.1 kHz mono: audio under the whole picture.
        ({"audio_seconds": 5}, {"audio_seconds": 5, "sample_rate": 44100, "mono": True}, True),
    ],
    ids=["gap-after-an-8-khz-part", "48-khz-stereo-then-44-khz-mono"],
)
def test_join_whose_audio_format_changes_is_counted_in_full(tmp_path, first, second, passed):
    # MPEG-TS parts joined byte for byte (cat a.ts b.ts) keep their own audio
    # format, so ffmpeg starts a new filter graph at the join and astats
    # prints one count per graph. Every count must add up, in one unit.
    part_a = make_clip(tmp_path / "a.ts", picture_seconds=5, extra_args=("-f", "mpegts"), **first)
    part_b = make_clip(tmp_path / "b.ts", picture_seconds=5,
                       extra_args=("-f", "mpegts", "-output_ts_offset", "5"), **second)
    joined = tmp_path / "joined.ts"
    joined.write_bytes(part_a.read_bytes() + part_b.read_bytes())

    result, report = run_gate(joined, tmp_path / "qa.json")

    assert report["video_duration_s"] == pytest.approx(10.0, abs=0.2)
    assert report["passed"] is passed, report["failures"]
    assert result.returncode == (0 if passed else 1)
    if passed:
        assert report["audio_under_picture_s"] == pytest.approx(10.0, abs=0.2)
    else:
        assert "AUDIO SHORTER THAN PICTURE" in failures(report)
        assert report["video_duration_s"] - report["audio_under_picture_s"] > 3


@pytest.mark.parametrize(
    "picture_seconds, audio_tracks, cue",
    [
        (10, [10], "00:00:14,000 --> 00:00:15,000"),
        (10, [10, 12], None),
        (10, [9.6, 12], None),
        (6, [10], None),
    ],
    ids=[
        "subtitle-after-the-picture",
        "second-longer-audio-track",
        "first-track-0.4-s-short",
        "picture-shorter-than-the-audio",
    ],
)
def test_matroska_picture_length_comes_from_the_picture(tmp_path, picture_seconds, audio_tracks,
                                                        cue):
    # MKV gives no stream durations, and the file lasts as long as its longest
    # stream. A subtitle, a second audio track or the audio itself running past
    # the last frame must not stretch the picture.
    clip = make_mkv(tmp_path / "final.mkv", picture_seconds, audio_tracks, cue)

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert report["video_duration_s"] == pytest.approx(picture_seconds, abs=0.05)
    if len(audio_tracks) == 1 and audio_tracks[0] == picture_seconds:
        assert result.returncode == 0, report["failures"]
        assert report["checks"]["audio_covers_picture"] is True
        return
    assert result.returncode == 1, report["failures"]
    if len(audio_tracks) > 1:
        assert "EXTRA AUDIO STREAMS" in failures(report)
    if audio_tracks and abs(audio_tracks[0] - picture_seconds) > 0.15:
        assert "VIDEO/AUDIO DURATION MISMATCH" in failures(report)


def test_ffmpeg_never_reads_the_callers_stdin(tmp_path):
    # ffmpeg reads keys from stdin while it runs, and a 'q' stops it early. A
    # caller that loops over a list of files on stdin would lose bytes of the
    # list, and a 'q' would cut the sample count short. This stand-in for
    # ffmpeg saves whatever stdin it is given, then runs the real one.
    seen = tmp_path / "stdin_seen.txt"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_in = bin_dir / "ffmpeg"
    stand_in.write_text(
        f"#!/bin/sh\ncat >> {shlex.quote(str(seen))}\nexec {shlex.quote(FFMPEG)} \"$@\"\n",
        encoding="utf-8",
    )
    stand_in.chmod(0o755)
    (bin_dir / "ffprobe").symlink_to(shutil.which("ffprobe"))
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)

    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(clip), "--json", str(tmp_path / "qa.json")],
        input="q\nsecond_final.mp4\n",
        capture_output=True,
        text=True,
        check=False,
        env={**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert seen.read_text(encoding="utf-8") == ""


def test_audio_that_never_overlaps_the_picture_fails_and_says_so(tmp_path):
    # Audio at 0-5 s, picture at 6-11 s: no sample falls under the picture, so
    # there is nothing to count. The failure must name that cause, not only
    # read like a broken tool.
    clip = make_clip(tmp_path / "apart.mp4", audio_seconds=5, picture_seconds=5, picture_delay=6)

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["audio_covers_picture"] is False
    assert "COULD NOT COUNT AUDIO SAMPLES" in failures(report)
    assert "no audio overlaps the picture" in failures(report)


@pytest.mark.parametrize(
    "suffix, extra_args",
    [("ts", ("-f", "mpegts")), ("mp4", ("-movflags", "frag_keyframe+empty_moov")), ("mkv", ())],
    ids=["mpegts", "fragmented-mp4", "mkv"],
)
def test_cut_file_that_does_not_record_its_length_reads_as_a_shorter_file(tmp_path, suffix,
                                                                          extra_args):
    # These formats give the picture's length only through the frames they
    # hold, so a copy cut at half reads as a 5 s file, not 10 s with a gap.
    # SKILL.md check 6 lists this limit. Finals are MP4, and a cut MP4 fails
    # (test_file_cut_off_mid_stream_fails).
    whole = make_clip(tmp_path / f"whole.{suffix}", audio_seconds=10, extra_args=extra_args)
    data = whole.read_bytes()
    cut = tmp_path / f"cut.{suffix}"
    cut.write_bytes(data[: len(data) // 2])

    _, report = run_gate(cut, tmp_path / "qa.json")

    assert report["video_duration_s"] < 7, report


def has_encoder(name):
    listing = subprocess.run([FFMPEG, "-hide_banner", "-encoders"], capture_output=True, text=True,
                             check=False).stdout if FFMPEG else ""
    return any(line.split()[1:2] == [name] for line in listing.splitlines())


@pytest.mark.skipif(not has_encoder("libx264"), reason="needs ffmpeg's libx264 encoder")
@pytest.mark.parametrize("audio_seconds, passed", [(6.2, False), (10.1, True)])
def test_variable_frame_rate_picture_with_b_frames_is_measured_to_its_last_frame(
        tmp_path, audio_seconds, passed):
    # Frames every 1/30 s up to 5 s, then one every 2 s up to 10 s, encoded
    # with B-frames. MP4 records this stream's length as about 6.1 s (the sum
    # of its decode steps), though its last frame shows from 10.0 s to 10.03 s.
    # Measured from the recorded length, 6.2 s of audio used to pass.
    picture = tmp_path / "vfr_picture.mp4"
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", PICTURE.format(seconds=11), "-vf", "select='lt(t,5)+not(mod(n,60))'",
         "-fps_mode", "vfr", "-c:v", "libx264", "-bf", "3", str(picture)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr
    clip = tmp_path / "vfr.mp4"
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-i", str(picture), "-f", "lavfi",
         "-i", f"sine=frequency=1000:sample_rate=48000:duration={audio_seconds}",
         "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", TONE_FILTER,
         "-c:a", "aac", "-b:a", "128k", str(clip)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert report["video_duration_s"] == pytest.approx(10.03, abs=0.05), report
    assert (result.returncode == 0) is passed, result.stdout
    assert ("AUDIO SHORTER THAN PICTURE" in failures(report)) is not passed


@pytest.mark.skipif(not has_encoder("libx264"), reason="needs ffmpeg's libx264 encoder")
def test_constant_frame_rate_picture_with_b_frames_and_full_audio_passes(tmp_path):
    # The usual final: H.264 with B-frames at a constant 30 fps. Reading the
    # frame times must not push its length past the recorded one.
    clip = make_clip(tmp_path / "final.mp4", audio_seconds=10,
                     extra_args=("-c:v", "libx264", "-bf", "3"))

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 0, result.stdout
    assert report["video_duration_s"] == pytest.approx(10.0, abs=0.05)


def test_a_tag_that_reads_like_a_sample_count_is_not_counted(tmp_path):
    # ffmpeg prints a file's tags in its log, next to astats' own lines. Only
    # astats' lines may be counted, or this tag adds 10 s of audio that is not
    # there.
    clip = make_clip(tmp_path / "tagged.mp4", audio_seconds=5,
                     extra_args=("-metadata", "comment=Number of samples: 480000"))

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["audio_under_picture_s"] == pytest.approx(5.0, abs=0.1)
    assert "AUDIO SHORTER THAN PICTURE" in failures(report)


def test_more_audio_counted_than_the_picture_can_hold_fails(monkeypatch):
    # Only samples inside the picture's span are counted, so a count longer
    # than the picture means the count is wrong (for example a clock that
    # restarts part way through the file). It must not pass as covered.
    monkeypatch.setattr(audio_qa, "picture_span", lambda path, video: (0.0, 10.0))
    monkeypatch.setattr(audio_qa, "audio_seconds_between", lambda path, start, end: 13.0)
    report = {"checks": {}, "failures": [], "warnings": []}
    audio = {"start_time": "0.000000"}
    video = {"start_time": "0.000000", "duration": "10.000000"}

    audio_qa.check_coverage(report, "final.mp4", audio, video)

    assert report["checks"]["audio_covers_picture"] is False
    assert "AUDIO COUNT DOES NOT ADD UP" in failures(report)


def test_gate_fails_when_the_silence_check_cannot_run(tmp_path):
    # A stand-in ffmpeg that fails only the silence pass. No silences are
    # parsed from a failed run, so it used to pass.
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    stand_in = bin_dir / "ffmpeg"
    stand_in.write_text(
        "#!/bin/sh\ncase \"$*\" in *silencedetect*) exit 1;; esac\n"
        f"exec {shlex.quote(FFMPEG)} \"$@\"\n",
        encoding="utf-8",
    )
    stand_in.chmod(0o755)
    (bin_dir / "ffprobe").symlink_to(shutil.which("ffprobe"))
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)

    result, report = run_gate(
        clip, tmp_path / "qa.json",
        env={**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"},
    )

    assert result.returncode == 1, result.stdout
    assert "COULD NOT RUN THE SILENCE CHECK" in failures(report)


def test_duration_mismatch_of_three_tenths_fails_even_when_coverage_passes(tmp_path):
    # 9.7 s of audio under a 10 s picture is inside the 0.5 s coverage gap,
    # but outside the 0.15 s duration-match gate. This is the class of miss
    # that let a 60.4 s mix sit under a 69.8 s preview.
    clip = make_clip(tmp_path / "short_tail.mp4", audio_seconds=9.7)
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["audio_covers_picture"] is True
    assert report["checks"]["duration_match"] is False
    assert "VIDEO/AUDIO DURATION MISMATCH" in failures(report)
    assert report["duration_delta_s"] == pytest.approx(0.3, abs=0.05)


def test_second_audio_stream_fails(tmp_path):
    clip = make_mkv(tmp_path / "dual.mkv", 10, [10, 10])
    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["single_audio_stream"] is False
    assert report["audio_stream_count"] == 2
    assert "EXTRA AUDIO STREAMS" in failures(report)


def _mux_wav(tmp_path, wav, name, seconds=10, audio_codec="aac"):
    clip = tmp_path / name
    codec_args = ["-c:a", "aac", "-b:a", "128k"] if audio_codec == "aac" else ["-c:a", "pcm_s16le"]
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y",
         "-f", "lavfi", "-i", PICTURE.format(seconds=seconds), "-i", str(wav),
         "-af", TONE_FILTER, *codec_args, "-c:v", "mpeg4",
         "-shortest", str(clip)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr
    return clip


def _write_pcm(path, samples, rate=48000):
    import wave
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        frames = b"".join(
            int(max(-1.0, min(1.0, sample)) * 32767).to_bytes(2, "little", signed=True)
            for sample in samples
        )
        handle.writeframes(frames)


def test_sharp_narration_and_orchestral_cold_open_passes(tmp_path):
    import math
    rate = 48000
    samples = []
    for i in range(rate * 10):
        t = i / rate
        speech = 0.16 * math.sin(2 * math.pi * 180 * t) + 0.07 * math.sin(2 * math.pi * 360 * t)
        phase = (t * 5.5) % 1.0
        if phase < 0.012:
            speech += 0.28 * ((i * 1103515245 + 12345) % 1000 / 500 - 1)
        syll = (t * 4) % 1.0
        gain = min(1.0, syll / 0.006) if syll < 0.2 else 0.7
        note = int(t / 0.25)
        local = t - note * 0.25
        orch_gain = min(1.0, local / 0.003) * (0.85 if local < 0.18 else 0.2)
        freq = 220 * (1.0 + 0.12 * (note % 5))
        orch = 0.10 * math.sin(2 * math.pi * freq * t) + 0.05 * math.sin(2 * math.pi * 2 * freq * t)
        samples.append(speech * gain + orch * orch_gain)
    wav = tmp_path / "narration_orch.wav"
    _write_pcm(wav, samples)
    clip = _mux_wav(tmp_path, wav, "narration_orch.mp4")

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert report["checks"]["cold_open_clean"] is True, report["failures"]
    assert "COLD-OPEN SPLICE DISCONTINUITY" not in failures(report)
    # Loudness may miss the -14 LUFS target on this synthetic mix; the cold-open
    # gate itself must still pass.
    assert result.returncode in (0, 1)


def test_dc_step_cold_open_fails(tmp_path):
    import math
    rate = 48000
    samples = [0.2 * math.sin(2 * math.pi * 1000 * i / rate) for i in range(rate * 5)]
    samples += [0.2 * math.sin(2 * math.pi * 1000 * i / rate) + 0.45 for i in range(rate * 5)]
    wav = tmp_path / "dc.wav"
    _write_pcm(wav, samples)
    clip = _mux_wav(tmp_path, wav, "dc.mp4")

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["cold_open_clean"] is False
    assert "COLD-OPEN SPLICE DISCONTINUITY" in failures(report)


def test_hard_splice_cold_open_fails(tmp_path):
    import math
    rate = 48000
    samples = [0.25 * math.sin(2 * math.pi * 1000 * i / rate) for i in range(rate * 5)]
    # AAC smears a one-sample click, so the hard splice leaves a DC step that
    # survives the encode, matching a patched intro laid onto muxed audio.
    samples += [0.25 * math.sin(2 * math.pi * 400 * i / rate) + 0.4 for i in range(rate * 5)]
    wav = tmp_path / "splice.wav"
    _write_pcm(wav, samples)
    clip = _mux_wav(tmp_path, wav, "splice.mp4")

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["cold_open_clean"] is False
    assert "COLD-OPEN SPLICE DISCONTINUITY" in failures(report)


def test_cold_open_click_fails(tmp_path):
    import wave

    wav = tmp_path / "tone.wav"
    made = subprocess.run(
        [FFMPEG, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
         "-i", "sine=frequency=1000:sample_rate=48000:duration=10", "-ac", "1", str(wav)],
        capture_output=True, text=True, check=False,
    )
    assert made.returncode == 0, made.stderr
    with wave.open(str(wav), "rb") as handle:
        params = handle.getparams()
        frames = bytearray(handle.readframes(handle.getnframes()))
        sample_rate = handle.getframerate()
        sample_width = handle.getsampwidth()
    index = 5 * sample_rate * sample_width
    frames[index:index + 2] = (30000).to_bytes(2, "little", signed=True)
    clicked = tmp_path / "clicked.wav"
    with wave.open(str(clicked), "wb") as handle:
        handle.setparams(params)
        handle.writeframes(frames)
    # Keep PCM audio so the impulse is not smeared by AAC before the gate runs.
    clip = _mux_wav(tmp_path, clicked, "click.mp4", audio_codec="pcm")

    result, report = run_gate(clip, tmp_path / "qa.json")

    assert result.returncode == 1, result.stdout
    assert report["checks"]["cold_open_clean"] is False
    assert "COLD-OPEN SPLICE DISCONTINUITY" in failures(report)


def test_timeline_overlap_fails_on_studio_beats_json(tmp_path):
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    timeline = tmp_path / "beats.json"
    timeline.write_text(json.dumps({
        "schema_version": "1.0.0",
        "beats": [
            {"beat_id": "b01", "start_sec": 0.0, "end_sec": 1.2, "spoken": "One."},
            {"beat_id": "b02", "start_sec": 1.0, "end_sec": 2.0, "spoken": "Two."},
        ],
    }), encoding="utf-8")

    result, report = run_gate(
        clip, tmp_path / "qa.json", extra_args=("--timeline", str(timeline))
    )

    assert result.returncode == 1, result.stdout
    assert report["checks"]["tts_timeline_clear"] is False
    assert "TTS BEATS OVERLAP" in failures(report)


def test_timeline_touching_beats_pass(tmp_path):
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    timeline = tmp_path / "timeline.json"
    timeline.write_text(json.dumps({
        "segments": [
            {"start": 0.0, "end": 1.0},
            {"start_time": "00:00:01.000", "end_time": "00:00:02.000"},
        ],
    }), encoding="utf-8")

    result, report = run_gate(
        clip, tmp_path / "qa.json", extra_args=("--timeline", str(timeline))
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert report["checks"]["tts_timeline_clear"] is True


def test_spanish_cold_open_english_bleed_fails(tmp_path):
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    fixture = tmp_path / "asr.txt"
    fixture.write_text("El prólogo empieza and then the heroes cruzan el umbral.", encoding="utf-8")

    result, report = run_gate(
        clip, tmp_path / "qa.json",
        extra_args=("--expected-lang", "es", "--asr-fixture", str(fixture)),
    )

    assert result.returncode == 1, result.stdout
    assert "WRONG-LANGUAGE BLEED" in failures(report)


def test_doubled_opening_phrase_fails(tmp_path):
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    fixture = tmp_path / "asr.txt"
    fixture.write_text(
        "Secret Wars begins now Secret Wars begins now on Battleworld.",
        encoding="utf-8",
    )

    result, report = run_gate(
        clip, tmp_path / "qa.json",
        extra_args=("--asr", "--asr-fixture", str(fixture)),
    )

    assert result.returncode == 1, result.stdout
    assert "DOUBLED OPENING PHRASE" in failures(report)


def test_repo_root_wrapper_runs_the_same_gate(tmp_path):
    clip = make_clip(tmp_path / "good.mp4", audio_seconds=10)
    report_path = tmp_path / "qa.json"
    wrapper = REPO_ROOT / "scripts" / "audio_qa.py"
    result = subprocess.run(
        [sys.executable, str(wrapper), str(clip), "--json", str(report_path)],
        capture_output=True, text=True, check=False,
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))

    assert result.returncode == 0, result.stdout + result.stderr
    assert report["passed"] is True
    assert report["checks"]["duration_match"] is True
    assert report["checks"]["single_audio_stream"] is True
    assert report["checks"]["cold_open_clean"] is True
