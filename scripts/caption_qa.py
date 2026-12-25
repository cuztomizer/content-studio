#!/usr/bin/env python3
"""Hard Shorts caption safe-margin QA gate.

Fails closed (exit 1) when burned-in or sidecar captions would overflow the
10% left/right safe zone on a 1080x1920 Short, when ASS Style margins are
tighter than that zone, or when sampled video frames show caption-colored
pixels touching the side edges.

Usage:
  python3 scripts/caption_qa.py --ass captions.ass --width 1080 --font FONT --font-size 76
  python3 scripts/caption_qa.py --srt captions.srt --width 1080 --font-size 76
  python3 scripts/caption_qa.py --captions-json captions.json --width 1080
  python3 scripts/caption_qa.py --video final.mp4 --sample-fps 2 --band-y 0.50:0.86
  python3 scripts/caption_qa.py --ass captions.ass --video final.mp4 --json
"""
from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Sequence


DEFAULT_WIDTH = 1080
DEFAULT_HEIGHT = 1920
MIN_SIDE_MARGIN_RATIO = 0.10
MAX_SAFE_TEXT_WIDTH_PX = 864  # 1080 - 2 * 108
MAX_LINES = 2
DEFAULT_MAX_FONT_SIZE = 76
DEFAULT_MIN_FONT_SIZE = 36
DEFAULT_STROKE_WIDTH = 6
DEFAULT_SAMPLE_FPS = 2.0
DEFAULT_BAND_Y = (0.50, 0.86)
DANGER_STRIP_RATIO = 0.06
OUTER_EDGE_RATIO = 0.08
FRAME_BORDER_PX = 4
MIN_CAPTION_COMPONENT_PIXELS = 18

EXIT_OK = 0
EXIT_FAIL = 1
EXIT_USAGE = 2

FONT_CANDIDATES = (
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    Path("/Library/Fonts/Arial Bold.ttf"),
    Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
)

ASS_OVERRIDE_RE = re.compile(r"\{[^}]*\}")
HTML_TAG_RE = re.compile(r"</?[^>]+>")
SRT_TS_RE = re.compile(
    r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})"
)
ASS_TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[.](\d{2})")


class CaptionQAError(Exception):
    """Raised when a caption artifact cannot be read or measured."""


@dataclass
class Finding:
    kind: str
    message: str
    timestamp: str | None = None
    line: str | None = None
    measured_px: int | None = None
    max_allowed_px: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"kind": self.kind, "message": self.message}
        if self.timestamp is not None:
            payload["timestamp"] = self.timestamp
        if self.line is not None:
            payload["line"] = self.line
        if self.measured_px is not None:
            payload["measured_px"] = self.measured_px
        if self.max_allowed_px is not None:
            payload["max_allowed_px"] = self.max_allowed_px
        payload.update(self.extra)
        return payload


def side_margin_px(width: int = DEFAULT_WIDTH) -> int:
    return int(math.ceil(width * MIN_SIDE_MARGIN_RATIO))


def max_safe_text_width_px(width: int = DEFAULT_WIDTH) -> int:
    margin = side_margin_px(width)
    return max(1, width - (2 * margin))


def find_font(explicit: str | Path | None = None) -> Path | None:
    if explicit:
        path = Path(explicit)
        return path if path.is_file() else None
    for candidate in FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _pillow_font(font_path: Path, font_size: int):
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    try:
        return ImageFont.truetype(str(font_path), font_size)
    except OSError:
        return None


def _measure_pillow(text: str, font_path: Path, font_size: int, stroke_width: int) -> int | None:
    font = _pillow_font(font_path, font_size)
    if font is None:
        return None
    try:
        bbox = font.getbbox(text, stroke_width=max(0, stroke_width))
        return max(0, int(math.ceil(bbox[2] - bbox[0])))
    except TypeError:
        width = float(font.getlength(text))
        return max(0, int(math.ceil(width + (2 * max(0, stroke_width)))))


def _u16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">H", data, offset)[0]


def _i16(data: bytes, offset: int) -> int:
    return struct.unpack_from(">h", data, offset)[0]


def _u32(data: bytes, offset: int) -> int:
    return struct.unpack_from(">I", data, offset)[0]


def _ttf_tables(data: bytes) -> dict[str, tuple[int, int]]:
    if len(data) < 12:
        raise CaptionQAError("font file is too small to be TrueType")
    num_tables = _u16(data, 4)
    tables: dict[str, tuple[int, int]] = {}
    offset = 12
    for _ in range(num_tables):
        if offset + 16 > len(data):
            break
        tag = data[offset : offset + 4].decode("ascii", "replace")
        tables[tag] = (_u32(data, offset + 8), _u32(data, offset + 12))
        offset += 16
    return tables


