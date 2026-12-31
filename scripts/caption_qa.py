#!/usr/bin/env python3
"""Hard Shorts caption safe-margin QA gate.

Fails closed (exit 1) when burned-in or sidecar captions would overflow the
studio 90 px left/right safe zone on a 1080x1920 Short, when ASS Style margins
are tighter than that zone, or when sampled video frames show stroked caption
glyphs touching the side edges.

Usage:
  python3 scripts/caption_qa.py --ass captions.ass --width 1080 --font FONT --font-size 76
  python3 scripts/caption_qa.py --srt captions.srt --width 1080 --font-size 76
  python3 scripts/caption_qa.py --captions-json captions.json --width 1080
  python3 scripts/caption_qa.py --video final.mp4 --sample-fps 2 --band-y 0.50:0.96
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
MIN_SIDE_MARGIN_PX = 90
MAX_SAFE_TEXT_WIDTH_PX = 900  # 1080 - 2 * 90
MAX_LINES = 2
DEFAULT_MAX_FONT_SIZE = 76
DEFAULT_MIN_FONT_SIZE = 36
DEFAULT_STROKE_WIDTH = 6
DEFAULT_SAMPLE_FPS = 2.0
DEFAULT_BAND_Y = (0.50, 0.96)
DANGER_STRIP_RATIO = 0.06
OUTER_EDGE_RATIO = 0.08
FRAME_BORDER_PX = 4
MIN_CAPTION_COMPONENT_PIXELS = 18
MAX_GLYPH_FILL_RATIO = 0.82
MIN_DARK_RING_FRACTION = 0.15
DARK_LUMA_MAX = 55
STROKE_SEARCH_RADIUS = 3
MIN_CAPTION_GLYPH_HEIGHT_PX = 32
CENTER_BAND_START = 0.30
CENTER_BAND_END = 0.70
LINE_Y_OVERLAP_PX = 8
LINE_X_GAP_PX = 104
LINE_BASELINE_SLACK_PX = 10
CLIP_ZONE_LEFT_PX = 24
CLIP_ZONE_RIGHT_INSET_PX = 25
ASYMMETRIC_JOIN_INSET_PX = 120
LIBASS_BATCH_FPS = 25
ASS_BAND_PADDING_PX = 24
NONBLACK_THRESHOLD = 8
_INK_TABLE = bytes(0 if value <= NONBLACK_THRESHOLD else 255 for value in range(256))
FONT_WEIGHT_TO_AXIS = {
    "thin": 100,
    "ultralight": 200,
    "light": 300,
    "regular": 400,
    "medium": 500,
    "semibold": 600,
    "bold": 700,
    "extrabold": 800,
    "ultrabold": 900,
    "black": 900,
}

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
FONT_SEARCH_DIRS = (
    Path("/usr/share/fonts"),
    Path("/usr/local/share/fonts"),
    Path.home() / ".fonts",
    Path.home() / ".local/share/fonts",
    Path("/Library/Fonts"),
    Path("/System/Library/Fonts"),
    Path("C:/Windows/Fonts"),
)

ASS_OVERRIDE_RE = re.compile(r"\{[^}]*\}")
ASS_BLOCK_RE = re.compile(r"\{([^}]*)\}")
HTML_TAG_RE = re.compile(r"</?[^>]+>")
SRT_TS_RE = re.compile(
    r"(\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,.]\d{3})"
)
ASS_TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[.](\d{2})")
ASS_TAG_RE = re.compile(
    r"\\(fscx|fscy|fsp|fs|bord|xbord|ybord|blur|be|r|b|i|u|s|fn|an|pos|move|fad|fade|c|1c|2c|3c|4c|alpha|1a|2a|3a|4a)([^\\]*)"
)
ASS_POS_RE = re.compile(r"\\pos\(\s*([-\d.]+)\s*,\s*([-\d.]+)\s*\)")
ASS_AN_RE = re.compile(r"\\an(\d)")
FONT_WEIGHT_SUFFIXES = (
    ("extrabold", "extrabold"),
    ("ultrabold", "ultrabold"),
    ("semibold", "semibold"),
    ("demibold", "semibold"),
    ("extralight", "ultralight"),
    ("ultralight", "ultralight"),
    ("black", "black"),
    ("heavy", "black"),
    ("bold", "bold"),
    ("medium", "medium"),
    ("light", "light"),
    ("thin", "thin"),
    ("regular", "regular"),
)
FONT_SLANT_SUFFIXES = (
    ("italic", "italic"),
    ("oblique", "oblique"),
)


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


@dataclass
class AssLayout:
    font_size: float
    scale_x: float
    scale_y: float
    outline: float
    peak_font_size: float = 0.0
    peak_scale_x: float = 0.0

    def __post_init__(self) -> None:
        if not self.peak_font_size:
            self.peak_font_size = self.font_size
        if not self.peak_scale_x:
            self.peak_scale_x = self.scale_x

    def copy(self) -> "AssLayout":
        return AssLayout(
            self.font_size,
            self.scale_x,
            self.scale_y,
            self.outline,
            self.peak_font_size,
            self.peak_scale_x,
        )


def default_min_margin_px(width: int = DEFAULT_WIDTH) -> int:
    if width == DEFAULT_WIDTH:
        return MIN_SIDE_MARGIN_PX
    return max(1, int(round(MIN_SIDE_MARGIN_PX * width / DEFAULT_WIDTH)))


def max_safe_text_width_px(width: int = DEFAULT_WIDTH, min_margin_px: int | None = None) -> int:
    margin = default_min_margin_px(width) if min_margin_px is None else int(min_margin_px)
    return max(1, width - (2 * margin))


def find_font(explicit: str | Path | None = None) -> Path | None:
    if explicit:
        path = Path(explicit)
        return path if path.is_file() else None
    for candidate in FONT_CANDIDATES:
        if candidate.is_file():
            return candidate
    return None


def _normalize_font_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def parse_ass_fontname(fontname: str | None) -> dict[str, str | None]:
    """Split an ASS Fontname into family plus optional weight/slant suffixes."""
    raw = (fontname or "").strip()
    tokens = raw.replace("-", " ").split()
    weight = None
    slant = None
    while tokens:
        tail = tokens[-1].lower()
        matched = False
        for suffix, value in FONT_SLANT_SUFFIXES:
            if tail == suffix:
                slant = value
                tokens.pop()
                matched = True
                break
        if matched:
            continue
        for suffix, value in FONT_WEIGHT_SUFFIXES:
            if tail == suffix:
                weight = value
                tokens.pop()
                matched = True
                break
        if not matched:
            break
    family = " ".join(tokens).strip() or raw
    return {"family": family, "weight": weight, "slant": slant, "requested": raw}


def fontconfig_pattern(
    fontname: str | None,
    *,
    bold: bool = False,
    italic: bool = False,
) -> str:
    parsed = parse_ass_fontname(fontname)
    family = parsed["family"] or (fontname or "").strip() or "sans-serif"
    parts = [family]
    weight = parsed["weight"] or ("bold" if bold else None)
    slant = parsed["slant"] or ("italic" if italic else "roman")
    if weight:
        parts.append(f"weight={weight}")
    parts.append(f"slant={slant}")
    return ":".join(parts)


def resolve_ass_font(
    fontname: str | None,
    *,
    bold: bool = False,
    italic: bool = False,
    explicit: str | Path | None = None,
) -> tuple[Path | None, str | None]:
    """Resolve an ASS Fontname to a font file.

    Returns ``(path, fallback_note)``. ``fallback_note`` is set when the
    requested family is unavailable and a substitute is used.
    """
    if explicit:
        path = Path(explicit)
        if not path.is_file():
            raise FileNotFoundError(f"font not found: {explicit}")
        return path, None
    requested = (fontname or "").strip()
    if requested:
        parsed = parse_ass_fontname(requested)
        family = parsed["family"] or requested
        query = fontconfig_pattern(requested, bold=bold, italic=italic)
        fc_match = shutil.which("fc-match")
        if fc_match:
            result = subprocess.run(
                [fc_match, "-f", "%{file}\\n%{family}\\n", query],
                capture_output=True,
                text=True,
                stdin=subprocess.DEVNULL,
                check=False,
            )
            lines = [line.strip() for line in result.stdout.splitlines() if line.strip()]
            if result.returncode == 0 and lines:
                matched = Path(lines[0])
                matched_family = lines[1] if len(lines) > 1 else ""
                family_key = _normalize_font_name(family)
                matched_key = _normalize_font_name(
                    matched_family.split(",")[0] if matched_family else ""
                )
                if matched.is_file() and family_key and (
                    family_key == matched_key
                    or family_key in matched_key
                    or matched_key in family_key
                ):
                    return matched, None
                fallback = find_font()
                note = (
                    f"ASS Fontname {requested!r} unavailable; "
                    f"fc-match substituted {matched_family or matched.name}"
                )
                return fallback, note
        needle = _normalize_font_name(family)
        weight = parsed["weight"] or ("bold" if bold else "")
        for directory in FONT_SEARCH_DIRS:
            if not directory.is_dir():
                continue
            for path in directory.rglob("*"):
                if path.suffix.lower() not in {".ttf", ".otf", ".ttc"}:
                    continue
                stem = _normalize_font_name(path.stem)
                if needle and needle in stem and (not weight or weight in stem or weight == "regular"):
                    return path, None
        fallback = find_font()
        note = f"ASS Fontname {requested!r} unavailable; using fallback {fallback}"
        return fallback, note
    return find_font(), None


def _pillow_font(font_path: Path, font_size: int, weight: str | None = None):
    try:
        from PIL import ImageFont
    except ImportError:
        return None
    try:
        font = ImageFont.truetype(str(font_path), font_size)
    except OSError:
        return None
    axis = FONT_WEIGHT_TO_AXIS.get((weight or "").lower())
    setter = getattr(font, "set_variation_by_axes", None)
    if axis and callable(setter):
        try:
            setter([axis])
        except Exception:
            pass
    return font


def _measure_pillow(text: str, font_path: Path, font_size: int, stroke_width: int) -> int | None:
    weight = None
    stem = font_path.stem.lower()
    for name in FONT_WEIGHT_TO_AXIS:
        if name in stem:
            weight = name
            break
    font = _pillow_font(font_path, font_size, weight=weight)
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
    scale_x: float = 100.0,
) -> int:
    """Return rendered pixel width of one caption line, including stroke."""
    cleaned = text.replace("\t", " ")
    if cleaned == "":
        return 0
    if font_path is not None and not Path(font_path).is_file():
        raise FileNotFoundError(f"font not found: {font_path}")
    resolved = find_font(font_path)
    raw = None
    if resolved is not None:
        raw = _measure_pillow(cleaned, resolved, int(round(font_size)), stroke_width)
        if raw is None:
            raw = _measure_ttf(cleaned, resolved, int(round(font_size)), stroke_width)
    if raw is None:
        raw = _measure_fallback(cleaned, int(round(font_size)), stroke_width)
    return max(0, int(math.ceil(raw * (float(scale_x) / 100.0))))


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

    one_line = " ".join(words)
    if line_width(0, n) <= max_width_px:
        return [one_line]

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
    for k in range(2, max_lines + 1):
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
    Raises ``FileNotFoundError`` if ``font_path`` is given but missing.
    """
    if font_path is not None and not Path(font_path).is_file():
        raise FileNotFoundError(f"font not found: {font_path}")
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


