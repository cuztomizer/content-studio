#!/usr/bin/env python3
"""Startup gate for every video build. Python 3 standard library only.

Usage:
  python3 tools/preflight.py <channel>
  python3 tools/preflight.py --all

Episode QA later uses scripts/preflight_check.py; this check only verifies the
channel documentation that must be read before a build starts.
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHANNEL_FILES = (
    "RULES.md",
    "VIDEO_STRUCTURE.md",
    "CREATION_GUIDE.md",
    "DO_AND_DONTS.md",
    "REFERENCE/REFERENCE.md",
)
SHARED_FILES = ("START_HERE.md", "docs/NARRATOR_VOICE_LOCK.md")


def fail(message):
    print("PREFLIGHT FAILED: " + message, file=sys.stderr)
    return 1


def lock_value(text, label):
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[0] == label:
            return cells[1].replace(chr(96), "")
    return None


def check(channel):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", channel):
        return fail("invalid channel slug: " + repr(channel))
    folder = ROOT / "channels" / channel
    if not folder.is_dir():
        return fail("channel folder missing: channels/" + channel + "/")

    paths = [ROOT / p for p in SHARED_FILES] + [folder / p for p in CHANNEL_FILES]
    missing = [
        str(p.relative_to(ROOT))
        for p in paths
        if not p.is_file() or not p.read_text(encoding="utf-8").strip()
    ]
    if missing:
        return fail("missing or empty required files: " + ", ".join(missing))

    lock = (ROOT / "docs/NARRATOR_VOICE_LOCK.md").read_text(encoding="utf-8")
    voice, rate, pitch = (lock_value(lock, k) for k in ("Voice", "Rate", "Pitch"))
    if not (voice and rate and pitch):
        return fail("could not read Voice, Rate and Pitch from docs/NARRATOR_VOICE_LOCK.md")

    rules = (folder / "RULES.md").read_text(encoding="utf-8")
    match = re.search(r"^## Voice settings\s*\n(.*?)(?=^## |\Z)", rules, re.M | re.S)
    if not match or not match.group(1).strip():
        return fail("no Voice settings section in channels/" + channel + "/RULES.md")

    styles = [str(p.relative_to(ROOT)) for p in paths]
    extra = ("LANE.md", "channel.json") if channel == "nuvo-cuts" else ("LANE.md", "STYLE_GUIDE.md", "RUNBOOK.md", "channel.json")
    styles += [str((folder / p).relative_to(ROOT)) for p in extra if (folder / p).is_file()]

    print("PREFLIGHT OK")
    print("Channel: " + channel)
    print("Locked English narrator: voice=" + voice + "; rate=" + rate + "; pitch=" + pitch)
    print("Channel voice settings:")
    print(match.group(1).strip())
    print("Style files to load:")
    for p in styles:
        print("  - " + p)
    todo_section = rules.split("## Open items", 1)[1] if "## Open items" in rules else ""
    todos = [l for l in todo_section.splitlines() if "TODO: confirm with Gabriel" in l]
    if todos:
        print("Open items: " + str(len(todos)) + " (see channels/" + channel + "/RULES.md#open-items)")
    warnings = [l for l in rules.splitlines() if l.startswith("> **")]
    for w in warnings:
        print(w[2:])
    print("Read every file above and print your startup confirmation before scripting, generating or rendering.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("channel", nargs="?", help="folder name under channels/")
    parser.add_argument("--all", action="store_true", help="check every channel folder (excluding templates)")
    args = parser.parse_args()
    if bool(args.channel) == bool(args.all):
        parser.error("give one channel or --all")
    if args.all:
        base = ROOT / "channels"
        channels = sorted(p.name for p in base.iterdir() if p.is_dir() and not p.name.startswith(("_", ".")))
        result = 0
        for name in channels:
            result = max(result, check(name))
            print()
        return result
    return check(args.channel)


if __name__ == "__main__":
    sys.exit(main())
