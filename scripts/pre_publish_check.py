#!/usr/bin/env python3
"""Hard-fail pre-ship gate for a studio release manifest.

Reads RULES.md checks that can be decided from a release JSON or YAML
manifest and exits 1 with clear reasons when any rule is violated.

Usage:
  python3 scripts/pre_publish_check.py --stage pre-approval --manifest <release.json>
  python3 scripts/pre_publish_check.py --stage pre-publish --manifest <release.yaml>
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
MAX_TITLE_CHARS = 40
MIN_DESCRIPTION_HASHTAGS = 3
MAX_DESCRIPTION_HASHTAGS = 5
MIN_HOURS_BETWEEN_SHORTS = 8.0
MAX_SHORTS_PER_DAY = 2
MIN_THUMBNAIL_MARGIN_PCT = 18.0
BANNED_VOICES = {"es-cu-manuelneural"}
SUBSCRIBE_CTA_MARKERS = (
    "subscribe",
    "suscríbete",
    "suscribete",
    "like and subscribe",
    "suscríbete al canal",
    "suscribete al canal",
)
DOOM_CLOSER_MARKERS = (
    "face my displeasure",
    "kneel before doom",
    "doom wills it",
    "doctor doom approves",
    "subscribe... or face my displeasure",
    "enfrenta mi ira",
)
CHANNEL_ALIASES = {
    "multiversewhatifs": "multiverse-what-ifs",
    "@multiversewhatifs": "multiverse-what-ifs",
    "multiversoquepasariasi": "multiverso-que-pasaria-si",
    "@multiversoquepasariasi": "multiverso-que-pasaria-si",
    "comics-lane-truth": "comic-panel-recaps",
    "comicslanetruth": "comic-panel-recaps",
    "@comicslanetruth": "comic-panel-recaps",
    "stillwaterafterdark": "stillwater-after-dark",
    "@stillwaterafterdark": "stillwater-after-dark",
}
HASHTAG_TOKEN_RE = re.compile(r"(?<!\w)#(\w+)", re.UNICODE)
PART_RE = re.compile(r"\bPART\s+(\d+)\b", re.IGNORECASE)
SPANISH_VOICE_RE = re.compile(r"^es-", re.IGNORECASE)
LATAM_VOICE_RE = re.compile(
    r"^es-(MX|US|CO|AR|CL|PE|VE|DO|PR|UY|BO|CR|EC|GT|HN|NI|PA|PY|SV)-",
    re.IGNORECASE,
)
SPAIN_VOICE_RE = re.compile(r"^es-ES-", re.IGNORECASE)
ELEVENLABS_MARKERS = ("elevenlabs", "eleven_labs", "eleven-labs")


class ManifestError(Exception):
    """Raised when the release manifest cannot be loaded."""


def normalize(text: Any) -> str:
    return " ".join(str(text or "").strip().lower().split())


def canonical_channel(value: Any) -> str:
    raw = str(value or "").strip()
    key = raw.lower().replace(" ", "")
    if key in CHANNEL_ALIASES:
        return CHANNEL_ALIASES[key]
    return raw.lower()


def truthy(value: Any) -> bool:
    if value is True:
        return True
    if value is False or value is None:
        return False
    if isinstance(value, (int, float)) and value == 1:
        return True
    return normalize(value) in {"true", "yes", "y", "1", "pass", "passed", "ok"}


def falsy_or_missing(value: Any) -> bool:
    if value is None:
        return True
    if value is False:
        return True
    if isinstance(value, str) and normalize(value) in {"", "false", "no", "n", "0", "fail", "failed"}:
        return True
    return False


def as_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def as_int(value: Any) -> int | None:
    number = as_float(value)
    if number is None:
        return None
    if number != int(number):
        return None
    return int(number)


def extract_hashtags(text: str) -> list[str]:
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


def description_hashtags_at_bottom(description: str) -> bool:
    lines = [line.strip() for line in str(description or "").splitlines() if line.strip()]
    if not lines:
        return False
    last = lines[-1]
    tags = extract_hashtags(last)
    leftover = HASHTAG_TOKEN_RE.sub("", last).strip(" ,;.|")
    return bool(tags) and leftover == ""


def collect_voices(manifest: dict[str, Any]) -> list[str]:
    voices: list[str] = []
    for key in ("voice", "voice_id", "narrator_voice", "narrator_voice_id"):
        value = manifest.get(key)
        if isinstance(value, str) and value.strip():
            voices.append(value.strip())
    raw = manifest.get("voices")
    if isinstance(raw, str) and raw.strip():
        voices.append(raw.strip())
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, str) and item.strip():
                voices.append(item.strip())
            elif isinstance(item, dict):
                voice_id = item.get("voice_id") or item.get("voice")
                if isinstance(voice_id, str) and voice_id.strip():
                    voices.append(voice_id.strip())
    elif isinstance(raw, dict):
        for item in raw.values():
            if isinstance(item, str) and item.strip():
                voices.append(item.strip())
            elif isinstance(item, dict):
                voice_id = item.get("voice_id") or item.get("voice")
                if isinstance(voice_id, str) and voice_id.strip():
                    voices.append(voice_id.strip())
    # Preserve order while dropping duplicates.
    unique: list[str] = []
    seen: set[str] = set()
    for voice in voices:
        key = voice.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(voice)
    return unique


def field_text(value: Any) -> str:
    if isinstance(value, dict):
        return " ".join(field_text(item) for item in value.values())
    if isinstance(value, list):
        return " ".join(field_text(item) for item in value)
    return str(value or "")


def spoken_blob(manifest: dict[str, Any]) -> str:
    parts = [
        field_text(manifest.get("title")),
        field_text(manifest.get("description")),
        field_text(manifest.get("closer")),
        field_text(manifest.get("script")),
        field_text(manifest.get("narration")),
        field_text(manifest.get("outro")),
    ]
    return "\n".join(parts)


def comics_lane_closer_blob(manifest: dict[str, Any]) -> str:
    return "\n".join(
        [
            field_text(manifest.get("closer")),
            field_text(manifest.get("script")),
            field_text(manifest.get("description")),
            field_text(manifest.get("outro")),
        ]
    )


def contains_doom_closer(text: str) -> bool:
    lowered = normalize(text)
    return any(marker in lowered for marker in DOOM_CLOSER_MARKERS)


def normalize_badge_text(text: Any) -> str:
    raw = str(text or "").replace("/", " ").replace("\n", " ")
    return " ".join(raw.split()).casefold()


def badge_text_candidates(manifest: dict[str, Any]) -> list[str]:
    candidates: list[str] = []
    spoiler_badge = manifest.get("spoiler_badge")
    if isinstance(spoiler_badge, str) and spoiler_badge.strip() and normalize(spoiler_badge) not in {
        "true",
        "yes",
        "y",
        "1",
    }:
        candidates.append(spoiler_badge)
    for key in ("thumbnail_badge", "thumbnail_text"):
        value = manifest.get(key)
        if isinstance(value, str) and value.strip():
            candidates.append(value)
    thumb = thumbnail_text(manifest)
    if thumb.strip():
        candidates.append(thumb)
    unique: list[str] = []
    seen: set[str] = set()
    for item in candidates:
        key = item.casefold()
        if key in seen:
            continue
        seen.add(key)
        unique.append(item)
    return unique


def has_allowed_doomsday_badge(manifest: dict[str, Any]) -> bool:
    for item in badge_text_candidates(manifest):
        normalized = normalize_badge_text(item)
        if normalized == "doomsday spoiler alert" or "doomsday spoiler alert" in normalized:
            return True
    return False


def contains_subscribe_cta(text: str) -> bool:
    lowered = normalize(text)
    return any(marker in lowered for marker in SUBSCRIBE_CTA_MARKERS)


SHORT_FORMATS = {"short", "shorts", "short_form", "short-form"}
LONG_FORM_FORMATS = {"long_form", "long-form", "longform", "widescreen"}


def declared_format(manifest: dict[str, Any]) -> str:
    return normalize(manifest.get("format") or manifest.get("episode_type") or "")


def has_format_declaration(manifest: dict[str, Any]) -> bool:
    if "is_short" in manifest and isinstance(manifest.get("is_short"), bool):
        return True
    return declared_format(manifest) in SHORT_FORMATS | LONG_FORM_FORMATS


def is_short(manifest: dict[str, Any]) -> bool:
    if "is_short" in manifest:
        return truthy(manifest.get("is_short"))
    return declared_format(manifest) in SHORT_FORMATS


def is_long_form(manifest: dict[str, Any]) -> bool:
    if manifest.get("is_long_form") is True:
        return True
    if "is_short" in manifest:
        return not truthy(manifest.get("is_short"))
    return declared_format(manifest) in LONG_FORM_FORMATS


def is_multipart(manifest: dict[str, Any]) -> bool:
    if truthy(manifest.get("is_multipart")):
        return True
    return as_int(manifest.get("part_number")) is not None and truthy(manifest.get("is_multipart"))


def thumbnail_text(manifest: dict[str, Any]) -> str:
    thumb = manifest.get("thumbnail")
    if isinstance(thumb, dict):
        return str(thumb.get("text") or thumb.get("title") or "")
    return str(manifest.get("thumbnail_text") or "")


def thumbnail_margins(manifest: dict[str, Any]) -> tuple[float | None, float | None]:
    thumb = manifest.get("thumbnail") if isinstance(manifest.get("thumbnail"), dict) else {}
    top = as_float(
        manifest.get("thumbnail_top_margin_pct", thumb.get("top_margin_pct") if thumb else None)
    )
    bottom = as_float(
        manifest.get(
            "thumbnail_bottom_margin_pct", thumb.get("bottom_margin_pct") if thumb else None
        )
    )
    return top, bottom


def parse_scalar(raw: str) -> Any:
    text = raw.strip()
    if text == "" or text in {"null", "Null", "NULL", "~"}:
        return None
    if text in {"true", "True", "TRUE", "yes", "Yes"}:
        return True
    if text in {"false", "False", "FALSE", "no", "No"}:
        return False
    if text.startswith('"') and text.endswith('"'):
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text[1:-1]
    if text.startswith("'") and text.endswith("'"):
        return text[1:-1]
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    if re.fullmatch(r"-?\d+\.\d+", text):
        return float(text)
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [parse_scalar(part) for part in inner.split(",")]
    return text


def load_simple_yaml(text: str) -> Any:
    """Load a small YAML subset used by release manifests.

    Supports mappings, nested mappings, lists of scalars, comments, and
    inline `[a, b]` lists. Enough for the pre-publish gate without PyYAML.
    """
    lines: list[tuple[int, str]] = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        lines.append((indent, raw.strip()))

    def parse_block(index: int, indent: int) -> tuple[Any, int]:
        if index >= len(lines):
            return {}, index
        current_indent, current = lines[index]
        if current.startswith("- "):
            items: list[Any] = []
            while index < len(lines):
                item_indent, item = lines[index]
                if item_indent < indent or not item.startswith("- "):
                    break
                if item_indent > indent:
                    raise ManifestError("Invalid YAML list indentation.")
                payload = item[2:].strip()
                index += 1
                if payload.endswith(":") and index < len(lines) and lines[index][0] > item_indent:
                    nested, index = parse_block(index, lines[index][0])
                    items.append({payload[:-1].strip(): nested} if not isinstance(nested, dict) else nested)
                elif ":" in payload and not payload.startswith(("'", '"')):
                    key, value = payload.split(":", 1)
                    mapping = {key.strip(): parse_scalar(value)}
                    if index < len(lines) and lines[index][0] > item_indent:
                        nested, index = parse_block(index, lines[index][0])
                        if isinstance(nested, dict):
                            mapping.update(nested)
                    items.append(mapping)
                else:
                    items.append(parse_scalar(payload))
            return items, index

        mapping: dict[str, Any] = {}
        while index < len(lines):
            item_indent, item = lines[index]
            if item_indent < indent:
                break
            if item_indent > indent:
                raise ManifestError("Invalid YAML mapping indentation.")
            if item.startswith("- "):
                break
            if ":" not in item:
                raise ManifestError(f"Invalid YAML line: {item}")
            key, value = item.split(":", 1)
            key = key.strip()
            value = value.strip()
            index += 1
            if value:
                mapping[key] = parse_scalar(value)
                continue
            if index < len(lines) and lines[index][0] > item_indent:
                nested, index = parse_block(index, lines[index][0])
                mapping[key] = nested
            else:
                mapping[key] = None
        return mapping, index

    if not lines:
        return {}
    data, index = parse_block(0, lines[0][0])
    if index != len(lines):
        raise ManifestError("Could not parse the full YAML manifest.")
    return data


def load_manifest(path: Path) -> dict[str, Any]:
    if path.is_dir():
        raise ManifestError(f"Manifest path is a directory, not a file: {path}")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ManifestError(f"File not found: {path}") from exc
    except OSError as exc:
        raise ManifestError(f"Could not read manifest {path}: {exc}") from exc
    suffix = path.suffix.lower()
    try:
        if suffix in {".yaml", ".yml"}:
            data = load_simple_yaml(text)
        else:
            data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ManifestError(f"Invalid JSON in {path}: {exc}") from exc
    except ManifestError:
        raise
    except Exception as exc:  # pragma: no cover - defensive
        raise ManifestError(f"Could not parse {path}: {exc}") from exc
    if not isinstance(data, dict):
        raise ManifestError("Release manifest must be a JSON or YAML object.")
    return data


def check_title(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    title = str(manifest.get("title") or "").strip()
    if not title:
        errors.append("TITLE CHECK FAILED: title is missing; keep titles short, punchy, and <= 40 characters.")
        return errors
    if len(title) > MAX_TITLE_CHARS:
        errors.append(
            "TITLE CHECK FAILED: title is too long "
            f"({len(title)} chars; <= {MAX_TITLE_CHARS} chars max)."
        )
    title_tags = extract_hashtags(title)
    if title_tags:
        rendered = ", ".join(f"#{tag}" for tag in title_tags)
        errors.append(
            "TITLE CHECK FAILED: video titles must not contain hashtags "
            f"({rendered}). Put 3 to 5 niche hashtags at the bottom of the description."
        )
    return errors


def check_description(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if "description" not in manifest:
        errors.append(
            "DESCRIPTION CHECK FAILED: description is missing; include 3 to 5 niche hashtags at the bottom."
        )
        return errors
    description = manifest.get("description")
    if not isinstance(description, str):
        errors.append("DESCRIPTION CHECK FAILED: description must be a string.")
        return errors
    tags = extract_hashtags(description)
    count = len(tags)
    if count < MIN_DESCRIPTION_HASHTAGS or count > MAX_DESCRIPTION_HASHTAGS:
        errors.append(
            "DESCRIPTION CHECK FAILED: description must include "
            f"{MIN_DESCRIPTION_HASHTAGS} to {MAX_DESCRIPTION_HASHTAGS} niche hashtags "
            f"at the bottom (found {count})."
        )
    elif not description_hashtags_at_bottom(description):
        errors.append(
            "DESCRIPTION CHECK FAILED: the 3 to 5 niche hashtags must sit at the bottom of the description."
        )
    return errors


def check_required_fields(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not has_format_declaration(manifest):
        errors.append(
            'FORMAT CHECK FAILED: declare format ("short" or "long_form") or an explicit boolean is_short.'
        )
    if is_short(manifest):
        if "shorts_posted_today" not in manifest or as_int(manifest.get("shorts_posted_today")) is None:
            errors.append(
                "CADENCE CHECK FAILED: Shorts require shorts_posted_today as an integer."
            )
        posted = as_int(manifest.get("shorts_posted_today"))
        hours_present = "last_short_hours_ago" in manifest or "hours_since_last_short" in manifest
        hours_value = manifest.get("last_short_hours_ago", manifest.get("hours_since_last_short"))
        if not hours_present:
            errors.append(
                "CADENCE CHECK FAILED: Shorts require last_short_hours_ago."
            )
        elif hours_value is None:
            if posted != 0:
                errors.append(
                    "CADENCE CHECK FAILED: last_short_hours_ago may be null only when "
                    "shorts_posted_today is 0 and this is the first Short ever/today."
                )
        elif as_float(hours_value) is None:
            errors.append(
                "CADENCE CHECK FAILED: last_short_hours_ago must be numeric, or null only "
                "when shorts_posted_today is 0."
            )
    return errors


def check_owner_approval(manifest: dict[str, Any]) -> list[str]:
    if truthy(manifest.get("owner_approved")):
        return []
    return [
        "APPROVAL CHECK FAILED: owner_approved is false. "
        "Deliver the video/preview, thumbnail, and title in chat and wait for explicit owner OK. "
        "Never auto-publish."
    ]


def check_audio_qa(manifest: dict[str, Any]) -> list[str]:
    if truthy(manifest.get("audio_qa_passed")):
        return []
    return [
        "AUDIO QA CHECK FAILED: audio_qa_passed is false. "
        "Run scripts/audio_qa.py on the exact final upload file. A fail never ships."
    ]


def check_visual_sync(manifest: dict[str, Any]) -> list[str]:
    if truthy(manifest.get("visual_sync_verified")):
        return []
    return [
        "VISUAL SYNC CHECK FAILED: visual_sync_verified is false. "
        "Whatever the narration describes must be on screen at that exact second."
    ]


def check_preview(manifest: dict[str, Any]) -> list[str]:
    if not is_long_form(manifest):
        return []
    if truthy(manifest.get("preview_includes_opening_20s")):
        return []
    return [
        "PREVIEW CHECK FAILED: long-form review previews must include 0:00-0:20 "
        "(preview_includes_opening_20s is false)."
    ]


def check_cadence(manifest: dict[str, Any]) -> list[str]:
    if not is_short(manifest):
        return []
    errors: list[str] = []
    hours_value = manifest.get("last_short_hours_ago", manifest.get("hours_since_last_short"))
    hours = as_float(hours_value)
    posted = as_int(manifest.get("shorts_posted_today"))
    if hours is not None and hours < MIN_HOURS_BETWEEN_SHORTS:
        errors.append(
            "CADENCE CHECK FAILED: Shorts need at least "
            f"{MIN_HOURS_BETWEEN_SHORTS:g} hours between posts; only {hours:g} hours have passed."
        )
    if posted is not None and posted >= MAX_SHORTS_PER_DAY:
        errors.append(
            "CADENCE CHECK FAILED: max 2 Shorts/day per channel; "
            f"this channel already has {posted} Shorts today."
        )
    return errors


def check_multipart(manifest: dict[str, Any]) -> list[str]:
    if not truthy(manifest.get("is_multipart")):
        return []
    errors: list[str] = []
    part = as_int(manifest.get("part_number"))
    title = str(manifest.get("title") or "")
    thumb = thumbnail_text(manifest)
    if part is None or part < 1:
        errors.append("MULTIPART CHECK FAILED: is_multipart is true but part_number is missing.")
        return errors
    expected = f"PART {part}"
    title_match = PART_RE.search(title)
    if not title_match or int(title_match.group(1)) != part:
        errors.append(
            f"MULTIPART CHECK FAILED: multi-part titles must show {expected}."
        )
    if thumb:
        thumb_match = PART_RE.search(thumb)
        if not thumb_match or int(thumb_match.group(1)) != part:
            errors.append(
                f"MULTIPART CHECK FAILED: multi-part thumbnails must show {expected}."
            )
    else:
        errors.append(
            f"MULTIPART CHECK FAILED: multi-part thumbnails must show {expected}."
        )
    return errors


def check_voices(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    channel = canonical_channel(manifest.get("channel") or manifest.get("channel_slug"))
    voices = collect_voices(manifest)
    for voice in voices:
        lowered = voice.casefold()
        if lowered in BANNED_VOICES or "manuelneural" in lowered:
            errors.append(
                f"VOICE CHECK FAILED: banned voice {voice}. Never use es-CU-ManuelNeural."
            )
        if any(marker in lowered for marker in ELEVENLABS_MARKERS):
            errors.append(
                f"VOICE CHECK FAILED: ElevenLabs is not allowed ({voice}). Use free TTS voices."
            )
        if channel == "multiverso-que-pasaria-si":
            if not SPANISH_VOICE_RE.search(voice) or not LATAM_VOICE_RE.search(voice):
                errors.append(
                    "VOICE CHECK FAILED: Multiverso uses Latin American Spanish free voices only, "
                    f"not {voice}."
                )
    if channel == "comic-panel-recaps":
        if not voices or not any("brian" in voice.casefold() for voice in voices):
            errors.append(
                "VOICE CHECK FAILED: Comics Lane Truth narrator is Brian "
                "(en-US-BrianMultilingualNeural)."
            )
    if channel == "multiverso-que-pasaria-si" and not voices:
        errors.append(
            "VOICE CHECK FAILED: Multiverso requires a Latin American Spanish free voice."
        )
    fmt = normalize(manifest.get("format") or "")
    if channel == "multiverse-what-ifs" and fmt in {
        "clip_comic",
        "clip + comic",
        "movie_clip_comic",
        "deadpan_loop",
        "deadpan loop",
    }:
        if len(voices) > 1:
            errors.append(
                "VOICE CHECK FAILED: movie-clip + comic Shorts and Deadpan Loop Shorts "
                "use a single clean narrator voice."
            )
        if truthy(manifest.get("separate_doom_voice")):
            errors.append(
                "VOICE CHECK FAILED: movie-clip + comic Shorts use no separate Doom character voice."
            )
    return errors


def check_cta(manifest: dict[str, Any]) -> list[str]:
    blob = spoken_blob(manifest)
    if truthy(manifest.get("subscribe_cta")) or contains_subscribe_cta(blob):
        return [
            "CTA CHECK FAILED: Subscribe CTA is dropped studio-wide on every channel."
        ]
    return []


def check_thumbnails(manifest: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    phone_verified = truthy(manifest.get("phone_verified"))
    custom = manifest.get("custom_thumbnail")
    if phone_verified and not truthy(custom):
        errors.append(
            "THUMBNAIL CHECK FAILED: custom thumbnails are required on phone-verified channels."
        )
    if is_short(manifest):
        top, bottom = thumbnail_margins(manifest)
        if top is None or bottom is None:
            errors.append(
                "THUMBNAIL CHECK FAILED: desktop-safe Shorts thumbnails must declare "
                "top and bottom margins of at least 18%."
            )
        elif top < MIN_THUMBNAIL_MARGIN_PCT or bottom < MIN_THUMBNAIL_MARGIN_PCT:
            errors.append(
                "THUMBNAIL CHECK FAILED: Shorts thumbnail text/faces must stay inside "
                f">= {MIN_THUMBNAIL_MARGIN_PCT:g}% top/bottom margin "
                f"(top={top:g}, bottom={bottom:g})."
            )
    spoiler = (
        truthy(manifest.get("is_doomsday_spoiler"))
        or truthy(manifest.get("doomsday_spoiler"))
        or truthy(manifest.get("spoiler_badge"))
    )
    if spoiler:
        candidates = badge_text_candidates(manifest)
        if not candidates:
            errors.append(
                "THUMBNAIL CHECK FAILED: Avengers: Doomsday spoiler Shorts require non-empty "
                "badge text matching DOOMSDAY / SPOILER ALERT or DOOMSDAY SPOILER ALERT."
            )
        elif not has_allowed_doomsday_badge(manifest):
            errors.append(
                "THUMBNAIL CHECK FAILED: spoiler badge must read DOOMSDAY / SPOILER ALERT "
                "or DOOMSDAY SPOILER ALERT."
            )
    return errors


def check_related_video(manifest: dict[str, Any]) -> list[str]:
    if not is_short(manifest):
        return []
    paired = truthy(manifest.get("paired_short")) or bool(manifest.get("paired_longform"))
    if not paired:
        return []
    verified = truthy(manifest.get("phone_verified")) or truthy(
        manifest.get("related_video_available")
    )
    if not verified:
        return []
    if truthy(manifest.get("related_video_linked")):
        return []
    return [
        "RELATED VIDEO CHECK FAILED: paired Shorts link to their long-form video via "
        "Related Video where the channel is verified."
    ]


def check_paid_credits(manifest: dict[str, Any]) -> list[str]:
    used = truthy(manifest.get("paid_generation")) or truthy(manifest.get("paid_credits_used"))
    if not used:
        return []
    if truthy(manifest.get("paid_credits_approved")):
        return []
    return [
        "CREDITS CHECK FAILED: paid generation credits require explicit per-job owner approval."
    ]


def check_delete_order(manifest: dict[str, Any]) -> list[str]:
    if not truthy(manifest.get("delete_live_video")):
        return []
    if truthy(manifest.get("explicit_delete_order")):
        return []
    return [
        "DELETE CHECK FAILED: never delete live videos without an explicit owner order."
    ]


def check_lip_sync(manifest: dict[str, Any]) -> list[str]:
    if truthy(manifest.get("post_hoc_lip_sync")):
        return [
            "LIP SYNC CHECK FAILED: post-hoc lip sync is permanently banned. "
            "Animate unmasked mouths natively at generation time."
        ]
    return []


def check_dub(manifest: dict[str, Any]) -> list[str]:
    channel = canonical_channel(manifest.get("channel") or manifest.get("channel_slug"))
    is_dub = truthy(manifest.get("is_dub")) or channel == "multiverso-que-pasaria-si"
    if not is_dub:
        return []
    errors: list[str] = []
    if manifest.get("source_audio_stripped") is not True:
        errors.append(
            "DUB CHECK FAILED: source_audio_stripped must be true. "
            "Strip source audio (-an) and mix only clean music stem + new TTS."
        )
    if manifest.get("tts_no_overlap_verified") is not True:
        errors.append(
            "DUB CHECK FAILED: tts_no_overlap_verified must be true "
            "(beat[i].end <= beat[i+1].start)."
        )
    if manifest.get("asr_cold_open_verified") is not True:
        errors.append(
            "DUB CHECK FAILED: asr_cold_open_verified must be true. "
            "Whisper ASR on 0:00-0:20 and full audio must block language bleed or doubled speech."
        )
    if truthy(manifest.get("overlapping_tts")):
        errors.append(
            "DUB CHECK FAILED: overlapping TTS timestamps are banned "
            "(beat[i].end <= beat[i+1].start)."
        )
    if truthy(manifest.get("language_bleed")) or truthy(manifest.get("doubled_speech")):
        errors.append(
            "DUB CHECK FAILED: Whisper ASR on 0:00-0:20 and full audio must block "
            "language bleed or doubled speech."
        )
    duration_delta = as_float(manifest.get("duration_delta_seconds"))
    if duration_delta is not None and abs(duration_delta) > 0.15:
        errors.append(
            "DUB CHECK FAILED: video/audio duration must match within 0.15s "
            f"(delta={duration_delta})."
        )
    if channel == "multiverso-que-pasaria-si" and is_long_form(manifest):
        if "chronological_mirror" in manifest and not truthy(manifest.get("chronological_mirror")):
            errors.append(
                "DUB CHECK FAILED: daily Spanish long-form dubs mirror Multiverse What Ifs "
                "strictly in chronological order, backfilling missed ones in order."
            )
    return errors


def check_music(manifest: dict[str, Any]) -> list[str]:
    if "background_music_audible" in manifest and not truthy(
        manifest.get("background_music_audible")
    ):
        return [
            "AUDIO MIX CHECK FAILED: background music sits audibly under voices "
            "(never mixed too low)."
        ]
    if truthy(manifest.get("music_too_low")):
        return [
            "AUDIO MIX CHECK FAILED: background music sits audibly under voices "
            "(never mixed too low)."
        ]
    return []


def check_comics_lane(manifest: dict[str, Any]) -> list[str]:
    channel = canonical_channel(manifest.get("channel") or manifest.get("channel_slug"))
    if channel != "comic-panel-recaps":
        return []
    errors: list[str] = []
    if truthy(manifest.get("ai_generated_comic_art")) or truthy(
        manifest.get("generated_comic_art")
    ):
        errors.append(
            "COMICS LANE CHECK FAILED: use real Marvel Comics panels, never generated comic-style art."
        )
    if truthy(manifest.get("doom_closer")) or contains_doom_closer(comics_lane_closer_blob(manifest)):
        errors.append("COMICS LANE CHECK FAILED: Comics Lane Truth has no Doom closer.")
    if truthy(manifest.get("sfx_enabled")) or truthy(manifest.get("has_sfx")):
        errors.append("COMICS LANE CHECK FAILED: Comics Lane Truth uses zero SFX.")
    speedup = as_float(manifest.get("speedup_pct"))
    if speedup is not None and speedup >= 45:
        errors.append(
            "COMICS LANE CHECK FAILED: fast-cut eval formats must keep a watchable pace "
            "(no +45% speedup)."
        )
    return errors


def check_stillwater(manifest: dict[str, Any]) -> list[str]:
    channel = canonical_channel(manifest.get("channel") or manifest.get("channel_slug"))
    if channel != "stillwater-after-dark":
        return []
    errors: list[str] = []
    if is_long_form(manifest):
        duration_hours = as_float(manifest.get("duration_hours"))
        if duration_hours is not None and not (3.0 <= duration_hours <= 8.0):
            errors.append(
                "STILLWATER CHECK FAILED: long-form ambience is a 3-hour daily default "
                "(3-8 hour overnight long-form)."
            )
        resolution = str(manifest.get("resolution") or "").replace(" ", "").lower()
        if resolution and resolution not in {"1920x1080", "1080p"}:
            errors.append("STILLWATER CHECK FAILED: encode 1080p.")
        fps = as_int(manifest.get("fps"))
        if fps is not None and fps != 30:
            errors.append("STILLWATER CHECK FAILED: encode 30 fps.")
        bitrate = as_float(manifest.get("video_bitrate_mbps"))
        if bitrate is not None and not (4.0 <= bitrate <= 5.0):
            errors.append("STILLWATER CHECK FAILED: encode at 4-5 Mbps.")
        if "paired_short" in manifest and not truthy(manifest.get("paired_short")):
            errors.append(
                "STILLWATER CHECK FAILED: each 3-hour upload ships with a paired vertical Short."
            )
    if truthy(manifest.get("repeating_visual_composition")):
        errors.append(
            "STILLWATER CHECK FAILED: rotate world nature scenes with non-repeating visual compositions."
        )
    return errors


def check_channel_present(manifest: dict[str, Any]) -> list[str]:
    channel = manifest.get("channel") or manifest.get("channel_slug")
    if str(channel or "").strip():
        return []
    return ["CHANNEL CHECK FAILED: channel is missing from the release manifest."]


def run_checks(manifest: dict[str, Any], stage: str = "pre-publish") -> list[str]:
    errors: list[str] = []
    errors.extend(check_channel_present(manifest))
    errors.extend(check_required_fields(manifest))
    errors.extend(check_title(manifest))
    errors.extend(check_description(manifest))
    if stage == "pre-publish":
        errors.extend(check_owner_approval(manifest))
    errors.extend(check_audio_qa(manifest))
    errors.extend(check_visual_sync(manifest))
    errors.extend(check_preview(manifest))
    errors.extend(check_cadence(manifest))
    errors.extend(check_multipart(manifest))
    errors.extend(check_voices(manifest))
    errors.extend(check_cta(manifest))
    errors.extend(check_thumbnails(manifest))
    errors.extend(check_related_video(manifest))
    errors.extend(check_paid_credits(manifest))
    errors.extend(check_delete_order(manifest))
    errors.extend(check_lip_sync(manifest))
    errors.extend(check_dub(manifest))
    errors.extend(check_music(manifest))
    errors.extend(check_comics_lane(manifest))
    errors.extend(check_stillwater(manifest))
    unique: list[str] = []
    seen: set[str] = set()
    for error in errors:
        if error not in seen:
            seen.add(error)
            unique.append(error)
    return unique


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Hard-fail a release manifest that violates standing studio rules."
    )
    parser.add_argument(
        "--manifest",
        required=True,
        help="Path to a release JSON or YAML manifest",
    )
    parser.add_argument(
        "--stage",
        choices=("pre-approval", "pre-publish"),
        default="pre-publish",
        help="pre-approval skips owner_approved; pre-publish requires it (default)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    manifest_path = Path(args.manifest)
    try:
        manifest = load_manifest(manifest_path)
        errors = run_checks(manifest, stage=args.stage)
    except ManifestError as exc:
        print(f"PRE-PUBLISH FAIL: {exc}", file=sys.stderr)
        return 2

    channel = manifest.get("channel") or manifest.get("channel_slug") or "unknown"
    if errors:
        print(f"PRE-PUBLISH FAIL: {channel} ({len(errors)} issue(s))")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"PRE-PUBLISH PASS: {channel}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
