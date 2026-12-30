#!/usr/bin/env python3
"""Pre-flight validator for a studio episode manifest.

Loads channels/<slug>/channel.json and checks the episode against the locked
channel rules. Python 3 standard library only.

Usage:
  python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>
  python3 scripts/preflight_check.py --channel <slug> --publish-dir <build-dir> --format short
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import publish_thumbnail  # noqa: E402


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
DROPPED_SUBSCRIBE_CLOSERS = DOOM_CLOSER_MARKERS + (
    "subscribe to crossover clash",
    "subscribe to crossover clash... for the next clash",
)
SUBSCRIBE_CTA_MARKERS = (
    "subscribe",
    "suscríbete",
    "suscribete",
    "like and subscribe",
)
OVERZOOM_FRAMING = {
    "overzoom",
    "over_zoom",
    "over-zoomed",
    "overly_tight",
    "tight_face_crop",
    "face_crop",
    "head_crop",
    "cropped_zoom",
    "crop_zoom",
}
LONG_FORM_FORMATS = {"long_form", "long-form", "longform", "widescreen"}
HOUSEHOLD_MCU_FALLBACK = (
    "doctor doom",
    "doom",
    "iron man",
    "captain america",
    "thor",
    "hulk",
    "spider-man",
    "spiderman",
    "black panther",
    "doctor strange",
    "thanos",
    "loki",
    "magneto",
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
HASHTAG_TOKEN_RE = re.compile(r"(?<!\w)#(\w+)", re.UNICODE)
DEFAULT_DESCRIPTION_HASHTAGS_MIN = 3
DEFAULT_DESCRIPTION_HASHTAGS_MAX = 5
LOCKED_PRODUCTION_MODES = {
    "comic-panel-recaps": "four_station_production_line",
    "multiverse-what-ifs": "four_station_production_line",
    "multiverso-que-pasaria-si": "four_station_production_line",
    "crossover-clash": "self_contained",
}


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
        if voices.get("require_spoken_voices", True) is False:
            return errors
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


def dropped_subscribe_closer_in(text: str) -> bool:
    return any(contains_phrase(text, marker) for marker in DROPPED_SUBSCRIBE_CLOSERS)


def subscribe_cta_in(text: str) -> bool:
    lowered = normalize(text)
    return any(marker in lowered for marker in SUBSCRIBE_CTA_MARKERS)


def manifest_closer_text(manifest: dict[str, Any]) -> str:
    closer = manifest.get("closer")
    if isinstance(closer, dict):
        return str(closer.get("text") or "").strip()
    if isinstance(closer, str):
        return closer.strip()
    return ""


def manifest_closer_speaker(manifest: dict[str, Any]) -> str:
    closer = manifest.get("closer")
    if isinstance(closer, dict):
        return str(closer.get("speaker") or closer.get("speaker_only") or "").strip()
    return str(manifest.get("closer_speaker") or "").strip()


def spoken_script_lines(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    lines: list[dict[str, Any]] = []
    for key in ("dialogue", "lines", "script"):
        raw = manifest.get(key)
        if isinstance(raw, list):
            for item in raw:
                if isinstance(item, dict):
                    lines.append(item)
                elif isinstance(item, str):
                    lines.append({"text": item})
    return lines


def final_spoken_line(manifest: dict[str, Any]) -> dict[str, Any] | None:
    lines = spoken_script_lines(manifest)
    return lines[-1] if lines else None


def speakers_match(left: Any, right: Any) -> bool:
    if not left or not right:
        return False
    if speaker_key(left) == speaker_key(right):
        return True
    return is_doctor_doom(left) and is_doctor_doom(right)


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

    for text in texts:
        if dropped_subscribe_closer_in(text):
            errors.append(
                "CLOSER CHECK FAILED: spoken Subscribe CTA closers are dropped studio-wide, "
                f"but text still contains {text!r}."
            )
            break

    allow_cta = channel.get("allow_cta", True)
    if allow_cta is False:
        cta_markers = SUBSCRIBE_CTA_MARKERS + ("follow me", "follow for")
        for text in texts:
            lowered = normalize(text)
            if any(marker in lowered for marker in cta_markers):
                errors.append(
                    "CLOSER CHECK FAILED: this channel forbids CTAs, "
                    f"but spoken/on-screen text contains a call to action: {text!r}."
                )
                break

    closer_text = manifest_closer_text(manifest)
    closer_speaker = manifest_closer_speaker(manifest)
    story_specific = isinstance(closer_cfg, dict) and (
        closer_cfg.get("type") == "story_specific" or closer_cfg.get("required") is True
    )
    if story_specific and is_long_form(manifest):
        story_specific = False
    if story_specific:
        spoken_lines = spoken_script_lines(manifest)
        if not spoken_lines:
            errors.append(
                "CLOSER CHECK FAILED: Shorts need spoken dialogue; a closer-only manifest is not enough."
            )
        if not closer_text:
            errors.append(
                "CLOSER CHECK FAILED: episode is missing the required story-specific closer."
            )
        else:
            if subscribe_cta_in(closer_text) or dropped_subscribe_closer_in(closer_text):
                errors.append(
                    "CLOSER CHECK FAILED: closer must be a story-specific line with zero Subscribe CTA, "
                    f"not {closer_text!r}."
                )
            found = False
            for line in spoken_script_lines(manifest):
                if contains_phrase(str(line.get("text") or ""), closer_text):
                    found = True
                    break
            if not found:
                errors.append(
                    "CLOSER CHECK FAILED: story-specific closer "
                    f"{closer_text!r} is missing from the spoken dialogue."
                )
            speaker_only = closer_cfg.get("speaker_only")
            require_doom = bool(closer_cfg.get("require_doom_last_word"))
            final_line = final_spoken_line(manifest)
            actual_speaker = str((final_line or {}).get("speaker") or "").strip()
            actual_text = str((final_line or {}).get("text") or "")
            if closer_text and final_line and not contains_phrase(actual_text, closer_text):
                errors.append(
                    "CLOSER CHECK FAILED: the final spoken dialogue line must be the "
                    f"story-specific closer {closer_text!r}."
                )
            if closer_speaker and actual_speaker and not speakers_match(closer_speaker, actual_speaker):
                errors.append(
                    "CLOSER CHECK FAILED: declared closer speaker "
                    f"{closer_speaker!r} does not match the final dialogue speaker {actual_speaker!r}."
                )
            if (speaker_only or require_doom) and closer_text:
                expected = speaker_only or "Doctor Doom"
                if not speakers_match(actual_speaker, expected):
                    errors.append(
                        "CLOSER CHECK FAILED: story-specific closer must be spoken by "
                        f"{expected!r}, not {actual_speaker!r}."
                    )
                if closer_speaker and not speakers_match(closer_speaker, expected):
                    errors.append(
                        "CLOSER CHECK FAILED: story-specific closer must be spoken by "
                        f"{expected!r}, not {closer_speaker!r}."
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
        if not found:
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


def is_long_form(manifest: dict[str, Any]) -> bool:
    if manifest.get("is_long_form") is True:
        return True
    fmt = normalize(manifest.get("format") or manifest.get("episode_type") or "")
    if fmt in LONG_FORM_FORMATS:
        return True
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    resolution = str(video.get("resolution") or manifest.get("resolution") or "").replace(" ", "")
    return resolution in {"1920x1080", "1920×1080", "3840x2160", "3840×2160"}


def srt_path(manifest: dict[str, Any]) -> str:
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    captions = manifest.get("captions") if isinstance(manifest.get("captions"), dict) else {}
    for value in (
        manifest.get("srt"),
        manifest.get("srt_path"),
        manifest.get("caption_track"),
        video.get("srt"),
        video.get("srt_path"),
        captions.get("srt"),
        captions.get("path"),
    ):
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def burned_in_captions(manifest: dict[str, Any]) -> bool:
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    captions = manifest.get("captions")
    if manifest.get("burned_in_captions") is True or video.get("burned_in_captions") is True:
        return True
    if isinstance(captions, dict) and captions.get("burned_in") is True:
        return True
    return False


def iter_chapters(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    chapters = manifest.get("chapters") or []
    if not isinstance(chapters, list):
        return []
    return [chapter for chapter in chapters if isinstance(chapter, dict)]


def chapter_field(chapter: dict[str, Any], *keys: str) -> str:
    for key in keys:
        value = chapter.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def check_long_form(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    if not is_long_form(manifest):
        return []
    errors: list[str] = []
    long_form_cfg = channel.get("long_form") or {}
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    required_resolution = str(long_form_cfg.get("resolution") or "1920x1080")
    allowed_resolutions = [
        str(item).replace(" ", "")
        for item in (long_form_cfg.get("allowed_resolutions") or [required_resolution])
        if str(item).strip()
    ]
    allowed_normalized = set()
    for item in allowed_resolutions:
        allowed_normalized.add(item)
        allowed_normalized.add(item.replace("x", "×"))
    required_fps = int(long_form_cfg.get("fps") or 30)
    resolution = str(video.get("resolution") or manifest.get("resolution") or "").replace(" ", "")
    fps = video.get("fps") or manifest.get("fps")
    if resolution and resolution not in allowed_normalized:
        errors.append(
            "LONG-FORM CHECK FAILED: long-form resolution must be "
            f"{' or '.join(allowed_resolutions)}, not {resolution}."
        )
    if not resolution:
        errors.append(
            f"LONG-FORM CHECK FAILED: long-form resolution must be {required_resolution}."
        )
    try:
        if fps is not None and int(fps) != required_fps:
            errors.append(
                f"LONG-FORM CHECK FAILED: long-form fps must be {required_fps}, not {fps}."
            )
    except (TypeError, ValueError):
        errors.append("LONG-FORM CHECK FAILED: long-form fps must be an integer.")
    if fps is None:
        errors.append(f"LONG-FORM CHECK FAILED: long-form fps must be {required_fps}.")
    if burned_in_captions(manifest) or long_form_cfg.get("burned_in_captions") is True:
        errors.append(
            "LONG-FORM CHECK FAILED: long-form 16:9 videos stay clean widescreen with "
            "NO burned-in captions."
        )
    if long_form_cfg.get("require_srt", True):
        path = srt_path(manifest)
        if not path or not path.lower().endswith(".srt"):
            errors.append(
                "LONG-FORM CHECK FAILED: long-form videos must upload a matching .srt "
                "closed-caption track."
            )
    if long_form_cfg.get("chapter_micro_payoffs", True):
        chapters = iter_chapters(manifest)
        if not chapters:
            errors.append(
                "LONG-FORM CHECK FAILED: long-form narration must declare chapter-by-chapter "
                "micro-payoffs."
            )
        for index, chapter in enumerate(chapters, start=1):
            beat = chapter_field(chapter, "story_beat", "canon_beat", "beat")
            explanation = chapter_field(
                chapter, "explanation", "why_it_matters", "explanation_of_the_explanation"
            )
            curiosity = chapter_field(
                chapter, "curiosity_forward", "next_chapter_hook", "curiosity_pump"
            )
            missing = []
            if not beat:
                missing.append("story/canon beat")
            if not explanation:
                missing.append("plain-stakes explanation")
            if not curiosity:
                missing.append("curiosity pump into the next chapter")
            if missing:
                errors.append(
                    "LONG-FORM CHECK FAILED: chapter "
                    f"{index} is missing {', '.join(missing)}."
                )
    return errors


def check_face_safe_framing(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    if not channel.get("face_safe_comic_panels"):
        return []
    errors: list[str] = []
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    if video.get("faces_cropped") or video.get("heads_cropped") or manifest.get("faces_cropped"):
        errors.append(
            "FRAMING CHECK FAILED: face-safe comic-panel framing forbids cropping heads or faces."
        )
    for clip in iter_clips(manifest):
        clip_id = clip.get("id") or clip.get("name") or "unnamed clip"
        framing = framing_value(clip)
        if (
            clip.get("faces_cropped")
            or clip.get("heads_cropped")
            or clip.get("face_safe") is False
            or framing in OVERZOOM_FRAMING
        ):
            errors.append(
                "FRAMING CHECK FAILED: comic-panel clip "
                f"{clip_id!r} over-zooms so heads or faces are cropped. "
                "Zoom out so faces stay clearly visible."
            )
    return errors


def check_household_hook(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    hook_cfg = channel.get("hook") or {}
    if not hook_cfg.get("first_2_seconds_household_mcu_name"):
        return []
    if is_long_form(manifest):
        return []
    names = [
        normalize(name)
        for name in (hook_cfg.get("household_mcu_names") or HOUSEHOLD_MCU_FALLBACK)
        if str(name).strip()
    ]
    hook = manifest.get("hook") if isinstance(manifest.get("hook"), dict) else {}
    spoken = spoken_script_lines(manifest)
    first_line = str((spoken[0].get("text") if spoken else "") or "")
    opening = " ".join(
        part
        for part in (
            str(hook.get("first_2_seconds") or ""),
            str(manifest.get("hook_line") or ""),
            str(manifest.get("opening_line") or ""),
            first_line,
        )
        if part
    )
    haystack = normalize(opening)
    if any(name and re.search(rf"(?<!\w){re.escape(name)}(?!\w)", haystack) for name in names):
        return []
    return [
        "HOOK CHECK FAILED: Multiverse What Ifs Shorts must open in the first 2 seconds "
        "with an MCU household name."
    ]


def check_comic_source(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    source_cfg = channel.get("comic_source") or {}
    if not source_cfg:
        return []
    errors: list[str] = []
    required_host = normalize(source_cfg.get("required_host") or "")
    forbidden_hosts = [normalize(host) for host in (source_cfg.get("forbidden_hosts") or [])]
    blobs = [
        str(manifest.get("comic_source") or ""),
        str(manifest.get("panel_source") or ""),
        str((manifest.get("video") or {}).get("comic_source") or "")
        if isinstance(manifest.get("video"), dict)
        else "",
    ]
    for clip in iter_clips(manifest):
        blobs.append(str(clip.get("comic_source") or clip.get("source") or clip.get("panel_source") or ""))
        if clip.get("ai_generated_comic_art") is True or clip.get("ai_generated") is True:
            errors.append(
                "COMIC SOURCE CHECK FAILED: AI-generated comic art is forbidden. "
                "Use untouched real panels from marvelcomicsapp.com."
            )
    haystack = normalize(" ".join(blobs))
    if haystack:
        for host in forbidden_hosts:
            if host and host in haystack:
                errors.append(
                    f"COMIC SOURCE CHECK FAILED: legacy comic host {host!r} is forbidden. "
                    "Use marvelcomicsapp.com."
                )
        if required_host and required_host not in haystack and any(
            token in haystack for token in ("marvel", "comic", "webtoon", "read.")
        ):
            errors.append(
                "COMIC SOURCE CHECK FAILED: comic panels must come from "
                f"{source_cfg.get('required_host')}."
            )
    if manifest.get("ai_generated_comic_art") is True:
        errors.append(
            "COMIC SOURCE CHECK FAILED: AI-generated comic art is forbidden. "
            "Use untouched real panels from marvelcomicsapp.com."
        )
    return errors


def check_video(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    if is_long_form(manifest):
        return []
    errors: list[str] = []
    video_cfg = channel.get("video") or {}
    required_margins = video_cfg.get("caption_margins") or {"left": 90, "right": 90}
    min_left = int(required_margins.get("left", 90))
    min_right = int(required_margins.get("right", 90))
    margins = caption_margins(manifest)
    captions_optional = bool(video_cfg.get("captions_optional"))
    if not margins:
        if captions_optional:
            margins = {"left": min_left, "right": min_right}
        else:
            errors.append(
                "CAPTION CHECK FAILED: caption margins are missing; "
                f"left and right must be at least {min_left}."
            )
            margins = {}
    if margins:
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
    if music_rule == "original_royalty_free_or_youtube_audio_library" and music_source:
        allowed = {
            "youtube_audio_library",
            "youtube_audio_library_only",
            "youtube audio library",
            "original",
            "original_royalty_free",
            "royalty_free",
            "royalty-free",
            "original_royalty_free_or_youtube_audio_library",
            "none",
            "no_music",
        }
        if normalize(music_source) not in allowed:
            errors.append(
                "AUDIO QA CHECK FAILED: music_source must be original, royalty-free, "
                f"or the YouTube Audio Library, not {music_source!r}."
            )
    return errors


def shorts_daily_cap(channel: dict[str, Any]) -> int | None:
    approval = channel.get("approval") or {}
    cadence = channel.get("cadence") or {}
    for value in (
        approval.get("max_shorts_per_day"),
        cadence.get("shorts_per_day"),
        approval.get("max_posts_per_day"),
    ):
        if value is not None:
            try:
                return int(value)
            except (TypeError, ValueError):
                return None
    return None


def shorts_min_gap_hours(channel: dict[str, Any]) -> float | None:
    approval = channel.get("approval") or {}
    cadence = channel.get("cadence") or {}
    for value in (
        approval.get("min_hours_between_shorts"),
        cadence.get("min_hours_between_shorts"),
        approval.get("min_hours_between_posts"),
    ):
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
    return None


def check_cadence(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    approval = channel.get("approval") or {}
    if is_long_form(manifest):
        target = approval.get("target_longform_per_day")
        cadence = channel.get("cadence") or {}
        if target is None:
            target = cadence.get("long_form_per_day_min")
        posted = manifest.get("longform_posted_today")
        try:
            if target is not None and posted is not None and int(posted) < 0:
                errors.append("CADENCE CHECK FAILED: longform_posted_today cannot be negative.")
        except (TypeError, ValueError):
            errors.append("CADENCE CHECK FAILED: longform_posted_today must be an integer.")
        return errors

    cap = shorts_daily_cap(channel)
    posted = manifest.get("shorts_posted_today", manifest.get("posts_today"))
    try:
        if cap is not None and posted is not None and int(posted) >= cap:
            errors.append(
                "CADENCE CHECK FAILED: Shorts daily cap is "
                f"{cap}; this channel already has {posted} Shorts today. "
                "Long-form videos do not count against the Shorts cap."
            )
    except (TypeError, ValueError):
        errors.append("CADENCE CHECK FAILED: shorts_posted_today must be an integer.")

    gap = shorts_min_gap_hours(channel)
    hours_since = manifest.get("hours_since_last_short", manifest.get("hours_since_last_post"))
    try:
        if gap is not None and hours_since is not None and float(hours_since) < gap:
            errors.append(
                "CADENCE CHECK FAILED: Shorts need at least "
                f"{gap:g} hours between posts; only {hours_since} hours have passed."
            )
    except (TypeError, ValueError):
        errors.append("CADENCE CHECK FAILED: hours_since_last_short must be numeric.")
    return errors


def thumbnail_block(manifest: dict[str, Any]) -> dict[str, Any]:
    thumbnail = manifest.get("thumbnail")
    if isinstance(thumbnail, dict):
        return thumbnail
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    nested = video.get("thumbnail")
    return nested if isinstance(nested, dict) else {}


def paired_longform(manifest: dict[str, Any]) -> dict[str, Any]:
    for key in ("paired_longform", "paired_episode", "promotes_longform"):
        value = manifest.get(key)
        if isinstance(value, dict):
            return value
        if value is True:
            return {"paired": True}
    return {}


def fold_apostrophes(text: str) -> str:
    return (
        str(text or "")
        .replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u02bc", "'")
        .replace("`", "'")
    )


def later_part_tease(text: str, current_part: int | None) -> bool:
    lowered = normalize(fold_apostrophes(text))
    generic = (
        "next part",
        "siguiente parte",
        "part 2",
        "parte 2",
    )
    if any(needle in lowered for needle in generic):
        if current_part is None or current_part < 2:
            return True
    if current_part is None:
        return "part 2" in lowered or "parte 2" in lowered
    next_part = current_part + 1
    needles = (
        f"part {next_part}",
        f"parte {next_part}",
        f"part{next_part}",
    )
    return any(needle in lowered for needle in needles)


def spoken_and_script_texts(manifest: dict[str, Any]) -> list[str]:
    texts = collect_texts(manifest)
    for key in ("script", "script_text", "narration"):
        value = manifest.get(key)
        if isinstance(value, str) and value.strip():
            texts.append(value)
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, str) and item.strip():
                    texts.append(item)
                elif isinstance(item, dict) and item.get("text"):
                    texts.append(str(item.get("text")))
    return texts


def extract_hashtags(text: str) -> list[str]:
    """Return unique YouTube-style hashtags that contain at least one letter.

    Issue markers such as ``#1`` are ignored so comic titles can keep issue numbers.
    """
    tags: list[str] = []
    seen: set[str] = set()
    for match in HASHTAG_TOKEN_RE.finditer(str(text or "")):
        token = match.group(1)
        if not any(ch.isalpha() for ch in token):
            continue
        key = token.casefold()
        if key in seen:
            continue
        seen.add(key)
        tags.append(token)
    return tags


def check_hashtags(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    packaging = channel.get("packaging") or {}
    errors: list[str] = []
    title = str(manifest.get("title") or "")
    forbid_title_hashtags = packaging.get("forbid_title_hashtags", True)
    if forbid_title_hashtags:
        title_tags = extract_hashtags(title)
        if title_tags:
            rendered = ", ".join(f"#{tag}" for tag in title_tags)
            errors.append(
                "TITLE CHECK FAILED: video titles must not contain hashtags "
                f"({rendered}). Put 3 to 5 targeted, niche-relevant hashtags at the "
                "bottom of the description instead."
            )

    if "description" not in manifest:
        return errors
    description = manifest.get("description")
    if not isinstance(description, str):
        return errors

    min_tags = packaging.get("description_hashtags_min", DEFAULT_DESCRIPTION_HASHTAGS_MIN)
    max_tags = packaging.get("description_hashtags_max", DEFAULT_DESCRIPTION_HASHTAGS_MAX)
    try:
        min_tags = int(min_tags)
        max_tags = int(max_tags)
    except (TypeError, ValueError):
        min_tags = DEFAULT_DESCRIPTION_HASHTAGS_MIN
        max_tags = DEFAULT_DESCRIPTION_HASHTAGS_MAX

    tags = extract_hashtags(description)
    count = len(tags)
    if count < min_tags or count > max_tags:
        errors.append(
            "DESCRIPTION CHECK FAILED: description metadata must include "
            f"{min_tags} to {max_tags} targeted, niche-relevant hashtags "
            f"at the bottom (found {count}). Never fewer than {min_tags}, never spammy."
        )
    return errors


def check_packaging(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    packaging = channel.get("packaging") or {}
    if not packaging:
        return []
    errors: list[str] = []
    max_title = packaging.get("max_title_chars")
    title = str(manifest.get("title") or "").strip()
    if max_title is not None:
        if not title:
            errors.append(
                "TITLE CHECK FAILED: title is missing; keep titles short, punchy, "
                f"and <= {int(max_title)} characters."
            )
        elif len(title) > int(max_title):
            errors.append(
                "TITLE CHECK FAILED: title is too long to stay fully readable "
                f"({len(title)} chars; <= {int(max_title)} / {int(max_title)} chars max)."
            )

    if not is_long_form(manifest):
        margin = packaging.get("shorts_thumbnail_desktop_safe_margin_pct")
        if margin is not None:
            thumb = thumbnail_block(manifest)
            if not thumb:
                errors.append(
                    "THUMBNAIL CHECK FAILED: Shorts thumbnail is missing desktop-safe "
                    f"center-zone metadata; keep at least {int(margin)}% margin from top and bottom."
                )
            else:
                try:
                    top = float(thumb.get("top_margin_pct"))
                    bottom = float(thumb.get("bottom_margin_pct"))
                except (TypeError, ValueError):
                    errors.append(
                        "THUMBNAIL CHECK FAILED: desktop-safe thumbnail margins must be numeric "
                        f"and at least {int(margin)}% from top and bottom."
                    )
                else:
                    if top < float(margin) or bottom < float(margin):
                        errors.append(
                            "THUMBNAIL CHECK FAILED: Shorts thumbnail text, badge, or key face "
                            f"sits outside the desktop-safe center zone (top={top}, bottom={bottom}; "
                            f"minimum {int(margin)}% from both edges)."
                        )
                if thumb.get("desktop_safe_center_zone") is False:
                    errors.append(
                        "THUMBNAIL CHECK FAILED: Shorts thumbnail is not marked desktop-safe; "
                        "desktop YouTube's Shorts shelf crop must not slice off title text."
                    )

    if packaging.get("paired_shorts_pump_same_episode") and not is_long_form(manifest):
        paired = paired_longform(manifest)
        if paired:
            closer_text = manifest_closer_text(manifest)
            part_raw = paired.get("part") or paired.get("episode_part")
            try:
                current_part = int(part_raw) if part_raw is not None else None
            except (TypeError, ValueError):
                current_part = None
            full_episode_live = paired.get("full_episode_live")
            scan_texts = [closer_text, *spoken_and_script_texts(manifest)]
            if any(later_part_tease(text, current_part) for text in scan_texts if text):
                errors.append(
                    "CLOSER CHECK FAILED: a paired Short must pump its own full long-form "
                    "episode, not tease a future part that is not live yet."
                )
            if full_episode_live is False and any(
                later_part_tease(text, current_part) for text in scan_texts if text
            ):
                errors.append(
                    "CLOSER CHECK FAILED: full_episode_live is false, so the Short cannot "
                    "tease a later part that is not live yet."
                )
            episode_label = str(
                paired.get("episode") or paired.get("title") or paired.get("label") or ""
            ).strip()
            pumps_same = False
            lowered = normalize(closer_text)
            if current_part is not None and (
                f"part {current_part}" in lowered or f"parte {current_part}" in lowered
            ):
                pumps_same = True
            if episode_label and normalize(episode_label) in lowered:
                pumps_same = True
            if "full episode" in lowered or "episodio completo" in lowered:
                pumps_same = True
            if paired.get("pump_phrase") and normalize(paired.get("pump_phrase")) in lowered:
                pumps_same = True
            if not pumps_same:
                errors.append(
                    "CLOSER CHECK FAILED: paired Short closer must pump the same Part / "
                    "full long-form episode."
                )
    return errors


XMEN_CLIP_MARKERS = (
    "x-men: the animated series",
    "x-men the animated series",
    "x-men animated series",
    "x-men: tas",
    "x-men tas",
    "xmen tas",
    "x-men '92",
    "x-men 92",
    "xmen 92",
    "x-men '97",
    "x-men 97",
    "xmen 97",
    "x-men97",
)
MCU_CLIP_MARKERS = (
    "mcu clip",
    "mcu clips",
    "marvel cinematic",
    "marvel studios",
    "avengers: infinity war",
    "avengers infinity war",
    "avengers: endgame",
    "avengers endgame",
    "captain america: civil war",
)
CARTOON_CLIP_MARKERS = (
    "earth's mightiest heroes",
    "earths mightiest heroes",
    "avengers: earth's mightiest heroes",
    "avengers earths mightiest heroes",
    "fantastic four animated",
    "fantastic four cartoon",
    "spider-man: the animated series",
    "spider-man animated",
    "spectacular spider-man",
    "ultimate spider-man",
    "cartoon clip",
    "cartoon clips",
    "animated clip",
    "animated clips",
    "animated series",
    "marvel cartoon",
)
FORBIDDEN_CLIP_KINDS = {
    "mcu",
    "mcu_clip",
    "movie",
    "movie_clip",
    "cartoon",
    "cartoon_clip",
    "animated",
    "animated_clip",
    "animation",
}
CANON_RECAP_FORMATS = {
    "comic_recap",
    "canon_recap",
    "straight_canon",
    "straight-canon",
    "canon_explainer",
    "canon_fight",
    "straight recap",
    "straight_recap",
}


def clip_source_blob(manifest: dict[str, Any]) -> str:
    blobs = [
        str(manifest.get("clip_source") or ""),
        str(manifest.get("footage_source") or ""),
        str(manifest.get("clip_kind") or ""),
    ]
    for clip in iter_clips(manifest):
        blobs.append(str(clip.get("clip_source") or clip.get("source") or clip.get("footage_source") or ""))
        blobs.append(str(clip.get("series") or ""))
        blobs.append(str(clip.get("clip_kind") or clip.get("visual_kind") or clip.get("media_type") or ""))
    return normalize(" ".join(blobs))


def clip_declares_mcu_or_cartoon(clip: dict[str, Any]) -> bool:
    kind = normalize(clip.get("clip_kind") or clip.get("visual_kind") or clip.get("media_type") or "")
    if kind in FORBIDDEN_CLIP_KINDS:
        return True
    return bool(
        clip.get("mcu_clip")
        or clip.get("cartoon_clip")
        or clip.get("animated_clip")
        or clip.get("uses_mcu_clips")
        or clip.get("uses_cartoon_clips")
    )


def check_clip_sources(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    source_cfg = channel.get("clip_sources") or {}
    if not source_cfg:
        return []
    haystack = normalize(fold_apostrophes(clip_source_blob(manifest)))
    errors: list[str] = []
    uses_xmen = any(marker in haystack for marker in XMEN_CLIP_MARKERS)
    if uses_xmen and not (
        source_cfg.get("allow_xmen_tas_92") or source_cfg.get("allow_xmen_97")
    ):
        errors.append(
            "CLIP SOURCE CHECK FAILED: X-Men '92 / X-Men '97 animated clips are not "
            f"allowed on {channel.get('channel_slug')}."
        )

    forbid_mcu = source_cfg.get("allow_mcu_clips") is False
    forbid_cartoon = (
        source_cfg.get("allow_marvel_cartoon_clips") is False
        or source_cfg.get("allow_animated_clips") is False
    )
    if not (forbid_mcu or forbid_cartoon):
        return errors

    declared = bool(
        manifest.get("uses_mcu_clips")
        or manifest.get("uses_cartoon_clips")
        or manifest.get("uses_animated_clips")
        or manifest.get("mcu_clip")
        or manifest.get("cartoon_clip")
    )
    clip_flagged = any(clip_declares_mcu_or_cartoon(clip) for clip in iter_clips(manifest))
    uses_mcu = forbid_mcu and (
        declared or clip_flagged or any(marker in haystack for marker in MCU_CLIP_MARKERS)
    )
    uses_cartoon = forbid_cartoon and (
        declared
        or clip_flagged
        or uses_xmen
        or any(marker in haystack for marker in CARTOON_CLIP_MARKERS)
    )
    if uses_mcu or uses_cartoon:
        errors.append(
            "CLIP SOURCE CHECK FAILED: Comics Lane Truth stays 100% real Marvel Comics / "
            "WEBTOON panels. Cartoon/animated clips and MCU clips are not allowed on "
            f"{channel.get('channel_slug')}."
        )
    return errors


def _as_int(value: Any) -> int | None:
    try:
        if value is None or value is False:
            return None
        return int(value)
    except (TypeError, ValueError):
        return None


def check_canon_sequence(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    workflow = channel.get("canon_workflow") or {}
    if not workflow.get("issue_by_issue_sequential"):
        return []
    errors: list[str] = []
    if manifest.get("skip_ahead") is True or manifest.get("jumped_ahead") is True:
        errors.append(
            "CANON SEQUENCE CHECK FAILED: Comics Lane Truth covers canon issue-by-issue. "
            "Never jump ahead to a later issue before earlier parts are produced and published."
        )
    unpublished = manifest.get("unpublished_prior_issues") or manifest.get("prior_issues_unpublished")
    if unpublished:
        errors.append(
            "CANON SEQUENCE CHECK FAILED: earlier issues are still unpublished. "
            "Produce and publish those parts before a later issue."
        )
    issue_number = _as_int(manifest.get("issue_number") or manifest.get("issue"))
    published_through = _as_int(
        manifest.get("published_through_issue") or manifest.get("published_through")
    )
    if (
        workflow.get("forbid_skipping_ahead", True)
        and issue_number is not None
        and published_through is not None
        and issue_number > published_through + 1
    ):
        errors.append(
            "CANON SEQUENCE CHECK FAILED: issue "
            f"{issue_number} jumps ahead of published-through issue {published_through}. "
            "Comics Lane Truth stays strictly issue-by-issue."
        )
    return errors


def check_what_if_twist(channel: dict[str, Any], manifest: dict[str, Any]) -> list[str]:
    rules = channel.get("what_if_rules") or {}
    if not rules.get("require_canon_vs_twist") and not rules.get("require_what_if_divergence"):
        return []
    errors: list[str] = []
    fmt = normalize(manifest.get("format") or manifest.get("episode_type") or "")
    if rules.get("forbid_straight_canon_recaps") or rules.get("require_what_if_divergence"):
        if (
            manifest.get("is_canon_recap") is True
            or manifest.get("straight_canon_recap") is True
            or manifest.get("is_what_if") is False
            or fmt in CANON_RECAP_FORMATS
        ):
            errors.append(
                "WHAT-IF CHECK FAILED: Multiverse What Ifs and Multiverso never publish "
                "straight canon comic recaps or fights that already happened in Marvel comics. "
                "Every video needs an unmistakable What-If divergence."
            )
    needs_check = bool(rules.get("require_what_if_divergence")) or (
        manifest.get("is_what_if") is True
        or "what if" in fmt
        or "what-if" in fmt
        or fmt in {"what_if", "whatif"}
        or bool(paired_longform(manifest))
        or is_long_form(manifest)
    )
    if not needs_check:
        return errors
    pitch = manifest.get("canon_vs_twist") or manifest.get("canon_vs_twist_check")
    if isinstance(pitch, dict):
        pitch = pitch.get("line") or pitch.get("text")
    text = str(pitch or "").strip()
    if not text:
        errors.append(
            "WHAT-IF CHECK FAILED: What-If pitch is missing the one-line "
            "Canon vs. Twist check."
        )
        return errors
    if rules.get("require_market_check") and not (
        manifest.get("market_check") or manifest.get("market_checked") is True
    ):
        errors.append(
            "WHAT-IF CHECK FAILED: What-If pitch is missing the current-market check "
            "(MCU movies, trailers, current news)."
        )
    if rules.get("require_what_if_divergence") and manifest.get("what_if_divergence") is False:
        errors.append(
            "WHAT-IF CHECK FAILED: every What-If video must declare an unmistakable "
            "alternate-timeline divergence."
        )
    return errors


def check_production(channel: dict[str, Any], manifest: dict[str, Any], channel_slug: str) -> list[str]:
    errors: list[str] = []
    production = channel.get("production") or {}
    mode = production.get("mode") if isinstance(production, dict) else None
    expected = LOCKED_PRODUCTION_MODES.get(canonical_channel_slug(channel_slug))
    if expected:
        if mode != expected:
            errors.append(
                f"PRODUCTION CHECK FAILED: {channel_slug} must use production.mode {expected!r}, "
                f"got {mode!r}."
            )
        owns = production.get("channel_bot_owns") if isinstance(production, dict) else None
        if not isinstance(owns, list) or "publishing" not in owns:
            errors.append(
                "PRODUCTION CHECK FAILED: channel bot must own publishing in channel.json production.channel_bot_owns."
            )
    manifest_mode = manifest.get("production_mode") or (manifest.get("production") or {}).get("mode")
    if manifest_mode and mode and manifest_mode != mode:
        errors.append(
            f"PRODUCTION CHECK FAILED: manifest production_mode {manifest_mode!r} "
            f"does not match channel production.mode {mode!r}."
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
    errors.extend(check_production(channel, manifest, canonical_channel_slug(channel_slug)))
    errors.extend(check_voices(channel, manifest))
    errors.extend(check_cadence(channel, manifest))
    errors.extend(check_closer_and_phrases(channel, manifest))
    errors.extend(check_winner(channel, manifest))
    errors.extend(check_video(channel, manifest))
    errors.extend(check_long_form(channel, manifest))
    errors.extend(check_face_safe_framing(channel, manifest))
    errors.extend(check_household_hook(channel, manifest))
    errors.extend(check_comic_source(channel, manifest))
    errors.extend(check_packaging(channel, manifest))
    errors.extend(check_hashtags(channel, manifest))
    errors.extend(check_clip_sources(channel, manifest))
    errors.extend(check_canon_sequence(channel, manifest))
    errors.extend(check_what_if_twist(channel, manifest))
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
        description="Validate an episode manifest or a finished build folder before publishing."
    )
    parser.add_argument("--channel", required=True, help="Channel slug, e.g. multiverse-what-ifs")
    parser.add_argument("--manifest", help="Path to episode_manifest.json")
    parser.add_argument(
        "--channels-dir",
        default=str(REPO_ROOT / "channels"),
        help="Directory that contains channel folders (default: <repo>/channels)",
    )
    parser.add_argument("--publish-dir", help="Finished video build folder; requires a valid custom thumbnail")
    parser.add_argument(
        "--format",
        choices=publish_thumbnail.FORMATS,
        help="Video format for --publish-dir (optional when --manifest identifies the format)",
    )
    parser.add_argument("--thumbnail", help="Approved thumbnail inside --publish-dir; overrides automatic discovery")
    parser.add_argument("--upload-brief", help="Also validate thumbnail instructions in this upload brief")
    parser.add_argument("--publish-report", help="Also validate the post-upload publish_report.json")
    args = parser.parse_args(argv)
    if not args.manifest and not args.publish_dir:
        parser.error("give --manifest, --publish-dir, or both")
    if not args.publish_dir and any(
        value is not None
        for value in (args.format, args.thumbnail, args.upload_brief, args.publish_report)
    ):
        parser.error("--format, --thumbnail, --upload-brief and --publish-report require --publish-dir")
    return args


def manifest_format(manifest: dict[str, Any]) -> str | None:
    if is_long_form(manifest):
        return "long-form"
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    resolution = str(video.get("resolution") or manifest.get("resolution") or "").replace(" ", "")
    resolution = resolution.replace("×", "x")
    match = re.fullmatch(r"(\d+)x(\d+)", resolution)
    fmt = normalize(manifest.get("format") or manifest.get("episode_type") or "")
    if match:
        width, height = int(match.group(1)), int(match.group(2))
        if height > width:
            return "short"
        if width > height:
            return "long-form"
    if fmt in {"short", "shorts", "youtube_short", "youtube-short"}:
        return "short"
    return None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    channels_dir = Path(args.channels_dir)
    try:
        errors: list[str] = []
        manifest: dict[str, Any] | None = None
        if args.manifest:
            manifest_path = Path(args.manifest)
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

    result = None
    if args.publish_dir:
        try:
            fmt = args.format
            thumbnail = args.thumbnail
            if manifest is not None:
                inferred = manifest_format(manifest)
                if fmt and inferred and fmt != inferred:
                    raise publish_thumbnail.ThumbnailError(
                        f"--format {fmt} does not match the manifest format {inferred}."
                    )
                fmt = fmt or inferred
                if thumbnail is None:
                    declared = publish_thumbnail.manifest_thumbnail(manifest)
                    if declared is not None:
                        build = Path(args.publish_dir).resolve()
                        candidate = Path(declared)
                        in_build = candidate if candidate.is_absolute() else build / candidate
                        beside_manifest = Path(args.manifest).resolve().parent / candidate
                        if not in_build.exists() and not candidate.is_absolute() and beside_manifest.exists():
                            thumbnail = str(beside_manifest)
                        else:
                            thumbnail = declared
            if not fmt:
                raise publish_thumbnail.ThumbnailError(
                    "Cannot determine video format; pass --format short or --format long-form."
                )
            result = publish_thumbnail.check_publish(
                canonical_channel_slug(args.channel),
                Path(args.publish_dir),
                fmt,
                thumbnail=thumbnail,
                brief=Path(args.upload_brief) if args.upload_brief else None,
                report=Path(args.publish_report) if args.publish_report else None,
            )
        except publish_thumbnail.ThumbnailError as exc:
            errors.append(f"THUMBNAIL CHECK FAILED: {exc}")

    if errors:
        print(f"PREFLIGHT FAIL: {args.channel} ({len(errors)} issue(s))")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"PREFLIGHT PASS: {args.channel}")
    if result is not None:
        print(f"Thumbnail dimensions: {result['width']}x{result['height']}")
        print("Copy into the upload brief:")
        for line in publish_thumbnail.brief_lines(result):
            print(line)
        print("Visually confirm that the thumbnail matches this channel's own thumbnail style.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
