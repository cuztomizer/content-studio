#!/usr/bin/env python3
"""Load a versioned studio persona for runtime injection.

Each production-lane and channel bot loads `personas/<slug>.md` at execution
time and injects that text before doing work.

Usage:
  python3 scripts/load_persona.py --list
  python3 scripts/load_persona.py --slug script-and-story
  python3 scripts/load_persona.py --slug assembly-and-qa --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REQUIRED_FIELDS = ("slug", "title", "version", "lane", "bot", "updated")
FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n?(.*)\Z", re.DOTALL)

EXIT_OK = 0
EXIT_USAGE = 2
EXIT_NOT_FOUND = 3
EXIT_INVALID = 4


class PersonaError(Exception):
    """Base error for persona loading failures."""


class PersonaNotFoundError(PersonaError):
    pass


class PersonaInvalidError(PersonaError):
    pass


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def personas_dir(root: Path | None = None) -> Path:
    return (root or repo_root()) / "personas"


def validate_slug(slug: str) -> str:
    if not SLUG_RE.fullmatch(slug):
        raise PersonaInvalidError(
            f"invalid persona slug {slug!r}: use lowercase letters, digits, and hyphens"
        )
    return slug


def parse_frontmatter(text: str, source: str) -> tuple[dict[str, str], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        raise PersonaInvalidError(f"{source}: missing YAML frontmatter")

    meta: dict[str, str] = {}
    for raw_line in match.group(1).splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            raise PersonaInvalidError(f"{source}: invalid frontmatter line {raw_line!r}")
        key, value = line.split(":", 1)
        meta[key.strip()] = value.strip()

    missing = [field for field in REQUIRED_FIELDS if not meta.get(field)]
    if missing:
        raise PersonaInvalidError(
            f"{source}: missing frontmatter fields: {', '.join(missing)}"
        )
    return meta, match.group(2).lstrip("\n")


def persona_path(slug: str, root: Path | None = None) -> Path:
    validate_slug(slug)
    return personas_dir(root) / f"{slug}.md"


def list_personas(root: Path | None = None) -> list[dict[str, str]]:
    directory = personas_dir(root)
    if not directory.is_dir():
        raise PersonaNotFoundError(f"personas directory not found: {directory}")

    catalog: list[dict[str, str]] = []
    for path in sorted(directory.glob("*.md")):
        if path.name == "README.md":
            continue
        meta, _body = parse_frontmatter(path.read_text(encoding="utf-8"), path.name)
        if meta["slug"] != path.stem:
            raise PersonaInvalidError(
                f"{path.name}: frontmatter slug {meta['slug']!r} does not match filename"
            )
        catalog.append(
            {
                "slug": meta["slug"],
                "title": meta["title"],
                "version": meta["version"],
                "lane": meta["lane"],
                "bot": meta["bot"],
                "updated": meta["updated"],
                "path": str(path.relative_to(root or repo_root())),
            }
        )
    return catalog


def load_persona(slug: str, root: Path | None = None) -> dict[str, Any]:
    path = persona_path(slug, root)
    if not path.is_file():
        raise PersonaNotFoundError(f"persona not found: {slug}")

    text = path.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(text, path.name)
    if meta["slug"] != slug:
        raise PersonaInvalidError(
            f"{path.name}: frontmatter slug {meta['slug']!r} does not match requested slug"
        )
    return {
        "slug": meta["slug"],
        "title": meta["title"],
        "version": meta["version"],
        "lane": meta["lane"],
        "bot": meta["bot"],
        "updated": meta["updated"],
        "path": str(path.relative_to(root or repo_root())),
        "body": body,
        "text": text,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Load a versioned studio persona for runtime injection."
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list", action="store_true", help="list available personas")
    group.add_argument("--slug", help="persona slug, e.g. script-and-story")
    parser.add_argument(
        "--json",
        action="store_true",
        help="emit JSON instead of persona text",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else repo_root()

    try:
        if args.list:
            catalog = list_personas(root)
            if args.json:
                json.dump(catalog, sys.stdout, indent=2)
                sys.stdout.write("\n")
            else:
                for item in catalog:
                    print(
                        f"{item['slug']}\t{item['version']}\t{item['lane']}\t{item['title']}"
                    )
            return EXIT_OK

        persona = load_persona(args.slug, root)
        if args.json:
            json.dump(persona, sys.stdout, indent=2)
            sys.stdout.write("\n")
        else:
            sys.stdout.write(persona["text"])
            if not persona["text"].endswith("\n"):
                sys.stdout.write("\n")
        return EXIT_OK
    except PersonaNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_NOT_FOUND
    except PersonaInvalidError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_INVALID


if __name__ == "__main__":
    sys.exit(main())
