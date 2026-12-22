#!/usr/bin/env python3
"""Pre-flight validator for a studio episode manifest.

Loads channels/<slug>/channel.json and checks the episode against the locked
channel rules. Python 3 standard library only.

Usage:
  python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
NARRATOR_NAMES = {"narrator", "narrador", "narradora"}
DOOM_NAMES = {"doctor doom", "doom", "dr. doom", "dr doom"}
DOOM_CLOSER_MARKERS = (
    "face my displeasure",
    "subscribe... or face my displeasure",
    "enfrenta mi ira",
    "suscríbete... o enfrenta mi ira",
    "suscribete... o enfrenta mi ira",
)
FORBIDDEN_FRAMING = {
    "full_width_blurred_bg",
    "blurred_bg",
    "blurred_background",
    "blur",
    "letterbox",
    "letterboxed",
    "pillarbox",
    "bars",
    "pad",
    "padded",
    "cropped_zoom",
    "crop_zoom",
    "overzoom",
    "over_zoom",
    "over-zoomed",
    "overly_tight",
}
WIDE_ASPECTS = {"16:9", "16/9", "widescreen", "landscape"}
PASS_VALUES = {"pass", "passed", "ok", "true", "success"}
CHANNEL_ALIASES = {
    "comics-lane-truth": "comic-panel-recaps",
    "comicslanetruth": "comic-panel-recaps",
}
FULL_BLEED_FRAMING = "full_bleed_9x16_subject_centered"


class PreflightError(Exception):
    """Raised when channel.json or the manifest cannot be loaded."""


def load_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PreflightError(f"File not found: {path}") from exc
    except json.JSONDecodeError as exc:
        raise PreflightError(f"Invalid JSON in {path}: {exc}") from exc


def normalize(text: Any) -> str:
    return " ".join(str(text or "").strip().lower().split())


def speaker_key(name: Any) -> str:
    return normalize(name)


def is_narrator(name: Any, role: Any = None) -> bool:
    if normalize(role) in {"narrator", "narration"}:
        return True
    return speaker_key(name) in NARRATOR_NAMES


def is_doctor_doom(name: Any) -> bool:
    return speaker_key(name) in DOOM_NAMES


def contains_phrase(haystack: str, phrase: str) -> bool:
    return normalize(phrase) in normalize(haystack)


def canonical_channel_slug(channel: str) -> str:
    return CHANNEL_ALIASES.get(channel, channel)


def channel_config_path(channel: str, channels_dir: Path) -> Path:
    return channels_dir / canonical_channel_slug(channel) / "channel.json"


def load_channel(channel: str, channels_dir: Path) -> dict[str, Any]:
    path = channel_config_path(channel, channels_dir)
    data = load_json(path)
    if not isinstance(data, dict):
        raise PreflightError(f"{path} must contain a JSON object.")
    slug = data.get("channel_slug")
    aliases = {canonical_channel_slug(channel), channel}
    aliases.update(str(item) for item in (data.get("aliases") or []) if item)
    if slug:
        aliases.add(str(slug))
        aliases.add(canonical_channel_slug(str(slug)))
    if slug and canonical_channel_slug(channel) not in {
        str(slug),
        canonical_channel_slug(str(slug)),
    }:
        raise PreflightError(
            f"Channel slug mismatch: --channel {channel!r} but {path} has channel_slug {slug!r}."
        )
    return data


def iter_speakers(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    speakers = manifest.get("speakers") or []
    if isinstance(speakers, dict):
        rows = []
        for name, value in speakers.items():
            if isinstance(value, dict):
                row = dict(value)
                row.setdefault("speaker", name)
                rows.append(row)
            else:
                rows.append({"speaker": name, "voice_id": value})
        return rows
    if not isinstance(speakers, list):
        return []
    rows = []
    for item in speakers:
        if isinstance(item, dict):
            rows.append(item)
        elif isinstance(item, str):
            rows.append({"speaker": item})
    return rows


def speaker_name(row: dict[str, Any]) -> str:
    return str(row.get("speaker") or row.get("name") or "").strip()


def iter_dialogue(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for key in ("dialogue", "lines", "script"):
        raw = manifest.get(key)
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    lines.append(item)
                elif isinstance(item, str):
                    lines.append({"text": item})
    closer = manifest.get("closer")
    if isinstance(closer, dict) and closer.get("text"):
        lines.append(
            {
                "speaker": closer.get("speaker") or closer.get("speaker_only"),
                "text": closer.get("text"),
                "is_closer": True,
            }
        )
    elif isinstance(closer, str) and closer.strip():
        lines.append(
            {
                "speaker": manifest.get("closer_speaker"),
                "text": closer,
                "is_closer": True,
            }
        )
    for extra_key in ("captions", "on_screen_text", "title", "description"):
        extra = manifest.get(extra_key)
        if isinstance(extra, str) and extra.strip():
            lines.append({"speaker": None, "text": extra, "scan_only": True})
        elif isinstance(extra, list):
            for item in extra:
                if isinstance(item, str):
                    lines.append({"speaker": None, "text": item, "scan_only": True})
                elif isinstance(item, dict) and item.get("text"):
                    lines.append(
                        {
                            "speaker": item.get("speaker"),
                            "text": item.get("text"),
                            "scan_only": True,
                        }
                    )
    return lines


def collect_texts(manifest: dict[str, Any]) -> list[str]:
    texts = []
    for line in iter_dialogue(manifest):
        text = line.get("text")
        if text:
            texts.append(str(text))
    return texts


def narrator_voice_id(channel: dict[str, Any], speakers: list[dict[str, Any]]) -> str | None:
    voices = channel.get("voices") or {}
    narrator = voices.get("narrator") or {}
    if isinstance(narrator, dict) and narrator.get("voice_id"):
        default = str(narrator["voice_id"])
    else:
        default = None
    for row in speakers:
        if is_narrator(speaker_name(row), row.get("role")) and row.get("voice_id"):
            return str(row["voice_id"])
    speaker_map = voices.get("speakers") or {}
    if isinstance(speaker_map, dict):
        for name, voice_id in speaker_map.items():
            if is_narrator(name) and voice_id:
                return str(voice_id)
    return default


def locked_voice_for(channel: dict[str, Any], name: str) -> str | None:
    speaker_map = (channel.get("voices") or {}).get("speakers") or {}
    if not isinstance(speaker_map, dict):
        return None
    wanted = speaker_key(name)
    for locked_name, voice_id in speaker_map.items():
        if speaker_key(locked_name) == wanted and voice_id:
            return str(voice_id)
    return None


def check_voices(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    voices = channel.get("voices") or {}
    speakers = iter_speakers(manifest)
    narrator_voice = narrator_voice_id(channel, speakers)
    narrator_speaker = ((voices.get("narrator") or {}) if isinstance(voices.get("narrator"), dict) else {}).get(
        "speaker", "Narrator"
    )

    if not speakers:
        errors.append("VOICE CHECK FAILED: manifest has no speakers with voice_id assignments.")
        return errors

    character_voices: dict[str, str] = {}
    for row in speakers:
        name = speaker_name(row)
        voice_id = str(row.get("voice_id") or "").strip()
        role = row.get("role")
        if not name:
            errors.append("VOICE CHECK FAILED: a speaker entry is missing a name.")
            continue
        if not voice_id:
            errors.append(f"VOICE CHECK FAILED: speaker {name!r} is missing a voice_id.")
            continue

        locked = locked_voice_for(channel, name)
        if locked and voice_id != locked:
            errors.append(
                f"VOICE CHECK FAILED: {name} must use locked voice_id {locked}, not {voice_id}."
            )

        if is_narrator(name, role):
            if narrator_voice and voice_id != narrator_voice:
                errors.append(
                    f"VOICE CHECK FAILED: narrator {name!r} must use {narrator_voice}, not {voice_id}."
                )
            continue

        if narrator_voice and voice_id == narrator_voice:
            errors.append(
                "VOICE CHECK FAILED: non-narrator speaker "
                f"{name!r} shares the narrator voice_id {narrator_voice}. "
                "Character voices must be distinct from the narrator."
            )

        if voices.get("require_distinct_character_voices", True):
            previous = character_voices.get(voice_id)
            if previous and speaker_key(previous) != speaker_key(name):
                # Doombots may share Doctor Doom's locked voice.
                doom_pair = {speaker_key(previous), speaker_key(name)} <= {
                    "doctor doom",
                    "doom",
                    "doombot",
                    "doombots",
                }
                if not doom_pair:
                    errors.append(
                        "VOICE CHECK FAILED: characters "
                        f"{previous!r} and {name!r} share voice_id {voice_id}."
                    )
            else:
                character_voices[voice_id] = name

    if voices.get("narrator_cannot_read_character_dialogue", True):
        speaker_voice = {
            speaker_key(speaker_name(row)): str(row.get("voice_id") or "")
            for row in speakers
            if speaker_name(row)
        }
        for line in iter_dialogue(manifest):
            if line.get("scan_only"):
                continue
            name = str(line.get("speaker") or "").strip()
            if not name or is_narrator(name):
                continue
            line_voice = str(line.get("voice_id") or speaker_voice.get(speaker_key(name)) or "")
            if narrator_voice and line_voice == narrator_voice:
                errors.append(
                    "VOICE CHECK FAILED: narrator cannot read character dialogue. "
                    f"{name!r} is assigned the narrator voice {narrator_voice}."
                )
            if is_narrator(line.get("read_by")):
                errors.append(
                    "VOICE CHECK FAILED: narrator cannot read character dialogue. "
                    f"Line for {name!r} is marked as read by the narrator."
                )

        narrator_lines_for_characters = manifest.get("narrator_reads_character_dialogue")
        if narrator_lines_for_characters:
            errors.append(
                "VOICE CHECK FAILED: narrator_reads_character_dialogue is set; "
                f"{narrator_speaker} cannot read character dialogue."
            )

    return errors


def doom_closer_in(text: str) -> bool:
    return any(contains_phrase(text, marker) for marker in DOOM_CLOSER_MARKERS)


def channel_allows_doom_closer(channel: dict[str, Any]) -> bool:
    closer = channel.get("closer")
    if not isinstance(closer, dict):
        return False
    text = str(closer.get("text") or "")
    speaker_only = closer.get("speaker_only")
    return bool(speaker_only) and doom_closer_in(text)


def doctor_doom_speaks(manifest: dict[str, Any]) -> bool:
    if manifest.get("narration_only") is True:
        # Narration-only masters can mention Doom without him speaking.
        for line in iter_dialogue(manifest):
            if line.get("scan_only"):
                continue
            if is_doctor_doom(line.get("speaker")) and str(line.get("text") or "").strip():
                return True
        return False
    for line in iter_dialogue(manifest):
        if line.get("scan_only"):
            continue
        if is_doctor_doom(line.get("speaker")) and str(line.get("text") or "").strip():
            return True
    return False


def check_closer_and_phrases(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    forbidden = [str(p) for p in (channel.get("forbidden_phrases") or []) if str(p).strip()]
    closer_cfg = channel.get("closer")
    texts = collect_texts(manifest)
    dialogue = iter_dialogue(manifest)

    for phrase in forbidden:
        for text in texts:
            if contains_phrase(text, phrase):
                errors.append(
                    f"CLOSER CHECK FAILED: forbidden phrase {phrase!r} appears on "
                    f"{channel.get('channel_slug')}."
                )
                break

    allow_cta = channel.get("allow_cta", True)
    if allow_cta is False:
        cta_markers = (
            "subscribe",
            "suscríbete",
            "suscribete",
            "follow me",
            "like and subscribe",
        )
        closer = manifest.get("closer")
        closer_text = ""
        if isinstance(closer, dict):
            closer_text = str(closer.get("text") or "")
        elif isinstance(closer, str):
            closer_text = closer
        if closer_text.strip():
            errors.append(
                "CLOSER CHECK FAILED: this channel forbids a CTA/closer, "
                f"but the manifest declares {closer_text!r}."
            )
        for text in texts:
            lowered = normalize(text)
            if any(marker in lowered for marker in cta_markers):
                errors.append(
                    "CLOSER CHECK FAILED: this channel forbids CTAs, "
                    f"but spoken/on-screen text contains a call to action: {text!r}."
                )
                break

    for line in dialogue:
        text = str(line.get("text") or "")
        if not text or not doom_closer_in(text):
            continue
        speaker = line.get("speaker")
        if line.get("scan_only") and not speaker:
            if not channel_allows_doom_closer(channel):
                errors.append(
                    "CLOSER CHECK FAILED: Doctor Doom's signature closer appears on a channel "
                    "that is not allowed to use it."
                )
            continue
        if not channel_allows_doom_closer(channel):
            errors.append(
                "CLOSER CHECK FAILED: Doctor Doom's signature closer is not allowed on "
                f"{channel.get('channel_slug')}."
            )
        if not is_doctor_doom(speaker):
            errors.append(
                "CLOSER CHECK FAILED: Doctor Doom's closer must be spoken by "
                f"'Doctor Doom', not {speaker!r}."
            )

    if isinstance(closer_cfg, dict) and closer_cfg.get("text"):
        required = str(closer_cfg["text"])
        speaker_only = closer_cfg.get("speaker_only")
        found = False
        for line in dialogue:
            if line.get("scan_only"):
                continue
            if contains_phrase(str(line.get("text") or ""), required):
                found = True
                if speaker_only and not (
                    speaker_key(line.get("speaker")) == speaker_key(speaker_only)
                    or (is_doctor_doom(speaker_only) and is_doctor_doom(line.get("speaker")))
                ):
                    errors.append(
                        "CLOSER CHECK FAILED: closer "
                        f"{required!r} must be spoken only by {speaker_only!r}, "
                        f"not {line.get('speaker')!r}."
                    )
        required_when = closer_cfg.get("required_when_speaker_present") or speaker_only
        doom_must_close = bool(speaker_only) and is_doctor_doom(speaker_only or required_when)
        if not found:
            if doom_must_close and not doctor_doom_speaks(manifest):
                # Narration-only masters skip Doom's closer when Doom never speaks.
                pass
            else:
                errors.append(
                    f"CLOSER CHECK FAILED: episode is missing the required closer {required!r}."
                )

    return errors


def declared_winner(manifest: dict[str, Any]) -> str:
    for key in ("winner", "declared_winner", "explicit_winner"):
        value = manifest.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
        if isinstance(value, dict):
            name = value.get("name") or value.get("winner")
            if isinstance(name, str) and name.strip():
                return name.strip()
    battle = manifest.get("battle")
    if isinstance(battle, dict):
        value = battle.get("winner") or battle.get("declared_winner")
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def is_battle_episode(channel: dict[str, Any], manifest: dict[str, Any]) -> bool:
    if manifest.get("is_battle") is True:
        return True
    fmt = normalize(manifest.get("format") or manifest.get("episode_type") or "")
    if fmt in {"battle", "who wins", "who_wins", "clash", "fight"}:
        return True
    require = channel.get("require_explicit_winner")
    closer = channel.get("closer")
    if isinstance(closer, dict) and closer.get("require_explicit_winner"):
        require = True
    if require and channel.get("channel_slug") == "crossover-clash":
        # Crossover Clash episodes are battle Shorts unless marked otherwise.
        if manifest.get("is_battle") is False:
            return False
        if fmt in {"non_battle", "non-battle", "promo"}:
            return False
        return True
    return bool(require) and fmt in {"battle", "who wins", "who_wins", "clash", "fight"}


def check_winner(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    require = bool(channel.get("require_explicit_winner"))
    closer = channel.get("closer")
    if isinstance(closer, dict) and closer.get("require_explicit_winner"):
        require = True
    if not require:
        return []
    if not is_battle_episode(channel, manifest):
        return []
    if declared_winner(manifest):
        return []
    return [
        "WINNER CHECK FAILED: Crossover Clash battle episode lacks an explicit declared winner."
        if channel.get("channel_slug") == "crossover-clash"
        else "WINNER CHECK FAILED: battle episode lacks an explicit declared winner."
    ]


def caption_margins(manifest: dict[str, Any]) -> dict[str, Any]:
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    margins = (
        manifest.get("caption_margins")
        or video.get("caption_margins")
        or (manifest.get("captions") if isinstance(manifest.get("captions"), dict) else {}).get("margins")
        or {}
    )
    return margins if isinstance(margins, dict) else {}


def iter_clips(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    clips = manifest.get("clips") or video.get("clips") or []
    if not isinstance(clips, list):
        return []
    return [clip for clip in clips if isinstance(clip, dict)]


def clip_is_widescreen(clip: dict[str, Any]) -> bool:
    if clip.get("widescreen") is True:
        return True
    aspect = normalize(clip.get("source_aspect") or clip.get("aspect") or clip.get("aspect_ratio") or "")
    if aspect in WIDE_ASPECTS:
        return True
    width = clip.get("source_width") or clip.get("width")
    height = clip.get("source_height") or clip.get("height")
    try:
        if width and height and float(width) > float(height):
            return True
    except (TypeError, ValueError):
        return False
    return False


def framing_value(clip: dict[str, Any]) -> str:
    return normalize(
        clip.get("framing")
        or clip.get("widescreen_framing")
        or clip.get("fit")
        or clip.get("crop_mode")
        or ""
    )


def check_video(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    video_cfg = channel.get("video") or {}
    required_margins = video_cfg.get("caption_margins") or {"left": 90, "right": 90}
    min_left = int(required_margins.get("left", 90))
    min_right = int(required_margins.get("right", 90))
    margins = caption_margins(manifest)
    if not margins:
        errors.append(
            "CAPTION CHECK FAILED: caption margins are missing; "
            f"left and right must be at least {min_left}."
        )
    else:
        try:
            left = int(margins.get("left"))
            right = int(margins.get("right"))
        except (TypeError, ValueError):
            errors.append("CAPTION CHECK FAILED: caption margins must be integers.")
        else:
            if left < min_left or right < min_right:
                errors.append(
                    "CAPTION CHECK FAILED: caption margins are too tight "
                    f"(left={left}, right={right}; minimum {min_left}/{min_right})."
                )

    required_framing = normalize(video_cfg.get("widescreen_framing") or FULL_BLEED_FRAMING)
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    manifest_framing = normalize(
        manifest.get("widescreen_framing") or video.get("widescreen_framing") or ""
    )
    if manifest_framing and manifest_framing != required_framing:
        errors.append(
            "FRAMING CHECK FAILED: widescreen_framing must be "
            f"{required_framing} (100% full-bleed 9:16 subject-centered, "
            f"zero blurred or letterbox bars), not {manifest_framing}."
        )
    if video.get("blurred_background") or video.get("letterbox") or video.get("bars"):
        errors.append(
            "FRAMING CHECK FAILED: widescreen clips must fill the 9:16 frame with "
            "zero blurred or letterbox bars."
        )

    clips = iter_clips(manifest)
    for clip in clips:
        if not clip_is_widescreen(clip):
            continue
        framing = framing_value(clip)
        clip_id = clip.get("id") or clip.get("name") or "unnamed clip"
        if clip.get("blurred_background") or clip.get("letterbox") or clip.get("bars"):
            errors.append(
                f"FRAMING CHECK FAILED: widescreen clip {clip_id!r} uses blurred or "
                "letterbox bars. Use 100% full-bleed 9:16 subject-centered framing."
            )
        if not framing:
            errors.append(
                f"FRAMING CHECK FAILED: widescreen clip {clip_id!r} is missing framing; "
                f"use {required_framing}."
            )
            continue
        if framing != required_framing or framing in FORBIDDEN_FRAMING:
            errors.append(
                f"FRAMING CHECK FAILED: widescreen clip {clip_id!r} uses {framing!r} "
                f"instead of {required_framing} (full-bleed 9:16 subject-centered, "
                "zero blurred or letterbox bars)."
            )
    return errors


def pinned_source_path(manifest: dict[str, Any]) -> str:
    dub = manifest.get("dub") if isinstance(manifest.get("dub"), dict) else {}
    for value in (
        manifest.get("pinned_source_video"),
        manifest.get("source_video"),
        manifest.get("source_footage_path"),
        dub.get("pinned_source_video"),
        dub.get("source_video"),
        dub.get("source_footage_path"),
    ):
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def episode_is_dub(channel: dict[str, Any], manifest: dict[str, Any]) -> bool:
    if (channel.get("dub_rules") or {}).get("require_pinned_source_video"):
        return True
    if manifest.get("is_dub") is True:
        return True
    fmt = normalize(manifest.get("format") or "")
    return fmt in {"dub", "spanish_dub", "spanish-dub"}


def check_dub(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    if not episode_is_dub(channel, manifest):
        return []
    path = pinned_source_path(manifest)
    if path:
        return []
    return [
        "DUB CHECK FAILED: dub episode omits the pinned source video path. "
        "Pin the exact original published English source footage path."
    ]


def audio_qa_report(manifest: dict[str, Any]) -> dict[str, Any] | None:
    audio = manifest.get("audio") if isinstance(manifest.get("audio"), dict) else {}
    for candidate in (
        manifest.get("audio_qa"),
        manifest.get("audio_qa_report"),
        audio.get("qa_report"),
        audio.get("audio_qa"),
        audio.get("qa"),
    ):
        if isinstance(candidate, dict):
            return candidate
        if isinstance(candidate, str) and candidate.strip():
            path = Path(candidate)
            if not path.is_absolute():
                # Relative paths are resolved later by the caller if needed.
                return {"_report_path": candidate}
            if path.exists():
                loaded = load_json(path)
                return loaded if isinstance(loaded, dict) else None
    return None


def qa_passed(report: dict[str, Any]) -> bool:
    if report.get("passed") is True:
        return True
    if report.get("passed") is False:
        return False
    status = normalize(report.get("status") or report.get("result") or report.get("qa") or "")
    if status in PASS_VALUES:
        return True
    if status in {"fail", "failed", "error", "false"}:
        return False
    return False


def check_audio(channel: dict[str, Any], manifest: dict[str, Any], manifest_path: Path) -> list[str]:
    errors: list[str] = []
    audio_cfg = channel.get("audio") or {}
    if not audio_cfg.get("require_audio_qa_pass", True):
        return errors

    report = audio_qa_report(manifest)
    if report and report.get("_report_path"):
        raw_path = Path(str(report["_report_path"]))
        candidates = [
            raw_path,
            manifest_path.parent / raw_path,
            REPO_ROOT / raw_path,
        ]
        loaded = None
        for candidate in candidates:
            if candidate.exists():
                data = load_json(candidate)
                if isinstance(data, dict):
                    loaded = data
                    break
        report = loaded

    if not report:
        errors.append("AUDIO QA CHECK FAILED: audio QA report is missing.")
        return errors
    if not qa_passed(report):
        errors.append("AUDIO QA CHECK FAILED: audio QA report is missing a pass or the report failed.")
        return errors

    target = audio_cfg.get("target_lufs")
    max_peak = audio_cfg.get("max_true_peak_dbtp")
    lufs = report.get("integrated_lufs", report.get("lufs"))
    peak = report.get("true_peak_dbtp", report.get("true_peak"))
    try:
        if target is not None and lufs is not None and abs(float(lufs) - float(target)) > 1.0:
            errors.append(
                f"AUDIO QA CHECK FAILED: integrated loudness {lufs} LUFS is off the {target} LUFS target."
            )
    except (TypeError, ValueError):
        errors.append("AUDIO QA CHECK FAILED: integrated loudness value is not numeric.")
    try:
        if max_peak is not None and peak is not None and float(peak) > float(max_peak):
            errors.append(
                f"AUDIO QA CHECK FAILED: true peak {peak} dBTP exceeds {max_peak} dBTP."
            )
    except (TypeError, ValueError):
        errors.append("AUDIO QA CHECK FAILED: true peak value is not numeric.")

    music_rule = audio_cfg.get("music_source")
    audio = manifest.get("audio") if isinstance(manifest.get("audio"), dict) else {}
    music_source = audio.get("music_source") or manifest.get("music_source")
    if music_rule == "youtube_audio_library_only" and music_source:
        allowed = {
            "youtube_audio_library",
            "youtube_audio_library_only",
            "youtube audio library",
            "none",
            "no_music",
        }
        if normalize(music_source) not in allowed:
            errors.append(
                "AUDIO QA CHECK FAILED: music_source must be the YouTube Audio Library only, "
                f"not {music_source!r}."
            )
    return errors


def check_identity(channel: dict[str, Any], manifest: dict[str, Any], channel_slug: str) -> list[str]:
    errors: list[str] = []
    manifest_slug = manifest.get("channel_slug") or manifest.get("channel")
    if manifest_slug and canonical_channel_slug(str(manifest_slug)) != canonical_channel_slug(channel_slug):
        errors.append(
            f"CHANNEL CHECK FAILED: manifest channel {manifest_slug!r} does not match --channel {channel_slug!r}."
        )
    language = channel.get("language")
    if language and manifest.get("language") and manifest.get("language") != language:
        errors.append(
            f"CHANNEL CHECK FAILED: manifest language {manifest.get('language')!r} "
            f"does not match channel language {language!r}."
        )
    return errors


def run_checks(
    channel_slug: str,
    manifest: dict[str, Any],
    *,
    channels_dir: Path,
    manifest_path: Path,
) -> list[str]:
    channel = load_channel(channel_slug, channels_dir)
    errors: list[str] = []
    errors.extend(check_identity(channel, manifest, canonical_channel_slug(channel_slug)))
    errors.extend(check_voices(channel, manifest))
    errors.extend(check_closer_and_phrases(channel, manifest))
    errors.extend(check_winner(channel, manifest))
    errors.extend(check_video(channel, manifest))
    errors.extend(check_dub(channel, manifest))
    errors.extend(check_audio(channel, manifest, manifest_path))
    # Deduplicate while preserving order.
    seen = set()
    unique = []
    for error in errors:
        if error not in seen:
            seen.add(error)
            unique.append(error)
    return unique


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate an episode manifest against a channel's locked channel.json rules."
    )
    parser.add_argument("--channel", required=True, help="Channel slug, e.g. multiverse-what-ifs")
    parser.add_argument("--manifest", required=True, help="Path to episode_manifest.json")
    parser.add_argument(
        "--channels-dir",
        default=str(REPO_ROOT / "channels"),
        help="Directory that contains channel folders (default: <repo>/channels)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest_path = Path(args.manifest)
    channels_dir = Path(args.channels_dir)
    try:
        manifest = load_json(manifest_path)
        if not isinstance(manifest, dict):
            raise PreflightError("Episode manifest must be a JSON object.")
        errors = run_checks(
            args.channel,
            manifest,
            channels_dir=channels_dir,
            manifest_path=manifest_path,
        )
    except PreflightError as exc:
        print(f"PREFLIGHT FAIL: {exc}", file=sys.stderr)
        return 2

    if errors:
        print(f"PREFLIGHT FAIL: {args.channel} ({len(errors)} issue(s))")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"PREFLIGHT PASS: {args.channel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
