#!/usr/bin/env python3
"""Refresh the reference library: public numbers, per-day rates and ranks.

references/catalog.json holds every reference video the owner has sent. This
script re-reads each video's public numbers, works out views per day (likes
per day on Instagram), ranks the references inside each sector, and rewrites
references/catalog.json and references/RANKED.md.

It reads public pages only, through yt-dlp with --no-cookies. It never signs
in and never touches YouTube Studio numbers.

Usage:
  python3 scripts/refresh_references.py              refresh every reference
  python3 scripts/refresh_references.py --only ref-2026-015
  python3 scripts/refresh_references.py --no-fetch   re-rank and re-render from stored numbers
  python3 scripts/refresh_references.py --check      validate the catalog, change nothing

Adding a reference: append an object with "id", "url", "sector", "sent_on" and
"logged_in" to the "references" list, then run this script. See references/README.md.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "references" / "catalog.json"
RANKED_PATH = ROOT / "references" / "RANKED.md"

SECTORS = ("comics", "politics", "gaming", "comedy", "celebrity-clips", "history", "finance", "other")
PLATFORMS = ("youtube", "instagram", "tiktok", "x", "facebook")
REQUIRED = ("id", "url", "sector", "sent_on", "logged_in")
MIN_AGE_DAYS = 0.25  # a video younger than six hours is rated as if it were six hours old

TAG_VALUES = {
    "format": {
        "scene-breakdown", "deleted-or-post-credit-scene", "theory", "comic-story-recap",
        "lore-explainer", "series-episode", "matchup", "ranking", "what-if", "sitcom-sketch",
        "fan-edit", "longform-deep-dive", "clip", "news-explainer", "story", "other",
    },
    "visual_source": {
        "movie-clips", "comic-panels", "ai-animation", "ai-stills", "gameplay",
        "mixed-movie-and-comic", "mixed-other", "talking-head", "text-and-graphics",
        "real-footage",
    },
    "narration": {"human-voice", "ai-voice", "uncertain-voice", "character-dialogue", "none"},
    "hook_type": {
        "cold-open-climax", "question", "bold-claim-or-myth-bust", "event-anchor", "title-card",
        "character-line", "visual-shock-only", "slow-setup",
    },
    "captions": {"single-word-pop", "phrase-pop", "sentence-subtitles", "title-text-only", "none"},
    "ending": {
        "hard-cut-loop", "cliffhanger-next-part", "verdict", "call-to-action",
        "question-to-viewer", "outro-fade",
    },
    "length_band": {"under-30s", "30-60s", "60-90s", "90-180s", "over-180s"},
}
# event_tie is free text on purpose: each sector names its own events
# (for example "doomsday-film", "doomsday-adjacent", "evergreen").


def platform_of(url: str) -> str:
    u = url.lower()
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    if "instagram.com" in u:
        return "instagram"
    if "tiktok.com" in u:
        return "tiktok"
    if "facebook.com" in u or "fb.watch" in u:
        return "facebook"
    if "x.com" in u or "twitter.com" in u:
        return "x"
    return "other"


def per_day(count: int | None, age_days: float | None) -> int | None:
    """Count divided by age in days, with a six-hour floor on the age."""
    if count is None or age_days is None:
        return None
    return round(count / max(age_days, MIN_AGE_DAYS))


def apply_rates(entry: dict[str, Any]) -> None:
    age = entry.get("age_days")
    entry["views_per_day"] = per_day(entry.get("views"), age)
    likes = None if entry.get("like_count_hidden") else entry.get("likes")
    entry["likes_per_day"] = per_day(likes, age)


def rank(references: list[dict[str, Any]]) -> None:
    """Rank inside each sector: YouTube by views per day, Instagram by likes per day.

    A view and a like are different units, so the two lists are never merged.
    An entry with no usable number (for example a hidden like count) is left unranked.
    """
    for entry in references:
        entry["rank_youtube_views_per_day"] = None
        entry["rank_instagram_likes_per_day"] = None
    for sector in {e.get("sector") for e in references}:
        group = [e for e in references if e.get("sector") == sector]
        yt = [e for e in group if e.get("platform") == "youtube" and e.get("views_per_day") is not None]
        ig = [e for e in group if e.get("platform") == "instagram" and e.get("likes_per_day") is not None]
        for i, e in enumerate(sorted(yt, key=lambda e: -e["views_per_day"]), 1):
            e["rank_youtube_views_per_day"] = i
        for i, e in enumerate(sorted(ig, key=lambda e: -e["likes_per_day"]), 1):
            e["rank_instagram_likes_per_day"] = i


def validate(catalog: dict[str, Any]) -> list[str]:
    """Return a list of problems; empty means the catalog is well formed."""
    problems: list[str] = []
    refs = catalog.get("references")
    if not isinstance(refs, list):
        return ["catalog has no 'references' list"]
    seen: set[str] = set()
    for i, e in enumerate(refs):
        where = e.get("id") or f"entry {i}"
        for field in REQUIRED:
            if not e.get(field):
                problems.append(f"{where}: missing '{field}'")
        if e.get("id") in seen:
            problems.append(f"{where}: duplicate id")
        seen.add(e.get("id", ""))
        if e.get("sector") and e["sector"] not in SECTORS:
            problems.append(f"{where}: unknown sector '{e['sector']}' (use one of {', '.join(SECTORS)})")
        for tag, value in (e.get("tags") or {}).items():
            allowed = TAG_VALUES.get(tag)
            if allowed is None or not value:
                continue
            for part in str(value).split(" or "):  # "a or b" records a disagreement between two coders
                if part not in allowed and not part.startswith("other"):
                    problems.append(f"{where}: tag {tag}='{part}' is not in the vocabulary")
    return problems


def fetch_public(url: str) -> dict[str, Any] | None:
    """Public metadata for one video, or None when the page cannot be read."""
    try:
        result = subprocess.run(
            ["yt-dlp", "--no-cookies", "--skip-download", "-J", url],
            capture_output=True, text=True, timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError:
        return None


def apply_numbers(entry: dict[str, Any], info: dict[str, Any], now: float) -> None:
    """Copy the public numbers from a yt-dlp result onto a catalog entry."""
    entry["platform"] = entry.get("platform") or platform_of(entry["url"])
    for src, dst in (("view_count", "views"), ("like_count", "likes"), ("comment_count", "comments")):
        if info.get(src) is not None:
            entry[dst] = info[src]
    if info.get("channel_follower_count") is not None:
        entry["channel_subscribers"] = info["channel_follower_count"]
    if info.get("duration") is not None:
        entry["duration_s"] = round(float(info["duration"]), 1)
    if not entry.get("creator"):
        entry["creator"] = info.get("channel") or info.get("uploader")
    if not entry.get("title"):
        entry["title"] = (info.get("title") or "").split(" #")[0].strip()
    stamp = info.get("timestamp")
    if stamp:
        entry["uploaded"] = datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%d")
        entry["uploaded_epoch"] = int(stamp)
    if entry.get("uploaded_epoch"):
        entry["age_days"] = round((now - entry["uploaded_epoch"]) / 86400, 2)
    entry["pulled"] = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
    entry.pop("pull_error", None)


def _n(value: Any) -> str:
    return f"{value:,}" if isinstance(value, int) else ("" if value is None else str(value))


def _cell(text: Any) -> str:
    return str(text or "").replace("|", "/").replace("\n", " ").strip()


def render_ranked(catalog: dict[str, Any]) -> str:
    refs = catalog.get("references", [])
    lines = [
        "# References ranked by views per day",
        "",
        "Written by `scripts/refresh_references.py` from `references/catalog.json`. Do not edit by hand.",
        "",
        "YouTube is ranked by views per day. Instagram shows no play count to a signed-out reader, so Reels are ranked by likes per day in a separate list. Each count is a public number read on the date shown.",
        "",
    ]
    for sector in SECTORS:
        group = [e for e in refs if e.get("sector") == sector]
        if not group:
            continue
        lines += [f"## {sector}", ""]
        yt = sorted([e for e in group if e.get("rank_youtube_views_per_day")], key=lambda e: e["rank_youtube_views_per_day"])
        ig = sorted([e for e in group if e.get("rank_instagram_likes_per_day")], key=lambda e: e["rank_instagram_likes_per_day"])
        rest = [e for e in group if e not in yt and e not in ig]
        if yt:
            lines += ["| # | Reference | Creator (subscribers) | Views | Age | Views/day | Format | Picture | Read on |", "|---|---|---|---|---|---|---|---|---|"]
            for e in yt:
                tags = e.get("tags") or {}
                lines.append(
                    f"| {e['rank_youtube_views_per_day']} | [{e['id']}]({e['url']}) {_cell(e.get('title'))[:70]} | {_cell(e.get('creator'))} ({_n(e.get('channel_subscribers'))}) | {_n(e.get('views'))} | {_n(e.get('age_days'))} d | {_n(e.get('views_per_day'))} | {_cell(tags.get('format'))} | {_cell(tags.get('visual_source'))} | {_cell(e.get('pulled'))} |"
                )
            lines.append("")
        if ig:
            lines += ["| # | Reference | Creator | Likes | Age | Likes/day | Format | Picture | Read on |", "|---|---|---|---|---|---|---|---|---|"]
            for e in ig:
                tags = e.get("tags") or {}
                lines.append(
                    f"| {e['rank_instagram_likes_per_day']} | [{e['id']}]({e['url']}) {_cell(e.get('title'))[:70]} | {_cell(e.get('creator'))} | {_n(e.get('likes'))} | {_n(e.get('age_days'))} d | {_n(e.get('likes_per_day'))} | {_cell(tags.get('format'))} | {_cell(tags.get('visual_source'))} | {_cell(e.get('pulled'))} |"
                )
            lines.append("")
        if rest:
            lines += ["Not ranked (no usable public number yet):", ""]
            lines += [f"- [{e['id']}]({e['url']}) {_cell(e.get('title'))[:80]}" for e in rest]
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", help="refresh a single reference id")
    parser.add_argument("--no-fetch", action="store_true", help="re-rank and re-render without reading any page")
    parser.add_argument("--check", action="store_true", help="validate the catalog and exit")
    args = parser.parse_args(argv)

    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    problems = validate(catalog)
    if problems:
        for p in problems:
            print(p, file=sys.stderr)
        return 1
    if args.check:
        print(f"catalog ok: {len(catalog['references'])} references")
        return 0

    refs = catalog["references"]
    now = time.time()
    failed = 0
    if not args.no_fetch:
        for entry in refs:
            if args.only and entry["id"] != args.only:
                continue
            info = fetch_public(entry["url"])
            if info is None:
                entry["pull_error"] = "page could not be read; numbers are from the last good pull"
                failed += 1
                continue
            apply_numbers(entry, info, now)
            time.sleep(1.0)  # be gentle: one request a second
        catalog["pulled"] = datetime.fromtimestamp(now, timezone.utc).strftime("%Y-%m-%d")
    for entry in refs:
        entry.setdefault("platform", platform_of(entry["url"]))
        apply_rates(entry)
    rank(refs)
    CATALOG_PATH.write_text(json.dumps(catalog, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    RANKED_PATH.write_text(render_ranked(catalog), encoding="utf-8")
    print(f"{len(refs)} references ranked; {failed} could not be read")
    return 0


if __name__ == "__main__":
    sys.exit(main())
