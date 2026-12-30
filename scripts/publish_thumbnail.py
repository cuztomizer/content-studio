#!/usr/bin/env python3
"""Validate the custom thumbnail in a video build before and after publishing.

Standard library only. Capabilities come from docs/PUBLISH_CHECKLIST.md.
"""
from __future__ import annotations

import json
import re
import struct
import zlib
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

REPO_ROOT = Path(__file__).resolve().parents[1]
CHECKLIST = REPO_ROOT / "docs" / "PUBLISH_CHECKLIST.md"
ALIASES = {
    "comics-lane-truth": "comic-panel-recaps",
    "comicslanetruth": "comic-panel-recaps",
    "clt": "comic-panel-recaps",
    "mwi": "multiverse-what-ifs",
    "multiverso": "multiverso-que-pasaria-si",
}
# thumbnail-design documents a 50 MB cap since early 2026 (previously 2 MB).
MAX_THUMBNAIL_BYTES = 50 * 1024 * 1024
FORMATS = ("short", "long-form")
EXTENSIONS = {".jpg", ".jpeg", ".png"}


class ThumbnailError(Exception):
    """The build or publishing instructions fail the thumbnail requirements."""


def load_capabilities(path: Path = CHECKLIST) -> dict[str, dict[str, str]]:
    try:
        text = path.read_text(encoding="utf-8")
        section = text.split("<!-- thumbnail-capabilities:start -->", 1)[1].split(
            "<!-- thumbnail-capabilities:end -->", 1
        )[0]
    except (OSError, IndexError) as exc:
        raise ThumbnailError(f"Cannot read thumbnail capability table in {path}.") from exc
    capabilities: dict[str, dict[str, str]] = {}
    for line in section.splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5:
            raise ThumbnailError(f"Malformed capability row: {line}")
        match = re.fullmatch(r"\x60([a-z0-9-]+)\x60", cells[1])
        if not match:
            continue
        slug = match.group(1)
        values = {"long-form": cells[2], "short": cells[3]}
        if any(value not in {"Yes", "No", "check in Studio"} for value in values.values()):
            raise ThumbnailError(f"Invalid capability for {slug}.")
        if slug in capabilities:
            raise ThumbnailError(f"Duplicate capability row for {slug}.")
        capabilities[slug] = values
    if not capabilities:
        raise ThumbnailError(f"No channel capabilities found in {path}.")
    return capabilities


def capability(channel: str, fmt: str) -> str:
    if fmt not in FORMATS:
        raise ThumbnailError(f"Unknown video format: {fmt}")
    slug = ALIASES.get(channel, channel)
    rows = load_capabilities()
    if slug not in rows:
        raise ThumbnailError(
            f"Channel {channel!r} is not in the capability table in docs/PUBLISH_CHECKLIST.md."
        )
    return rows[slug][fmt]


def image_size(path: Path) -> tuple[int, int]:
    """Read PNG or JPEG dimensions and reject files that are not those images."""
    try:
        data = path.read_bytes()
    except OSError as exc:
        raise ThumbnailError(f"Cannot read thumbnail {path}: {exc}") from exc

    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        offset = 8
        size = None
        has_pixels = False
        while offset + 12 <= len(data):
            length = struct.unpack(">I", data[offset:offset + 4])[0]
            kind = data[offset + 4:offset + 8]
            end = offset + 12 + length
            if end > len(data):
                break
            payload = data[offset + 8:offset + 8 + length]
            crc = struct.unpack(">I", data[offset + 8 + length:end])[0]
            if zlib.crc32(kind + payload) & 0xFFFFFFFF != crc:
                break
            if size is None:
                if kind != b"IHDR" or length != 13:
                    break
                size = struct.unpack(">II", payload[:8])
            if kind == b"IDAT" and payload:
                has_pixels = True
            if kind == b"IEND":
                if size and has_pixels and all(size) and path.suffix.lower() == ".png":
                    return size
                break
            offset = end
        raise ThumbnailError(f"{path} is not a valid PNG image.")

    if data.startswith(b"\xff\xd8") and path.suffix.lower() in {".jpg", ".jpeg"}:
        offset = 2
        size = None
        while offset < len(data):
            if data[offset] != 0xFF:
                break
            while offset < len(data) and data[offset] == 0xFF:
                offset += 1
            if offset >= len(data):
                break
            marker = data[offset]
            offset += 1
            if marker in {0xD8, 0x01} or 0xD0 <= marker <= 0xD7:
                continue
            if marker in {0xD9, 0xDA}:
                if marker == 0xDA and size and data.rstrip(b"\x00").endswith(b"\xff\xd9"):
                    return size
                break
            if offset + 2 > len(data):
                break
            length = struct.unpack(">H", data[offset:offset + 2])[0]
            if length < 2 or offset + length > len(data):
                break
            if marker in {
                0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF,
            } and length >= 8:
                height, width = struct.unpack(">HH", data[offset + 3:offset + 7])
                if width and height:
                    size = (width, height)
            offset += length
        raise ThumbnailError(f"{path} is not a valid JPEG image.")

    raise ThumbnailError(f"{path} is not a readable JPEG or PNG thumbnail.")


