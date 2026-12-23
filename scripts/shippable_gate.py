#!/usr/bin/env python3
"""Hard blocker: refuse to mark a video shippable unless beat-to-visual sync passes.

Runs all three gates:
  1. beats.json schema and 1-to-1 spoken/visual/TTS mapping
  2. sync_qa_sheet.png present, current, and signed off with sync_qa_verified: true
  3. assembly QA bans: blind trailer slices, unnarrated blank pages, audio-only closers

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


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Refuse shippable status unless 1-to-1 beat-to-visual sync gates pass."
    )
    parser.add_argument("--build-dir", required=True, help="Video build directory")
    parser.add_argument("--beats", help="Path to beats.json (default: <build-dir>/beats.json)")
    parser.add_argument("--video", help="Assembled video path")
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
            ],
        }
        status_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")

    print(f"SHIPPABLE PASS: {build_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