def _cmap_format4(data: bytes, offset: int) -> dict[int, int]:
    length = _u16(data, offset + 2)
    end = min(len(data), offset + length)
    seg_count = _u16(data, offset + 6) // 2
    end_codes = offset + 14
    start_codes = end_codes + (2 * seg_count) + 2
    id_deltas = start_codes + (2 * seg_count)
    id_range_offsets = id_deltas + (2 * seg_count)
    mapping: dict[int, int] = {}
    for i in range(seg_count):
        start = _u16(data, start_codes + (2 * i))
        stop = _u16(data, end_codes + (2 * i))
        delta = _i16(data, id_deltas + (2 * i))
        range_offset_pos = id_range_offsets + (2 * i)
        range_offset = _u16(data, range_offset_pos)
        for code in range(start, stop + 1):
            if code == 0xFFFF:
                continue
            if range_offset == 0:
                glyph = (code + delta) & 0xFFFF
            else:
                glyph_pos = range_offset_pos + range_offset + (2 * (code - start))
                if glyph_pos + 2 > end:
                    continue
                glyph = _u16(data, glyph_pos)
                if glyph:
                    glyph = (glyph + delta) & 0xFFFF
            mapping[code] = glyph
    return mapping


def _load_ttf_advances(font_path: Path) -> tuple[int, dict[int, int], list[int]] | None:
    try:
        data = font_path.read_bytes()
        tables = _ttf_tables(data)
        head_off = tables["head"][0]
        hhea_off = tables["hhea"][0]
        maxp_off = tables["maxp"][0]
        hmtx_off = tables["hmtx"][0]
        cmap_off = tables["cmap"][0]
    except (OSError, KeyError, struct.error, CaptionQAError):
        return None
    try:
        units_per_em = _u16(data, head_off + 18)
        num_glyphs = _u16(data, maxp_off + 4)
        num_h_metrics = _u16(data, hhea_off + 34)
        advances: list[int] = []
        for i in range(num_h_metrics):
            advances.append(_u16(data, hmtx_off + (4 * i)))
        if num_h_metrics:
            last = advances[-1]
            advances.extend([last] * max(0, num_glyphs - num_h_metrics))
        cmap_count = _u16(data, cmap_off + 2)
        chosen = None
        for i in range(cmap_count):
            rec = cmap_off + 4 + (8 * i)
            platform = _u16(data, rec)
            encoding = _u16(data, rec + 2)
            sub_off = cmap_off + _u32(data, rec + 4)
            fmt = _u16(data, sub_off)
            if fmt == 4 and (platform, encoding) in {(0, 3), (3, 1), (3, 0), (0, 4)}:
                chosen = sub_off
                break
            if fmt == 4 and chosen is None:
                chosen = sub_off
        if chosen is None:
            return None
        mapping = _cmap_format4(data, chosen)
        return units_per_em, mapping, advances
    except (struct.error, IndexError):
        return None


_TTF_CACHE: dict[str, tuple[int, dict[int, int], list[int]] | None] = {}


def _measure_ttf(text: str, font_path: Path, font_size: int, stroke_width: int) -> int | None:
    key = str(font_path)
    if key not in _TTF_CACHE:
        _TTF_CACHE[key] = _load_ttf_advances(font_path)
    loaded = _TTF_CACHE[key]
    if not loaded:
        return None
    units_per_em, mapping, advances = loaded
    if units_per_em <= 0:
        return None
    total = 0
    missing = mapping.get(0, 0)
    for char in text:
        glyph = mapping.get(ord(char), missing)
        if glyph >= len(advances):
            return None
        total += advances[glyph]
    px = (total * font_size) / units_per_em
    return max(0, int(math.ceil(px + (2 * max(0, stroke_width)))))


