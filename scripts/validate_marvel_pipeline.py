#!/usr/bin/env python3
"""Validate the Marvel paired Short-first pipeline ledger.

Python 3 standard library only.

Usage:
  python3 scripts/validate_marvel_pipeline.py
  python3 scripts/validate_marvel_pipeline.py --ledger path/to/marvel_paired_pipeline.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LEDGER = REPO_ROOT / "docs" / "marvel_paired_pipeline.json"
STATUSES = {
    "planned",
    "queued",
    "in_production",
    "ready_for_review",
    "published",
    "held_missing_what_if",
}
PUBLISH_BLOCKING_STATUSES = {"published", "ready_for_review", "in_production"}
VISUAL_MIX_KEYS = ("movie_clips", "cartoon_clips", "comic_panels", "custom_visuals")
REQUIRED_TOP = (
    "schema_version",
    "updated_at_et",
    "pipeline",
    "series",
    "comics_lane_truth",
    "multiverse_what_ifs",
)
REQUIRED_MWI = (
    "id",
    "source_clt_episode",
    "what_if_premise",
    "divergence_point",
    "visual_mix",
    "status",
)
REQUIRED_CLT = ("id", "part", "issue", "title", "format", "status", "visual_mix")


def load_ledger(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _check_visual_mix(errors: list[str], prefix: str, mix: Any, *, comics_lane: bool) -> None:
    if not isinstance(mix, dict):
        errors.append(f"{prefix}.visual_mix must be an object")
        return
    for key in VISUAL_MIX_KEYS:
        if key not in mix:
            errors.append(f"{prefix}.visual_mix missing {key}")
        elif not isinstance(mix.get(key), bool):
            errors.append(f"{prefix}.visual_mix.{key} must be a boolean")
    if comics_lane:
        if mix.get("comic_panels") is not True:
            errors.append(f"{prefix} Comics Lane Truth picture must use comic_panels")
        if mix.get("movie_clips") or mix.get("cartoon_clips"):
            errors.append(
                f"{prefix} Comics Lane Truth stays 100% real comic panels: "
                "no movie clips and no cartoon clips"
            )
    else:
        if mix.get("comic_panels") is not True:
            errors.append(f"{prefix} Multiverse What Ifs visual_mix must include comic_panels")
        if not (mix.get("movie_clips") or mix.get("cartoon_clips") or mix.get("custom_visuals")):
            errors.append(
                f"{prefix} Multiverse What Ifs visual_mix must allow movie clips, "
                "cartoon clips, or custom visuals alongside comic panels"
            )


def validate_ledger(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["ledger must be a JSON object"]
    for field in REQUIRED_TOP:
        if field not in data:
            errors.append(f"missing top-level field {field}")
    if data.get("schema_version") != "1.0.0":
        errors.append("schema_version must be 1.0.0")
    if data.get("pipeline") != "paired_short_first":
        errors.append("pipeline must be paired_short_first")

    clt_rows = data.get("comics_lane_truth")
    mwi_rows = data.get("multiverse_what_ifs")
    if not isinstance(clt_rows, list) or not clt_rows:
        errors.append("comics_lane_truth must be a non-empty array")
        clt_rows = []
    if not isinstance(mwi_rows, list) or not mwi_rows:
        errors.append("multiverse_what_ifs must be a non-empty array")
        mwi_rows = []

    clt_by_id: dict[str, dict[str, Any]] = {}
    seen_parts: set[int] = set()
    for index, row in enumerate(clt_rows):
        prefix = f"comics_lane_truth[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in REQUIRED_CLT:
            if field not in row:
                errors.append(f"{prefix} missing {field}")
        episode_id = str(row.get("id") or "")
        if not episode_id:
            errors.append(f"{prefix} missing id")
        elif episode_id in clt_by_id:
            errors.append(f"duplicate Comics Lane Truth id {episode_id}")
        else:
            clt_by_id[episode_id] = row
        part = row.get("part")
        issue = row.get("issue")
        if part != issue:
            errors.append(f"{prefix} part must match issue in the Secret Wars sequence")
        if isinstance(part, int) and not isinstance(part, bool):
            if part in seen_parts:
                errors.append(f"duplicate Comics Lane Truth part {part}")
            seen_parts.add(part)
        else:
            errors.append(f"{prefix} part must be a whole number, not {part!r}")
        if row.get("format") != "Short":
            errors.append(f"{prefix} format must be Short")
        if row.get("status") not in STATUSES:
            errors.append(f"{prefix} has invalid status {row.get('status')!r}")
        _check_visual_mix(errors, prefix, row.get("visual_mix"), comics_lane=True)
        if row.get("status") == "published" and not _nonempty(row.get("youtube_id")):
            errors.append(f"{prefix} published Comics Lane Truth Short needs a youtube_id")

    expected_parts = set(range(1, 10))
    if seen_parts and seen_parts != expected_parts:
        errors.append("comics_lane_truth must record Secret Wars (2015) Parts 1-9")

    published_parts = [
        row.get("part")
        for row in clt_rows
        if isinstance(row, dict) and row.get("status") == "published"
    ]
    published_parts = [
        part for part in published_parts if isinstance(part, int) and not isinstance(part, bool)
    ]
    if published_parts:
        highest = max(published_parts)
        for part in range(1, highest + 1):
            match = next(
                (
                    row
                    for row in clt_rows
                    if isinstance(row, dict) and row.get("part") == part
                ),
                None,
            )
            if not match or match.get("status") != "published":
                errors.append(
                    f"Comics Lane Truth Part {part} must be published before a later part"
                )

    seen_mwi: set[str] = set()
    for index, row in enumerate(mwi_rows):
        prefix = f"multiverse_what_ifs[{index}]"
        if not isinstance(row, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for field in REQUIRED_MWI:
            if field not in row:
                errors.append(f"{prefix} missing {field}")
        episode_id = str(row.get("id") or "")
        if episode_id in seen_mwi:
            errors.append(f"duplicate Multiverse What Ifs id {episode_id}")
        elif episode_id:
            seen_mwi.add(episode_id)
        if not _nonempty(row.get("what_if_premise")):
            errors.append(f"{prefix} missing what_if_premise")
        if not _nonempty(row.get("divergence_point")):
            errors.append(f"{prefix} missing divergence_point")
        if row.get("status") not in STATUSES:
            errors.append(f"{prefix} has invalid status {row.get('status')!r}")
        _check_visual_mix(errors, prefix, row.get("visual_mix"), comics_lane=False)

        source_id = str(row.get("source_clt_episode") or "").strip()
        if not source_id:
            errors.append(f"{prefix} missing source_clt_episode")
            continue
        source = clt_by_id.get(source_id)
        if source is None:
            errors.append(f"{prefix} source_clt_episode {source_id!r} is not in the Comics Lane Truth ledger")
            continue
        premise = str(row.get("what_if_premise") or "").strip().lower()
        divergence = str(row.get("divergence_point") or "").strip().lower()
        canon = str(source.get("canon_beat") or source.get("title") or "").strip().lower()
        if premise and canon and premise == canon:
            errors.append(f"{prefix} what_if_premise must be distinct from the canon beat")
        if divergence and canon and divergence == canon:
            errors.append(f"{prefix} divergence_point must be distinct from the canon beat")
        if row.get("status") in PUBLISH_BLOCKING_STATUSES and source.get("status") != "published":
            errors.append(
                f"{prefix} cannot move to {row.get('status')} before paired Comics Lane Truth "
                f"Short {source_id} is published"
            )
        if row.get("status") == "published" and not _nonempty(row.get("youtube_id")):
            errors.append(f"{prefix} published Multiverse What Ifs Short needs a youtube_id")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Marvel paired pipeline ledger.")
    parser.add_argument(
        "--ledger",
        default=str(DEFAULT_LEDGER),
        help="path to marvel_paired_pipeline.json",
    )
    args = parser.parse_args(argv)
    path = Path(args.ledger)
    if not path.exists():
        print(f"missing ledger: {path}", file=sys.stderr)
        return 1
    try:
        data = load_ledger(path)
    except json.JSONDecodeError as exc:
        print(f"{path}: {exc}", file=sys.stderr)
        return 1
    errors = validate_ledger(data)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"{len(errors)} marvel pipeline error(s)", file=sys.stderr)
        return 1
    print(
        f"validated {path} "
        f"({len(data.get('comics_lane_truth') or [])} CLT part(s), "
        f"{len(data.get('multiverse_what_ifs') or [])} What-If spin-off(s))"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
