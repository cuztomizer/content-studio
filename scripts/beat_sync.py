#!/usr/bin/env python3
"""1-to-1 beat-to-visual sync guardrails for studio video builds.

Python 3 standard library plus ffmpeg/ffprobe. Shared by:
  scripts/validate_beats.py
  scripts/sync_qa_sheet.py
  scripts/shippable_gate.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import zlib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_VERSION = "1.0.0"
SHEET_NAME = "sync_qa_sheet.png"
SHEET_SIDECAR_NAME = "sync_qa_sheet.json"
BEATS_NAME = "beats.json"
MAX_SENTENCES_PER_BEAT = 3
PNG_TEXT_KEYWORD = "SpokenBeats"
# QA writes these into beats.json after looking at the sheet, so they are left out
# of the hash that ties the sheet to beats.json.
SIGNOFF_KEYS = ("sync_qa_verified", "sync_qa_signed_by", "sync_qa_signed_at")
CLIP_KINDS = {"clip", "movie_clip", "animated_clip", "mcu_clip", "trailer_clip"}
COMIC_KINDS = {"comic_panel", "comic", "panel"}
BLANK_KINDS = {
    "blank",
    "text_only",
    "text-only",
    "memorial",
    "memorial_page",
    "void",
    "void_card",
    "section_title",
    "title_card",
    "white_card",
    "white_section_title",
}
PARAGRAPH_SPLIT_MODES = {
    "paragraph_weight",
    "paragraph_weights",
    "weight_split",
    "weighted_split",
    "fixed_weights",
    "paragraph_split",
}
PARAGRAPH_WEIGHT_KEYS = {
    "paragraph_weights",
    "shot_weights",
    "weights",
    "split_weights",
    "weight_split",
    "paragraph_weight",
}
FREEZE_HOLD_KEYS = {
    "freeze_hold",
    "freeze_last_frame",
    "hold_last_frame",
    "freeze_hold_closer",
    "reuse_previous_visual_for_closer",
}
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")
# Beat timing. Beat-level start_sec/end_sec place a beat on the final video's timeline.
# Neighbouring beats may touch but never overlap, and every beat has a length, as in PR #34's --timeline check.
FIT_TOLERANCE_SEC = 0.15  # a beat's end past the video end, or TTS past its beat (as PR #34's duration check)
VIDEO_CANDIDATES = ("final.mp4", "video.mp4", "export.mp4", "master.mp4")
FONT_ENV = "BEAT_SYNC_FONT"
FONT_CANDIDATES = (
    # Linux (CI and the bots' runners)
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/usr/share/fonts/truetype/freefont/FreeSans.ttf"),
    # macOS
    Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    Path("/Library/Fonts/Arial Unicode.ttf"),
)
DRAWTEXT_MISSING = (
    "this ffmpeg has no drawtext filter (it needs libfreetype), so "
    "sync_qa_sheet.png cannot show the spoken sentences. Homebrew's ffmpeg 8.1 "
    "lacks it. Put an ffmpeg built with libfreetype first on PATH."
)


class BeatSyncError(Exception):
    """Raised when a build artifact cannot be loaded."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise BeatSyncError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise BeatSyncError(f"Invalid JSON in {path}: {exc}") from exc


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def beats_content_sha256(data: Any) -> str:
    """Hash of beats.json content, ignoring QA sign-off keys and JSON formatting."""
    if isinstance(data, dict):
        data = {key: value for key, value in data.items() if key not in SIGNOFF_KEYS}
    canonical = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def normalize(text: Any) -> str:
    return " ".join(str(text or "").strip().lower().split())


def spoken_sentences(text: str) -> list[str]:
    cleaned = " ".join(str(text or "").strip().split())
    if not cleaned:
        return []
    parts = [part.strip() for part in SENTENCE_SPLIT_RE.split(cleaned) if part.strip()]
    return parts or [cleaned]


def truthy(value: Any) -> bool:
    if value is True:
        return True
    if isinstance(value, str) and normalize(value) in {"true", "yes", "1", "verified"}:
        return True
    return False


def visual_block(beat: dict[str, Any]) -> dict[str, Any]:
    visual = beat.get("visual")
    if isinstance(visual, dict):
        return visual
    # Allow a flattened mapping on the beat itself.
    keys = (
        "kind",
        "page",
        "panel",
        "region",
        "clip_path",
        "start_sec",
        "end_sec",
        "visual_subject",
        "frames_verified",
    )
    flattened = {key: beat[key] for key in keys if key in beat}
    return flattened


def visual_kind(visual: dict[str, Any]) -> str:
    kind = normalize(visual.get("kind") or visual.get("type") or visual.get("visual_type") or "")
    if kind:
        return kind.replace("-", "_").replace(" ", "_")
    if visual.get("page") is not None or visual.get("panel") is not None or visual.get("region"):
        return "comic_panel"
    if visual.get("clip_path") or visual.get("clip"):
        return "clip"
    if visual.get("blank") or visual.get("text_only") or visual.get("memorial_page"):
        return "blank"
    return ""