def dimensions_ok(size: tuple[int, int], fmt: str | None) -> bool:
    width, height = size
    long_ok = width >= 1280 and height >= 720 and width * 9 == height * 16
    short_ok = (width, height) == (1080, 1920)
    if fmt == "long-form":
        return long_ok
    if fmt == "short":
        return short_ok
    return long_ok or short_ok


def inside(build: Path, value: str | Path) -> Path:
    root = build.resolve()
    path = Path(value)
    resolved = (path if path.is_absolute() else root / path).resolve()
    if resolved != root and root not in resolved.parents:
        raise ThumbnailError(f"Thumbnail must be inside the build folder {root}: {value}")
    if resolved == root:
        raise ThumbnailError("Thumbnail path must name a file, not the build folder itself.")
    return resolved


def manifest_thumbnail(manifest: dict[str, Any]) -> str | None:
    video = manifest.get("video") if isinstance(manifest.get("video"), dict) else {}
    for block in (manifest, video):
        direct = block.get("thumbnail_path")
        if direct is not None:
            if not isinstance(direct, str) or not direct.strip():
                raise ThumbnailError("thumbnail_path must be a non-empty path.")
            return direct.strip()
        thumb = block.get("thumbnail")
        if isinstance(thumb, str):
            if not thumb.strip():
                raise ThumbnailError("Thumbnail path in the manifest is empty.")
            return thumb.strip()
        if isinstance(thumb, dict):
            for key in ("path", "file"):
                if key in thumb:
                    value = thumb[key]
                    if not isinstance(value, str) or not value.strip():
                        raise ThumbnailError(f"thumbnail.{key} must be a non-empty path.")
                    return value.strip()
    return None


def check_thumbnail(
    build_dir: Path,
    fmt: str | None,
    thumbnail: str | None = None,
) -> dict[str, Any]:
    if not build_dir.is_dir():
        raise ThumbnailError(f"Build folder not found: {build_dir}")
    requirement = {
        "long-form": "1280x720 or larger horizontal 16:9 image",
        "short": "1080x1920 image",
        None: "1280x720 or larger horizontal 16:9 image, or a 1080x1920 image",
    }[fmt]

    if thumbnail is not None:
        candidates = [inside(build_dir, thumbnail)]
    else:
        try:
            candidates = sorted(
                p.absolute() for p in build_dir.iterdir()
                if not p.name.startswith(".")
                and "thumb" in p.stem.lower()
                and p.suffix.lower() in EXTENSIONS
            )
        except OSError as exc:
            raise ThumbnailError(f"Cannot read build folder {build_dir}: {exc}") from exc

    if not candidates or not any(p.exists() for p in candidates):
        raise ThumbnailError(
            f"No thumbnail file in {build_dir}. Add thumbnail.jpg or thumbnail.png "
            f"({requirement}) before uploading."
        )

    valid: list[dict[str, Any]] = []
    problems: list[str] = []
    for candidate in candidates:
        try:
            path = inside(build_dir, candidate)
            if not path.is_file():
                raise ThumbnailError(f"Thumbnail is not a file: {candidate}")
            if path.suffix.lower() not in EXTENSIONS:
                raise ThumbnailError(f"Thumbnail must be a JPEG or PNG file: {candidate}")
            try:
                file_size = path.stat().st_size
            except OSError as exc:
                raise ThumbnailError(f"Cannot read thumbnail {path}: {exc}") from exc
            if file_size > MAX_THUMBNAIL_BYTES:
                raise ThumbnailError(
                    f"{path.name} is {file_size / (1024 * 1024):.1f} MB; "
                    "the thumbnail size limit is 50 MB."
                )
            size = image_size(path)
            if not dimensions_ok(size, fmt):
                raise ThumbnailError(
                    f"{path.name} is {size[0]}x{size[1]}; required {requirement}."
                )
            valid.append({"path": str(path), "width": size[0], "height": size[1]})
        except ThumbnailError as exc:
            problems.append(str(exc))

    if not valid:
        raise ThumbnailError(" ".join(problems))
    if len(valid) > 1:
        names = ", ".join(Path(item["path"]).name for item in valid)
        raise ThumbnailError(
            f"Several valid thumbnails found ({names}). Select the approved file with --thumbnail."
        )
    return valid[0]