def timestamp_to_seconds(value: str | float | int | None) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    raw = str(value).strip()
    ass = ASS_TIME_RE.fullmatch(raw)
    if ass:
        hours, minutes, seconds, centis = ass.groups()
        return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(centis) / 100.0
    srt = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2})[,.](\d{3})", raw)
    if srt:
        hours, minutes, seconds, millis = srt.groups()
        return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(millis) / 1000.0
    try:
        return float(raw)
    except ValueError:
        return None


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
    if not raw.strip():
        return []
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
        cues.append(
            {
                "start": match.group(1).replace(".", ","),
                "end": match.group(2).replace(".", ","),
                "text": text,
            }
        )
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
        end = item.get("end") or item.get("endMs") or item.get("end_ms")
        if isinstance(start, (int, float)):
            start_s = float(start) / 1000.0 if ("startMs" in item or "start_ms" in item) else float(start)
            start = _ms_to_timestamp(start_s * 1000.0)
        if isinstance(end, (int, float)):
            end_s = float(end) / 1000.0 if ("endMs" in item or "end_ms" in item) else float(end)
            end = _ms_to_timestamp(end_s * 1000.0)
        cues.append(
            {
                "start": str(start) if start is not None else f"cue-{index + 1}",
                "end": str(end) if end is not None else None,
                "text": str(text),
            }
        )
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


def _float_field(row: dict[str, Any], key: str, default: float = 0.0) -> float:
    try:
        return float(row.get(key, default))
    except (TypeError, ValueError):
        return default