def _measure_fallback(text: str, font_size: int, stroke_width: int) -> int:
    """Conservative em-width estimate used only when no font metrics exist."""
    if not text:
        return 0
    wide = sum(1 for ch in text if ch.isupper() or ch in "MW@%")
    ratio = 0.78 if wide >= max(1, len(text) // 2) else 0.64
    return int(math.ceil(len(text) * font_size * ratio) + (2 * max(0, stroke_width)))


def measure_line_width(
    text: str,
    font_path: str | Path | None = None,
    font_size: int = DEFAULT_MAX_FONT_SIZE,
    stroke_width: int = DEFAULT_STROKE_WIDTH,
) -> int:
    """Return rendered pixel width of one caption line, including stroke."""
    cleaned = text.replace("\t", " ")
    if cleaned == "":
        return 0
    resolved = find_font(font_path)
    if resolved is not None:
        pillow_width = _measure_pillow(cleaned, resolved, font_size, stroke_width)
        if pillow_width is not None:
            return pillow_width
        ttf_width = _measure_ttf(cleaned, resolved, font_size, stroke_width)
        if ttf_width is not None:
            return ttf_width
    return _measure_fallback(cleaned, font_size, stroke_width)


def _wrap_words(
    words: Sequence[str],
    max_lines: int,
    font_path: str | Path | None,
    font_size: int,
    max_width_px: int,
    stroke_width: int,
) -> list[str] | None:
    if not words:
        return [""]
    n = len(words)
    if max_lines < 1:
        return None

    def line_width(start: int, end: int) -> int:
        return measure_line_width(
            " ".join(words[start:end]),
            font_path=font_path,
            font_size=font_size,
            stroke_width=stroke_width,
        )

    # dp[k][i] = best max-line-width wrapping first i words into k lines.
    inf = 10**9
    dp = [[inf] * (n + 1) for _ in range(max_lines + 1)]
    prev = [[-1] * (n + 1) for _ in range(max_lines + 1)]
    dp[0][0] = 0
    for k in range(1, max_lines + 1):
        for i in range(1, n + 1):
            for j in range(k - 1, i):
                if dp[k - 1][j] >= inf:
                    continue
                width = line_width(j, i)
                candidate = max(dp[k - 1][j], width)
                if candidate < dp[k][i]:
                    dp[k][i] = candidate
                    prev[k][i] = j
    best_k = None
    best_score = inf
    for k in range(1, max_lines + 1):
        if dp[k][n] < best_score:
            best_score = dp[k][n]
            best_k = k
    if best_k is None or best_score > max_width_px:
        return None
    lines: list[str] = []
    i = n
    k = best_k
    while k > 0:
        j = prev[k][i]
        lines.append(" ".join(words[j:i]))
        i = j
        k -= 1
    lines.reverse()
    return lines


def fit_caption_lines(
    text: str,
    font_path: str | Path | None = None,
    max_font_size: int = DEFAULT_MAX_FONT_SIZE,
    min_font_size: int = DEFAULT_MIN_FONT_SIZE,
    max_width_px: int = MAX_SAFE_TEXT_WIDTH_PX,
    max_lines: int = MAX_LINES,
    stroke_width: int = DEFAULT_STROKE_WIDTH,
) -> tuple[list[str], int]:
    """Wrap and shrink caption text until every line fits the safe width.

    Returns ``(lines, font_size)``. Raises ``ValueError`` if a single
    unbreakable token is still wider than ``max_width_px`` at ``min_font_size``.
    """
    cleaned = " ".join(strip_caption_markup(text).replace("\\N", " ").replace("\n", " ").split())
    if not cleaned:
        return [""], max_font_size
    if min_font_size > max_font_size:
        raise ValueError("min_font_size cannot exceed max_font_size")
    words = cleaned.split(" ")
    for size in range(max_font_size, min_font_size - 1, -1):
        for word in words:
            if measure_line_width(word, font_path, size, stroke_width) > max_width_px:
                break
        else:
            wrapped = _wrap_words(
                words, max_lines, font_path, size, max_width_px, stroke_width
            )
            if wrapped is not None:
                return wrapped, size
    too_wide = [
        word
        for word in words
        if measure_line_width(word, font_path, min_font_size, stroke_width) > max_width_px
    ]
    if too_wide:
        raise ValueError(
            f"unbreakable token {too_wide[0]!r} exceeds {max_width_px}px "
            f"even at min_font_size={min_font_size}"
        )
    raise ValueError(
        f"caption {cleaned!r} cannot fit in {max_lines} lines of {max_width_px}px "
        f"even at min_font_size={min_font_size}"
    )


def strip_caption_markup(text: str) -> str:
    without_ass = ASS_OVERRIDE_RE.sub("", text)
    without_html = HTML_TAG_RE.sub("", without_ass)
    return (
        without_html.replace("\\h", " ")
        .replace("\\n", "\n")
        .replace("\\N", "\n")
        .replace("\r\n", "\n")
        .replace("\r", "\n")
    )


def split_caption_lines(text: str) -> list[str]:
    stripped = strip_caption_markup(text)
    lines = [line.strip() for line in stripped.split("\n")]
    return [line for line in lines if line] or [""]


def _parse_ass_time(value: str) -> str:
    match = ASS_TIME_RE.fullmatch(value.strip())
    if not match:
        return value.strip()
    hours, minutes, seconds, centis = match.groups()
    return f"{int(hours):02d}:{minutes}:{seconds}.{centis}0"


def parse_ass(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8-sig")
    play_res_x = None
    play_res_y = None
    styles: dict[str, dict[str, Any]] = {}
    events: list[dict[str, Any]] = []
    section = ""
    style_format: list[str] = []
    event_format: list[str] = []
    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
            continue
        if section == "script info" and ":" in line:
            key, value = line.split(":", 1)
            key = key.strip().lower()
            value = value.strip()
            if key == "playresx":
                play_res_x = int(float(value))
            elif key == "playresy":
                play_res_y = int(float(value))
            continue
        if section in {"v4+ styles", "v4 styles"}:
            if line.lower().startswith("format:"):
                style_format = [part.strip() for part in line.split(":", 1)[1].split(",")]
                continue
            if line.lower().startswith("style:"):
                values = [part.strip() for part in line.split(":", 1)[1].split(",")]
                if not style_format:
                    style_format = [
                        "Name",
                        "Fontname",
                        "Fontsize",
                        "PrimaryColour",
                        "SecondaryColour",
                        "OutlineColour",
                        "BackColour",
                        "Bold",
                        "Italic",
                        "Underline",
                        "StrikeOut",
                        "ScaleX",
                        "ScaleY",
                        "Spacing",
                        "Angle",
                        "BorderStyle",
                        "Outline",
                        "Shadow",
                        "Alignment",
                        "MarginL",
                        "MarginR",
                        "MarginV",
                        "Encoding",
                    ]
                row = dict(zip(style_format, values))
                name = row.get("Name") or f"style{len(styles)}"
                styles[name] = row
            continue
        if section == "events":
            if line.lower().startswith("format:"):
                event_format = [part.strip() for part in line.split(":", 1)[1].split(",")]
                continue
            if line.lower().startswith("dialogue:"):
                payload = line.split(":", 1)[1]
                if not event_format:
                    event_format = [
                        "Layer",
                        "Start",
                        "End",
                        "Style",
                        "Name",
                        "MarginL",
                        "MarginR",
                        "MarginV",
                        "Effect",
                        "Text",
                    ]
                # Text is the last field and may contain commas.
                parts = payload.split(",", len(event_format) - 1)
                row = dict(zip(event_format, [part.strip() for part in parts]))
                events.append(row)
    return {
        "play_res_x": play_res_x,
        "play_res_y": play_res_y,
        "styles": styles,
        "events": events,
    }


def parse_srt(path: Path) -> list[dict[str, Any]]:
    raw = path.read_text(encoding="utf-8-sig")
    blocks = re.split(r"\n\s*\n", raw.replace("\r\n", "\n").replace("\r", "\n").strip())
    cues: list[dict[str, Any]] = []
    for block in blocks:
        lines = [line for line in block.split("\n") if line.strip() != ""]
        if not lines:
            continue
        ts_index = 0
        if SRT_TS_RE.search(lines[0]) is None and len(lines) > 1:
            ts_index = 1
        if ts_index >= len(lines):
            continue
        match = SRT_TS_RE.search(lines[ts_index])
        if not match:
            continue
        text = "\n".join(lines[ts_index + 1 :])
        cues.append({"start": match.group(1).replace(".", ","), "end": match.group(2), "text": text})
    return cues


def parse_captions_json(path: Path) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, dict):
        items = data.get("captions") or data.get("cues") or data.get("events") or []
    elif isinstance(data, list):
        items = data
    else:
        raise CaptionQAError("captions JSON must be a list or an object with a captions list")
    cues: list[dict[str, Any]] = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise CaptionQAError(f"caption JSON entry {index} is not an object")
        text = item.get("text") or item.get("line") or item.get("caption") or ""
        start = item.get("timestamp") or item.get("start") or item.get("startMs") or item.get("start_ms")
        if isinstance(start, (int, float)):
            start = _ms_to_timestamp(float(start) if "startMs" in item or "start_ms" in item else float(start) * 1000.0)
        cues.append({"start": str(start) if start is not None else f"cue-{index + 1}", "text": str(text)})
    return cues


def _ms_to_timestamp(ms: float) -> str:
    total = max(0, int(round(ms)))
    hours, rem = divmod(total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    seconds, millis = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def _int_field(row: dict[str, Any], key: str, default: int = 0) -> int:
    try:
        return int(float(row.get(key, default)))
    except (TypeError, ValueError):
        return default


def check_caption_lines(
    *,
    timestamp: str,
    text: str,
    font_path: str | Path | None,
    font_size: int,
    stroke_width: int,
    max_width_px: int,
    max_lines: int,
) -> list[Finding]:
    findings: list[Finding] = []
    lines = split_caption_lines(text)
    if len(lines) > max_lines:
        findings.append(
            Finding(
                kind="too_many_lines",
                message=(
                    f"{timestamp}: caption has {len(lines)} lines; "
                    f"Shorts captions may use at most {max_lines}"
                ),
                timestamp=timestamp,
                line=" / ".join(lines),
            )
        )
    for line in lines:
        measured = measure_line_width(line, font_path, font_size, stroke_width)
        if measured > max_width_px:
            findings.append(
                Finding(
                    kind="line_overflow",
                    message=(
                        f"{timestamp}: line {line!r} measured {measured}px; "
                        f"max allowed {max_width_px}px"
                    ),
                    timestamp=timestamp,
                    line=line,
                    measured_px=measured,
                    max_allowed_px=max_width_px,
                )
            )
    return findings


def check_ass_file(
    path: Path,
    *,
    width: int,
    font_path: str | Path | None,
    font_size: int | None,
    stroke_width: int,
    max_lines: int,
) -> tuple[list[Finding], dict[str, Any]]:
    parsed = parse_ass(path)
    findings: list[Finding] = []
    play_res_x = parsed["play_res_x"] or width
    min_margin = side_margin_px(play_res_x)
    safe_width = max_safe_text_width_px(play_res_x)
    meta = {
        "play_res_x": parsed["play_res_x"],
        "play_res_y": parsed["play_res_y"],
        "min_margin_px": min_margin,
        "max_safe_text_width_px": safe_width,
        "styles": {},
        "events_checked": 0,
    }
    if parsed["play_res_x"] is None:
        findings.append(
            Finding(
                kind="missing_play_res_x",
                message=f"ASS file is missing PlayResX; expected {width}",
            )
        )
    elif parsed["play_res_x"] != width:
        findings.append(
            Finding(
                kind="play_res_x_mismatch",
                message=f"ASS PlayResX is {parsed['play_res_x']}; expected {width}",
                extra={"play_res_x": parsed["play_res_x"], "width": width},
            )
        )
    if not parsed["styles"]:
        findings.append(Finding(kind="missing_styles", message="ASS file has no Style lines"))
    for name, style in parsed["styles"].items():
        margin_l = _int_field(style, "MarginL")
        margin_r = _int_field(style, "MarginR")
        style_size = _int_field(style, "Fontsize", font_size or DEFAULT_MAX_FONT_SIZE)
        outline = _int_field(style, "Outline", stroke_width)
        meta["styles"][name] = {
            "MarginL": margin_l,
            "MarginR": margin_r,
            "Fontsize": style_size,
            "Outline": outline,
        }
        if margin_l < min_margin:
            findings.append(
                Finding(
                    kind="margin_l",
                    message=(
                        f"ASS Style {name!r} MarginL is {margin_l}px; "
                        f"must be >= {min_margin}px (10% of PlayResX {play_res_x})"
                    ),
                    measured_px=margin_l,
                    max_allowed_px=min_margin,
                    extra={"style": name, "MarginL": margin_l},
                )
            )
        if margin_r < min_margin:
            findings.append(
                Finding(
                    kind="margin_r",
                    message=(
                        f"ASS Style {name!r} MarginR is {margin_r}px; "
                        f"must be >= {min_margin}px (10% of PlayResX {play_res_x})"
                    ),
                    measured_px=margin_r,
                    max_allowed_px=min_margin,
                    extra={"style": name, "MarginR": margin_r},
                )
            )
    default_style = next(iter(parsed["styles"].values()), {})
    for event in parsed["events"]:
        meta["events_checked"] += 1
        style_name = event.get("Style") or next(iter(parsed["styles"]), "Default")
        style = parsed["styles"].get(style_name, default_style)
        event_margin_l = _int_field(event, "MarginL")
        event_margin_r = _int_field(event, "MarginR")
        if event_margin_l and event_margin_l < min_margin:
            findings.append(
                Finding(
                    kind="event_margin_l",
                    message=(
                        f"{_parse_ass_time(event.get('Start', ''))}: Dialogue MarginL "
                        f"is {event_margin_l}px; must be >= {min_margin}px"
                    ),
                    timestamp=_parse_ass_time(event.get("Start", "")),
                    measured_px=event_margin_l,
                    max_allowed_px=min_margin,
                )
            )
        if event_margin_r and event_margin_r < min_margin:
            findings.append(
                Finding(
                    kind="event_margin_r",
                    message=(
                        f"{_parse_ass_time(event.get('Start', ''))}: Dialogue MarginR "
                        f"is {event_margin_r}px; must be >= {min_margin}px"
                    ),
                    timestamp=_parse_ass_time(event.get("Start", "")),
                    measured_px=event_margin_r,
                    max_allowed_px=min_margin,
                )
            )
        size = font_size or _int_field(style, "Fontsize", DEFAULT_MAX_FONT_SIZE)
        outline = stroke_width if stroke_width is not None else _int_field(style, "Outline", DEFAULT_STROKE_WIDTH)
        timestamp = _parse_ass_time(event.get("Start", "0:00:00.00"))
        findings.extend(
            check_caption_lines(
                timestamp=timestamp,
                text=event.get("Text", ""),
                font_path=font_path,
                font_size=size,
                stroke_width=outline,
                max_width_px=safe_width,
                max_lines=max_lines,
            )
        )
    return findings, meta


def check_cue_file(
    cues: Iterable[dict[str, Any]],
    *,
    width: int,
    font_path: str | Path | None,
    font_size: int,
    stroke_width: int,
    max_lines: int,
) -> tuple[list[Finding], dict[str, Any]]:
    safe_width = max_safe_text_width_px(width)
    findings: list[Finding] = []
    count = 0
    for cue in cues:
        count += 1
        findings.extend(
            check_caption_lines(
                timestamp=str(cue.get("start") or f"cue-{count}"),
                text=str(cue.get("text") or ""),
                font_path=font_path,
                font_size=font_size,
                stroke_width=stroke_width,
                max_width_px=safe_width,
                max_lines=max_lines,
            )
        )
    return findings, {"cues_checked": count, "max_safe_text_width_px": safe_width}


def _run(cmd: list[str]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, check=False)


def probe_video(path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise CaptionQAError("ffprobe is required for --video checks")
    result = _run(
        [
            ffprobe,
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height,duration,avg_frame_rate:format=duration",
            "-of",
            "json",
            str(path),
        ]
    )
    if result.returncode != 0:
        raise CaptionQAError(result.stderr.decode("utf-8", "replace").strip() or "ffprobe failed")
    payload = json.loads(result.stdout.decode("utf-8"))
    streams = payload.get("streams") or []
    if not streams:
        raise CaptionQAError(f"no video stream in {path}")
    stream = streams[0]
    duration = stream.get("duration") or (payload.get("format") or {}).get("duration") or 0
    return {
        "width": int(stream["width"]),
        "height": int(stream["height"]),
        "duration": float(duration or 0),
    }


def iter_sampled_frames(
    path: Path, sample_fps: float, width: int, height: int
) -> Iterable[tuple[int, bytes]]:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise CaptionQAError("ffmpeg is required for --video checks")
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(path),
        "-vf",
        f"fps={sample_fps}",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "pipe:1",
    ]
    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.DEVNULL,
    )
    assert proc.stdout is not None
    frame_size = width * height * 3
    index = 0
    try:
        while True:
            buf = proc.stdout.read(frame_size)
            if not buf:
                break
            if len(buf) < frame_size:
                raise CaptionQAError("ffmpeg returned a truncated video frame")
            yield index, buf
            index += 1
    finally:
        proc.stdout.close()
        stderr = proc.stderr.read() if proc.stderr else b""
        proc.wait()
        if proc.returncode not in (0, None) and index == 0:
            raise CaptionQAError(stderr.decode("utf-8", "replace").strip() or "ffmpeg frame sample failed")


def is_caption_pixel(r: int, g: int, b: int) -> bool:
    # High-contrast yellow (typical Shorts caption fill).
    if r >= 180 and g >= 150 and b <= 140 and (r + g) >= (2 * b + 90):
        return True
    # High-contrast white.
    if r >= 210 and g >= 210 and b >= 210 and min(r, g, b) >= 200:
        return True
    return False


def _connected_components(mask: list[list[bool]]) -> list[tuple[int, int, int, int, int]]:
    if not mask or not mask[0]:
        return []
    height = len(mask)
    width = len(mask[0])
    seen = [[False] * width for _ in range(height)]
    components: list[tuple[int, int, int, int, int]] = []
    for y in range(height):
        for x in range(width):
            if not mask[y][x] or seen[y][x]:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            min_x = max_x = x
            min_y = max_y = y
            count = 0
            while stack:
                cx, cy = stack.pop()
                count += 1
                min_x = min(min_x, cx)
                max_x = max(max_x, cx)
                min_y = min(min_y, cy)
                max_y = max(max_y, cy)
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < width and 0 <= ny < height and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            components.append((min_x, min_y, max_x, max_y, count))
    return components


def inspect_frame_edges(
    frame: bytes,
    *,
    width: int,
    height: int,
    band_y: tuple[float, float],
    timestamp_s: float,
) -> list[Finding]:
    y0 = max(0, min(height - 1, int(height * band_y[0])))
    y1 = max(y0 + 1, min(height, int(height * band_y[1])))
    band_h = y1 - y0
    mask = [[False] * width for _ in range(band_h)]
    danger_left = int(width * DANGER_STRIP_RATIO)
    danger_right = int(width * (1.0 - DANGER_STRIP_RATIO))
    outer_left = int(width * OUTER_EDGE_RATIO)
    outer_right = int(width * (1.0 - OUTER_EDGE_RATIO))
    danger_hits = 0
    for row, y in enumerate(range(y0, y1)):
        row_off = y * width * 3
        for x in range(width):
            i = row_off + (x * 3)
            if is_caption_pixel(frame[i], frame[i + 1], frame[i + 2]):
                mask[row][x] = True
                if x < danger_left or x > danger_right:
                    danger_hits += 1
    findings: list[Finding] = []
    stamp = f"{timestamp_s:.2f}s"
    if danger_hits:
        findings.append(
            Finding(
                kind="danger_strip",
                message=(
                    f"{stamp}: {danger_hits} caption-colored pixels sit in the outer "
                    f"danger strips x < {danger_left} or x > {danger_right}"
                ),
                timestamp=stamp,
                extra={"danger_hits": danger_hits, "frame_width": width},
            )
        )
    for min_x, min_y, max_x, max_y, count in _connected_components(mask):
        if count < MIN_CAPTION_COMPONENT_PIXELS:
            continue
        touches_border = min_x <= FRAME_BORDER_PX or max_x >= (width - 1 - FRAME_BORDER_PX)
        touches_outer = min_x < outer_left or max_x > outer_right
        if touches_border or touches_outer:
            findings.append(
                Finding(
                    kind="clipped_caption_edge",
                    message=(
                        f"{stamp}: caption-colored component x={min_x}..{max_x} "
                        f"touches the outer edge (safe interior starts at x={outer_left})"
                    ),
                    timestamp=stamp,
                    extra={
                        "bbox": [min_x, y0 + min_y, max_x, y0 + max_y],
                        "pixels": count,
                        "touches_border": touches_border,
                    },
                )
            )
    return findings


def check_video_file(
    path: Path,
    *,
    sample_fps: float,
    band_y: tuple[float, float],
) -> tuple[list[Finding], dict[str, Any]]:
    info = probe_video(path)
    findings: list[Finding] = []
    frames = 0
    for index, frame in iter_sampled_frames(path, sample_fps, info["width"], info["height"]):
        frames += 1
        timestamp_s = index / sample_fps if sample_fps else 0.0
        findings.extend(
            inspect_frame_edges(
                frame,
                width=info["width"],
                height=info["height"],
                band_y=band_y,
                timestamp_s=timestamp_s,
            )
        )
    if frames == 0:
        findings.append(Finding(kind="no_frames", message=f"no frames sampled from {path}"))
    return findings, {
        "video_width": info["width"],
        "video_height": info["height"],
        "duration_s": info["duration"],
        "frames_sampled": frames,
        "sample_fps": sample_fps,
        "band_y": list(band_y),
    }


def parse_band_y(value: str) -> tuple[float, float]:
    parts = value.split(":")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("band-y must look like 0.50:0.86")
    start, end = float(parts[0]), float(parts[1])
    if not (0.0 <= start < end <= 1.0):
        raise argparse.ArgumentTypeError("band-y values must satisfy 0 <= start < end <= 1")
    return start, end


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Hard-fail Shorts captions that overflow the 10% left/right safe zone "
            "or touch the frame edges."
        )
    )
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--ass", type=Path, help="ASS/SSA caption file to check before render")
    source.add_argument("--srt", type=Path, help="SRT caption file to check before render")
    source.add_argument("--captions-json", type=Path, help="Caption JSON file to check before render")
    parser.add_argument("--video", type=Path, help="Rendered MP4 to scan for edge-clipped captions")
    parser.add_argument("--width", type=int, default=DEFAULT_WIDTH, help="Frame width (default 1080)")
    parser.add_argument("--height", type=int, default=DEFAULT_HEIGHT, help="Frame height (default 1920)")
    parser.add_argument("--font", type=Path, help="TrueType/OpenType font used to measure lines")
    parser.add_argument("--font-size", type=int, default=None, help="Caption font size in pixels")
    parser.add_argument("--stroke-width", type=int, default=DEFAULT_STROKE_WIDTH)
    parser.add_argument("--max-lines", type=int, default=MAX_LINES)
    parser.add_argument("--sample-fps", type=float, default=DEFAULT_SAMPLE_FPS)
    parser.add_argument("--band-y", type=parse_band_y, default=DEFAULT_BAND_Y)
    parser.add_argument("--json", action="store_true", help="Print a structured JSON report")
    return parser


