#!/usr/bin/env python3
"""Hard blocker: refuse to mark a video shippable unless beat-to-visual sync passes.

Runs all four gates:
  1. beats.json schema and 1-to-1 spoken/visual/TTS mapping
  2. sync_qa_sheet.png present, current, and signed off with sync_qa_verified: true
  3. assembly QA bans: blind trailer slices, unnarrated blank pages, audio-only closers
  4. a custom thumbnail with the correct dimensions in the build folder

Usage:
  python3 scripts/shippable_gate.py --build-dir path/to/video_build
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import beat_sync  # noqa: E402
import publish_thumbnail  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Refuse shippable status unless 1-to-1 beat-to-visual sync gates pass."
    )
    parser.add_argument("--build-dir", required=True, help="Video build directory")
    parser.add_argument("--beats", help="Path to beats.json (default: <build-dir>/beats.json)")
    parser.add_argument("--video", help="Assembled video path")
    parser.add_argument(
        "--format",
        choices=publish_thumbnail.FORMATS,
        help="Video format (default: detect from the assembled video)",
    )
    parser.add_argument("--thumbnail", help="Approved thumbnail inside the build directory")
    parser.add_argument(
        "--require-audio-files",
        action="store_true",
        help="Fail if a beat's per-beat TTS audio file is missing",
    )
    parser.add_argument(
        "--write-status",
        action="store_true",
        help="Write shippable.json only when every gate passes",
    )
    return parser.parse_args(argv)


def video_format(build_dir: Path, video_path: Path | None) -> str | None:
    video = video_path or beat_sync.find_video(build_dir)
    if video is None or not video.exists():
        return None
    try:
        info = beat_sync.probe_video(video)
    except (OSError, ValueError, beat_sync.BeatSyncError):
        return None
    for stream in info.get("streams", []):
        if stream.get("codec_type") == "video":
            width, height = stream.get("width"), stream.get("height")
            if isinstance(width, int) and isinstance(height, int) and width and height:
                if width != height:
                    return "long-form" if width > height else "short"
    return None


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    build_dir = Path(args.build_dir)
    beats_path = Path(args.beats) if args.beats else None
    video_path = Path(args.video) if args.video else None
    if video_path is not None and not video_path.is_absolute():
        video_path = build_dir / video_path

    errors = beat_sync.validate_build(
        build_dir,
        beats_path=beats_path,
        video_path=video_path,
        require_shippable=True,
        require_audio_files=args.require_audio_files,
    )
    try:
        fmt = args.format or video_format(build_dir, video_path)
        if fmt is None:
            # Still report a missing thumbnail first; never pass without knowing the format.
            publish_thumbnail.check_thumbnail(build_dir, None, args.thumbnail)
            raise publish_thumbnail.ThumbnailError(
                "Cannot determine video format; pass --format short or --format long-form."
            )
        publish_thumbnail.check_thumbnail(build_dir, fmt, args.thumbnail)
    except publish_thumbnail.ThumbnailError as exc:
        errors = [*errors, f"THUMBNAIL CHECK FAILED: {exc}"]
    status_path = build_dir / "shippable.json"
    if errors:
        if status_path.exists():
            status_path.unlink()
        print(f"SHIPPABLE FAIL: {build_dir} ({len(errors)} issue(s))")
        for error in errors:
            print(f"- {error}")
        print("Refusing to finalize or mark this video shippable.")
        return 1

    if args.write_status:
        payload = {
            "shippable": True,
            "sync_qa_verified": True,
            "gates": [
                "beats_schema_and_sync",
                "sync_qa_sheet",
                "assembly_qa_blocker",
                "custom_thumbnail",
            ],
        }
        status_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(f"SHIPPABLE PASS: {build_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
