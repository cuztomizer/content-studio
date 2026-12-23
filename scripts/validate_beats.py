#!/usr/bin/env python3
"""Validate beats.json schema and 1-to-1 beat-to-visual sync.

Rejects a video build that lacks a valid beats.json, a spoken beat without an
explicit visual mapping, or paragraph-weight splitting.

Usage:
  python3 scripts/validate_beats.py --beats path/to/beats.json
  python3 scripts/validate_beats.py --build-dir path/to/video_build
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

import beat_sync  # noqa: E402


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate beats.json against the 1-to-1 beat-to-visual sync schema."
    )
    parser.add_argument("--beats", help="Path to beats.json")
    parser.add_argument("--build-dir", help="Video build directory that must contain beats.json")
    parser.add_argument(
        "--require-audio-files",
        action="store_true",
        help="Fail if a beat's per-beat TTS audio file is missing",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.beats and not args.build_dir:
        print("BEATS SCHEMA CHECK FAILED: pass --beats or --build-dir.", file=sys.stderr)
        return 2

    build_dir = Path(args.build_dir) if args.build_dir else None
    beats_path = Path(args.beats) if args.beats else (build_dir / beat_sync.BEATS_NAME)
    if build_dir is None:
        build_dir = beats_path.parent

    if not beats_path.exists():
        print(
            "BEATS SCHEMA CHECK FAILED: video build lacks a valid beats.json.",
            file=sys.stderr,
        )
        return 1

    try:
        data = beat_sync.load_json(beats_path)
    except beat_sync.BeatSyncError as exc:
        print(f"BEATS SCHEMA CHECK FAILED: {exc}", file=sys.stderr)
        return 1

    errors = beat_sync.validate_beats_document(
        data,
        beats_path=beats_path,
        build_dir=build_dir,
        require_audio_files=args.require_audio_files,
    )
    if errors:
        print(f"BEATS FAIL: {beats_path} ({len(errors)} issue(s))")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"BEATS PASS: {beats_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
