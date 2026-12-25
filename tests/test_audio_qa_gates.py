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


def test_rhetorical_hook_repetition_is_not_flagged():
    assert audio_qa.repeated_opening_phrase("Doom wins. Doom always wins.") is None
    assert audio_qa.repeated_opening_phrase("No. No. Listen to the gate.") is None
    assert audio_qa.repeated_opening_phrase("Run. Run. The city is falling.") is None


def test_visual_beats_json_without_tts_times_is_skipped(tmp_path):
    path = tmp_path / "beats.json"
    path.write_text(json.dumps({
        "schema_version": "1.0.0",
        "beats": [
            {
                "beat_id": "b01",
                "spoken": "What if Doctor Doom ran the DMV?",
                "tts_audio": "tts/b01.wav",
                "visual": {
                    "kind": "clip",
                    "clip_path": "clips/doom-desk.mp4",
                    "start_sec": 12.0,
                    "end_sec": 13.4,
                },
            },
            {
                "beat_id": "b02",
                "spoken": "Take a number.",
                "tts_audio": "tts/b02.wav",
                "visual": {"kind": "comic_panel", "page": 2, "panel": 1},
            },
        ],
    }), encoding="utf-8")
    report = {"checks": {}, "failures": [], "warnings": []}
    audio_qa.check_timeline_overlap(report, path)
    assert report["failures"] == []
    assert report["checks"]["tts_timeline_clear"] is None
    assert any("TTS TIMELINE SKIPPED" in item for item in report["warnings"])


def test_visual_clip_source_times_are_not_used_as_tts_times(tmp_path):
    path = tmp_path / "beats.json"
    path.write_text(json.dumps({
        "schema_version": "1.0.0",
        "beats": [
            {
                "beat_id": "b01",
                "spoken": "One.",
                "tts_audio": "tts/b01.wav",
                "start_sec": 0.0,
                "end_sec": 1.0,
                "visual": {"kind": "clip", "start_sec": 12.0, "end_sec": 20.0},
            },
            {
                "beat_id": "b02",
                "spoken": "Two.",
                "tts_audio": "tts/b02.wav",
                "start_sec": 1.0,
                "end_sec": 2.0,
                "visual": {"kind": "clip", "start_sec": 4.0, "end_sec": 8.0},
            },
        ],
    }), encoding="utf-8")
    report = {"checks": {}, "failures": [], "warnings": []}
    audio_qa.check_timeline_overlap(report, path)
    assert report["failures"] == []
    assert report["checks"]["tts_timeline_clear"] is True


def test_explicit_tts_timeline_fields_are_preferred(tmp_path):
    path = tmp_path / "tts_timeline.json"
    path.write_text(json.dumps({
        "tts_timeline": [
            {"beat_id": "b01", "tts_start_sec": 0.0, "tts_end_sec": 1.2},
            {"beat_id": "b02", "tts_start_sec": 1.0, "tts_end_sec": 2.0},
        ],
    }), encoding="utf-8")
    report = {"checks": {}, "failures": [], "warnings": []}
    audio_qa.check_timeline_overlap(report, path)
    assert report["checks"]["tts_timeline_clear"] is False
    assert any("TTS BEATS OVERLAP" in item for item in report["failures"])


def test_duration_match_allows_exact_0_15s_boundary(monkeypatch):
    monkeypatch.setattr(audio_qa, "picture_span", lambda path, video: (0.0, 10.0))
    monkeypatch.setattr(audio_qa, "audio_duration_seconds", lambda path, audio: 10.15)
    report = {
        "checks": {},
        "failures": [],
        "warnings": [],
        "video_duration_s": 10.0,
    }
    audio_qa.check_duration_match(report, "final.mp4", {}, {}, 0.15)
    assert report["checks"]["duration_match"] is True
    assert report["failures"] == []


def test_duration_match_fails_just_over_0_15s(monkeypatch):
    monkeypatch.setattr(audio_qa, "picture_span", lambda path, video: (0.0, 10.0))
    monkeypatch.setattr(audio_qa, "audio_duration_seconds", lambda path, audio: 10.151)
    report = {
        "checks": {},
        "failures": [],
        "warnings": [],
        "video_duration_s": 10.0,
    }
    audio_qa.check_duration_match(report, "final.mp4", {}, {}, 0.15)
    assert report["checks"]["duration_match"] is False
    assert any("VIDEO/AUDIO DURATION MISMATCH" in item for item in report["failures"])


def test_click_detector_ignores_speech_and_music_attacks():
    import math
    rate = audio_qa.CLICK_RATE
    speech = []
    for i in range(rate * 2):
        t = i / rate
        sample = 0.18 * math.sin(2 * math.pi * 180 * t)
        phase = (t * 5.5) % 1.0
        if phase < 0.012:
            sample += 0.35 * ((i * 1103515245 + 12345) % 1000 / 500 - 1)
        syll = (t * 4) % 1.0
        gain = min(1.0, syll / 0.006) if syll < 0.2 else 0.7
        speech.append(sample * gain)
    orch = []
    for i in range(rate * 2):
        t = i / rate
        note = int(t / 0.25)
        local = t - note * 0.25
        gain = min(1.0, local / 0.003) * (0.85 if local < 0.18 else 0.2)
        freq = 220 * (1.0 + 0.12 * (note % 5))
        sample = (
            0.16 * math.sin(2 * math.pi * freq * t)
            + 0.08 * math.sin(2 * math.pi * 2 * freq * t)
        )
        orch.append(sample * gain)
    assert audio_qa.find_clicks(speech) == []
    assert audio_qa.find_dc_steps(speech) == []
    assert audio_qa.find_clicks(orch) == []
    assert audio_qa.find_dc_steps(orch) == []


def test_click_detector_flags_impulse_and_dc_step():
    import math
    rate = audio_qa.CLICK_RATE
    click = [0.2 * math.sin(2 * math.pi * 1000 * i / rate) for i in range(rate * 2)]
    click[rate] = 0.95
    click[rate + 1] = -0.9
    dc = (
        [0.2 * math.sin(2 * math.pi * 1000 * i / rate) for i in range(rate)]
        + [0.2 * math.sin(2 * math.pi * 1000 * i / rate) + 0.45 for i in range(rate)]
    )
    clicks = audio_qa.find_clicks(click)
    steps = audio_qa.find_dc_steps(dc)
    assert clicks, "impulse click must fail the cold-open detector"
    assert steps, "DC step must fail the cold-open detector"
    # Adjacent samples of one transient collapse to a single hit.
    assert len(clicks) == 1