def _parse_number(raw: str) -> float | None:
    text = raw.strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _extract_t_blocks(modifiers: str) -> tuple[list[tuple[int, int, str]], str | None]:
    """Return (start, end, inner) for each balanced \\t(...) block."""
    blocks: list[tuple[int, int, str]] = []
    i = 0
    while True:
        start = modifiers.find("\\t(", i)
        if start < 0:
            break
        depth = 0
        j = start + 2
        inner_start = None
        while j < len(modifiers):
            char = modifiers[j]
            if char == "(":
                if depth == 0:
                    inner_start = j + 1
                depth += 1
            elif char == ")":
                depth -= 1
                if depth == 0 and inner_start is not None:
                    blocks.append((start, j + 1, modifiers[inner_start:j]))
                    i = j + 1
                    break
            j += 1
        else:
            return [], "uninterpretable ASS override \\t(...)"
        if depth != 0:
            return [], "uninterpretable ASS override \\t(...)"
    return blocks, None


def _t_inner_tags(inner: str) -> str:
    tags = []
    for part in inner.split(","):
        piece = part.strip()
        slash = piece.find("\\")
        if slash >= 0:
            tags.append(piece[slash:])
    return "".join(tags)


def _apply_tag(
    layout: AssLayout,
    tag: str,
    value: str,
    style_layout: AssLayout,
    *,
    inside_transform: bool,
) -> str | None:
    value = value.strip().rstrip(")")
    if tag == "r":
        layout.font_size = style_layout.font_size
        layout.scale_x = style_layout.scale_x
        layout.scale_y = style_layout.scale_y
        layout.outline = style_layout.outline
        layout.peak_font_size = layout.font_size
        layout.peak_scale_x = layout.scale_x
        return None
    if tag in {"fs", "fscx"}:
        number = _parse_number(value)
        if number is None:
            return f"uninterpretable ASS override \\{tag}{value}"
        if tag == "fs":
            layout.font_size = number
            layout.peak_font_size = number
        else:
            layout.scale_x = number
            layout.peak_scale_x = number
        return None
    if tag in {"fscy", "bord"}:
        number = _parse_number(value)
        if number is None:
            if inside_transform:
                return None
            return f"uninterpretable ASS override \\{tag}{value}"
        if tag == "fscy":
            layout.scale_y = number
        else:
            layout.outline = number
        return None
    return None


def _apply_ass_modifiers(layout: AssLayout, modifiers: str, style_layout: AssLayout) -> str | None:
    """Apply ASS override tags left to right, tracking peak size/scale."""
    blocks, error = _extract_t_blocks(modifiers)
    if error:
        return error
    cursor = 0
    spans: list[tuple[str, str]] = []
    for start, end, inner in blocks:
        if start > cursor:
            spans.append(("tags", modifiers[cursor:start]))
        spans.append(("t", inner))
        cursor = end
    if cursor < len(modifiers):
        spans.append(("tags", modifiers[cursor:]))
    if not spans:
        spans.append(("tags", modifiers))
    for kind, payload in spans:
        if kind == "t":
            target = layout.copy()
            inner_tags = _t_inner_tags(payload)
            for match in ASS_TAG_RE.finditer(inner_tags):
                tag_error = _apply_tag(
                    target,
                    match.group(1),
                    match.group(2),
                    style_layout,
                    inside_transform=True,
                )
                if tag_error:
                    return tag_error
            layout.peak_font_size = max(layout.font_size, target.font_size, target.peak_font_size)
            layout.peak_scale_x = max(layout.scale_x, target.scale_x, target.peak_scale_x)
            layout.font_size = target.font_size
            layout.scale_x = target.scale_x
            layout.scale_y = target.scale_y
            layout.outline = target.outline
            continue
        for match in ASS_TAG_RE.finditer(payload):
            tag_error = _apply_tag(
                layout,
                match.group(1),
                match.group(2),
                style_layout,
                inside_transform=False,
            )
            if tag_error:
                return tag_error
    return None


def iter_ass_segments(text: str, style_layout: AssLayout) -> tuple[list[tuple[str, AssLayout]], str | None]:
    """Split ASS text into measured segments with the active size/scale."""
    layout = style_layout.copy()
    segments: list[tuple[str, AssLayout]] = []
    cursor = 0
    for match in ASS_BLOCK_RE.finditer(text):
        if match.start() > cursor:
            chunk = text[cursor : match.start()]
            segments.append((chunk, layout.copy()))
        error = _apply_ass_modifiers(layout, match.group(1), style_layout)
        if error:
            return [], error
        cursor = match.end()
    if cursor < len(text):
        segments.append((text[cursor:], layout.copy()))
    if not segments:
        segments.append(("", layout.copy()))
    return segments, None


def measure_ass_line(
    text: str,
    *,
    font_path: str | Path | None,
    style_layout: AssLayout,
) -> tuple[list[tuple[str, int]], str | None]:
    segments, error = iter_ass_segments(text, style_layout)
    if error:
        return [], error
    lines: list[list[tuple[str, AssLayout]]] = [[]]
    for chunk, layout in segments:
        cleaned = HTML_TAG_RE.sub("", chunk).replace("\\h", " ")
        parts = cleaned.replace("\\n", "\n").replace("\\N", "\n").split("\n")
        for index, part in enumerate(parts):
            if index:
                lines.append([])
            if part:
                lines[-1].append((part, layout))
    measured: list[tuple[str, int]] = []
    for line in lines:
        visible = "".join(part for part, _layout in line).strip()
        if not visible:
            continue
        width = 0
        for part, layout in line:
            width += measure_line_width(
                part,
                font_path=font_path,
                font_size=int(round(layout.peak_font_size or layout.font_size)),
                stroke_width=int(round(layout.outline)),
                scale_x=layout.peak_scale_x or layout.scale_x,
            )
        measured.append((visible, width))
    return measured, None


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


def ffmpeg_ass_available() -> bool:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return False
    result = subprocess.run(
        [ffmpeg, "-hide_banner", "-filters"],
        capture_output=True,
        text=True,
        stdin=subprocess.DEVNULL,
        check=False,
    )
    return any(line.split()[1:2] == ["ass"] for line in result.stdout.splitlines() if line.strip())


def escape_ffmpeg_filter_path(path: Path) -> str:
    value = str(path.resolve()).replace("\\", "/")
    for char in ("\\", ":", "'", "[", "]", ","):
        value = value.replace(char, "\\" + char)
    return value


def _ass_transform_peak_times(text: str, start_s: float) -> list[float]:
    times: list[float] = []
    blocks, error = _extract_t_blocks(text or "")
    if error:
        return times
    for _start, _end, inner in blocks:
        parts = [part.strip() for part in inner.split(",")]
        numeric = []
        for part in parts:
            if "\\" in part:
                break
            number = _parse_number(part)
            if number is None:
                break
            numeric.append(number)
        # ASS \t times are milliseconds relative to the event start.
        if len(numeric) >= 2:
            times.append(start_s + (numeric[1] / 1000.0))
        elif len(numeric) == 1:
            times.append(start_s + (numeric[0] / 1000.0))
        else:
            times.append(start_s)
    return times