def render_human(report: dict[str, Any]) -> str:
    status = "PASS" if report["passed"] else "FAIL"
    lines = [f"{status} caption safe-margin QA"]
    lines.append(
        f"safe zone: x={report['side_margin_px']}..{report['width'] - report['side_margin_px']} "
        f"on {report['width']}x{report['height']} "
        f"(max text width {report['max_safe_text_width_px']}px)"
    )
    if report.get("font"):
        lines.append(f"font: {report['font']} size={report.get('font_size')}")
    for finding in report["failures"]:
        lines.append(f"- {finding['message']}")
    if report["passed"]:
        lines.append("every checked caption line and sampled frame stayed inside the safe margins")
    return "\n".join(lines)


def run_qa(args: argparse.Namespace) -> dict[str, Any]:
    if not any([args.ass, args.srt, args.captions_json, args.video]):
        raise CaptionQAError("pass --ass, --srt, --captions-json, and/or --video")
    width = args.width
    font_path = find_font(args.font) if args.font else find_font()
    if args.font and font_path is None:
        raise CaptionQAError(f"font not found: {args.font}")
    font_size = args.font_size or DEFAULT_MAX_FONT_SIZE
    findings: list[Finding] = []
    checks: dict[str, Any] = {}
    if args.ass:
        ass_findings, ass_meta = check_ass_file(
            args.ass,
            width=width,
            font_path=font_path,
            font_size=args.font_size,
            stroke_width=args.stroke_width,
            max_lines=args.max_lines,
        )
        findings.extend(ass_findings)
        checks["ass"] = ass_meta
    if args.srt:
        srt_findings, srt_meta = check_cue_file(
            parse_srt(args.srt),
            width=width,
            font_path=font_path,
            font_size=font_size,
            stroke_width=args.stroke_width,
            max_lines=args.max_lines,
        )
        findings.extend(srt_findings)
        checks["srt"] = srt_meta
    if args.captions_json:
        json_findings, json_meta = check_cue_file(
            parse_captions_json(args.captions_json),
            width=width,
            font_path=font_path,
            font_size=font_size,
            stroke_width=args.stroke_width,
            max_lines=args.max_lines,
        )
        findings.extend(json_findings)
        checks["captions_json"] = json_meta
    if args.video:
        video_findings, video_meta = check_video_file(
            args.video, sample_fps=args.sample_fps, band_y=args.band_y
        )
        findings.extend(video_findings)
        checks["video"] = video_meta
    report = {
        "passed": not findings,
        "width": width,
        "height": args.height,
        "side_margin_px": side_margin_px(width),
        "max_safe_text_width_px": max_safe_text_width_px(width),
        "min_side_margin_ratio": MIN_SIDE_MARGIN_RATIO,
        "max_lines": args.max_lines,
        "font": str(font_path) if font_path else None,
        "font_size": font_size,
        "stroke_width": args.stroke_width,
        "failures": [finding.as_dict() for finding in findings],
        "checks": checks,
    }
    return report


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        report = run_qa(args)
    except (CaptionQAError, OSError, json.JSONDecodeError, ValueError) as exc:
        if getattr(args, "json", False):
            print(json.dumps({"passed": False, "error": str(exc)}, indent=2))
        else:
            print(f"FAIL caption safe-margin QA: {exc}", file=sys.stderr)
        return EXIT_USAGE if isinstance(exc, CaptionQAError) and "pass --" in str(exc) else EXIT_FAIL
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(render_human(report))
    return EXIT_OK if report["passed"] else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