def is_blank_visual(visual: dict[str, Any]) -> bool:
    kind = visual_kind(visual)
    if kind in BLANK_KINDS:
        return True
    for key in (
        "blank",
        "text_only",
        "memorial_page",
        "void_card",
        "section_title",
        "white_card",
        "unnarrated_blank",
    ):
        if visual.get(key) is True:
            return True
    page_type = normalize(visual.get("page_type") or visual.get("card_type") or "")
    return page_type in BLANK_KINDS


def freeze_hold_flagged(payload: Any) -> bool:
    if isinstance(payload, dict):
        for key, value in payload.items():
            if key in FREEZE_HOLD_KEYS and truthy(value):
                return True
            if freeze_hold_flagged(value):
                return True
    elif isinstance(payload, list):
        return any(freeze_hold_flagged(item) for item in payload)
    return False


def paragraph_weight_flagged(payload: Any, path: str = "beats.json") -> list[str]:
    errors: list[str] = []
    if isinstance(payload, dict):
        split_mode = normalize(payload.get("split_mode") or payload.get("timing_mode") or "")
        if split_mode in PARAGRAPH_SPLIT_MODES:
            errors.append(
                "BEAT SYNC CHECK FAILED: paragraph-weight splitting is banned "
                f"({path} uses split_mode {split_mode!r}). Every 1-3 sentence spoken "
                "beat must map 1-to-1 to its own per-beat TTS audio and matching visual."
            )
        for key in PARAGRAPH_WEIGHT_KEYS:
            if key in payload and payload.get(key) not in (None, "", [], {}):
                errors.append(
                    "BEAT SYNC CHECK FAILED: paragraph-weight splitting is banned "
                    f"({path} assigns shots with {key}). Every 1-3 sentence spoken "
                    "beat must map 1-to-1 to its own per-beat TTS audio and matching visual."
                )
        visuals = payload.get("visuals") or payload.get("shots")
        if isinstance(visuals, list) and len(visuals) > 1 and (
            payload.get("paragraph") or payload.get("spoken_paragraph") or payload.get("weights")
        ):
            errors.append(
                "BEAT SYNC CHECK FAILED: paragraph-weight splitting is banned "
                f"({path} assigns multiple shots across one paragraph). Every 1-3 "
                "sentence spoken beat must map 1-to-1 to its own visual beat."
            )
        for key, value in payload.items():
            errors.extend(paragraph_weight_flagged(value, f"{path}.{key}"))
    elif isinstance(payload, list):
        for index, item in enumerate(payload):
            errors.extend(paragraph_weight_flagged(item, f"{path}[{index}]"))
    return errors


def iter_beats(data: dict[str, Any]) -> list[dict[str, Any]]:
    beats = data.get("beats")
    if not isinstance(beats, list):
        return []
    return [beat for beat in beats if isinstance(beat, dict)]


def beat_label(beat: dict[str, Any], index: int) -> str:
    return str(beat.get("beat_id") or beat.get("id") or f"beat-{index}")


def spoken_text(beat: dict[str, Any]) -> str:
    for key in ("spoken", "text", "narration", "line"):
        value = beat.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def tts_path(beat: dict[str, Any]) -> str:
    for key in ("tts_audio", "tts_path", "audio_path", "per_beat_tts"):
        value = beat.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def clip_path_value(visual: dict[str, Any]) -> str:
    for key in ("clip_path", "clip", "source_clip", "path"):
        value = visual.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def numeric(value: Any) -> float | None:
    try:
        if value is None or value is False:
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def present(value: Any) -> bool:
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def timeline_window(beat: dict[str, Any]) -> tuple[float | None, float | None] | None:
    """A beat's (start, end) on the final video's timeline, from beat-level keys.

    Returns None for a flattened clip beat (no visual object, clip_path on the beat):
    there start_sec/end_sec are the clip's source times, not the timeline.
    """
    if not isinstance(beat.get("visual"), dict) and clip_path_value(beat):
        return None
    return numeric(beat.get("start_sec")), numeric(beat.get("end_sec"))