SKIP_RE = re.compile(
    r"\b(?:no|without|skip(?:ping)?|omit)\s+(?:a\s+|the\s+|uploading\s+(?:a\s+|the\s+)?)?"
    r"(?:custom\s+)?thumbnails?\b"
    r"|\bthumbnails?\s*[:=]\s*(?:none|no|skip|n/a)\b"
    r"|\b(?:do\s+not|don't|don’t|never)\s+(?:upload|add|attach|set)\s+"
    r"(?:a\s+|the\s+)?(?:custom\s+)?thumbnails?\b",
    re.IGNORECASE,
)


OPTIONAL_THUMBNAIL_RE = re.compile(
    r"\boptional\s+(?:custom\s+)?thumbnails?\b"
    r"|\bthumbnails?\b[^\n.!?;]{0,100}?"
    r"\b(?:is|are|was|were|remains?|becomes?|as)\s+(?:entirely\s+|completely\s+|strictly\s+)?"
    r"(?:optional|unnecessary|not\s+(?:required|needed|necessary|mandatory))\b"
    r"|\bthumbnails?\b[^\n.!?;]{0,60}?"
    r"\b(?:isn't|isn’t|aren't|aren’t|need\s+not)\s+(?:be\s+)?"
    r"(?:required|needed|necessary|mandatory|uploaded|added)\b"
    r"|\bthumbnails?\b\s*(?:\([^\n)]{0,30}\boptional\b[^\n)]*\)"
    r"|[:=-]\s*(?:optional|unnecessary|not\s+required))"
    r"|\b(?:optional(?:ly)?|if\s+(?:you\s+)?(?:want(?:ed)?|needed|possible|desired))\s*[:,-]?\s*"
    r"(?:upload|add|attach|set)\b[^\n]{0,100}\bthumbnails?\b"
    r"|\b(?:upload|add|attach|set)\b[^\n.!?;]{0,100}\bthumbnails?\b[^\n.!?;]{0,60}?"
    r"\b(?:if\s+(?:you\s+)?(?:want|like|needed|desired|possible)|optionally)\b"
    r"|\bthumbnails?\b[^\n.!?;]{0,60}?\bcan\s+be\s+(?:skipped|omitted)\b",
    re.IGNORECASE,
)


def brief_lines(result: dict[str, Any]) -> list[str]:
    lines = [f"Thumbnail: {result['path']}"]
    state = result["capability"]
    if state == "Yes":
        lines.append(
            "Upload thumbnail: Upload the thumbnail file above in YouTube Studio. "
            "Verify it on the Studio Details page before marking the publish done."
        )
    elif state == "check in Studio":
        lines.append(
            "Upload thumbnail: Check in YouTube Studio and upload the thumbnail file above. "
            "Verify it on the Studio Details page; if uploads are unavailable, escalate."
        )
    else:
        lines.append(
            "Thumbnail exception: docs/PUBLISH_CHECKLIST.md records No for "
            f"{result['channel']} ({result['format']}). Record this exception in the publish report."
        )
    return lines


def contains_path(text: str, path: str, build_dir: Path) -> bool:
    resolved = Path(path).resolve()
    relative = resolved.relative_to(build_dir.resolve()).as_posix()
    for value in (path, relative):
        pattern = r"(?<![\w./-])" + re.escape(value) + r"(?![\w./-])"
        if re.search(pattern, text):
            return True
    # Absolute path with a different spelling that resolves to the same location.
    return False