def cue_sample_times(start_s: float, end_s: float, text: str) -> list[float]:
    midpoint = (start_s + end_s) / 2.0
    times = [midpoint, *_ass_transform_peak_times(text, start_s)]
    unique: list[float] = []
    for value in times:
        clamped = min(max(value, start_s + 0.001), max(start_s + 0.001, end_s - 0.001))
        if all(abs(clamped - seen) > 0.001 for seen in unique):
            unique.append(clamped)
    return unique


def gray_bbox(frame: bytes, width: int, height: int) -> tuple[int, int, int, int] | None:
    """Return the non-black bounding box of a grayscale frame."""
    expected = width * height
    if len(frame) < expected:
        return None
    data = frame[:expected]
    try:
        from PIL import Image
    except ImportError:
        Image = None  # type: ignore[assignment]
    if Image is not None:
        image = Image.frombytes("L", (width, height), data)
        if NONBLACK_THRESHOLD:
            image = image.point(lambda value: 255 if value > NONBLACK_THRESHOLD else 0)
        box = image.getbbox()
        if not box:
            return None
        return box[0], box[1], box[2] - 1, box[3] - 1
    ink = data.translate(_INK_TABLE)
    first = ink.find(b"\xff")
    if first < 0:
        return None
    last = ink.rfind(b"\xff")
    min_y = first // width
    max_y = last // width
    min_x = width
    max_x = -1
    zero = b"\x00"
    for y in range(min_y, max_y + 1):
        row = ink[y * width : (y + 1) * width]
        left_stripped = row.lstrip(zero)
        if not left_stripped:
            continue
        left = width - len(left_stripped)
        right = len(row.rstrip(zero)) - 1
        if left < min_x:
            min_x = left
        if right > max_x:
            max_x = right
    if max_x < 0:
        return None
    return min_x, min_y, max_x, max_y