def beat_timing_errors(beats: list[dict[str, Any]]) -> list[str]:
    """Timed beats must all be timed, start at 0 or later, have a length, and run in order without overlap."""
    errors: list[str] = []
    windows: list[tuple[str, float | None, float | None]] = []
    for index, beat in enumerate(beats, start=1):
        window = timeline_window(beat)
        if window is None:
            continue
        label = beat_label(beat, index)
        start, end = window
        if (start is None) != (end is None):
            errors.append(
                f"BEAT TIMING CHECK FAILED: {label} has only one of start_sec/end_sec. "
                "Give both, or neither."
            )
            continue
        windows.append((label, start, end))

    timed = [(label, start, end) for label, start, end in windows if start is not None]
    untimed = [label for label, start, _end in windows if start is None]
    if timed and untimed:
        errors.append(
            f"BEAT TIMING CHECK FAILED: {', '.join(untimed)} "
            f"{'has' if len(untimed) == 1 else 'have'} no start_sec/end_sec while other "
            "beats do. Time every beat on the video timeline, or none."
        )

    previous: tuple[str, float, float] | None = None
    for label, start, end in timed:
        assert start is not None and end is not None
        if start < 0:
            errors.append(f"BEAT TIMING CHECK FAILED: {label} starts before 0 s ({start:.2f} s).")
        if end <= start:
            errors.append(
                f"BEAT TIMING CHECK FAILED: {label} ends at {end:.2f} s, not after its start "
                f"at {start:.2f} s. Every beat needs a length."
            )
        if previous is not None and start < previous[2]:
            errors.append(
                f"BEAT TIMING CHECK FAILED: {label} starts at {start:.2f} s, before "
                f"{previous[0]} ends at {previous[2]:.2f} s. Beats must run in order "
                "without overlapping."
            )
        previous = (label, start, end)
    return errors


def beats_fit_video_errors(data: Any, duration: float) -> list[str]:
    """Every timed beat must sit inside the video."""
    errors: list[str] = []
    if not isinstance(data, dict) or duration <= 0:
        return errors
    for index, beat in enumerate(iter_beats(data), start=1):
        window = timeline_window(beat)
        if window is None or window[0] is None or window[1] is None:
            continue
        start, end = window
        if start >= duration or end > duration + FIT_TOLERANCE_SEC:
            errors.append(
                f"BEAT TIMING CHECK FAILED: {beat_label(beat, index)} runs "
                f"{start:.2f}-{end:.2f} s, past the end of the {duration:.2f} s video. "
                "Its sheet frame would be the video's last frame, not its own picture."
            )
    return errors


def media_duration(path: Path) -> float:
    if shutil.which("ffprobe") is None:
        raise BeatSyncError("ffprobe is required to measure per-beat TTS audio length.")
    return video_duration(path)


def tts_fit_errors(beat: dict[str, Any], label: str, audio: str, audio_file: Path) -> list[str]:
    """A timed beat's TTS file must fit inside the beat, or the voice runs over the next picture."""
    window = timeline_window(beat)
    if window is None or window[0] is None or window[1] is None or window[1] <= window[0]:
        return []
    start, end = window
    try:
        length = media_duration(audio_file)
    except BeatSyncError as exc:
        return [f"BEAT TIMING CHECK FAILED: cannot measure {label} TTS audio {audio}: {exc}"]
    if length > (end - start) + FIT_TOLERANCE_SEC:
        return [
            f"BEAT TIMING CHECK FAILED: {label} TTS audio {audio} runs {length:.2f} s, "
            f"longer than its {end - start:.2f} s beat ({start:.2f}-{end:.2f} s). The voice "
            "would run over the next beat's picture."
        ]
    return []


