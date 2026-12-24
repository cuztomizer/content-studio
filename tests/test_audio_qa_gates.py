"""Unit tests for audio QA timeline, language, and repeat-phrase helpers.

These checks do not need ffmpeg. Media-backed gate tests live in test_audio_qa.py.
"""
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = (
    REPO_ROOT / "skills" / "audio-and-lip-sync" / "studio-audible-audio-qa" / "scripts" / "audio_qa.py"
)
sys.path.insert(0, str(SCRIPT.parent))

import audio_qa  # noqa: E402


def test_load_timeline_accepts_common_studio_shapes(tmp_path):
    shapes = [
        {"beats": [{"start_sec": 0, "end_sec": 1}, {"start_sec": 1, "end_sec": 2}]},
        {"timeline": [{"start": 0, "end": 1.5}, {"start": 1.5, "end": 3}]},
        {"voice_beats": [{"start_ms": 0, "end_ms": 800}, {"start_ms": 800, "end_ms": 1600}]},
        [{"start_time": "00:00:00.000", "end_time": "00:00:01.000"},
         {"start_time": "00:00:01.000", "end_time": "00:00:02.000"}],
        {"audio": {"segments": [{"from": 0, "to": 1}, {"from": 1, "to": 2}]}},
    ]
    for i, payload in enumerate(shapes):
        path = tmp_path / f"shape_{i}.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        beats = audio_qa.load_timeline_beats(path)
        assert len(beats) == 2
        assert beats[0]["end"] <= beats[1]["start"]


def test_overlapping_beats_fail(tmp_path):
    path = tmp_path / "overlap.json"
    path.write_text(
        '{"beats":[{"start_sec":0,"end_sec":1.2},{"start_sec":1.0,"end_sec":2}]}',
        encoding="utf-8",
    )
    report = {"checks": {}, "failures": [], "warnings": []}
    audio_qa.check_timeline_overlap(report, path)
    assert report["checks"]["tts_timeline_clear"] is False
    assert any("TTS BEATS OVERLAP" in item for item in report["failures"])


def test_negative_duration_fails(tmp_path):
    path = tmp_path / "neg.json"
    path.write_text(
        '{"beats":[{"start_sec":2,"end_sec":1},{"start_sec":2,"end_sec":3}]}',
        encoding="utf-8",
    )
    report = {"checks": {}, "failures": [], "warnings": []}
    audio_qa.check_timeline_overlap(report, path)
    assert report["checks"]["tts_timeline_clear"] is False
    assert any("negative duration" in item for item in report["failures"])


def test_english_bleed_in_spanish_transcript():
    hits = audio_qa.language_bleed(
        "El prólogo empieza and then the heroes cruzan.", "es"
    )
    assert "and" in hits
    assert "the" in hits


def test_spanish_bleed_in_english_transcript():
    hits = audio_qa.language_bleed(
        "The battle starts cuando Doom llega.", "en"
    )
    assert "cuando" in hits


def test_clean_spanish_transcript_has_no_english_bleed():
    hits = audio_qa.language_bleed(
        "El prólogo de Secret Wars abre Battleworld con Doom.", "es"
    )
    assert hits == []


def test_repeated_opening_phrase_detects_doubled_intro():
    phrase = audio_qa.repeated_opening_phrase(
        "Secret Wars begins now Secret Wars begins now on Battleworld."
    )
    assert phrase == "secret wars begins now"


def test_unique_opening_phrase_is_not_flagged():
    phrase = audio_qa.repeated_opening_phrase(
        "Secret Wars begins now on Battleworld as Doom waits."
    )
    assert phrase is None
