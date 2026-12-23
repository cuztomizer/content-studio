#!/usr/bin/env python3
"""Generate a timestamped sync_qa_sheet.png contact sheet.

Each tile is a frame from the assembled video, stamped with its timestamp,
with the exact spoken sentence rendered underneath.

Usage:
  python3 scripts/sync_qa_sheet.py --build-dir path/to/video_build
  python3 scripts/sync_qa_sheet.py --beats beats.json --video final.mp4 --out sync_qa_sheet.png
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
        description="Generate sync_qa_sheet.png with the exact spoken sentence under each frame."
    )
    parser.add_argument("--build-dir", help="Video build directory")
    parser.add_argument("--beats", help="Path to beats.json")
    parser.add_argument("--video", help="Assembled video path")
    parser.add_argument("--out", help="Output PNG path (default: <build-dir>/sync_qa_sheet.png)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    build_dir = Path(args.build_dir) if args.build_dir else None
    beats_path = Path(args.beats) if args.beats else None
    video_path = Path(args.video) if args.video else None

    if build_dir is None and beats_path is None:
        print("SYNC QA SHEET CHECK FAILED: pass --build-dir or --beats.", file=sys.stderr)
        return 2

    if build_dir is None:
        build_dir = beats_path.parent
    if beats_path is None:
        beats_path = build_dir / beat_sync.BEATS_NAME
    if video_path is None:
        found = beat_sync.find_video(build_dir, args.video)
        video_path = found
    output_path = Path(args.out) if args.out else (build_dir / beat_sync.SHEET_NAME)

    try:
        sidecar = beat_sync.generate_sync_qa_sheet(
            beats_path=beats_path,
            video_path=video_path,
            output_path=output_path,
        )
    except beat_sync.BeatSyncError as exc:
        print(f"SYNC QA SHEET FAIL: {exc}", file=sys.stderr)
        return 1

    print(f"SYNC QA SHEET PASS: wrote {output_path} ({len(sidecar.get('beats') or [])} beat(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