def validate_beats_document(
    data: Any,
    *,
    beats_path: Path | None = None,
    build_dir: Path | None = None,
    require_audio_files: bool = False,
) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["BEATS SCHEMA CHECK FAILED: beats.json must contain a JSON object."]

    errors.extend(paragraph_weight_flagged(data))

    version = str(data.get("schema_version") or "").strip()
    if version != SCHEMA_VERSION:
        errors.append(
            "BEATS SCHEMA CHECK FAILED: schema_version must be "
            f"{SCHEMA_VERSION}, not {version or 'missing'}."
        )

    beats = data.get("beats")
    if not isinstance(beats, list) or not beats:
        errors.append("BEATS SCHEMA CHECK FAILED: beats.json is missing a non-empty beats array.")
        return _unique(errors)

    seen_ids: set[str] = set()
    seen_tts: dict[str, str] = {}
    closer_beats = 0

    for index, raw in enumerate(beats, start=1):
        if not isinstance(raw, dict):
            errors.append(f"BEATS SCHEMA CHECK FAILED: beat {index} must be a JSON object.")
            continue
        label = beat_label(raw, index)
        if label in seen_ids:
            errors.append(f"BEATS SCHEMA CHECK FAILED: duplicate beat_id {label!r}.")
        seen_ids.add(label)

        spoken = spoken_text(raw)
        if not spoken:
            errors.append(
                f"BEAT SYNC CHECK FAILED: {label} is missing spoken text. "
                "Every beat needs 1-3 spoken sentences mapped 1-to-1 to a visual."
            )
        else:
            sentences = spoken_sentences(spoken)
            if len(sentences) > MAX_SENTENCES_PER_BEAT:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: {label} has {len(sentences)} sentences. "
                    "Every spoken beat must be 1-3 sentences mapped 1-to-1 to its own "
                    "per-beat TTS audio and matching visual. Paragraph-weight splitting is banned."
                )

        audio = tts_path(raw)
        if not audio:
            errors.append(
                f"BEAT SYNC CHECK FAILED: {label} is missing per-beat TTS audio "
                "(tts_audio). Paragraph-level TTS split by weights is banned."
            )
        else:
            previous = seen_tts.get(audio)
            if previous:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: {label} reuses TTS audio {audio!r} "
                    f"already assigned to {previous}. Each spoken beat needs its own "
                    "per-beat TTS file."
                )
            else:
                seen_tts[audio] = label
            if require_audio_files and build_dir is not None:
                audio_file = Path(audio)
                if not audio_file.is_absolute():
                    audio_file = build_dir / audio_file
                if not audio_file.exists():
                    errors.append(
                        f"BEAT SYNC CHECK FAILED: {label} TTS audio is missing: {audio}."
                    )
                else:
                    errors.extend(tts_fit_errors(raw, label, audio, audio_file))

        visual = visual_block(raw)
        if not visual:
            errors.append(
                f"BEAT SYNC CHECK FAILED: spoken beat {label} is missing an explicit "
                "visual mapping."
            )
            continue

        kind = visual_kind(visual)
        blank = is_blank_visual(visual)
        if blank:
            narrated = truthy(raw.get("explicitly_narrated")) or truthy(
                visual.get("explicitly_narrated")
            )
            if not spoken or not narrated:
                errors.append(
                    "ASSEMBLY SYNC CHECK FAILED: unnarrated blank/text-only comic page "
                    f"on {label}. Memorial pages, white section-title cards, and void "
                    "cards are banned unless that beat explicitly narrates them."
                )
        elif kind in COMIC_KINDS or (present(visual.get("page")) and not clip_path_value(visual)):
            if not present(visual.get("page")):
                errors.append(
                    f"BEAT SYNC CHECK FAILED: comic beat {label} is missing page."
                )
            if not present(visual.get("panel")) and not present(visual.get("region")):
                errors.append(
                    f"BEAT SYNC CHECK FAILED: comic beat {label} is missing panel/region."
                )
        elif kind in CLIP_KINDS or clip_path_value(visual):
            clip = clip_path_value(visual)
            start = numeric(visual.get("start_sec", visual.get("clip_start_sec")))
            end = numeric(visual.get("end_sec", visual.get("clip_end_sec")))
            subject = str(visual.get("visual_subject") or raw.get("visual_subject") or "").strip()
            verified = visual.get("frames_verified", raw.get("frames_verified"))
            if not clip:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: clip beat {label} is missing clip_path."
                )
            if start is None or end is None:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: clip beat {label} is missing start_sec/end_sec."
                )
            elif end <= start:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: clip beat {label} end_sec must be greater than start_sec."
                )
            if not subject:
                errors.append(
                    f"BEAT SYNC CHECK FAILED: clip beat {label} is missing visual_subject."
                )
            if verified is not True:
                errors.append(
                    "ASSEMBLY SYNC CHECK FAILED: blind MCU trailer timestamp slicing "
                    f"without verified frame inspection on {label}. "
                    "Set frames_verified: true only after inspecting the frames."
                )
            if raw.get("blind_timestamp_slice") is True or visual.get("blind_timestamp_slice") is True:
                errors.append(
                    "ASSEMBLY SYNC CHECK FAILED: blind MCU trailer timestamp slicing "
                    f"is banned on {label}."
                )
        else:
            errors.append(
                f"BEAT SYNC CHECK FAILED: spoken beat {label} is missing an explicit "
                "visual mapping (page + panel/region for comic panels, or clip_path + "
                "start_sec/end_sec + visual_subject + frames_verified: true for clips)."
            )

        if freeze_hold_flagged(raw) or freeze_hold_flagged(visual):
            errors.append(
                "ASSEMBLY SYNC CHECK FAILED: freeze-hold of the last frame through a "
                f"new closer is banned on {label}. Give the closer its own visual beat."
            )

        match_flag = raw.get("narration_visual_match", visual.get("narration_visual_match"))
        if match_flag is False:
            errors.append(
                f"ASSEMBLY SYNC CHECK FAILED: narration and visuals do not match on {label}."
            )

        on_screen = raw.get("on_screen_sentence") or visual.get("on_screen_sentence")
        if isinstance(on_screen, str) and spoken and normalize(on_screen) != normalize(spoken):
            errors.append(
                f"ASSEMBLY SYNC CHECK FAILED: narration and visuals do not match on {label}."
            )

        if truthy(raw.get("is_closer")) or truthy(raw.get("closer")):
            closer_beats += 1
            if not visual or (not blank and not kind and not clip_path_value(visual) and not present(visual.get("page"))):
                errors.append(
                    "ASSEMBLY SYNC CHECK FAILED: audio-only closer tack-on without a "
                    f"dedicated visual beat on {label}."
                )

        start_sec = numeric(raw.get("start_sec"))
        end_sec = numeric(raw.get("end_sec"))
        if start_sec is not None and end_sec is not None and end_sec <= start_sec:
            errors.append(
                f"BEAT SYNC CHECK FAILED: {label} end_sec must be greater than start_sec."
            )

    errors.extend(beat_timing_errors(iter_beats(data)))

    closer_text = ""
    closer = data.get("closer")
    if isinstance(closer, dict):
        closer_text = str(closer.get("text") or closer.get("spoken") or "").strip()
        if closer.get("audio_only") is True or closer.get("visual") in (None, "", {}):
            if closer.get("audio_only") is True or "visual" in closer:
                errors.append(
                    "ASSEMBLY SYNC CHECK FAILED: audio-only closer tack-on without a "
                    "dedicated visual beat in beats.json."
                )
    elif isinstance(closer, str):
        closer_text = closer.strip()

    if closer_text:
        matched = False
        for raw in iter_beats(data):
            if normalize(spoken_text(raw)) == normalize(closer_text) or (
                closer_text and normalize(closer_text) in normalize(spoken_text(raw))
            ):
                matched = True
                visual = visual_block(raw)
                if not visual or (
                    not is_blank_visual(visual)
                    and not visual_kind(visual)
                    and not clip_path_value(visual)
                    and not present(visual.get("page"))
                ):
                    errors.append(
                        "ASSEMBLY SYNC CHECK FAILED: audio-only closer tack-on without a "
                        "dedicated visual beat in beats.json."
                    )
                break
        if not matched:
            errors.append(
                "ASSEMBLY SYNC CHECK FAILED: audio-only closer tack-on without a "
                "dedicated visual beat in beats.json. Never freeze-hold the last frame "
                "through a new closer."
            )

    if freeze_hold_flagged({k: v for k, v in data.items() if k != "beats"}):
        errors.append(
            "ASSEMBLY SYNC CHECK FAILED: freeze-hold of the last frame through a new "
            "closer is banned. Never tack on closer audio without a dedicated visual beat."
        )

    if data.get("narration_visual_match") is False:
        errors.append("ASSEMBLY SYNC CHECK FAILED: narration and visuals do not match.")

    if beats_path is not None and not beats_path.exists():
        errors.append(f"BEATS SCHEMA CHECK FAILED: valid beats.json is missing: {beats_path}.")

    return _unique(errors)