def _seconds_to_ass_time(seconds: float) -> str:
    total_cs = max(0, int(round(seconds * 100)))
    hours, rem = divmod(total_cs, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def bake_peak_ass_text(text: str, style_layout: AssLayout) -> str:
    segments, error = iter_ass_segments(text, style_layout)
    if error:
        return text
    parts: list[str] = []
    for chunk, layout in segments:
        parts.append(
            f"{{\\fs{layout.peak_font_size:g}\\fscx{layout.peak_scale_x:g}}}{chunk}"
        )
    return "".join(parts) if parts else text


def measure_ass_events_libass(
    source_path: Path,
    parsed: dict[str, Any],
    play_res_x: int,
    play_res_y: int,
    *,
    font_size: int | None,
    stroke_width: int | None,
) -> dict[int, tuple[int, int, int] | None]:
    """Render every cue in one ffmpeg/libass pass and return per-event bounds."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise CaptionQAError("ffmpeg is required for libass ASS measurement")
    events = parsed.get("events") or []
    if not events:
        return {}
    prefix = source_path.read_text(encoding="utf-8-sig").split("[Events]", 1)[0]
    default_style = next(iter((parsed.get("styles") or {}).values()), {})
    lines = [
        prefix.rstrip(),
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    slot = 1.0 / LIBASS_BATCH_FPS
    for index, event in enumerate(events):
        style_name = event.get("Style") or next(iter(parsed.get("styles") or {}), "Default")
        style = (parsed.get("styles") or {}).get(style_name, default_style)
        size = font_size or _int_field(style, "Fontsize", DEFAULT_MAX_FONT_SIZE)
        outline = (
            stroke_width
            if stroke_width is not None
            else _int_field(style, "Outline", DEFAULT_STROKE_WIDTH)
        )
        scale_x = _float_field(style, "ScaleX", 100.0) or 100.0
        baked = bake_peak_ass_text(
            event.get("Text", ""),
            AssLayout(float(size), float(scale_x), 100.0, float(outline)),
        )
        start = index * slot
        end = start + slot
        lines.append(
            "Dialogue: {Layer},{Start},{End},{Style},{Name},{MarginL},{MarginR},{MarginV},{Effect},{Text}".format(
                Layer=event.get("Layer", "0"),
                Start=_seconds_to_ass_time(start),
                End=_seconds_to_ass_time(end),
                Style=style_name,
                Name=event.get("Name", ""),
                MarginL=event.get("MarginL", "0"),
                MarginR=event.get("MarginR", "0"),
                MarginV=event.get("MarginV", "0"),
                Effect=event.get("Effect", ""),
                Text=baked,
            )
        )
    tmp = source_path.with_suffix(source_path.suffix + ".qa-batch.ass")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    duration = max(len(events) * slot, slot)
    cmd = [
        ffmpeg,
        "-hide_banner",
        "-loglevel",
        "error",
        "-f",
        "lavfi",
        "-i",
        f"color=c=black:s={play_res_x}x{play_res_y}:d={duration:.3f}:r={LIBASS_BATCH_FPS}",
        "-vf",
        f"ass={escape_ffmpeg_filter_path(tmp)}",
        "-frames:v",
        str(len(events)),
        "-f",
        "rawvideo",
        "-pix_fmt",
        "gray",
        "pipe:1",
    ]
    try:
        result = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL, check=False)
        frame_size = play_res_x * play_res_y
        expected = frame_size * len(events)
        if result.returncode != 0 or len(result.stdout) < expected:
            raise CaptionQAError(
                result.stderr.decode("utf-8", "replace").strip() or "libass batch render failed"
            )
        bounds: dict[int, tuple[int, int, int] | None] = {}
        for index in range(len(events)):
            frame = result.stdout[index * frame_size : (index + 1) * frame_size]
            bbox = gray_bbox(frame, play_res_x, play_res_y)
            if bbox is None:
                bounds[index] = None
            else:
                bounds[index] = (bbox[0], bbox[2], bbox[2] - bbox[0] + 1)
        return bounds
    finally:
        if tmp.exists():
            tmp.unlink()


def check_ass_file(
    path: Path,
    *,
    width: int,
    font_path: str | Path | None,
    font_size: int | None,
    stroke_width: int | None,
    max_lines: int,
    min_margin_px: int,
    ass_engine: str = "auto",
) -> tuple[list[Finding], dict[str, Any]]:
    parsed = parse_ass(path)
    findings: list[Finding] = []
    play_res_x = parsed["play_res_x"] or width
    min_margin = min_margin_px if play_res_x == width else max(
        1, int(round(min_margin_px * play_res_x / width))
    )
    safe_width = max(1, play_res_x - (2 * min_margin))
    meta: dict[str, Any] = {
        "play_res_x": parsed["play_res_x"],
        "play_res_y": parsed["play_res_y"],
        "min_margin_px": min_margin,
        "max_safe_text_width_px": safe_width,
        "styles": {},
        "events_checked": 0,
        "font_fallbacks": [],
        "windows": [],
        "bands": [],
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
        outline = _int_field(style, "Outline", DEFAULT_STROKE_WIDTH)
        scale_x = _float_field(style, "ScaleX", 100.0) or 100.0
        fontname = style.get("Fontname") or ""
        bold = _int_field(style, "Bold") not in {0}
        italic = _int_field(style, "Italic") not in {0}
        resolved, fallback_note = resolve_ass_font(
            fontname, bold=bold, italic=italic, explicit=font_path
        )
        meta["styles"][name] = {
            "MarginL": margin_l,
            "MarginR": margin_r,
            "Fontsize": style_size,
            "Fontname": fontname,
            "ScaleX": scale_x,
            "Outline": outline,
            "font_path": str(resolved) if resolved else None,
        }
        if fallback_note:
            meta["font_fallbacks"].append(fallback_note)
        if margin_l < min_margin:
            findings.append(
                Finding(
                    kind="margin_l",
                    message=(
                        f"ASS Style {name!r} MarginL is {margin_l}px; "
                        f"must be >= {min_margin}px"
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
                        f"must be >= {min_margin}px"
                    ),
                    measured_px=margin_r,
                    max_allowed_px=min_margin,
                    extra={"style": name, "MarginR": margin_r},
                )
            )
    default_style = next(iter(parsed["styles"].values()), {})
    use_libass = ass_engine == "libass" or (ass_engine == "auto" and ffmpeg_ass_available())
    libass_bounds: dict[int, tuple[int, int, int] | None] = {}
    if use_libass:
        try:
            libass_bounds = measure_ass_events_libass(
                path,
                parsed,
                play_res_x,
                parsed["play_res_y"] or DEFAULT_HEIGHT,
                font_size=font_size,
                stroke_width=stroke_width,
            )
            meta["ass_engine"] = "libass"
        except CaptionQAError:
            if ass_engine == "libass":
                raise
            use_libass = False
            meta["ass_engine"] = "pillow"
    elif ass_engine == "pillow" or not use_libass:
        meta["ass_engine"] = "pillow"
    for event_index, event in enumerate(parsed["events"]):
        meta["events_checked"] += 1
        style_name = event.get("Style") or next(iter(parsed["styles"]), "Default")
        style = parsed["styles"].get(style_name, default_style)
        event_margin_l = _int_field(event, "MarginL")
        event_margin_r = _int_field(event, "MarginR")
        timestamp = _parse_ass_time(event.get("Start", "0:00:00.00"))
        start_s = timestamp_to_seconds(event.get("Start"))
        end_s = timestamp_to_seconds(event.get("End"))
        if start_s is not None and end_s is not None:
            meta["windows"].append((start_s, end_s))
            meta.setdefault("bands", []).append(
                {
                    "start": start_s,
                    "end": end_s,
                    "band_y": list(
                        ass_event_band_y(
                            style,
                            event.get("Text", ""),
                            play_res_y=parsed["play_res_y"] or DEFAULT_HEIGHT,
                            font_size=font_size or _int_field(style, "Fontsize", DEFAULT_MAX_FONT_SIZE),
                        )
                    ),
                }
            )
        if event_margin_l and event_margin_l < min_margin:
            findings.append(
                Finding(
                    kind="event_margin_l",
                    message=(
                        f"{timestamp}: Dialogue MarginL "
                        f"is {event_margin_l}px; must be >= {min_margin}px"
                    ),
                    timestamp=timestamp,
                    measured_px=event_margin_l,
                    max_allowed_px=min_margin,
                )
            )
        if event_margin_r and event_margin_r < min_margin:
            findings.append(
                Finding(
                    kind="event_margin_r",
                    message=(
                        f"{timestamp}: Dialogue MarginR "
                        f"is {event_margin_r}px; must be >= {min_margin}px"
                    ),
                    timestamp=timestamp,
                    measured_px=event_margin_r,
                    max_allowed_px=min_margin,
                )
            )
        size = font_size or _int_field(style, "Fontsize", DEFAULT_MAX_FONT_SIZE)
        outline = (
            stroke_width
            if stroke_width is not None
            else _int_field(style, "Outline", DEFAULT_STROKE_WIDTH)
        )
        scale_x = _float_field(style, "ScaleX", 100.0) or 100.0
        fontname = style.get("Fontname") or ""
        bold = _int_field(style, "Bold") not in {0}
        italic = _int_field(style, "Italic") not in {0}
        resolved, _note = resolve_ass_font(
            fontname, bold=bold, italic=italic, explicit=font_path
        )
        style_layout = AssLayout(float(size), float(scale_x), 100.0, float(outline))
        measured_lines, error = measure_ass_line(
            event.get("Text", ""),
            font_path=resolved,
            style_layout=style_layout,
        )
        if error:
            findings.append(
                Finding(
                    kind="uninterpretable_override",
                    message=f"{timestamp}: {error}",
                    timestamp=timestamp,
                    line=event.get("Text", ""),
                )
            )
            continue
        if len(measured_lines) > max_lines:
            findings.append(
                Finding(
                    kind="too_many_lines",
                    message=(
                        f"{timestamp}: caption has {len(measured_lines)} lines; "
                        f"Shorts captions may use at most {max_lines}"
                    ),
                    timestamp=timestamp,
                    line=" / ".join(line for line, _width in measured_lines),
                )
            )
        event_bounds = libass_bounds.get(event_index) if use_libass else None
        if event_bounds is not None:
            min_x, max_x, measured = event_bounds
            visible = strip_caption_markup(event.get("Text", "")).replace("\n", " / ")
            if min_x < min_margin or max_x > (play_res_x - min_margin):
                findings.append(
                    Finding(
                        kind="line_overflow",
                        message=(
                            f"{timestamp}: line {visible!r} rendered at x={min_x}..{max_x} "
                            f"({measured}px); safe zone is x={min_margin}..{play_res_x - min_margin}"
                        ),
                        timestamp=timestamp,
                        line=visible,
                        measured_px=measured,
                        max_allowed_px=safe_width,
                        extra={"min_x": min_x, "max_x": max_x, "engine": "libass"},
                    )
                )
            continue
        meta["ass_engine"] = "pillow"
        for line, measured in measured_lines:
            if measured > safe_width:
                findings.append(
                    Finding(
                        kind="line_overflow",
                        message=(
                            f"{timestamp}: line {line!r} measured {measured}px; "
                            f"max allowed {safe_width}px"
                        ),
                        timestamp=timestamp,
                        line=line,
                        measured_px=measured,
                        max_allowed_px=safe_width,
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
    min_margin_px: int,
) -> tuple[list[Finding], dict[str, Any]]:
    safe_width = max_safe_text_width_px(width, min_margin_px)
    findings: list[Finding] = []
    windows: list[tuple[float, float]] = []
    count = 0
    for cue in cues:
        count += 1
        start_s = timestamp_to_seconds(cue.get("start"))
        end_s = timestamp_to_seconds(cue.get("end"))
        if start_s is not None:
            windows.append((start_s, end_s if end_s is not None else start_s + 2.0))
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
    return findings, {
        "cues_checked": count,
        "max_safe_text_width_px": safe_width,
        "windows": windows,
    }


def empty_sidecar_finding(kind: str, path: Path) -> Finding:
    return Finding(
        kind="empty_captions",
        message=(
            f"{kind} {path} has no parseable caption cues; "
            "pass --allow-empty-captions to override"
        ),
        extra={"path": str(path)},
    )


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


def _luma(r: int, g: int, b: int) -> float:
    return (0.2126 * r) + (0.7152 * g) + (0.0722 * b)


def is_caption_fill_pixel(r: int, g: int, b: int) -> bool:
    if r >= 180 and g >= 150 and b <= 140 and (r + g) >= (2 * b + 90):
        return True
    if r >= 210 and g >= 210 and b >= 210 and min(r, g, b) >= 200:
        return True
    return False


def is_dark_pixel(r: int, g: int, b: int) -> bool:
    return _luma(r, g, b) <= DARK_LUMA_MAX


def _connected_components(mask: list[list[bool]]) -> list[tuple[int, int, int, int, int, list[tuple[int, int]]]]:
    if not mask or not mask[0]:
        return []
    height = len(mask)
    width = len(mask[0])
    seen = [[False] * width for _ in range(height)]
    components: list[tuple[int, int, int, int, int, list[tuple[int, int]]]] = []
    for y in range(height):
        for x in range(width):
            if not mask[y][x] or seen[y][x]:
                continue
            stack = [(x, y)]
            seen[y][x] = True
            min_x = max_x = x
            min_y = max_y = y
            pixels: list[tuple[int, int]] = []
            while stack:
                cx, cy = stack.pop()
                pixels.append((cx, cy))
                min_x = min(min_x, cx)
                max_x = max(max_x, cx)
                min_y = min(min_y, cy)
                max_y = max(max_y, cy)
                for nx, ny in ((cx - 1, cy), (cx + 1, cy), (cx, cy - 1), (cx, cy + 1)):
                    if 0 <= nx < width and 0 <= ny < height and mask[ny][nx] and not seen[ny][nx]:
                        seen[ny][nx] = True
                        stack.append((nx, ny))
            components.append((min_x, min_y, max_x, max_y, len(pixels), pixels))
    return components


def _pixel(frame: bytes, width: int, x: int, y: int) -> tuple[int, int, int]:
    i = ((y * width) + x) * 3
    return frame[i], frame[i + 1], frame[i + 2]


def _has_dark_neighbor(frame: bytes, width: int, height: int, x: int, y: int) -> bool:
    for dy in range(-STROKE_SEARCH_RADIUS, STROKE_SEARCH_RADIUS + 1):
        for dx in range(-STROKE_SEARCH_RADIUS, STROKE_SEARCH_RADIUS + 1):
            if dx == 0 and dy == 0:
                continue
            nx, ny = x + dx, y + dy
            if 0 <= nx < width and 0 <= ny < height:
                r, g, b = _pixel(frame, width, nx, ny)
                if is_dark_pixel(r, g, b):
                    return True
    return False


def ass_event_band_y(
    style: dict[str, Any],
    text: str,
    *,
    play_res_y: int,
    font_size: int,
) -> tuple[float, float]:
    """Return a padded vertical band for one ASS event."""
    alignment = _int_field(style, "Alignment", 2) or 2
    an_match = ASS_AN_RE.search(text or "")
    if an_match:
        alignment = int(an_match.group(1))
    margin_v = _int_field(style, "MarginV", 0)
    outline = _int_field(style, "Outline", DEFAULT_STROKE_WIDTH)
    pos_match = ASS_POS_RE.search(text or "")
    pad = font_size + (2 * outline) + ASS_BAND_PADDING_PX
    if pos_match:
        y = float(pos_match.group(2))
        y0 = y - pad
        y1 = y + pad
    elif alignment in {1, 2, 3}:
        y1 = play_res_y - margin_v + ASS_BAND_PADDING_PX
        y0 = y1 - pad - ASS_BAND_PADDING_PX
    elif alignment in {7, 8, 9}:
        y0 = margin_v - ASS_BAND_PADDING_PX
        y1 = y0 + pad + ASS_BAND_PADDING_PX
    else:
        mid = play_res_y / 2.0
        y0 = mid - pad
        y1 = mid + pad
    y0 = max(0.0, y0)
    y1 = min(float(play_res_y), max(y0 + 1.0, y1))
    return (y0 / float(play_res_y), y1 / float(play_res_y))


def _asymmetric_comic_art_join(line_left: int, line_right: int, width: int) -> bool:
    """True when one-sided edge art joined a centered line that stays inset."""
    clip_right = width - CLIP_ZONE_RIGHT_INSET_PX
    clips_left = line_left <= CLIP_ZONE_LEFT_PX
    clips_right = line_right >= clip_right
    left_inset = line_left
    right_inset = (width - 1) - line_right
    if clips_right and not clips_left and left_inset > ASYMMETRIC_JOIN_INSET_PX:
        return True
    if clips_left and not clips_right and right_inset > ASYMMETRIC_JOIN_INSET_PX:
        # Mirror case: left-edge art joined a centered caption. A real left clip
        # that ends well short of the far side still fails.
        return line_right >= int(width * CENTER_BAND_END)
    return False


def _caption_line_is_continuous(line: list[tuple[int, int, int, int]]) -> bool:
    ordered = sorted(line, key=lambda item: item[0])
    baselines = [item[3] for item in ordered]
    if max(baselines) - min(baselines) > LINE_BASELINE_SLACK_PX:
        return False
    for prev, current in zip(ordered, ordered[1:]):
        if current[0] - prev[2] > LINE_X_GAP_PX:
            return False
    return True


def _caption_line_is_uniform(
    frame: bytes,
    width: int,
    height: int,
    line: list[tuple[int, int, int, int]],
) -> bool:
    yellow = 0
    white = 0
    other = 0
    for min_x, min_y, max_x, max_y in line:
        for y in range(min_y, max_y + 1):
            if y < 0 or y >= height:
                continue
            for x in range(min_x, max_x + 1):
                r, g, b = _pixel(frame, width, x, y)
                if not is_caption_fill_pixel(r, g, b):
                    continue
                if r >= 180 and g >= 150 and b <= 140:
                    yellow += 1
                elif min(r, g, b) >= 200:
                    white += 1
                else:
                    other += 1
    total = yellow + white + other
    if total < MIN_CAPTION_COMPONENT_PIXELS:
        return False
    dominant = max(yellow, white)
    return dominant / float(total) >= 0.85 and other / float(total) <= 0.10


def _cluster_caption_lines(
    glyphs: list[tuple[int, int, int, int]],
) -> list[list[tuple[int, int, int, int]]]:
    lines: list[list[tuple[int, int, int, int]]] = []
    for glyph in sorted(glyphs, key=lambda item: (item[1], item[0])):
        placed = False
        for line in lines:
            line_top = min(item[1] for item in line)
            line_bot = max(item[3] for item in line)
            overlap = min(line_bot, glyph[3]) - max(line_top, glyph[1])
            if overlap >= -LINE_Y_OVERLAP_PX:
                line.append(glyph)
                placed = True
                break
        if not placed:
            lines.append([glyph])
    return lines


def inspect_frame_edges(
    frame: bytes,
    *,
    width: int,
    height: int,
    band_y: tuple[float, float],
    timestamp_s: float,
    min_margin_px: int | None = None,
) -> list[Finding]:
    y0 = max(0, min(height - 1, int(height * band_y[0])))
    y1 = max(y0 + 1, min(height, int(height * band_y[1])))
    band_h = y1 - y0
    mask = [[False] * width for _ in range(band_h)]
    margin = default_min_margin_px(width) if min_margin_px is None else int(min_margin_px)
    min_glyph_h = max(1, int(round(MIN_CAPTION_GLYPH_HEIGHT_PX * height / DEFAULT_HEIGHT)))
    center_left = int(width * CENTER_BAND_START)
    center_right = int(width * CENTER_BAND_END)
    clip_right = width - CLIP_ZONE_RIGHT_INSET_PX
    for row, y in enumerate(range(y0, y1)):
        for x in range(width):
            r, g, b = _pixel(frame, width, x, y)
            if is_caption_fill_pixel(r, g, b):
                mask[row][x] = True
    glyphs: list[tuple[int, int, int, int]] = []
    fragments: list[tuple[int, int, int, int]] = []
    for min_x, min_y, max_x, max_y, count, pixels in _connected_components(mask):
        if count < MIN_CAPTION_COMPONENT_PIXELS:
            continue
        bbox_w = max_x - min_x + 1
        bbox_h = max_y - min_y + 1
        fill_ratio = count / float(bbox_w * bbox_h)
        dark_hits = 0
        for px, py in pixels:
            if _has_dark_neighbor(frame, width, height, px, y0 + py):
                dark_hits += 1
        dark_fraction = dark_hits / float(count)
        if fill_ratio > MAX_GLYPH_FILL_RATIO or dark_fraction < MIN_DARK_RING_FRACTION:
            continue
        box = (min_x, y0 + min_y, max_x, y0 + max_y)
        if bbox_h < min_glyph_h:
            fragments.append(box)
            continue
        glyphs.append(box)
    findings: list[Finding] = []
    stamp = f"{timestamp_s:.2f}s"
    for line in _cluster_caption_lines(glyphs):
        if not _caption_line_is_uniform(frame, width, height, line):
            continue
        if not _caption_line_is_continuous(line):
            continue
        line_top = min(item[1] for item in line)
        line_bot = max(item[3] for item in line)
        grown = list(line)
        changed = True
        while changed:
            changed = False
            left = min(item[0] for item in grown)
            right = max(item[2] for item in grown)
            for frag in fragments:
                if frag in grown:
                    continue
                overlap = min(line_bot, frag[3]) - max(line_top, frag[1])
                if overlap < -LINE_Y_OVERLAP_PX:
                    continue
                if frag[2] >= left - LINE_X_GAP_PX and frag[0] <= right + LINE_X_GAP_PX:
                    grown.append(frag)
                    changed = True
        line_left = max(0, min(item[0] for item in grown) - STROKE_SEARCH_RADIUS)
        line_right = min(width - 1, max(item[2] for item in grown) + STROKE_SEARCH_RADIUS)
        overlaps_center = line_right >= center_left and line_left <= center_right
        clips_edge = line_left <= CLIP_ZONE_LEFT_PX or line_right >= clip_right
        if overlaps_center and clips_edge and _asymmetric_comic_art_join(
            line_left, line_right, width
        ):
            continue
        if overlaps_center and clips_edge:
            findings.append(
                Finding(
                    kind="clipped_caption_edge",
                    message=(
                        f"{stamp}: caption-scale stroked line x={line_left}..{line_right} "
                        f"enters the outer clip zone"
                    ),
                    timestamp=stamp,
                    extra={
                        "bbox": [line_left, line_top, line_right, line_bot],
                        "margin_px": margin,
                    },
                )
            )
            if line_left < int(width * DANGER_STRIP_RATIO) or line_right > int(
                width * (1.0 - DANGER_STRIP_RATIO)
            ):
                findings.append(
                    Finding(
                        kind="danger_strip",
                        message=(
                            f"{stamp}: caption-scale stroked line enters the outer "
                            f"danger strips at x={line_left}..{line_right}"
                        ),
                        timestamp=stamp,
                        extra={"bbox": [line_left, line_top, line_right, line_bot]},
                    )
                )
    return findings


def _frame_in_windows(timestamp_s: float, windows: Sequence[tuple[float, float]] | None) -> bool:
    if not windows:
        return True
    for start, end in windows:
        if start - 0.05 <= timestamp_s <= end + 0.05:
            return True
    return False


def _band_for_timestamp(
    timestamp_s: float,
    default_band: tuple[float, float],
    bands: Sequence[dict[str, Any]] | None,
) -> tuple[float, float]:
    if not bands:
        return default_band
    active = [
        tuple(item["band_y"])
        for item in bands
        if item["start"] - 0.05 <= timestamp_s <= item["end"] + 0.05
    ]
    if not active:
        return default_band
    return (min(band[0] for band in active), max(band[1] for band in active))


def check_video_file(
    path: Path,
    *,
    sample_fps: float,
    band_y: tuple[float, float],
    windows: Sequence[tuple[float, float]] | None = None,
    bands: Sequence[dict[str, Any]] | None = None,
    min_margin_px: int | None = None,
) -> tuple[list[Finding], dict[str, Any]]:
    info = probe_video(path)
    findings: list[Finding] = []
    frames = 0
    inspected = 0
    for index, frame in iter_sampled_frames(path, sample_fps, info["width"], info["height"]):
        frames += 1
        timestamp_s = index / sample_fps if sample_fps else 0.0
        if not _frame_in_windows(timestamp_s, windows):
            continue
        inspected += 1
        findings.extend(
            inspect_frame_edges(
                frame,
                width=info["width"],
                height=info["height"],
                band_y=_band_for_timestamp(timestamp_s, band_y, bands),
                timestamp_s=timestamp_s,
                min_margin_px=min_margin_px,
            )
        )
    if frames == 0:
        findings.append(Finding(kind="no_frames", message=f"no frames sampled from {path}"))
    return findings, {
        "video_width": info["width"],
        "video_height": info["height"],
        "duration_s": info["duration"],
        "frames_sampled": frames,
        "frames_inspected": inspected,
        "sample_fps": sample_fps,
        "band_y": list(band_y),
        "caption_windows": [list(window) for window in windows] if windows else None,
        "ass_bands": list(bands) if bands else None,
    }


def parse_band_y(value: str) -> tuple[float, float]:
    parts = value.split(":")
    if len(parts) != 2:
        raise argparse.ArgumentTypeError("band-y must look like 0.50:0.96")
    start, end = float(parts[0]), float(parts[1])
    if not (0.0 <= start < end <= 1.0):
        raise argparse.ArgumentTypeError("band-y values must satisfy 0 <= start < end <= 1")
    return start, end


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Hard-fail Shorts captions that overflow the 90 px left/right safe zone "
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
    parser.add_argument(
        "--stroke-width",
        type=int,
        default=None,
        help="Override caption outline width; ASS files otherwise use Style Outline",
    )
    parser.add_argument("--max-lines", type=int, default=MAX_LINES)
    parser.add_argument(
        "--min-margin-px",
        type=int,
        default=None,
        help="Minimum left/right margin in pixels (default 90 on 1080-wide frames)",
    )
    parser.add_argument("--sample-fps", type=float, default=DEFAULT_SAMPLE_FPS)
    parser.add_argument("--band-y", type=parse_band_y, default=DEFAULT_BAND_Y)
    parser.add_argument(
        "--allow-empty-captions",
        action="store_true",
        help="Allow empty or unparseable caption sidecars",
    )
    parser.add_argument(
        "--ass-engine",
        choices=("auto", "libass", "pillow"),
        default="auto",
        help="ASS measurement engine: libass blank-canvas render, Pillow metrics, or auto",
    )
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
    for note in report.get("font_fallbacks") or []:
        lines.append(f"font fallback: {note}")
    for finding in report["failures"]:
        lines.append(f"- {finding['message']}")
    if report["passed"]:
        lines.append("every checked caption line and sampled frame stayed inside the safe margins")
    return "\n".join(lines)


def run_qa(args: argparse.Namespace) -> dict[str, Any]:
    if not any([args.ass, args.srt, args.captions_json, args.video]):
        raise CaptionQAError("pass --ass, --srt, --captions-json, and/or --video")
    width = args.width
    min_margin = (
        args.min_margin_px if args.min_margin_px is not None else default_min_margin_px(width)
    )
    font_path = None
    if args.font:
        font_path = find_font(args.font)
        if font_path is None:
            raise CaptionQAError(f"font not found: {args.font}")
    else:
        font_path = find_font()
    font_size = args.font_size or DEFAULT_MAX_FONT_SIZE
    stroke_width = args.stroke_width if args.stroke_width is not None else DEFAULT_STROKE_WIDTH
    findings: list[Finding] = []
    checks: dict[str, Any] = {}
    windows: list[tuple[float, float]] = []
    font_fallbacks: list[str] = []
    if args.ass:
        ass_findings, ass_meta = check_ass_file(
            args.ass,
            width=width,
            font_path=args.font,
            font_size=args.font_size,
            stroke_width=args.stroke_width,
            max_lines=args.max_lines,
            min_margin_px=min_margin,
            ass_engine=args.ass_engine,
        )
        findings.extend(ass_findings)
        checks["ass"] = ass_meta
        windows.extend(tuple(window) for window in ass_meta.get("windows") or [])
        font_fallbacks.extend(ass_meta.get("font_fallbacks") or [])
        if ass_meta.get("events_checked", 0) == 0 and not args.allow_empty_captions:
            findings.append(empty_sidecar_finding("ASS", args.ass))
    if args.srt:
        cues = parse_srt(args.srt)
        if not cues and not args.allow_empty_captions:
            findings.append(empty_sidecar_finding("SRT", args.srt))
        srt_findings, srt_meta = check_cue_file(
            cues,
            width=width,
            font_path=font_path,
            font_size=font_size,
            stroke_width=stroke_width,
            max_lines=args.max_lines,
            min_margin_px=min_margin,
        )
        findings.extend(srt_findings)
        checks["srt"] = srt_meta
        windows.extend(tuple(window) for window in srt_meta.get("windows") or [])
    if args.captions_json:
        cues = parse_captions_json(args.captions_json)
        if not cues and not args.allow_empty_captions:
            findings.append(empty_sidecar_finding("captions JSON", args.captions_json))
        json_findings, json_meta = check_cue_file(
            cues,
            width=width,
            font_path=font_path,
            font_size=font_size,
            stroke_width=stroke_width,
            max_lines=args.max_lines,
            min_margin_px=min_margin,
        )
        findings.extend(json_findings)
        checks["captions_json"] = json_meta
        windows.extend(tuple(window) for window in json_meta.get("windows") or [])
    if args.video and not args.ass:
        ass_bands = None
        video_findings, video_meta = check_video_file(
            args.video,
            sample_fps=args.sample_fps,
            band_y=args.band_y,
            windows=windows or None,
            bands=ass_bands,
            min_margin_px=min_margin,
        )
        findings.extend(video_findings)
        checks["video"] = video_meta
    report = {
        "passed": not findings,
        "width": width,
        "height": args.height,
        "side_margin_px": min_margin,
        "max_safe_text_width_px": max_safe_text_width_px(width, min_margin),
        "min_side_margin_px": min_margin,
        "max_lines": args.max_lines,
        "font": str(font_path) if font_path else None,
        "font_size": font_size,
        "stroke_width": stroke_width,
        "font_fallbacks": font_fallbacks,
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