def validate_brief(path: Path, result: dict[str, Any], build_dir: Path) -> None:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ThumbnailError(f"Cannot read upload brief {path}: {exc}") from exc
    if result["capability"] == "No":
        expected = f"{result['channel']} ({result['format']})"
        if "docs/PUBLISH_CHECKLIST.md" not in text or expected not in text:
            raise ThumbnailError(
                "Upload brief skips the thumbnail without citing the capability table entry for "
                f"{expected} in docs/PUBLISH_CHECKLIST.md."
            )
        return
    if not contains_path(text, result["path"], build_dir):
        raise ThumbnailError(f"Upload brief must include the thumbnail path: {result['path']}")
    if SKIP_RE.search(text) or OPTIONAL_THUMBNAIL_RE.search(text):
        raise ThumbnailError(
            "Upload brief tells the uploader to skip the thumbnail, but the capability table "
            "does not mark this channel and format as unsupported."
        )
    upload = re.search(
        r"\b(?:upload|attach|add|set)\b[^\n]{0,160}\bthumbnails?\b"
        r"|\bthumbnails?\b[^\n]{0,100}\bupload\s+(?:it|this|the)\b",
        text,
        re.IGNORECASE,
    )
    if not upload:
        raise ThumbnailError("Upload brief must explicitly instruct the uploader to upload the thumbnail.")


def valid_video_url(value: str) -> bool:
    if any(ch.isspace() for ch in value) or "<" in value or ">" in value:
        return False
    try:
        parsed = urlsplit(value)
        parsed.port  # Reject invalid ports.
    except ValueError:
        return False
    return (
        parsed.scheme.lower() in {"http", "https"}
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
    )


def valid_iso_timestamp(value: str) -> bool:
    pattern = (
        r"\d{4}-\d{2}-\d{2}[Tt ]\d{2}:\d{2}"
        r"(?::\d{2}(?:[.,]\d{1,6})?)?(?:Z|[+-]\d{2}:\d{2})?"
    )
    if not re.fullmatch(pattern, value):
        return False
    try:
        datetime.fromisoformat(value.upper().replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def validate_report(path: Path, result: dict[str, Any], build_dir: Path, channel: str) -> None:
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ThumbnailError(f"Cannot read publish report {path}: {exc}") from exc
    if not isinstance(report, dict):
        raise ThumbnailError("Publish report must be a JSON object.")
    errors = []
    reported_channel = report.get("channel")
    if not isinstance(reported_channel, str) or ALIASES.get(reported_channel, reported_channel) != result["channel"]:
        errors.append("channel does not match")
    if report.get("format") != result["format"]:
        errors.append("format does not match")
    thumb = report.get("thumbnail")
    if not isinstance(thumb, str) or not thumb.strip():
        errors.append("thumbnail path is missing")
    else:
        try:
            if inside(build_dir, thumb) != Path(result["path"]):
                errors.append("thumbnail does not match the approved build thumbnail")
        except ThumbnailError:
            errors.append("thumbnail is outside the build folder")
    for key in ("video_url", "thumbnail_evidence", "thumbnail_checked_at"):
        if not isinstance(report.get(key), str) or not report[key].strip():
            errors.append(f"{key} is missing")
    url = report.get("video_url")
    if isinstance(url, str) and url.strip() and not valid_video_url(url):
        errors.append("video_url must be a valid http or https URL")
    checked_at = report.get("thumbnail_checked_at")
    if isinstance(checked_at, str) and checked_at.strip() and not valid_iso_timestamp(checked_at):
        errors.append("thumbnail_checked_at must be an ISO 8601 date and time")
    if result["capability"] == "No":
        if report.get("thumbnail_status") != "unsupported":
            errors.append("thumbnail_status must be 'unsupported'")
    else:
        if report.get("thumbnail_status") != "verified":
            errors.append("thumbnail_status must be 'verified'")
        if report.get("studio_details_verified") is not True:
            errors.append("studio_details_verified must be true after checking Studio Details")
    if errors:
        raise ThumbnailError("Publish is not done: " + "; ".join(errors) + ".")


def check_publish(
    channel: str,
    build_dir: Path,
    fmt: str,
    thumbnail: str | None = None,
    brief: Path | None = None,
    report: Path | None = None,
) -> dict[str, Any]:
    state = capability(channel, fmt)
    result = check_thumbnail(build_dir, fmt, thumbnail)
    result.update(
        channel=ALIASES.get(channel, channel),
        format=fmt,
        capability=state,
    )
    if brief is not None:
        validate_brief(brief, result, build_dir)
    if report is not None:
        validate_report(report, result, build_dir, channel)
    return result