def _unique(errors: list[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for error in errors:
        if error not in seen:
            seen.add(error)
            unique.append(error)
    return unique


def find_video(build_dir: Path, explicit: str | None = None) -> Path | None:
    if explicit:
        path = Path(explicit)
        if not path.is_absolute():
            path = build_dir / path
        return path
    for name in VIDEO_CANDIDATES:
        candidate = build_dir / name
        if candidate.exists():
            return candidate
    return None


def find_font() -> Path:
    override = os.environ.get(FONT_ENV, "").strip()
    if override:
        path = Path(override).expanduser()
        if path.is_file():
            return path
        raise BeatSyncError(
            f"{FONT_ENV} is set to {override}, but no font file is there."
        )
    for candidate in FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    raise BeatSyncError(
        "No TrueType font found for sync_qa_sheet.png captions. "
        f"Set {FONT_ENV} to the path of a .ttf font."
    )


def ffmpeg_has_drawtext() -> bool:
    """True when the ffmpeg on PATH lists the drawtext filter."""
    if shutil.which("ffmpeg") is None:
        return False
    result = run_cmd(["ffmpeg", "-hide_banner", "-filters"])
    if result.returncode != 0:
        return False
    for line in result.stdout.splitlines():
        fields = line.split()
        if len(fields) >= 2 and fields[1] == "drawtext":
            return True
    return False


def run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def probe_video(path: Path) -> dict[str, Any]:
    result = run_cmd(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,width,height:format=duration",
            "-of",
            "json",
            str(path),
        ]
    )
    if result.returncode != 0:
        raise BeatSyncError(f"ffprobe failed for {path}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def video_duration(path: Path) -> float:
    info = probe_video(path)
    try:
        return float((info.get("format") or {}).get("duration") or 0)
    except (TypeError, ValueError):
        return 0.0


def video_size(path: Path) -> tuple[int, int]:
    info = probe_video(path)
    for stream in info.get("streams") or []:
        if stream.get("codec_type") == "video":
            return int(stream.get("width") or 0), int(stream.get("height") or 0)
    return 0, 0


def beat_timestamp(beat: dict[str, Any], duration: float, index: int, total: int) -> float:
    start, end = timeline_window(beat) or (None, None)
    if start is not None and end is not None and end > start:
        stamp = (start + end) / 2.0
    elif start is not None:
        stamp = start
    elif duration > 0 and total > 0:
        stamp = duration * ((index + 0.5) / total)
    else:
        stamp = float(index)
    if duration > 0:
        stamp = min(max(stamp, 0.0), max(duration - 0.04, 0.0))
    return round(stamp, 3)


def filter_value(value: str) -> str:
    """Escape one option value for an ffmpeg filtergraph.

    ffmpeg unescapes twice: once when it splits the graph into filters (special:
    backslash, quote, brackets, comma, semicolon) and once when it splits a filter's
    options (special: backslash, quote, colon). Escape for the inner level first,
    then the outer one. Used for file paths; caption text never goes into the graph.
    """
    inner = "".join("\\" + ch if ch in "\\':" else ch for ch in str(value))
    return "".join("\\" + ch if ch in "\\'[],;" else ch for ch in inner)


def caption_chars(tile_w: int) -> int:
    """Characters per caption line that fit a tile at the 14 px caption size."""
    return max(16, (tile_w - 16) // 8)


def wrap_caption(text: str, width: int = 28) -> list[str]:
    words = str(text).split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if len(trial) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def extract_frame(video: Path, timestamp: float, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    result = run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            str(dest),
        ]
    )
    if result.returncode != 0 or not dest.exists():
        raise BeatSyncError(
            f"ffmpeg could not extract a frame at {timestamp:.3f}s from {video}: "
            f"{result.stderr.strip()}"
        )


def render_tile(
    frame_path: Path,
    dest: Path,
    *,
    timestamp: float,
    spoken: str,
    tile_w: int,
    tile_h: int,
    font: Path,
) -> None:
    """Draw one tile: the frame, its timestamp, and the spoken line under it.

    The stamp and every caption line are written to text files and drawn with
    drawtext's textfile option and expansion=none, so apostrophes, colons, commas,
    brackets and percent signs in a script line are drawn as typed.
    """
    caption_lines = wrap_caption(spoken, caption_chars(tile_w))
    caption_h = 28 + (22 * len(caption_lines))
    text_dir = dest.parent
    text_dir.mkdir(parents=True, exist_ok=True)

    def text_file(suffix: str, text: str) -> str:
        path = text_dir / f"{dest.stem}_{suffix}.txt"
        path.write_text(text, encoding="utf-8")
        return filter_value(str(path))

    font_value = filter_value(str(font))
    filters = [
        f"scale={tile_w}:{tile_h}:force_original_aspect_ratio=decrease",
        f"pad={tile_w}:{tile_h}:(ow-iw)/2:(oh-ih)/2:black",
        f"pad={tile_w}:{tile_h + caption_h}:0:0:black",
        (
            f"drawtext=fontfile={font_value}:textfile={text_file('stamp', f'{timestamp:.2f}s')}:"
            "expansion=none:x=8:y=8:fontsize=16:fontcolor=white:box=1:boxcolor=black@0.6"
        ),
    ]
    y = tile_h + 6
    for number, line in enumerate(caption_lines):
        filters.append(
            f"drawtext=fontfile={font_value}:textfile={text_file(f'line{number}', line)}:"
            f"expansion=none:x=8:y={y}:fontsize=14:fontcolor=white"
        )
        y += 20
    result = run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            str(frame_path),
            "-vf",
            ",".join(filters),
            str(dest),
        ]
    )
    if result.returncode != 0 or not dest.exists():
        raise BeatSyncError(f"ffmpeg could not render a QA tile: {result.stderr.strip()}")


