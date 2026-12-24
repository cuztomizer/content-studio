#!/usr/bin/env python3
"""Validate the public Tests & Evals registry.

Python 3 standard library only. Checks docs/evals.json against the studio
schema rules, unique EVAL-NNN ids, metric windows, and the public-repo rule
that Studio-only retention fields stay null.

Usage:
  python3 scripts/validate_evals.py
  python3 scripts/validate_evals.py --registry path/to/evals.json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REGISTRY = REPO_ROOT / "docs" / "evals.json"

SCHEMA_VERSION = "1.0.0"
METRIC_WINDOWS = ("24h", "72h", "7d")
PUBLIC_METRIC_FIELDS = ("views", "likes")
STUDIO_ONLY_METRIC_FIELDS = ("stayed_to_watch_pct", "avg_pct_viewed", "subs_gained")
SNAPSHOT_FIELDS = ("captured_at_et",) + PUBLIC_METRIC_FIELDS + STUDIO_ONLY_METRIC_FIELDS
STATUSES = ("planned", "in_progress", "published", "scoring", "complete")
VERDICTS = ("adopt", "iterate", "drop")
FORMATS = ("Short", "Long-form")
EVAL_ID_RE = re.compile(r"^EVAL-[0-9]{3}$")
YOUTUBE_URL_RE = re.compile(
    r"^https://(?:www\.)?youtube\.com/(?:shorts/|watch\?v=)[A-Za-z0-9_-]{11}$"
)
INSTAGRAM_REEL_URL_RE = re.compile(
    r"^https://(?:www\.)?instagram\.com/reel/[A-Za-z0-9_-]+/?$"
)
REQUIRED_TOP = (
    "schema_version",
    "updated_at_et",
    "docs",
    "metric_windows",
    "public_metric_fields",
    "studio_only_metric_fields",
    "statuses",
    "verdicts",
    "tests",
)
REQUIRED_TEST = (
    "id",
    "title",
    "channel",
    "channel_slug",
    "handle",
    "format",
    "status",
    "hypothesis",
    "variables_tested",
    "held_constant",
    "reference",
    "baseline",
    "test_video",
    "metrics",
    "verdict",
)


def load_registry(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_public_youtube_url(value: Any) -> bool:
    return _is_nonempty_str(value) and bool(YOUTUBE_URL_RE.match(str(value)))


def is_public_reference_url(value: Any) -> bool:
    """YouTube Short/watch URLs or public Instagram Reel URLs."""
    if not _is_nonempty_str(value):
        return False
    text = str(value)
    return bool(YOUTUBE_URL_RE.match(text) or INSTAGRAM_REEL_URL_RE.match(text))


def _check_snapshot(errors: list[str], prefix: str, snapshot: Any) -> None:
    if not isinstance(snapshot, dict):
        errors.append(f"{prefix} must be an object")
        return
    for field in SNAPSHOT_FIELDS:
        if field not in snapshot:
            errors.append(f"{prefix} missing {field}")
    captured = snapshot.get("captured_at_et")
    if captured is not None and not _is_nonempty_str(captured):
        errors.append(f"{prefix}.captured_at_et must be a timestamp string or null")
    for field in PUBLIC_METRIC_FIELDS:
        value = snapshot.get(field)
        if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value < 0):
            errors.append(f"{prefix}.{field} must be a non-negative integer or null")
    for field in STUDIO_ONLY_METRIC_FIELDS:
        if snapshot.get(field) is not None:
            errors.append(
                f"{prefix}.{field} is Studio-only and must stay null in the public registry"
            )


def _check_video_ref(errors: list[str], prefix: str, video: Any, *, url_required: bool) -> None:
    if not isinstance(video, dict):
        errors.append(f"{prefix} must be an object")
        return
    if not _is_nonempty_str(video.get("label")):
        errors.append(f"{prefix}.label is required")
    title = video.get("title")
    url = video.get("url")
    if url_required:
        if not _is_nonempty_str(title):
            errors.append(f"{prefix}.title is required")
        if not is_public_youtube_url(url):
            errors.append(f"{prefix}.url must be a public YouTube Short or watch URL")
    else:
        if title is not None and not _is_nonempty_str(title):
            errors.append(f"{prefix}.title must be a string or null")
        if url is not None and not is_public_youtube_url(url):
            errors.append(f"{prefix}.url must be a public YouTube Short or watch URL or null")


def validate_registry(data: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(data, dict):
        return ["registry must be a JSON object"]

    for key in REQUIRED_TOP:
        if key not in data:
            errors.append(f"missing top-level key: {key}")

    if data.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    if list(data.get("metric_windows") or []) != list(METRIC_WINDOWS):
        errors.append("metric_windows must be ['24h', '72h', '7d']")
    if list(data.get("public_metric_fields") or []) != list(PUBLIC_METRIC_FIELDS):
        errors.append("public_metric_fields must be ['views', 'likes']")
    if list(data.get("studio_only_metric_fields") or []) != list(STUDIO_ONLY_METRIC_FIELDS):
        errors.append(
            "studio_only_metric_fields must be "
            "['stayed_to_watch_pct', 'avg_pct_viewed', 'subs_gained']"
        )
    if list(data.get("statuses") or []) != list(STATUSES):
        errors.append("statuses list does not match the locked eval statuses")
    if list(data.get("verdicts") or []) != list(VERDICTS):
        errors.append("verdicts must be ['adopt', 'iterate', 'drop']")

    tests = data.get("tests")
    if not isinstance(tests, list) or not tests:
        errors.append("tests must be a non-empty array")
        return errors

    seen_ids: set[str] = set()
    for index, test in enumerate(tests):
        prefix = f"tests[{index}]"
        if not isinstance(test, dict):
            errors.append(f"{prefix} must be an object")
            continue
        for key in REQUIRED_TEST:
            if key not in test:
                errors.append(f"{prefix} missing {key}")
        eval_id = test.get("id")
        if not isinstance(eval_id, str) or not EVAL_ID_RE.match(eval_id):
            errors.append(f"{prefix}.id must match EVAL-NNN")
        elif eval_id in seen_ids:
            errors.append(f"duplicate test id: {eval_id}")
        else:
            seen_ids.add(eval_id)
            prefix = eval_id

        for field in ("title", "channel", "channel_slug", "handle", "hypothesis"):
            if not _is_nonempty_str(test.get(field)):
                errors.append(f"{prefix}.{field} is required")
        if test.get("format") not in FORMATS:
            errors.append(f"{prefix}.format must be Short or Long-form")
        status = test.get("status")
        if status not in STATUSES:
            errors.append(f"{prefix}.status must be one of {', '.join(STATUSES)}")
        handle = test.get("handle")
        if isinstance(handle, str) and not handle.startswith("@"):
            errors.append(f"{prefix}.handle must start with @")

        for field in ("variables_tested", "held_constant"):
            values = test.get(field)
            if not isinstance(values, list) or not values or not all(_is_nonempty_str(v) for v in values):
                errors.append(f"{prefix}.{field} must be a non-empty array of strings")

        reference = test.get("reference")
        if not isinstance(reference, dict):
            errors.append(f"{prefix}.reference must be an object")
        else:
            if not is_public_reference_url(reference.get("url")):
                errors.append(
                    f"{prefix}.reference.url must be a public YouTube URL or Instagram Reel URL"
                )
            if not _is_nonempty_str(reference.get("channel")):
                errors.append(f"{prefix}.reference.channel is required")
            if not _is_nonempty_str(reference.get("title")):
                errors.append(f"{prefix}.reference.title is required")

        baseline = test.get("baseline")
        if not isinstance(baseline, dict):
            errors.append(f"{prefix}.baseline must be an object")
        else:
            if not _is_nonempty_str(baseline.get("label")):
                errors.append(f"{prefix}.baseline.label is required")
            videos = baseline.get("videos")
            if not isinstance(videos, list) or not videos:
                errors.append(f"{prefix}.baseline.videos must be a non-empty array")
            else:
                for video_index, video in enumerate(videos):
                    _check_video_ref(
                        errors,
                        f"{prefix}.baseline.videos[{video_index}]",
                        video,
                        url_required=True,
                    )

        _check_video_ref(errors, f"{prefix}.test_video", test.get("test_video"), url_required=False)

        metrics = test.get("metrics")
        if not isinstance(metrics, dict):
            errors.append(f"{prefix}.metrics must be an object")
        else:
            for window in METRIC_WINDOWS:
                pair = metrics.get(window)
                if not isinstance(pair, dict):
                    errors.append(f"{prefix}.metrics.{window} must be an object")
                    continue
                _check_snapshot(errors, f"{prefix}.metrics.{window}.test", pair.get("test"))
                _check_snapshot(errors, f"{prefix}.metrics.{window}.baseline", pair.get("baseline"))

        verdict = test.get("verdict")
        if verdict is not None and verdict not in VERDICTS:
            errors.append(f"{prefix}.verdict must be adopt, iterate, drop, or null")
        if status == "complete" and verdict not in VERDICTS:
            errors.append(f"{prefix} is complete and needs a final verdict")
        if status != "complete" and verdict is not None:
            errors.append(f"{prefix} is still open, so verdict must stay null")

    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate the Tests & Evals registry.")
    parser.add_argument(
        "--registry",
        default=str(DEFAULT_REGISTRY),
        help="path to evals.json (default docs/evals.json)",
    )
    args = parser.parse_args(argv)
    path = Path(args.registry)
    if not path.exists():
        print(f"missing registry: {path}", file=sys.stderr)
        return 1
    try:
        data = load_registry(path)
    except json.JSONDecodeError as exc:
        print(f"{path}: {exc}", file=sys.stderr)
        return 1
    errors = validate_registry(data)
    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        print(f"{len(errors)} eval registry error(s)", file=sys.stderr)
        return 1
    print(f"validated {path} ({len(data.get('tests') or [])} test(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main())