def tile_sheet(tile_paths: list[Path], dest: Path, columns: int) -> None:
    """Lay the tiles out left to right, top to bottom, one beat per cell.

    Tiles differ in height (captions wrap to more or fewer lines), so every tile is
    padded to the tallest one and placed at pixel offsets. Empty cells in the last
    row stay black; no beat is repeated.
    """
    if not tile_paths:
        raise BeatSyncError("Cannot build a contact sheet with zero beats.")
    columns = max(1, min(columns, len(tile_paths)))
    sizes = [video_size(path) for path in tile_paths]
    cell_w = max(width for width, _height in sizes)
    cell_h = max(height for _width, height in sizes)
    if cell_w <= 0 or cell_h <= 0:
        raise BeatSyncError("ffprobe could not read the size of a QA tile.")
    inputs: list[str] = []
    graph: list[str] = []
    labels: list[str] = []
    positions: list[str] = []
    for index, path in enumerate(tile_paths):
        inputs.extend(["-i", str(path)])
        graph.append(f"[{index}:v]pad={cell_w}:{cell_h}:0:0:black[t{index}]")
        labels.append(f"[t{index}]")
        col = index % columns
        row = index // columns
        positions.append(f"{col * cell_w}_{row * cell_h}")
    if len(tile_paths) == 1:
        # xstack needs at least two inputs; one padded tile is the whole sheet.
        graph[0] = f"[0:v]pad={cell_w}:{cell_h}:0:0:black"
    else:
        graph.append(
            "".join(labels)
            + f"xstack=inputs={len(tile_paths)}:layout={'|'.join(positions)}:fill=black"
        )
    result = run_cmd(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            *inputs,
            "-filter_complex",
            ";".join(graph),
            "-frames:v",
            "1",
            str(dest),
        ]
    )
    if result.returncode != 0 or not dest.exists():
        raise BeatSyncError(f"ffmpeg could not tile sync_qa_sheet.png: {result.stderr.strip()}")


def png_chunk(tag: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(tag + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)


def embed_png_text(path: Path, keyword: str, text: str) -> None:
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise BeatSyncError(f"{path} is not a PNG.")
    payload = keyword.encode("latin-1") + b"\x00" + text.encode("utf-8")
    chunk = png_chunk(b"tEXt", payload)
    iend = raw.rfind(b"IEND")
    if iend < 4:
        raise BeatSyncError(f"{path} is missing an IEND chunk.")
    insert_at = iend - 4
    path.write_bytes(raw[:insert_at] + chunk + raw[insert_at:])


def read_png_text(path: Path, keyword: str) -> str | None:
    raw = path.read_bytes()
    if raw[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    offset = 8
    while offset + 8 <= len(raw):
        length = struct.unpack(">I", raw[offset : offset + 4])[0]
        tag = raw[offset + 4 : offset + 8]
        data = raw[offset + 8 : offset + 8 + length]
        offset += 12 + length
        if tag == b"tEXt" and b"\x00" in data:
            key, value = data.split(b"\x00", 1)
            if key.decode("latin-1", errors="replace") == keyword:
                return value.decode("utf-8", errors="replace")
        if tag == b"IEND":
            break
    return None


def sheet_spoken_lines(path: Path) -> list[str] | None:
    """The spoken lines embedded in a sheet, one per beat.

    Sheets store a JSON list, so a line break inside a spoken line survives.
    Sheets made before that stored the lines joined with newlines.
    """
    embedded = read_png_text(path, PNG_TEXT_KEYWORD)
    if embedded is None:
        return None
    try:
        parsed = json.loads(embedded)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, list) and all(isinstance(item, str) for item in parsed):
        return parsed
    return embedded.split("\n")


def generate_sync_qa_sheet(
    *,
    beats_path: Path,
    video_path: Path,
    output_path: Path,
    work_dir: Path | None = None,
) -> dict[str, Any]:
    data = load_json(beats_path)
    errors = validate_beats_document(data, beats_path=beats_path)
    if errors:
        raise BeatSyncError("Cannot generate sync_qa_sheet.png until beats.json is valid:\n- " + "\n- ".join(errors))
    if video_path is None or not Path(video_path).exists():
        raise BeatSyncError(f"Video file not found: {video_path}")
    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise BeatSyncError("ffmpeg and ffprobe are required to generate sync_qa_sheet.png.")
    if not ffmpeg_has_drawtext():
        raise BeatSyncError(DRAWTEXT_MISSING[0].upper() + DRAWTEXT_MISSING[1:])
    font = find_font()

    beats = iter_beats(data)
    duration = video_duration(video_path)
    fit_errors = beats_fit_video_errors(data, duration)
    if fit_errors:
        raise BeatSyncError(
            "Cannot generate sync_qa_sheet.png until beats fit the video:\n- "
            + "\n- ".join(fit_errors)
        )
    width, height = video_size(video_path)
    portrait = height >= width
    tile_w, tile_h = (240, 426) if portrait else (320, 180)
    scratch = work_dir or (output_path.parent / ".sync_qa_work")
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True, exist_ok=True)

    tiles: list[Path] = []
    sidecar_beats: list[dict[str, Any]] = []
    spoken_lines: list[str] = []
    try:
        for index, beat in enumerate(beats):
            spoken = spoken_text(beat)
            stamp = beat_timestamp(beat, duration, index, len(beats))
            frame_path = scratch / f"frame_{index:03d}.png"
            tile_path = scratch / f"tile_{index:03d}.png"
            extract_frame(video_path, stamp, frame_path)
            render_tile(
                frame_path,
                tile_path,
                timestamp=stamp,
                spoken=spoken,
                tile_w=tile_w,
                tile_h=tile_h,
                font=font,
            )
            tiles.append(tile_path)
            sidecar_beats.append(
                {
                    "beat_id": beat_label(beat, index + 1),
                    "timestamp_sec": stamp,
                    "spoken": spoken,
                }
            )
            spoken_lines.append(spoken)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        tile_sheet(tiles, output_path, columns=min(4, len(tiles)))
        embed_png_text(output_path, PNG_TEXT_KEYWORD, json.dumps(spoken_lines, ensure_ascii=True))
    finally:
        shutil.rmtree(scratch, ignore_errors=True)

    sidecar = {
        "sheet": output_path.name,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "beats_sha256": sha256_file(beats_path),
        "beats_content_sha256": beats_content_sha256(data),
        "video_sha256": sha256_file(video_path),
        "video": video_path.name,
        "beats": sidecar_beats,
    }
    sidecar_path = output_path.with_name(SHEET_SIDECAR_NAME)
    sidecar_path.write_text(json.dumps(sidecar, indent=2) + "\n", encoding="utf-8")
    return sidecar


def validate_sync_qa_sheet(
    *,
    build_dir: Path,
    beats_path: Path,
    video_path: Path | None,
    beats_data: dict[str, Any],
    require_signoff: bool = True,
) -> list[str]:
    errors: list[str] = []
    sheet_name = str(beats_data.get("sync_qa_sheet") or SHEET_NAME)
    sheet_path = Path(sheet_name)
    if not sheet_path.is_absolute():
        sheet_path = build_dir / sheet_path
    sidecar_path = sheet_path.with_name(SHEET_SIDECAR_NAME)

    if not sheet_path.exists():
        errors.append(
            "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png is missing. "
            "Generate the timestamped contact sheet before marking the video shippable."
        )
        return errors

    if sheet_path.stat().st_size < 32:
        errors.append("SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png is empty or truncated.")

    # Freshness is judged by the hashes in the sidecar, not file times: QA signs off
    # in beats.json after looking at the sheet, and copies change file times.

    if not sidecar_path.exists():
        errors.append(
            "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.json sidecar is missing."
        )
        sidecar = None
    else:
        try:
            sidecar = load_json(sidecar_path)
        except BeatSyncError as exc:
            errors.append(f"SYNC QA SHEET CHECK FAILED: {exc}")
            sidecar = None

    expected_spoken = [spoken_text(beat) for beat in iter_beats(beats_data)]
    embedded_lines = sheet_spoken_lines(sheet_path)
    if embedded_lines is None:
        errors.append(
            "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png is missing the exact spoken "
            "sentences under each timestamped frame."
        )
    else:
        if embedded_lines != expected_spoken:
            errors.append(
                "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png spoken sentences do not "
                "match beats.json. The exact spoken sentence must appear under each frame."
            )

    if isinstance(sidecar, dict):
        if "beats_content_sha256" in sidecar:
            beats_stale = sidecar.get("beats_content_sha256") != beats_content_sha256(beats_data)
        else:  # sheet made before sign-off keys were left out of the hash
            beats_stale = beats_path.exists() and sidecar.get("beats_sha256") != sha256_file(beats_path)
        if beats_stale:
            errors.append(
                "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png is out of date versus beats.json."
            )
        if video_path is not None and video_path.exists():
            if sidecar.get("video_sha256") != sha256_file(video_path):
                errors.append(
                    "SYNC QA SHEET CHECK FAILED: sync_qa_sheet.png is out of date versus the video."
                )
        sidecar_spoken = [
            str(item.get("spoken") or "")
            for item in (sidecar.get("beats") or [])
            if isinstance(item, dict)
        ]
        if sidecar_spoken != expected_spoken:
            errors.append(
                "SYNC QA SHEET CHECK FAILED: contact-sheet sidecar sentences do not match beats.json."
            )

    if require_signoff and beats_data.get("sync_qa_verified") is not True:
        errors.append(
            "SYNC QA SHEET CHECK FAILED: shippable status is blocked until QA sign-off "
            "sets sync_qa_verified: true."
        )
    return _unique(errors)


def validate_build(
    build_dir: Path,
    *,
    beats_path: Path | None = None,
    video_path: Path | None = None,
    require_shippable: bool = True,
    require_audio_files: bool = False,
) -> list[str]:
    errors: list[str] = []
    beats_file = beats_path or (build_dir / BEATS_NAME)
    if not beats_file.exists():
        return [
            "BEATS SCHEMA CHECK FAILED: video build lacks a valid beats.json. "
            "Every spoken beat must map 1-to-1 to per-beat TTS audio and a visual."
        ]
    try:
        data = load_json(beats_file)
    except BeatSyncError as exc:
        return [f"BEATS SCHEMA CHECK FAILED: {exc}"]

    errors.extend(
        validate_beats_document(
            data,
            beats_path=beats_file,
            build_dir=build_dir,
            require_audio_files=require_audio_files,
        )
    )
    video = video_path or find_video(build_dir)
    if require_shippable:
        if video is None or not video.exists():
            errors.append(
                "ASSEMBLY SYNC CHECK FAILED: video build is missing the assembled video file."
            )
        elif shutil.which("ffprobe") is not None:
            # The sheet step already refuses beats past the video's end; this repeats it
            # for sheets made before that check. Without ffprobe the sheet's hashes cover it.
            try:
                errors.extend(beats_fit_video_errors(data, video_duration(video)))
            except BeatSyncError as exc:
                errors.append(f"BEAT TIMING CHECK FAILED: {exc}")
        if isinstance(data, dict):
            errors.extend(
                validate_sync_qa_sheet(
                    build_dir=build_dir,
                    beats_path=beats_file,
                    video_path=video if video and video.exists() else None,
                    beats_data=data,
                    require_signoff=True,
                )
            )
        if isinstance(data, dict) and data.get("shippable") is True and errors:
            errors.append(
                "ASSEMBLY SYNC CHECK FAILED: refusing to mark shippable while narration "
                "and visuals are unsynced or a hard gate failed."
            )
    return _unique(errors)
