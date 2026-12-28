#!/usr/bin/env python3
"""Storyline bank: validate records, build the dashboard feed and wiki pages,
search the bank, and list idea cards.

Python 3 standard library only. Records live at storylines/<id>.json and follow
schemas/storyline.schema.json. The field guide is docs/STORYLINE_BANK.md.

Usage:
  python3 scripts/storylines.py validate [paths...] [--strict]
  python3 scripts/storylines.py build [--check]
  python3 scripts/storylines.py search "doom kills strange" [--channel SLUG]
      [--character NAME] [--publisher Marvel|DC] [--frame FRAME] [--kind KIND]
      [--storyline ID] [--verified-only] [--limit N] [--json]
  python3 scripts/storylines.py ideas [--channel SLUG] [--frame FRAME]
      [--storyline ID] [--json]

validate checks every record against the schema (a stdlib subset validator)
and the cross-checks the schema can't express: unique ids, every referenced id
exists, titles <= 40 characters, What-If rules, paired episodes, verification
levels, Comics Lane Truth issue order, and no YouTube Studio-only metrics.
build writes docs/storylines.json, wiki/storylines/<id>.md and
wiki/storylines/index.md; --check fails when those files are stale.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable
from urllib.parse import urlparse


REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = REPO_ROOT / "schemas" / "storyline.schema.json"
RECORDS_DIR = "storylines"
DOCS_FEED = "docs/storylines.json"
WIKI_DIR = "wiki/storylines"
SCHEMA_VERSION = "1.0.0"

SUPPORTED_SCHEMA_KEYWORDS = frozenset(
    {
        "$schema",
        "$id",
        "$ref",
        "$defs",
        "title",
        "description",
        "type",
        "required",
        "properties",
        "additionalProperties",
        "items",
        "minItems",
        "maxItems",
        "uniqueItems",
        "enum",
        "const",
        "pattern",
        "minLength",
        "maxLength",
        "minimum",
        "maximum",
        "anyOf",
        "format",
    }
)

VERIFICATION_LEVELS = ("panel_checked", "verified", "single-source", "unverified")
SCRIPTABLE = frozenset({"panel_checked", "verified"})
VERIFICATION_LABELS = {
    "panel_checked": "Seen in the Marvel Comics app with page and panel recorded.",
    "verified": "Two different sites agree, at least one not a wiki; or the publisher's page / GCD for an issue's credits and dates.",
    "single-source": "One site only. Never stated as fact in a script.",
    "unverified": "A lead to check. Never stated as fact in a script.",
}
# User-edited wikis copy each other, so together they count as one source family.
WIKI_HOSTS = ("wikipedia.org", "fandom.com", "comicvine.gamespot.com", "tvtropes.org")
# An issue's credits and dates are verified by the publisher's page or the Grand Comics Database alone.
CREDIT_HOSTS = ("marvel.com", "dc.com", "comics.org")
# Studio docs (this repo, its Pages site) are never sources.
STUDIO_DOC_RE = re.compile(
    r"(?i)^https?://(?:www\.)?(?:github\.com/cuztomizer/content-studio\b|raw\.githubusercontent\.com/cuztomizer/content-studio\b|cuztomizer\.github\.io/)"
)
ARCHIVE_RE = re.compile(r"^https?://(?:www\.)?web\.archive\.org/web/[^/]+/(https?://.+)$")

BEAT_KINDS = (
    "setup",
    "turn",
    "reveal",
    "fight",
    "set_piece",
    "feat",
    "death",
    "return",
    "climax",
    "aftermath",
)
FRAMES = ("canon_part", "what_if", "film_question", "film_gap_story", "versus", "feats_list")
FRAME_LABELS = {
    "canon_part": "Comics Lane Truth part: straight canon, no invention",
    "what_if": "What-If: one genuine divergence from a verified canon beat",
    "film_question": "Film question: answers a question about a film moment from the comics",
    "film_gap_story": "Film gap story: our labelled version of an offscreen moment",
    "versus": "Versus: one locked matchup with one winner",
    "feats_list": "Feats list: ranked, cited feats",
}
INVENTION_FRAMES = frozenset({"what_if", "film_gap_story"})
FILM_FRAMES = frozenset({"film_question", "film_gap_story"})
WHAT_IF_ONLY_FIELDS = (
    "what_if_premise",
    "canon_vs_twist",
    "canon_beat_id",
    "divergence_type",
    "doom_ending",
    "source_clt_episode",
    "market_check",
)
CLOSER_TYPES = (
    "lands_final_beat",
    "pumps_episode",
    "doom_last_word",
    "names_winner",
    "answers_question",
    "asks_viewer",
)

# Per-channel lane rules for idea cards. Comics Lane Truth's folder is
# channels/comic-panel-recaps (alias comics-lane-truth in channel.json).
CHANNELS: dict[str, dict[str, Any]] = {
    "comics-lane-truth": {
        "name": "Comics Lane Truth",
        "dir": "comic-panel-recaps",
        "frames": ("canon_part", "film_question"),
        "closers": ("lands_final_beat", "pumps_episode", "answers_question"),
        "doom": False,
    },
    "multiverse-what-ifs": {
        "name": "Multiverse What Ifs",
        "dir": "multiverse-what-ifs",
        "frames": ("what_if",),
        "closers": ("doom_last_word",),
        "doom": True,
        "mirror": "multiverso-que-pasaria-si",
    },
    "multiverso-que-pasaria-si": {
        "name": "Multiverso ¿Qué Pasaría Si?",
        "dir": "multiverso-que-pasaria-si",
        "frames": ("what_if",),
        "closers": ("doom_last_word",),
        "doom": True,
        "mirror_of": "multiverse-what-ifs",
    },
    "crossover-clash": {
        "name": "Crossover Clash",
        "dir": "crossover-clash",
        "frames": ("versus",),
        "closers": ("names_winner",),
        "doom": False,
    },
    "nuvo-cuts": {
        "name": "Nuvo Cuts",
        "dir": "nuvo-cuts",
        "frames": ("film_question", "film_gap_story", "what_if", "versus", "feats_list"),
        "closers": ("answers_question", "asks_viewer", "names_winner", "lands_final_beat"),
        "doom": False,
        "min_set_pieces": 2,
    },
}
TITLE_ES_CHANNELS = frozenset({"multiverse-what-ifs", "multiverso-que-pasaria-si"})
# What-Ifs on these channels spin off one Comics Lane Truth Short and publish after it.
PAIRED_CHANNELS = TITLE_ES_CHANNELS
DOOM_NAMES = frozenset({"doom", "doctor doom", "dr. doom", "dr doom", "god emperor doom", "victor von doom"})
MAX_TITLE_CHARS = 40
MAX_OPENING_WORDS = 12
MAX_LOGLINE_WORDS = 30
MAX_PICTURE_WORDS = 15
FALLBACK_HOUSEHOLD_NAMES = (
    "Doctor Doom",
    "Doom",
    "Iron Man",
    "Captain America",
    "Thor",
    "Hulk",
    "Spider-Man",
    "Black Panther",
    "Doctor Strange",
    "Scarlet Witch",
    "Thanos",
    "Loki",
)
CTA_PATTERNS = (re.compile(r"(?i)\bsubscri"), re.compile(r"(?i)\bsuscr[ií]b"))

# Studio-only metric keys, compared after lowercasing and removing _ and -.
STUDIO_ONLY_KEYS = frozenset(
    {
        "stayedtowatch",
        "stayedtowatchpct",
        "avgpctviewed",
        "averagepercentageviewed",
        "averageviewpercentage",
        "averageviewduration",
        "avgviewduration",
        "watchtime",
        "watchtimehours",
        "watchhours",
        "estimatedminuteswatched",
        "minuteswatched",
        "impressions",
        "impressionsctr",
        "ctr",
        "clickthroughrate",
        "retention",
        "retentionpct",
        "subsgained",
        "subscribersgained",
        "subscribergain",
        "countries",
        "topcountries",
        "trafficsource",
        "trafficsources",
        "revenue",
        "revenueusd",
        "estimatedrevenue",
        "earnings",
        "earningsusd",
        "rpm",
        "cpm",
    }
)
# Studio-only numbers written into text: a percentage after a rate metric,
# hours or minutes after watch time, or any count after impressions or
# subscribers gained.
STUDIO_TEXT_RES = (
    re.compile(
        r"(?i)\b(stayed[ -]to[ -]watch|retention|average (?:view duration|percentage viewed)|"
        r"avg\.? (?:view duration|% viewed)|click[- ]through(?: rate)?|ctr)\b[^.\n]{0,40}?\d+(?:\.\d+)?\s*%"
    ),
    re.compile(r"(?i)\b(watch[ -]?time|watch hours)\b[^.\n]{0,40}?\d[\d,.]*\s*(?:hours?|hrs?|h|minutes?|mins?)\b"),
    re.compile(r"(?i)\b(impressions|subscribers? gained|subs gained)\b[^.\n]{0,40}?\d"),
)
QUOTE_RES = (re.compile(r'"([^"]+)"'), re.compile(r"“([^”]+)”"), re.compile(r"‘([^’]+)’"))
IMAGE_RE = re.compile(r"(?i)(!\[|data:image/|\.(?:png|jpe?g|gif|webp)(?:\?|$))")
URL_RE = re.compile(r"^https?://\S+$")
RESERVED_IDS = frozenset({"index"})


# --------------------------------------------------------------------------
# Small helpers


def fold(text: str) -> str:
    """Lowercase and strip accents so ¿Qué Pasaría? matches que pasaria."""
    normalized = unicodedata.normalize("NFKD", str(text))
    return "".join(ch for ch in normalized if not unicodedata.combining(ch)).lower()


def word_count(text: str) -> int:
    return len(str(text).split())


def nonempty(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def as_dict(value: Any) -> dict[str, Any]:
    return value if isinstance(value, dict) else {}


def name_in_text(name: str, text: str) -> bool:
    """True when name appears as whole words in text (accent and case blind)."""
    needle = fold(name).strip()
    if not needle:
        return False
    pattern = r"(?<![a-z0-9])" + re.escape(needle) + r"(?![a-z0-9])"
    return re.search(pattern, fold(text)) is not None


def short_name_in_text(name: str, text: str) -> bool:
    """Full name, or its last word (Doom for God Emperor Doom), in text."""
    if name_in_text(name, text):
        return True
    words = [w for w in re.split(r"\s+", name.strip()) if w]
    return bool(words) and name_in_text(words[-1], text)


def issue_label(issue: dict[str, Any]) -> str:
    series = str(issue.get("series") or "?")
    year = issue.get("volume_year")
    number = str(issue.get("number") or "?")
    return f"{series} ({year}) #{number}" if year else f"{series} #{number}"


def host_of(url: str) -> str:
    archived = ARCHIVE_RE.match(url)
    if archived:
        return host_of(archived.group(1))
    host = urlparse(url).netloc.lower()
    return host[4:] if host.startswith("www.") else host


def url_label(url: str, limit: int = 90) -> str:
    parsed = urlparse(url)
    text = host_of(url) + parsed.path + (f"?{parsed.query}" if parsed.query else "")
    return text if len(text) <= limit else text[: limit - 1] + "…"


def _host_in(host: str, domains: Iterable[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def is_wiki_source(url: str) -> bool:
    return _host_in(host_of(url), WIKI_HOSTS)


def source_family(url: str) -> str:
    """The site a source counts as: one family for all wikis, else the host."""
    return "wiki" if is_wiki_source(url) else host_of(url)


def normalize_title(title: str) -> str:
    text = fold(title).replace("#shorts", " ")
    text = re.sub(r"[^a-z0-9]+", " ", text)
    return " ".join(text.split())


def fmt_int(value: Any) -> str:
    if isinstance(value, bool) or not isinstance(value, int):
        return "-"
    return f"{value:,}"


def windows_text(views: dict[str, Any]) -> str:
    """Public views by window, skipping windows that are not set: '24h 3,000, 72h 5,000'."""
    parts = [f"{w} {fmt_int(views.get(w))}" for w in ("24h", "72h", "7d") if w in views and views.get(w) is not None]
    return ", ".join(parts) or "no reads"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------
# Schema subset validator


def schema_keywords(schema: Any) -> set[str]:
    """Every keyword used anywhere in a schema (for the supported-subset test)."""
    found: set[str] = set()

    def walk(node: Any, in_properties: bool = False) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if in_properties:
                    walk(value)
                    continue
                found.add(key)
                if key in ("properties", "$defs"):
                    walk(value, in_properties=True)
                elif key in ("items", "additionalProperties"):
                    walk(value)
                elif key == "anyOf":
                    for item in value:
                        walk(item)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(schema)
    return found


def _json_type(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return type(value).__name__


def _type_ok(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _resolve_ref(root: dict[str, Any], ref: str) -> dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"unsupported $ref {ref}")
    node: Any = root
    for part in ref[2:].split("/"):
        node = node[part]
    return node


def _same(a: Any, b: Any) -> bool:
    return _json_type(a) == _json_type(b) and a == b


def schema_errors(value: Any, schema: dict[str, Any], root: dict[str, Any], path: str) -> list[str]:
    """Validate value against the supported draft 2020-12 subset."""
    if "$ref" in schema:
        errors = schema_errors(value, _resolve_ref(root, schema["$ref"]), root, path)
        rest = {k: v for k, v in schema.items() if k != "$ref"}
        return errors + schema_errors(value, rest, root, path)

    errors: list[str] = []
    expected = schema.get("type")
    if expected is not None:
        options = expected if isinstance(expected, list) else [expected]
        if not any(_type_ok(value, option) for option in options):
            return [f"{path}: expected {' or '.join(options)}, got {_json_type(value)}"]
    if "const" in schema and not _same(value, schema["const"]):
        errors.append(f"{path}: must be {json.dumps(schema['const'])}")
    if "enum" in schema and not any(_same(value, option) for option in schema["enum"]):
        allowed = ", ".join("null" if o is None else str(o) for o in schema["enum"])
        errors.append(f"{path}: {json.dumps(value, ensure_ascii=False)} is not one of: {allowed}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{path}: must not be empty" if schema["minLength"] == 1 else f"{path}: shorter than {schema['minLength']} characters")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            errors.append(f"{path}: {len(value)} characters, limit {schema['maxLength']}")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{path}: {json.dumps(value, ensure_ascii=False)} does not match {schema['pattern']}")
        if schema.get("format") == "date":
            try:
                dt.date.fromisoformat(value)
            except ValueError:
                errors.append(f"{path}: {value!r} is not a real YYYY-MM-DD date")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} is below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} is above {schema['maximum']}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{path}: needs at least {schema['minItems']} item(s), has {len(value)}")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errors.append(f"{path}: allows at most {schema['maxItems']} item(s), has {len(value)}")
        if schema.get("uniqueItems"):
            seen: set[str] = set()
            for item in value:
                key = json.dumps(item, sort_keys=True, ensure_ascii=False)
                if key in seen:
                    errors.append(f"{path}: repeats {key}")
                seen.add(key)
        if isinstance(schema.get("items"), dict):
            for index, item in enumerate(value):
                errors.extend(schema_errors(item, schema["items"], root, f"{path}[{index}]"))
    if isinstance(value, dict):
        for key in schema.get("required", ()):
            if key not in value:
                errors.append(f"{path}: missing required field {key}")
        properties = schema.get("properties", {})
        extra = schema.get("additionalProperties", True)
        for key, item in value.items():
            if key in properties:
                errors.extend(schema_errors(item, properties[key], root, f"{path}.{key}"))
            elif extra is False:
                errors.append(f"{path}: unknown field {key}")
            elif isinstance(extra, dict):
                errors.extend(schema_errors(item, extra, root, f"{path}.{key}"))
    if "anyOf" in schema:
        attempts = [schema_errors(value, option, root, path) for option in schema["anyOf"]]
        if all(attempts):
            closest = min(attempts, key=len)
            errors.append(f"{path}: matches none of the allowed shapes (closest: {closest[0]})")
    return errors


def load_schema() -> dict[str, Any]:
    return load_json(SCHEMA_PATH)


# --------------------------------------------------------------------------
# Repo context: channel rules, ledger, published videos, evals


@dataclass
class RepoContext:
    household_names: tuple[str, ...] = FALLBACK_HOUSEHOLD_NAMES
    forbidden_phrases: dict[str, tuple[str, ...]] = field(default_factory=dict)
    ledger: dict[str, dict[str, Any]] = field(default_factory=dict)
    ledger_series: str = ""
    published_titles: dict[str, str] = field(default_factory=dict)
    published_ids: frozenset[str] = frozenset()
    eval_ids: frozenset[str] = frozenset()


def load_repo_context(repo: Path = REPO_ROOT) -> RepoContext:
    ctx = RepoContext()
    try:
        mwi = load_json(repo / "channels" / "multiverse-what-ifs" / "channel.json")
        names = as_list(as_dict(mwi.get("hook")).get("household_mcu_names"))
        if names:
            ctx.household_names = tuple(str(n) for n in names if nonempty(n))
    except (OSError, ValueError):
        pass
    for slug, info in CHANNELS.items():
        try:
            data = load_json(repo / "channels" / info["dir"] / "channel.json")
        except (OSError, ValueError):
            continue
        phrases = [str(p) for p in as_list(data.get("forbidden_phrases")) if nonempty(p)]
        ctx.forbidden_phrases[slug] = tuple(phrases)
    try:
        ledger = load_json(repo / "docs" / "marvel_paired_pipeline.json")
        ctx.ledger_series = str(ledger.get("series") or "")
        for row in as_list(ledger.get("comics_lane_truth")):
            if isinstance(row, dict) and nonempty(row.get("id")):
                ctx.ledger[row["id"]] = row
    except (OSError, ValueError):
        pass
    try:
        data = load_json(repo / "docs" / "data.json")
        titles: dict[str, str] = {}
        ids: set[str] = set()
        for video in as_list(data.get("videos")):
            if not isinstance(video, dict):
                continue
            vid = str(video.get("id") or "")
            if vid:
                ids.add(vid)
            if nonempty(video.get("title")):
                titles.setdefault(normalize_title(video["title"]), vid)
        ctx.published_titles = titles
        ctx.published_ids = frozenset(ids)
    except (OSError, ValueError):
        pass
    try:
        evals = load_json(repo / "docs" / "evals.json")
        ctx.eval_ids = frozenset(
            str(t.get("id")) for t in as_list(evals.get("tests")) if isinstance(t, dict)
        )
    except (OSError, ValueError):
        pass
    return ctx


# --------------------------------------------------------------------------
# Loading records


@dataclass
class Loaded:
    path: Path
    data: Any
    error: str | None = None


def bank_files(root: Path) -> list[Path]:
    directory = root / RECORDS_DIR
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.glob("*.json") if p.is_file())


def load_files(paths: Iterable[Path]) -> list[Loaded]:
    loaded: list[Loaded] = []
    for path in paths:
        try:
            loaded.append(Loaded(path, load_json(path)))
        except (OSError, ValueError) as exc:
            loaded.append(Loaded(path, None, f"cannot read JSON: {exc}"))
    return loaded


def expand_paths(raw: Iterable[str]) -> list[Path]:
    out: list[Path] = []
    for item in raw:
        path = Path(item)
        if path.is_dir():
            out.extend(sorted(p for p in path.glob("*.json") if p.is_file()))
        else:
            out.append(path)
    return out


# --------------------------------------------------------------------------
# Cross-checks


@dataclass
class Fact:
    kind: str  # beat | rule | film
    record_id: str
    verification: str
    order: int  # issue reading order (beats and rules); 0 for film links
    beat_kinds: tuple[str, ...] = ()
    spoiler: bool = False
    film: str = ""


@dataclass
class BankIndex:
    facts: dict[str, Fact] = field(default_factory=dict)
    record_ids: dict[str, list[Path]] = field(default_factory=dict)
    prefixes: dict[str, list[Path]] = field(default_factory=dict)
    idea_ids: dict[str, list[Path]] = field(default_factory=dict)


def build_index(loaded: list[Loaded]) -> BankIndex:
    index = BankIndex()
    for item in loaded:
        rec = item.data
        if not isinstance(rec, dict):
            continue
        rid = str(rec.get("id") or "")
        if rid:
            index.record_ids.setdefault(rid, []).append(item.path)
        prefix = str(rec.get("prefix") or "")
        if prefix:
            index.prefixes.setdefault(prefix, []).append(item.path)
        order = {
            str(i.get("key")): i.get("reading_order")
            for i in as_list(rec.get("issues"))
            if isinstance(i, dict)
        }
        for beat in as_list(rec.get("story_beats")):
            if isinstance(beat, dict) and nonempty(beat.get("id")):
                index.facts.setdefault(
                    beat["id"],
                    Fact(
                        "beat",
                        rid,
                        str(beat.get("verification") or ""),
                        order.get(str(beat.get("issue"))) or 0,
                        tuple(str(k) for k in as_list(beat.get("kinds"))),
                    ),
                )
        for rule in as_list(rec.get("world_rules")):
            if isinstance(rule, dict) and nonempty(rule.get("id")):
                index.facts.setdefault(
                    rule["id"],
                    Fact("rule", rid, str(rule.get("verification") or ""), order.get(str(rule.get("issue"))) or 0),
                )
        for link in as_list(rec.get("screen_links")):
            if isinstance(link, dict) and nonempty(link.get("id")):
                index.facts.setdefault(
                    link["id"],
                    Fact(
                        "film",
                        rid,
                        str(link.get("verification") or ""),
                        0,
                        spoiler=bool(link.get("spoiler")),
                        film=str(link.get("film") or ""),
                    ),
                )
        for idea in as_list(rec.get("ideas")):
            if isinstance(idea, dict) and nonempty(idea.get("idea_id")):
                index.idea_ids.setdefault(idea["idea_id"], []).append(item.path)
    return index


def walk_strings(node: Any, path: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            yield from walk_strings(value, f"{path}.{key}" if path else key)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_strings(value, f"{path}[{index}]")
    elif isinstance(node, str):
        yield path, node


def walk_keys(node: Any, path: str = "") -> Iterable[tuple[str, str]]:
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{path}.{key}" if path else key
            yield here, key
            yield from walk_keys(value, here)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from walk_keys(value, f"{path}[{index}]")


class RecordChecker:
    """Cross-checks for one record. Collects errors and warnings."""

    def __init__(self, rec: dict[str, Any], path: Path, index: BankIndex, ctx: RepoContext):
        self.rec = rec
        self.path = path
        self.index = index
        self.ctx = ctx
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.prefix = str(rec.get("prefix") or "")
        self.issues: dict[str, dict[str, Any]] = {}
        self.order: dict[str, int] = {}
        self.beats: dict[str, dict[str, Any]] = {}
        self.beat_pos: dict[str, int] = {}
        self.cast: dict[str, dict[str, Any]] = {}
        self.rules: dict[str, dict[str, Any]] = {}
        self.films: dict[str, dict[str, Any]] = {}
        self.parts: dict[int, dict[str, Any]] = {}

    def err(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    # -- helpers ----------------------------------------------------------

    def beat_order(self, beat_id: str) -> int:
        beat = self.beats.get(beat_id)
        if beat is None:
            fact = self.index.facts.get(beat_id)
            return fact.order if fact else 0
        return self.order.get(str(beat.get("issue")), 0)

    def ledger_covers(self, issue_key: str) -> bool:
        """True when docs/marvel_paired_pipeline.json tracks this issue's series."""
        issue = self.issues.get(issue_key)
        series = self.ctx.ledger_series
        return bool(issue and series) and issue_label(issue).startswith(series + " #")

    def need_scriptable(self, where: str, beat_id: Any) -> None:
        """A beat a script shows or states as fact must be verified or panel_checked."""
        beat = self.beats.get(beat_id) if isinstance(beat_id, str) else None
        if beat is not None and beat.get("verification") not in SCRIPTABLE:
            self.err(f"{where}: {beat_id} is {beat.get('verification')}; scripts state only verified or panel_checked facts")

    def need_beat(self, where: str, beat_id: Any, *, local: bool = True) -> bool:
        if not nonempty(beat_id):
            return False
        if beat_id in self.beats:
            return True
        if not local and beat_id in self.index.facts and self.index.facts[beat_id].kind == "beat":
            return True
        self.err(f"{where}: beat {beat_id} does not exist in this record")
        return False

    def check_fact_entry(self, where: str, item: dict[str, Any], *, credits: bool = False) -> None:
        level = item.get("verification")
        sources = [s for s in as_list(item.get("sources")) if isinstance(s, str)]
        for url in sources:
            if STUDIO_DOC_RE.match(url):
                self.err(f"{where}: {url} is a studio doc; studio docs are never sources (cite what they cite)")
        if level != "verified":
            return
        if credits and any(_host_in(host_of(s), CREDIT_HOSTS) for s in sources):
            return  # the publisher's page or GCD verifies an issue's credits and dates
        families = {source_family(s) for s in sources if not STUDIO_DOC_RE.match(s)}
        if len(families) < 2:
            self.err(
                f"{where}: verified needs sources on two different sites, at least one not a wiki "
                f"(Wikipedia, Fandom, ComicVine and TV Tropes count as one); has {len(families)} (use single-source)"
            )

    # -- sections ---------------------------------------------------------

    def run(self) -> None:
        rec = self.rec
        rid = str(rec.get("id") or "")
        if rid and self.path.name != f"{rid}.json":
            self.err(f"file name must be {rid}.json")
        if rid in RESERVED_IDS:
            self.err(f"id {rid!r} is reserved")
        if rid and len(self.index.record_ids.get(rid, [])) > 1:
            self.err(f"id {rid} is used by more than one record")
        if self.prefix and len(self.index.prefixes.get(self.prefix, [])) > 1:
            self.err(f"prefix {self.prefix} is used by more than one record")
        if word_count(rec.get("logline") or "") > MAX_LOGLINE_WORDS:
            self.err(f"logline has {word_count(rec.get('logline'))} words, limit {MAX_LOGLINE_WORDS}")
        self.check_issues()
        self.check_cast()
        self.check_beats()
        self.check_rules()
        self.check_films()
        self.check_cautions()
        self.check_doom()
        self.check_ruled_out()
        self.check_parts()
        self.check_ideas()
        self.check_text_rules()

    def check_issues(self) -> None:
        seen_orders: dict[int, str] = {}
        for i, issue in enumerate(as_list(self.rec.get("issues"))):
            if not isinstance(issue, dict):
                continue
            where = f"issues[{i}]"
            key = str(issue.get("key") or "")
            if key in self.issues:
                self.err(f"{where}: issue key {key} is used twice")
            if key in ("rule", "film"):
                self.err(f"{where}: issue key {key} is reserved")
            self.issues[key] = issue
            order = issue.get("reading_order")
            if isinstance(order, int) and not isinstance(order, bool):
                if order in seen_orders:
                    self.err(f"{where}: reading_order {order} is also used by issue {seen_orders[order]}")
                seen_orders[order] = key
                self.order[key] = order
            app = as_dict(issue.get("in_marvel_app"))
            if app.get("status") in ("yes", "no") and not nonempty(app.get("checked_on")):
                self.err(f"{where}.in_marvel_app: {app.get('status')} needs checked_on")
            self.check_fact_entry(f"{where} ({issue_label(issue)})", issue, credits=True)
        orders = [self.order[k] for k in self.issues if k in self.order]
        if orders != sorted(orders):
            self.err("issues must be listed in reading_order")

    def check_cast(self) -> None:
        for i, member in enumerate(as_list(self.rec.get("cast"))):
            if not isinstance(member, dict):
                continue
            cid = str(member.get("id") or "")
            if cid in self.cast:
                self.err(f"cast[{i}]: cast id {cid} is used twice")
            self.cast[cid] = member

    def check_beats(self) -> None:
        beats = [b for b in as_list(self.rec.get("story_beats")) if isinstance(b, dict)]
        pattern = re.compile(r"^" + re.escape(self.prefix) + r"-([a-z0-9]{1,8})-b[0-9]{2}$")
        for pos, beat in enumerate(beats):
            bid = str(beat.get("id") or "")
            where = f"story_beats {bid or pos}"
            if bid in self.beats:
                self.err(f"{where}: beat id {bid} is used twice")
                continue
            self.beats[bid] = beat
            self.beat_pos.setdefault(bid, pos)
            key = str(beat.get("issue") or "")
            if key not in self.issues:
                self.err(f"{where}: issue {key} is not in issues")
            match = pattern.match(bid)
            if not match:
                self.err(f"{where}: id must be {self.prefix}-<issue key>-bNN")
            elif match.group(1) != key:
                self.err(f"{where}: id names issue {match.group(1)} but the beat's issue is {key}")
            for cid in as_list(beat.get("cast")):
                if cid not in self.cast:
                    self.err(f"{where}: cast id {cid} is not in cast")
            kinds = as_list(beat.get("kinds"))
            if "set_piece" in kinds:
                picture = beat.get("picture")
                if not nonempty(picture):
                    self.err(f"{where}: set_piece beats need a picture")
                elif word_count(picture) > MAX_PICTURE_WORDS:
                    self.err(f"{where}: picture has {word_count(picture)} words, limit {MAX_PICTURE_WORDS}")
            self.check_fact_entry(where, beat)
            has_page = False
            located = False
            for p, panel in enumerate(as_list(beat.get("panels"))):
                panel = as_dict(panel)
                if panel.get("page") is not None:
                    has_page = True
                    if panel.get("panel") is None and not nonempty(panel.get("region")):
                        self.err(f"{where}.panels[{p}]: page needs panel or region")
                    else:
                        located = True
                elif panel.get("panel") is not None or nonempty(panel.get("region")):
                    self.err(f"{where}.panels[{p}]: panel or region needs a page")
            if has_page and not nonempty(self.rec.get("page_basis")):
                self.err(f"{where}: panels have page numbers, so the record needs page_basis")
            if beat.get("verification") == "panel_checked" and not located:
                self.err(f"{where}: panel_checked needs a panel with page and panel or region")
        last = 0
        for beat in beats:
            order = self.order.get(str(beat.get("issue")), 0)
            if order < last:
                self.err(f"story_beats must follow reading order; {beat.get('id')} comes after a later issue")
                break
            last = order
        for bid, beat in self.beats.items():
            for target in as_list(beat.get("sets_up")):
                if self.need_beat(f"story_beats {bid}.sets_up", target) and self.beat_pos[target] <= self.beat_pos[bid]:
                    self.err(f"story_beats {bid}.sets_up: {target} must come later in the story")
            for target in as_list(beat.get("pays_off")):
                if self.need_beat(f"story_beats {bid}.pays_off", target) and self.beat_pos[target] >= self.beat_pos[bid]:
                    self.err(f"story_beats {bid}.pays_off: {target} must come earlier in the story")

    def check_rules(self) -> None:
        for rule in as_list(self.rec.get("world_rules")):
            if not isinstance(rule, dict):
                continue
            rid = str(rule.get("id") or "")
            where = f"world_rules {rid}"
            if rid in self.rules:
                self.err(f"{where}: id is used twice")
            self.rules[rid] = rule
            if not rid.startswith(self.prefix + "-rule-"):
                self.err(f"{where}: id must start with {self.prefix}-rule-")
            if str(rule.get("issue")) not in self.issues:
                self.err(f"{where}: issue {rule.get('issue')} is not in issues")
            self.check_fact_entry(where, rule)

    def check_films(self) -> None:
        for link in as_list(self.rec.get("screen_links")):
            if not isinstance(link, dict):
                continue
            fid = str(link.get("id") or "")
            where = f"screen_links {fid}"
            if fid in self.films:
                self.err(f"{where}: id is used twice")
            self.films[fid] = link
            if not fid.startswith(self.prefix + "-film-"):
                self.err(f"{where}: id must start with {self.prefix}-film-")
            for bid in as_list(link.get("beats")):
                self.need_beat(f"{where}.beats", bid)
            self.check_fact_entry(where, link)

    def check_cautions(self) -> None:
        for i, item in enumerate(as_list(as_dict(self.rec.get("canon_cautions")).get("items"))):
            if not isinstance(item, dict):
                continue
            for key in as_list(item.get("issues")):
                if key not in self.issues:
                    self.err(f"canon_cautions.items[{i}]: issue {key} is not in issues")
            self.check_fact_entry(f"canon_cautions.items[{i}]", item)

    def check_doom(self) -> None:
        doom = self.rec.get("doom_in_canon")
        if doom is None:
            if self.rec.get("publisher") == "Marvel":
                self.err("doom_in_canon is required on Marvel records")
            return
        doom = as_dict(doom)
        beats = as_list(doom.get("beats"))
        if doom.get("outcome") == "absent" and beats:
            self.err("doom_in_canon: outcome absent lists no beats")
        if doom.get("outcome") in ("wins", "loses", "mixed") and not beats:
            self.err("doom_in_canon: name the beats that show Doom's outcome")
        for bid in beats:
            self.need_beat("doom_in_canon.beats", bid)

    def check_ruled_out(self) -> None:
        for i, item in enumerate(as_list(as_dict(self.rec.get("ruled_out")).get("items"))):
            if not isinstance(item, dict):
                continue
            where = f"ruled_out.items[{i}]"
            if "already_made" in as_list(item.get("reasons")):
                vid = item.get("video_id")
                if not nonempty(vid):
                    self.err(f"{where}: already_made needs the public video_id")
                elif self.ctx.published_ids and vid not in self.ctx.published_ids:
                    self.warn(f"{where}: video {vid} is not in docs/data.json (fine if it is another channel's)")

    def check_parts(self) -> None:
        last_part = 0
        last_order = 0
        for i, part in enumerate(as_list(self.rec.get("clt_parts"))):
            if not isinstance(part, dict):
                continue
            number = part.get("part")
            where = f"clt_parts part {number if number is not None else i}"
            if isinstance(number, int):
                if number in self.parts:
                    self.err(f"{where}: part number is used twice")
                self.parts[number] = part
                if number <= last_part:
                    self.err(f"{where}: parts must be listed in order")
                last_part = number
            key = str(part.get("issue") or "")
            if key not in self.issues:
                self.err(f"{where}: issue {key} is not in issues")
                continue
            own = self.order.get(key, 0)
            if own <= last_order:
                self.err(f"{where}: parts must follow reading order")
            last_order = own
            ledger_id = part.get("ledger_id")
            if nonempty(ledger_id) and self.ctx.ledger and ledger_id not in self.ctx.ledger:
                if self.ledger_covers(key):
                    self.err(f"{where}: ledger_id {ledger_id} is not in docs/marvel_paired_pipeline.json")
                else:
                    self.warn(f"{where}: ledger_id {ledger_id} is a planned id; the ledger covers only {self.ctx.ledger_series}")
            checklist = as_dict(part.get("checklist"))
            title_character = checklist.get("title_character")
            if nonempty(title_character):
                member = self.cast.get(title_character)
                if member is None:
                    self.err(f"{where}.checklist.title_character: {title_character} is not in cast")
                elif member.get("kind") != "character":
                    self.err(f"{where}.checklist.title_character: {title_character} is a {member.get('kind')}, not one named character")
            for field_name in ("peak_event", "idea_panel", "late_turn"):
                bid = checklist.get(field_name)
                if self.need_beat(f"{where}.checklist.{field_name}", bid) and self.beats[bid].get("issue") != key:
                    self.err(f"{where}.checklist.{field_name}: {bid} must come from this part's issue {key}")
            rule = checklist.get("rule_break")
            if nonempty(rule) and rule not in self.rules:
                self.err(f"{where}.checklist.rule_break: {rule} is not in world_rules")
            cold = as_dict(part.get("cold_open")).get("beat")
            if self.need_beat(f"{where}.cold_open", cold) and self.beats[cold].get("issue") != key:
                self.err(f"{where}.cold_open: {cold} must come from this part's issue {key}")
            shorts = as_list(part.get("short_beats"))
            for bid in shorts:
                if self.need_beat(f"{where}.short_beats", bid) and self.beat_order(bid) > own:
                    self.err(f"{where}.short_beats: {bid} is from a later issue (Comics Lane Truth never skips ahead)")
            if shorts and not any(self.beats.get(b, {}).get("issue") == key for b in shorts):
                self.err(f"{where}.short_beats: at least one beat must come from this part's issue")
            cliff = part.get("cliffhanger")
            if part.get("final") is True and cliff is not None:
                self.err(f"{where}: a final part has no cliffhanger")
            if part.get("final") is not True and cliff is None:
                self.err(f"{where}: needs a cliffhanger, or final: true on the last part")
            cliff_beat = as_dict(cliff).get("beat")
            if self.need_beat(f"{where}.cliffhanger", cliff_beat) and self.beat_order(cliff_beat) < own:
                self.err(f"{where}.cliffhanger: {cliff_beat} is from an earlier issue")
            for c, chapter in enumerate(as_list(part.get("long_form_chapters"))):
                for bid in as_list(as_dict(chapter).get("beats")):
                    if self.need_beat(f"{where}.long_form_chapters[{c}]", bid) and self.beat_order(bid) > own:
                        self.err(f"{where}.long_form_chapters[{c}]: {bid} is from a later issue")

    # -- ideas ------------------------------------------------------------

    def check_ideas(self) -> None:
        doom_hows: dict[str, str] = {}
        for i, idea in enumerate(as_list(self.rec.get("ideas"))):
            if isinstance(idea, dict):
                self.check_idea(idea, i, doom_hows)

    def check_idea(self, idea: dict[str, Any], i: int, doom_hows: dict[str, str]) -> None:
        iid = str(idea.get("idea_id") or i)
        where = f"ideas {iid}"
        channel = str(idea.get("channel") or "")
        frame = str(idea.get("frame") or "")
        lane = CHANNELS.get(channel)
        if not iid.startswith(self.prefix + "-"):
            self.err(f"{where}: idea_id must start with {self.prefix}-")
        if len(self.index.idea_ids.get(iid, [])) > 1:
            self.err(f"{where}: idea_id is used more than once in the bank")
        if lane is None:
            return
        if frame and frame not in lane["frames"]:
            self.err(f"{where}: frame {frame} is not allowed on {channel} (allowed: {', '.join(lane['frames'])})")

        # Titles (the schema enforces the 40-character cap)
        for key in ("title_en", "title_es"):
            title = idea.get(key)
            if not nonempty(title):
                continue
            if "#" in title:
                self.err(f"{where}.{key}: no hashtags in titles")
            made = self.ctx.published_titles.get(normalize_title(title))
            result_id = as_dict(as_dict(idea.get("success")).get("result")).get("video_id")
            if made is not None and made != result_id:
                # A warning, not an error: once this card's own video goes out, its title is published too.
                self.warn(
                    f"{where}.{key}: matches published video {made} ({title!r}); pick a new angle, "
                    "or set success.result.video_id if this card made it"
                )
        if channel in TITLE_ES_CHANNELS and not nonempty(idea.get("title_es")):
            self.err(f"{where}: title_es is required on {channel} (Multiverso mirrors it)")

        # Opening line
        opening = str(idea.get("opening_line") or "")
        words = word_count(opening)
        if words > MAX_OPENING_WORDS:
            self.err(f"{where}.opening_line: {words} words, limit {MAX_OPENING_WORDS}")
        if channel == "multiverse-what-ifs" and opening:
            names = self.ctx.household_names
            found = [n for n in names if name_in_text(n, opening)]
            if not found:
                self.err(f"{where}.opening_line: name a household name from channels/multiverse-what-ifs/channel.json hook list")
            else:
                if not any(name_in_text(n, " ".join(opening.split()[:5])) for n in names):
                    self.warn(f"{where}.opening_line: the household name should land in the first 5 words")
                if all(fold(n) in DOOM_NAMES for n in found):
                    self.warn(
                        f"{where}.opening_line: Doom is the only household name; Doom's name passes the gate on every "
                        "pitch, so name the challenger (or its household_bridge) too"
                    )
        if frame == "canon_part" and "?" in opening:
            self.err(f"{where}.opening_line: Comics Lane Truth narration asks no questions")
        if frame == "film_question" and "?" not in opening:
            self.err(f"{where}.opening_line: a film_question opens on the question")

        # Set pieces and twist. Canon set pieces and a canon twist are shown as fact,
        # so they meet the same verification bar as facts_used.
        pieces = as_list(idea.get("set_pieces"))
        for s, piece in enumerate(pieces):
            if isinstance(piece, str):
                if self.need_beat(f"{where}.set_pieces", piece):
                    if "set_piece" not in as_list(self.beats[piece].get("kinds")):
                        self.err(f"{where}.set_pieces: {piece} is not a set_piece beat (add kind set_piece and a picture)")
                    self.need_scriptable(f"{where}.set_pieces", piece)
            elif isinstance(piece, dict) and frame not in INVENTION_FRAMES:
                self.err(f"{where}.set_pieces[{s}]: invented set pieces are only for what_if and film_gap_story")
        if len(pieces) < lane.get("min_set_pieces", 1):
            self.err(f"{where}.set_pieces: {lane['name']} cards need {lane['min_set_pieces']} to 3 set pieces (the escalating steps)")
        twist = as_dict(idea.get("twist"))
        if twist.get("invented") is True:
            if frame not in INVENTION_FRAMES:
                self.err(f"{where}.twist: an invented twist is only for what_if and film_gap_story")
            if nonempty(twist.get("beat")):
                self.need_beat(f"{where}.twist", twist.get("beat"))
        elif not nonempty(twist.get("beat")):
            self.err(f"{where}.twist: name the canon beat, or set invented: true on what_if and film_gap_story")
        elif self.need_beat(f"{where}.twist", twist.get("beat")):
            self.need_scriptable(f"{where}.twist", twist.get("beat"))

        # Closer
        closer = as_dict(idea.get("closer"))
        ctype = closer.get("type")
        if nonempty(ctype) and ctype not in lane["closers"]:
            self.err(f"{where}.closer: type {ctype} is not allowed on {channel} (allowed: {', '.join(lane['closers'])})")
        line = str(closer.get("line") or "")
        if any(p.search(line) for p in CTA_PATTERNS):
            self.err(f"{where}.closer: no Subscribe CTA")
        for phrase in self.ctx.forbidden_phrases.get(channel, ()):
            if fold(phrase) in fold(line):
                self.err(f"{where}.closer: uses the forbidden phrase {phrase!r}")

        # Facts used
        used = as_list(idea.get("facts_used"))
        films_used: list[Fact] = []
        for fid in used:
            fact = self.index.facts.get(fid) if isinstance(fid, str) else None
            if fact is None:
                self.err(f"{where}.facts_used: {fid} does not exist in the bank")
                continue
            if fact.verification not in SCRIPTABLE:
                self.err(f"{where}.facts_used: {fid} is {fact.verification}; scripts state only verified or panel_checked facts")
            if fact.kind == "film":
                films_used.append(fact)
        if frame in FILM_FRAMES and not films_used:
            self.err(f"{where}.facts_used: a {frame} idea cites the film fact it starts from (a screen_links id)")
        if any(f.spoiler and "doomsday" in fold(f.film) for f in films_used) and idea.get("doomsday_spoiler") is not True:
            self.err(f"{where}: uses a Doomsday spoiler film fact, so doomsday_spoiler must be true")

        # Lane-specific fields
        if frame != "what_if":
            for key in WHAT_IF_ONLY_FIELDS:
                if key in idea:
                    self.err(f"{where}.{key}: only what_if ideas carry this field")
        if frame == "canon_part":
            part_no = idea.get("clt_part")
            if part_no is None:
                self.err(f"{where}: a canon_part idea names its clt_part")
            elif part_no not in self.parts:
                self.err(f"{where}.clt_part: part {part_no} is not in clt_parts")
            else:
                own = self.order.get(str(self.parts[part_no].get("issue")), 0)
                refs = [p for p in as_list(idea.get("set_pieces")) if isinstance(p, str)]
                refs += [twist.get("beat")] if nonempty(twist.get("beat")) else []
                refs += [f for f in used if isinstance(f, str) and f in self.beats]
                for bid in refs:
                    if bid in self.beats and self.beat_order(bid) > own:
                        self.err(f"{where}: {bid} is from a later issue than part {part_no} (no spoilers ahead)")
        elif "clt_part" in idea:
            self.err(f"{where}.clt_part: only canon_part ideas carry this field")
        if frame == "what_if":
            self.check_what_if(idea, where, channel, lane, doom_hows)
        elif "doom_ending" in idea and not lane["doom"]:
            self.err(f"{where}.doom_ending: Doom endings are for Multiverse What Ifs and Multiverso only")
        if frame == "versus":
            self.check_versus(idea, where, channel, opening, line)
        elif "versus" in idea:
            self.err(f"{where}.versus: only versus ideas carry this field")
        self.check_success(idea, where)

    def check_what_if(self, idea: dict[str, Any], where: str, channel: str, lane: dict[str, Any], doom_hows: dict[str, str]) -> None:
        for key in ("what_if_premise", "canon_vs_twist", "canon_beat_id", "divergence_type", "market_check"):
            if key not in idea:
                self.err(f"{where}: what_if ideas need {key}")
        canon = idea.get("canon_beat_id")
        canon_issue: dict[str, Any] = {}
        if self.need_beat(f"{where}.canon_beat_id", canon):
            level = self.beats[canon].get("verification")
            if level not in SCRIPTABLE:
                self.err(f"{where}.canon_beat_id: {canon} is {level}; the Canon half needs a verified or panel_checked beat")
            canon_issue = self.issues.get(str(self.beats[canon].get("issue")), {})
            cited = re.match(r"^Canon \((.+?)\):", str(idea.get("canon_vs_twist") or ""))
            number = str(canon_issue.get("number") or "")
            if cited and number and not re.search(r"#\s*" + re.escape(number) + r"(?![0-9A-Za-z])", cited.group(1)):
                self.err(f"{where}.canon_vs_twist: the Canon half must cite the canon beat's issue, {issue_label(canon_issue)}")
        if idea.get("divergence_type") == "arrival":
            self.warn(f"{where}: divergence_type arrival goes to review (risk of a thin retelling with characters swapped in)")
        if lane["doom"]:
            doom = idea.get("doom_ending")
            if not isinstance(doom, dict):
                self.err(f"{where}: what_if ideas on {channel} need doom_ending (Doom gets the win or the last word)")
            else:
                how = fold(str(doom.get("how") or "")).strip()
                if how and how in doom_hows:
                    self.warn(f"{where}.doom_ending.how repeats {doom_hows[how]}; vary how Doom wins across a run")
                doom_hows.setdefault(how, str(idea.get("idea_id")))
        elif "doom_ending" in idea:
            self.err(f"{where}.doom_ending: Doom endings are for Multiverse What Ifs and Multiverso only")
        # Pairing: Multiverse What Ifs and Multiverso spin each What-If off one
        # Comics Lane Truth Short (STUDIO_STRATEGY section on the Marvel workflow).
        source = idea.get("source_clt_episode")
        if channel in PAIRED_CHANNELS and not nonempty(source):
            self.err(f"{where}: what_if ideas on {channel} need source_clt_episode (the Comics Lane Truth Short they spin off)")
        if not nonempty(source):
            return
        part = next((p for p in self.parts.values() if p.get("ledger_id") == source), None)
        ledger_row = self.ctx.ledger.get(source)
        canon_key = str(self.beats[canon].get("issue")) if canon in self.beats else ""
        if part is None and ledger_row is None:
            if canon_key and not self.ledger_covers(canon_key) and self.ctx.ledger:
                self.warn(
                    f"{where}.source_clt_episode: {source} is a planned id (no ledger covers {canon_issue.get('series')} yet); "
                    "the card stays unpublishable until that Short exists"
                )
            else:
                self.err(f"{where}.source_clt_episode: {source} is not in clt_parts or the ledger")
        elif part is not None:
            if canon_key and canon_key != str(part.get("issue")):
                self.err(f"{where}.canon_beat_id: {canon} must come from the paired part's issue {part.get('issue')}")
        elif (
            canon_key
            and isinstance(ledger_row.get("issue"), int)
            and self.ledger_covers(canon_key)
            and str(ledger_row.get("issue")) != str(canon_issue.get("number"))
        ):
            self.err(f"{where}.canon_beat_id: {canon} must come from {self.ctx.ledger_series} #{ledger_row.get('issue')}")

    def check_versus(self, idea: dict[str, Any], where: str, channel: str, opening: str, closer_line: str) -> None:
        versus = idea.get("versus")
        if not isinstance(versus, dict):
            self.err(f"{where}: versus ideas need the versus matchup")
            return
        fighters = [str(f) for f in as_list(versus.get("fighters"))]
        winner = str(versus.get("winner") or "")
        if winner and winner not in fighters:
            self.err(f"{where}.versus.winner: {winner!r} must be one of the fighters")
        thanos = [f for f in fighters if name_in_text("thanos", f)]
        condition = versus.get("condition")
        if thanos and condition == "n/a":
            self.err(f"{where}.versus.condition: Thanos is in it, so pick stones or no_stones")
        if condition in ("stones", "no_stones") and not thanos:
            self.err(f"{where}.versus.condition: {condition} applies only when Thanos fights")
        if thanos and condition == "stones" and (winner not in thanos or versus.get("basis") != "thanos_rule"):
            self.err(f"{where}.versus: Thanos with the Infinity Stones must win (basis thanos_rule)")
        if versus.get("basis") == "thanos_rule" and condition != "stones":
            self.err(f"{where}.versus.basis: thanos_rule applies only with the Stones")
        if versus.get("basis") == "cited_feats":
            feats = [
                f
                for f in as_list(idea.get("facts_used"))
                if f in self.index.facts and set(self.index.facts[f].beat_kinds) & {"feat", "fight"}
            ]
            if not feats:
                self.err(f"{where}: cited_feats needs at least one feat or fight beat in facts_used")
        missing = [f for f in fighters if not short_name_in_text(f, opening)]
        if missing:
            message = f"{where}.opening_line: name both fighters (missing {', '.join(missing)})"
            if channel == "crossover-clash":
                self.err(message)
            else:
                self.warn(message)
        if winner and as_dict(idea.get("closer")).get("type") == "names_winner" and not short_name_in_text(winner, closer_line):
            self.err(f"{where}.closer: a names_winner closer says the winner ({winner})")

    def check_success(self, idea: dict[str, Any], where: str) -> None:
        success = as_dict(idea.get("success"))
        passes = as_dict(success.get("pass_views"))
        values = [v for v in (passes.get(w) for w in ("24h", "72h", "7d")) if isinstance(v, int)]
        if values != sorted(values):
            self.err(f"{where}.success.pass_views: must not fall from 24h to 72h to 7d")
        strong = as_dict(success.get("strong_views"))
        for window in ("24h", "72h", "7d"):
            s, p = strong.get(window), passes.get(window)
            if isinstance(s, int) and isinstance(p, int) and s < p:
                self.err(f"{where}.success.strong_views.{window}: below the pass line")
        base = as_dict(success.get("baseline")).get("views_72h")
        if isinstance(base, int) and isinstance(passes.get("72h"), int) and passes["72h"] <= base:
            self.warn(f"{where}.success: the 72h pass line does not beat the baseline")
        eval_id = success.get("eval_id")
        if nonempty(eval_id) and self.ctx.eval_ids and eval_id not in self.ctx.eval_ids:
            self.warn(f"{where}.success.eval_id: {eval_id} is not in docs/evals.json yet")
        result = success.get("result")
        if isinstance(result, dict) and result.get("outcome") in ("pass", "miss") and not nonempty(result.get("video_id")):
            self.err(f"{where}.success.result: an outcome needs the public video_id")

    # -- whole-record text rules -----------------------------------------

    def check_text_rules(self) -> None:
        for path, key in walk_keys(self.rec):
            if re.sub(r"[_\-\s]", "", key.lower()) in STUDIO_ONLY_KEYS:
                self.err(f"{path}: {key} is a YouTube Studio-only metric; the bank holds public numbers only")
        for path, text in walk_strings(self.rec):
            if URL_RE.match(text):
                continue
            if IMAGE_RE.search(text):
                self.err(f"{path}: comic panels and images are never embedded; cite page and panel instead")
            if any(pattern.search(text) for pattern in STUDIO_TEXT_RES):
                self.err(f"{path}: quotes a YouTube Studio-only number; keep those private")
            if re.search(r"(?:^|\.)(?:title|issue_title|title_en|title_es)$", path):
                continue  # titles are names, not prose
            for pattern in QUOTE_RES:
                for match in pattern.finditer(text):
                    if word_count(match.group(1)) >= 5:
                        self.err(f"{path}: quoted passage of {word_count(match.group(1))} words looks like dialogue or a copied caption; paraphrase it")


# --------------------------------------------------------------------------
# Validation driver


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    records: list[dict[str, Any]] = field(default_factory=list)
    checked: int = 0


def display_path(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def validate(paths: list[Path] | None, root: Path = REPO_ROOT, ctx: RepoContext | None = None) -> Report:
    """Validate the given record files (default: every record in the bank)."""
    ctx = ctx or load_repo_context()
    schema = load_schema()
    bank = bank_files(root)
    targets = paths if paths else bank
    seen: set[Path] = set()
    every: list[Path] = []
    for path in list(bank) + list(targets):
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            every.append(path)
    loaded = load_files(every)
    by_path = {item.path.resolve(): item for item in loaded}
    index = build_index(loaded)
    report = Report()
    for path in targets:
        item = by_path[path.resolve()]
        name = display_path(path, root)
        report.checked += 1
        if item.error:
            report.errors.append(f"{name}: {item.error}")
            continue
        problems = schema_errors(item.data, schema, schema, "$")
        shape_broken = not isinstance(item.data, dict) or any(
            p.startswith("$: missing required field") or re.match(r"^\$\.[a-z_]+: expected ", p) for p in problems
        )
        if shape_broken:
            problems.append("cross-checks skipped until the record's top-level shape is fixed")
        else:
            checker = RecordChecker(item.data, path, index, ctx)
            try:
                checker.run()
            except Exception as exc:  # defensive: a malformed record must not crash CI
                checker.err(f"could not finish cross-checks ({type(exc).__name__}: {exc})")
            problems += checker.errors
            report.warnings.extend(f"{name}: {w}" for w in checker.warnings)
            if not problems:
                report.records.append(item.data)
        report.errors.extend(f"{name}: {p}" for p in problems)
    return report


# --------------------------------------------------------------------------
# Build: dashboard feed and wiki pages


def record_maps(rec: dict[str, Any]) -> dict[str, Any]:
    issues = {str(i["key"]): i for i in rec.get("issues", [])}
    beats = {b["id"]: b for b in rec.get("story_beats", [])}
    cast = {c["id"]: c for c in rec.get("cast", [])}
    return {"issues": issues, "beats": beats, "cast": cast}


def full_links(rec: dict[str, Any]) -> dict[str, dict[str, list[str]]]:
    """sets_up and pays_off filled in both directions, in story order."""
    pos = {b["id"]: n for n, b in enumerate(rec.get("story_beats", []))}
    links = {bid: {"sets_up": set(), "pays_off": set()} for bid in pos}
    for beat in rec.get("story_beats", []):
        for target in beat.get("sets_up", []):
            links[beat["id"]]["sets_up"].add(target)
            links[target]["pays_off"].add(beat["id"])
        for target in beat.get("pays_off", []):
            links[beat["id"]]["pays_off"].add(target)
            links[target]["sets_up"].add(beat["id"])
    return {
        bid: {key: sorted(values, key=lambda b: pos[b]) for key, values in pair.items()}
        for bid, pair in links.items()
    }


def mirror_channels(idea: dict[str, Any]) -> list[str]:
    mirror = CHANNELS.get(idea.get("channel"), {}).get("mirror")
    return [mirror] if mirror and nonempty(idea.get("title_es")) else []


def ordered_ideas(records: list[dict[str, Any]]) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    channel_rank = {slug: n for n, slug in enumerate(CHANNELS)}
    pairs = [(rec, idea) for rec in records for idea in rec.get("ideas", [])]
    pairs.sort(key=lambda p: (channel_rank.get(p[1]["channel"], 99), p[0]["id"], p[1]["idea_id"]))
    return pairs


def feed_record(rec: dict[str, Any]) -> dict[str, Any]:
    out = copy.deepcopy(rec)
    maps = record_maps(rec)
    links = full_links(rec)
    labels = {key: issue_label(issue) for key, issue in maps["issues"].items()}
    for issue in out.get("issues", []):
        issue["label"] = labels[str(issue["key"])]
    first_seen: dict[str, str] = {}
    for beat in out.get("story_beats", []):
        beat["issue_label"] = labels.get(str(beat["issue"]), str(beat["issue"]))
        beat["sets_up"] = links[beat["id"]]["sets_up"]
        beat["pays_off"] = links[beat["id"]]["pays_off"]
        for cid in beat.get("cast", []):
            first_seen.setdefault(cid, beat["issue_label"])
    for member in out.get("cast", []):
        member["first_seen"] = first_seen.get(member["id"])
    verification: dict[str, int] = {level: 0 for level in VERIFICATION_LEVELS}
    for beat in rec.get("story_beats", []):
        verification[beat["verification"]] += 1
    out["counts"] = {
        "issues": len(rec.get("issues", [])),
        "story_beats": len(rec.get("story_beats", [])),
        "ideas": len(rec.get("ideas", [])),
        "beats_by_verification": verification,
    }
    out["channels"] = sorted({i["channel"] for i in rec.get("ideas", [])} | {m for i in rec.get("ideas", []) for m in mirror_channels(i)})
    out["wiki_page"] = f"{WIKI_DIR}/{rec['id']}.md"
    return out


def build_feed(records: list[dict[str, Any]]) -> dict[str, Any]:
    """The dashboard feed. Depends only on the records, so edits elsewhere never make it stale."""
    feed_records = [feed_record(rec) for rec in records]
    ideas = []
    for rec, idea in ordered_ideas(records):
        card = copy.deepcopy(idea)
        card["storyline_id"] = rec["id"]
        card["storyline_title"] = rec["title"]
        card["publisher"] = rec["publisher"]
        card["mirrors_to"] = mirror_channels(idea)
        card["wiki_page"] = f"{WIKI_DIR}/{rec['id']}.md"
        ideas.append(card)
    return {
        "schema_version": SCHEMA_VERSION,
        "generated_by": "scripts/storylines.py build",
        "source": f"{RECORDS_DIR}/*.json",
        "schema": "schemas/storyline.schema.json",
        "docs": "docs/STORYLINE_BANK.md",
        "counts": {
            "storylines": len(records),
            "story_beats": sum(len(r.get("story_beats", [])) for r in records),
            "ideas": len(ideas),
        },
        "labels": {
            "channels": {slug: {"name": info["name"], "frames": list(info["frames"]), "closers": list(info["closers"])} for slug, info in CHANNELS.items()},
            "frames": FRAME_LABELS,
            "verification": VERIFICATION_LABELS,
            "beat_kinds": list(BEAT_KINDS),
            "closer_types": list(CLOSER_TYPES),
        },
        "storylines": feed_records,
        "ideas": ideas,
    }


def md_escape(text: Any) -> str:
    return " ".join(str(text).split()).replace("|", "\\|")


def md_sources(urls: Iterable[str]) -> str:
    return ", ".join(f"[{host_of(u)}]({u})" for u in urls)


def yaml_scalar(value: Any) -> str:
    """A one-line YAML scalar, double-quoted when plain YAML would misread it (Avengers: Doomsday)."""
    text = " ".join(str(value).split())
    if re.search(r":(\s|$)|\s#|^[\[\]{}&*!|>'\"%@`,?:#-]|^$", text):
        return json.dumps(text, ensure_ascii=False)
    return text


def frontmatter(fields: list[tuple[str, Any]]) -> list[str]:
    lines = ["---"]
    for key, value in fields:
        if isinstance(value, list):
            lines.append(f"{key}: [{', '.join(yaml_scalar(v) for v in value)}]")
        else:
            lines.append(f"{key}: {yaml_scalar(value)}")
    lines.append("---")
    return lines


def tag_slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", fold(text)).strip("-")


def render_idea(lines: list[str], rec: dict[str, Any], idea: dict[str, Any], maps: dict[str, Any]) -> None:
    beats = maps["beats"]

    def beat_ref(bid: str) -> str:
        beat = beats.get(bid)
        return f"{bid} ({md_escape(beat['text'])})" if beat else bid

    lane = CHANNELS[idea["channel"]]
    mirrors = mirror_channels(idea)
    lines.append(f"### {idea['idea_id']}: {md_escape(idea['title_en'])}")
    lines.append("")
    channel_text = f"{lane['name']} (`{idea['channel']}`)"
    if mirrors:
        channel_text += f", mirrored on {CHANNELS[mirrors[0]]['name']} (`{mirrors[0]}`)"
    lines.append(f"- **Channel:** {channel_text}. **Frame:** {idea['frame']} ({FRAME_LABELS[idea['frame']]}). **Doomsday spoiler:** {'yes' if idea['doomsday_spoiler'] else 'no'}.")
    titles = f"EN \"{md_escape(idea['title_en'])}\" ({len(idea['title_en'])})"
    if idea.get("title_es"):
        titles += f"; ES \"{md_escape(idea['title_es'])}\" ({len(idea['title_es'])})"
    lines.append(f"- **Titles:** {titles}")
    lines.append(f"- **Opening line:** {md_escape(idea['opening_line'])}")
    lines.append(f"- **Hero, threat, stakes:** {md_escape(idea['hero_threat_stakes'])}")
    if idea.get("clt_part") is not None:
        lines.append(f"- **Comics Lane Truth part:** {idea['clt_part']}")
    if idea.get("what_if_premise"):
        lines.append(f"- **What-If premise:** {md_escape(idea['what_if_premise'])}")
    if idea.get("canon_vs_twist"):
        lines.append(f"- **Canon vs. Twist:** {md_escape(idea['canon_vs_twist'])}")
    if idea.get("canon_beat_id"):
        lines.append(f"- **Canon beat:** {beat_ref(idea['canon_beat_id'])}. **Divergence:** {idea.get('divergence_type', '-')}.")
    if idea.get("source_clt_episode"):
        lines.append(f"- **Spins off Comics Lane Truth:** {idea['source_clt_episode']} (publishes after it)")
    if idea.get("versus"):
        vs = idea["versus"]
        lines.append(
            f"- **Matchup:** {md_escape(' vs '.join(vs['fighters']))}. Condition: {vs['condition']}. "
            f"Winner: {md_escape(vs['winner'])} ({vs['basis']})."
        )
    pieces = []
    for piece in idea["set_pieces"]:
        if isinstance(piece, str):
            picture = beats.get(piece, {}).get("picture")
            pieces.append(f"{piece}" + (f" ({md_escape(picture)})" if picture else ""))
        else:
            pieces.append(f"invented: {md_escape(piece['picture'])}")
    lines.append(f"- **Set pieces:** {'; '.join(pieces)}")
    twist = idea["twist"]
    source = "invented" if twist.get("invented") else twist.get("beat", "-")
    lines.append(f"- **Twist ({source}):** {md_escape(twist['flip'])}")
    if idea.get("doom_ending"):
        lines.append(f"- **Doom ending ({idea['doom_ending']['kind']}):** {md_escape(idea['doom_ending']['how'])}")
    lines.append(f"- **Closer ({idea['closer']['type']}):** {md_escape(idea['closer']['line'])}")
    lines.append(f"- **Facts used:** {', '.join(idea['facts_used'])}")
    if idea.get("market_check"):
        mc = idea["market_check"]
        lines.append(f"- **Market check ({mc['checked_on']}):** {md_escape(mc['line'])} Sources: {md_sources(mc['sources'])}")
    success = idea["success"]
    base = success["baseline"]
    passes = success["pass_views"]
    text = f"- **Success ({success['format']}, public views):** pass at {windows_text(passes)}"
    if success.get("strong_views"):
        text += f"; strong at {windows_text(success['strong_views'])}"
    base_views = {"24h": base.get("views_24h"), "72h": base.get("views_72h")}
    text += f". Baseline: {md_escape(base['label'])}, {windows_text(base_views)} ({md_escape(base['source'])})."
    if success.get("eval_id"):
        text += f" Eval: {success['eval_id']}."
    lines.append(text)
    if mirrors:
        lines.append(f"- **{CHANNELS[mirrors[0]]['name']} mirror:** a separate upload, judged on that lane's own line in `docs/MEASURES_OF_SUCCESS.md`, not on the pass line above.")
    result = success.get("result")
    if result and result.get("video_id"):
        views = f"{windows_text(result['views'])}; " if result.get("views") else ""
        lines.append(
            f"- **Result:** [{result['video_id']}](https://www.youtube.com/watch?v={result['video_id']}): "
            f"{views}outcome {result['outcome'] or 'not read yet'}."
        )
    else:
        lines.append("- **Result:** not made yet.")
    if idea.get("notes"):
        lines.append(f"- **Notes:** {md_escape(idea['notes'])}")
    lines.append("")


def render_page(rec: dict[str, Any], known_ids: frozenset[str] = frozenset(), spinoffs: dict[str, list[dict[str, Any]]] | None = None) -> str:
    """One storyline's wiki page. `spinoffs` maps a Comics Lane Truth ledger id to the What-If cards (from any record) that spin off it."""
    maps = record_maps(rec)
    issues = maps["issues"]
    beats = maps["beats"]
    cast = maps["cast"]
    links = full_links(rec)
    labels = {key: issue_label(issue) for key, issue in issues.items()}
    ideas = rec.get("ideas", [])
    channels = sorted({i["channel"] for i in ideas} | {m for i in ideas for m in mirror_channels(i)})
    lines = frontmatter(
        [
            ("title", rec["title"]),
            ("type", "storyline"),
            ("storyline_id", rec["id"]),
            ("publisher", rec["publisher"]),
            ("tags", ["storyline-bank", tag_slug(rec["publisher"]), rec["id"]] + channels),
        ]
    )
    lines += [
        "",
        f"# {rec['title']}",
        "",
        f"> Generated by `scripts/storylines.py build` from [`{RECORDS_DIR}/{rec['id']}.json`](../../{RECORDS_DIR}/{rec['id']}.json). Edit the JSON, then rebuild. Field guide: [`docs/STORYLINE_BANK.md`](../../docs/STORYLINE_BANK.md).",
        "",
        "## At a glance",
        "",
        f"- **Logline:** {md_escape(rec['logline'])}",
        f"- **Publisher:** {rec['publisher']}. **Continuity:** {md_escape(rec['continuity'])}",
    ]
    researched = f"- **Researched:** {rec['researched_on']}"
    if rec.get("updated_on"):
        researched += f", updated {rec['updated_on']}"
    lines.append(researched + ". Sources were read on that date unless an item gives its own date.")
    counts = {level: 0 for level in VERIFICATION_LEVELS}
    for beat in rec["story_beats"]:
        counts[beat["verification"]] += 1
    mix = ", ".join(f"{n} {level}" for level, n in counts.items() if n)
    lines.append(f"- **Story beats:** {len(rec['story_beats'])} ({mix}). Scripts state only verified or panel_checked facts.")
    if ideas:
        per = {}
        for idea in ideas:
            per[idea["channel"]] = per.get(idea["channel"], 0) + 1
        lines.append("- **Idea cards:** " + ", ".join(f"{CHANNELS[c]['name']} {n}" for c, n in sorted(per.items(), key=lambda kv: list(CHANNELS).index(kv[0]))))
    else:
        lines.append("- **Idea cards:** none yet.")
    lines.append(f"- **Search this storyline:** `python3 scripts/storylines.py search \"<words>\" --storyline {rec['id']}`")
    lines.append("")

    lines += ["## Reading order", "", "| # | Issue | Title | On sale | Role | In Marvel app | Check |", "|---:|---|---|---|---|---|---|"]
    for issue in rec["issues"]:
        app = issue.get("in_marvel_app") or {"status": "unknown"}
        app_text = app["status"] + (f" ({app['checked_on']})" if app.get("checked_on") else "")
        lines.append(
            f"| {issue['reading_order']} | {md_escape(labels[str(issue['key'])])} | {md_escape(issue.get('issue_title', '-'))} | "
            f"{issue['on_sale']} | {issue['role']} | {app_text} | {issue['verification']} |"
        )
    lines.append("")
    credits = [i for i in rec["issues"] if i.get("writers") or i.get("artists") or i.get("note")]
    if credits:
        lines.append("Credits and notes:")
        lines.append("")
        for issue in credits:
            parts = []
            if issue.get("writers"):
                parts.append(("writer " if len(issue["writers"]) == 1 else "writers ") + ", ".join(issue["writers"]))
            if issue.get("artists"):
                parts.append(("artist " if len(issue["artists"]) == 1 else "artists ") + ", ".join(issue["artists"]))
            if issue.get("note"):
                parts.append(md_escape(issue["note"]))
            joined = "; ".join(parts).rstrip(".")
            lines.append(f"- {md_escape(labels[str(issue['key'])])}: {joined}. Sources: {md_sources(issue['sources'])}")
        lines.append("")

    if rec.get("world_rules"):
        lines += ["## World rules", ""]
        for rule in rec["world_rules"]:
            lines.append(
                f"- **{rule['id']}** ({md_escape(labels.get(str(rule['issue']), rule['issue']))}, {rule['verification']}): "
                f"{md_escape(rule['rule'])} Sources: {md_sources(rule['sources'])}"
            )
        lines.append("")

    lines += ["## Cast", ""]
    first_seen: dict[str, str] = {}
    for beat in rec["story_beats"]:
        for cid in beat.get("cast", []):
            first_seen.setdefault(cid, labels.get(str(beat["issue"]), ""))
    for member in rec["cast"]:
        text = f"- **{md_escape(member['on_air_name'])}** (`{member['id']}`, {member['kind']})"
        if member.get("version"):
            text += f": {md_escape(member['version'])}."
        else:
            text += "."
        extras = []
        if member.get("aliases"):
            extras.append("Also called " + ", ".join(md_escape(a) for a in member["aliases"]) + ".")
        if member.get("household_name"):
            extras.append(f"Household name: {md_escape(member['household_name'])}.")
        if member.get("household_bridge"):
            bridge = member["household_bridge"]
            extras.append(f"Hook bridge: say {md_escape(bridge['say'])}, {md_escape(bridge['link'])}.")
        if member.get("wants"):
            extras.append(f"Wants: {md_escape(member['wants'])}")
        if member.get("look"):
            extras.append(f"Look: {md_escape(member['look'])}")
        if member.get("pronunciation"):
            extras.append(f"Say it: {md_escape(member['pronunciation'])}.")
        if member.get("film_tie"):
            tie = member["film_tie"]
            shown = "appears in" if tie["appears"] else "does not appear in"
            extras.append(f"Film tie: {shown} {md_escape(tie['film'])} ([{host_of(tie['source'])}]({tie['source']}), read {tie['read_on']}).")
        if first_seen.get(member["id"]):
            extras.append(f"First beat: {md_escape(first_seen[member['id']])}.")
        if member.get("note"):
            extras.append(f"Note: {md_escape(member['note'])}")
        lines.append(text + (" " + " ".join(extras) if extras else ""))
    lines.append("")

    lines += [
        "## Story beats",
        "",
        f"{rec['title']} in reading order. Each beat: id · kinds · verification, then picture, cast, setup and payoff links, panels and sources.",
        "",
    ]
    current = None
    for beat in rec["story_beats"]:
        key = str(beat["issue"])
        if key != current:
            if current is not None:
                lines.append("")
            current = key
            issue = issues.get(key, {})
            lines += [f"### {labels.get(key, key)} ({issue.get('role', '-')})", ""]
        names = [cast[c]["on_air_name"] for c in beat.get("cast", []) if c in cast]
        lines.append(f"- **{beat['id']}** · {', '.join(beat['kinds'])} · {beat['verification']}: {md_escape(beat['text'])}")
        detail = []
        if beat.get("picture"):
            detail.append(f"Picture: {md_escape(beat['picture'])}.")
        if names:
            detail.append(f"Cast: {', '.join(md_escape(n) for n in names)}.")
        link = links[beat["id"]]
        if link["sets_up"]:
            detail.append(f"Sets up: {', '.join(link['sets_up'])}.")
        if link["pays_off"]:
            detail.append(f"Pays off: {', '.join(link['pays_off'])}.")
        if beat.get("safe_framing"):
            detail.append(f"Safe framing: {md_escape(beat['safe_framing'])}")
        if beat.get("counterpoint"):
            detail.append(f"Counterpoint: {md_escape(beat['counterpoint'])}")
        for panel in beat.get("panels", []):
            where_text = []
            if panel.get("page") is not None:
                where_text.append(f"p. {panel['page']}")
            if panel.get("panel") is not None:
                where_text.append(f"panel {panel['panel']}")
            if panel.get("region"):
                where_text.append(md_escape(panel["region"]))
            cue = panel.get("visual_subject") or panel.get("scene_cue") or ""
            flag = " (gore: pick another panel)" if panel.get("gore") else ""
            detail.append(f"Panel: {', '.join(where_text) or 'page pending'}, {panel.get('kind', 'comic_panel')}: {md_escape(cue)}{flag}.")
        detail.append(f"Sources: {md_sources(beat['sources'])}")
        lines.append("  " + " ".join(detail))
    lines.append("")

    doom = rec.get("doom_in_canon")
    if doom:
        lines += ["## Doom in canon", ""]
        lines.append(f"- **Outcome:** {doom['outcome']}. {md_escape(doom['summary'])}")
        if doom.get("beats"):
            lines.append(f"- **Beats:** {', '.join(doom['beats'])}")
        lines.append("")

    cautions = rec["canon_cautions"]
    lines += ["## Canon cautions", "", f"Checked {cautions['checked_on']}."]
    lines.append("")
    if not cautions["items"]:
        lines.append("- None found.")
    for item in cautions["items"]:
        text = f"- **Risk:** {md_escape(item['risk'])} **What the issues show:** {md_escape(item['what_the_issues_show'])}"
        if item.get("issues"):
            text += f" Issues: {', '.join(md_escape(labels.get(k, k)) for k in item['issues'])}."
        if item.get("do_not_say"):
            text += f" Do not say: {md_escape(item['do_not_say'])}"
        text += f" ({item['verification']}; sources: {md_sources(item['sources'])})"
        lines.append(text)
    lines.append("")

    ruled = rec["ruled_out"]
    lines += ["## Ruled out", "", f"Checked {ruled['checked_on']}.", ""]
    if not ruled["items"]:
        lines.append("- None found.")
    for item in ruled["items"]:
        text = f"- **{md_escape(item['pitch'])}** ({', '.join(item['reasons'])}): {md_escape(item['evidence'])}"
        if item.get("video_id"):
            text += f" Video: [{item['video_id']}](https://www.youtube.com/watch?v={item['video_id']})."
        lines.append(text)
    lines.append("")

    if rec.get("screen_links"):
        lines += ["## Film and screen links", "", "Film facts are labelled as film, never narrated as comic canon.", ""]
        for link in rec["screen_links"]:
            text = f"- **{link['id']}** · {md_escape(link['film'])} · {'spoiler' if link['spoiler'] else 'no spoiler'} · {link['verification']}: {md_escape(link['fact'])}"
            if link.get("beats"):
                text += f" Pairs with: {', '.join(link['beats'])}."
            text += f" Read {link['read_on']}. Sources: {md_sources(link['sources'])}"
            lines.append(text)
        lines.append("")

    if rec.get("clt_parts"):
        lines += ["## Comics Lane Truth parts", ""]
        for part in rec["clt_parts"]:
            label = labels.get(str(part["issue"]), part["issue"])
            lines += [f"### Part {part['part']}: {md_escape(label)}", ""]
            if part.get("ledger_id"):
                lines.append(f"- **Ledger:** {part['ledger_id']} (status and YouTube id live in `docs/marvel_paired_pipeline.json`)")
            key = str(part["issue"])
            cards = [i for i in ideas if i.get("clt_part") == part["part"]]
            cards += (spinoffs or {}).get(part.get("ledger_id") or "", [])
            if cards:
                lines.append("- **Idea cards for this part:** " + "; ".join(f"{i['idea_id']} ({md_escape(i['title_en'])})" for i in cards) + ". Read their notes before scripting.")
            warn = [c for c in rec["canon_cautions"]["items"] if key in [str(k) for k in c.get("issues", [])]]
            if warn:
                lines.append("- **Canon cautions for this issue** (details under Canon cautions):")
                for c in warn:
                    lines.append(f"  - {md_escape(c['risk'])}" + (f" Do not say: {md_escape(c['do_not_say'])}" if c.get("do_not_say") else ""))
            short_pos = {bid: n for n, bid in enumerate(part["short_beats"], start=1)}

            def checklist_beat(bid: str) -> str:
                if bid in short_pos:
                    return f"{bid} (short beat {short_pos[bid]} below)"
                return f"{bid}: {md_escape(beats[bid]['text'])}"

            cl = part["checklist"]
            title_char = cast.get(cl["title_character"], {}).get("on_air_name", cl["title_character"])
            lines.append(f"- **1. Title character:** {md_escape(title_char)}")
            lines.append(f"- **2. Peak event:** {checklist_beat(cl['peak_event'])}")
            if cl.get("stakes_aloud"):
                lines.append(f"- **3. Stakes said aloud:** {md_escape(cl['stakes_aloud'])}")
            if cl.get("rule_break"):
                rule = next((r for r in rec.get("world_rules", []) if r["id"] == cl["rule_break"]), None)
                lines.append(f"- **4. Rule break:** {cl['rule_break']}" + (f": {md_escape(rule['rule'])}" if rule else ""))
            if cl.get("idea_panel"):
                lines.append(f"- **5. Idea panel:** {checklist_beat(cl['idea_panel'])}")
            if cl.get("late_turn"):
                lines.append(f"- **6. Late turn:** {checklist_beat(cl['late_turn'])}")
            cold = part["cold_open"]
            lines.append(f"- **Cold open:** {cold['beat']}: {md_escape(cold['why_strangest'])}")
            lines.append("- **Short beats:**")
            for bid in part["short_beats"]:
                lines.append(f"  - {bid}: {md_escape(beats[bid]['text'])}")
            if part.get("cliffhanger"):
                cliff = part["cliffhanger"]
                lines.append(f"- **Cliffhanger:** {cliff['beat']}: {md_escape(cliff['tease'])}")
            if part.get("final"):
                lines.append("- **Final part:** the closer lands the last beat.")
            for c, chapter in enumerate(part.get("long_form_chapters", []), start=1):
                lines.append(f"- **Long-form chapter {c}:** {', '.join(chapter['beats'])}. {md_escape(chapter['why_it_matters'])}")
            lines.append("")

    if ideas:
        lines += ["## Idea cards", ""]
        for idea in sorted(ideas, key=lambda i: (list(CHANNELS).index(i["channel"]), i["idea_id"])):
            render_idea(lines, rec, idea, maps)

    if rec.get("audience_demand"):
        lines += ["## Audience demand", "", "Public numbers only, as read on the date shown. They go stale fast.", ""]
        for item in rec["audience_demand"]:
            channel = f" ({md_escape(item['channel'])})" if item.get("channel") else ""
            lines.append(f"- [{md_escape(item['title'])}]({item['url']}){channel}: {fmt_int(item['views'])} views, published {item['published']}, read {item['read_on']}.")
        lines.append("")

    if rec.get("continuity_links"):
        lines += ["## Continuity links", ""]
        phrases = {
            "leads_into": "leads into this story",
            "follows": "follows this story",
            "tie_in": "ties in to this story",
            "related": "is related",
        }
        for link in rec["continuity_links"]:
            note = f" {md_escape(link['note'])}" if link.get("note") else ""
            target = link["storyline"]
            name = f"[{md_escape(target)}]({target}.md)" if target in known_ids else md_escape(target)
            lines.append(f"- {name} {phrases[link['relation']]}.{note}")
        lines.append("")

    if rec.get("open_questions"):
        lines += ["## Open questions", ""]
        lines += [f"- {md_escape(q)}" for q in rec["open_questions"]]
        lines.append("")

    urls: dict[str, int] = {}
    for _, text in walk_strings(rec):
        if URL_RE.match(text):
            urls[text] = urls.get(text, 0) + 1
    lines += ["## Sources", "", f"Every URL cited in this record ({len(urls)}), with how many items cite it.", ""]
    for url in sorted(urls):
        lines.append(f"- [{md_escape(url_label(url))}]({url}) ({urls[url]})")
    lines.append("")
    return "\n".join(lines)


def render_index(records: list[dict[str, Any]]) -> str:
    lines = frontmatter([("title", "Storyline bank"), ("type", "storyline-index"), ("tags", ["storyline-bank"])])
    lines += [
        "",
        "# Storyline bank",
        "",
        "> Generated by `scripts/storylines.py build` from `storylines/*.json`. Edit the records, then rebuild. Field guide and lane-by-lane search examples: [`docs/STORYLINE_BANK.md`](../../docs/STORYLINE_BANK.md).",
        "",
        "Comic storylines as script material: canon beats in our own words with issue, source and verification on every fact, plus scenario cards for each channel. Search from the repo root:",
        "",
        "```",
        "python3 scripts/storylines.py search \"doom kills strange\" --verified-only",
        "python3 scripts/storylines.py ideas --channel multiverse-what-ifs",
        "```",
        "",
        "## Storylines",
        "",
    ]
    if not records:
        lines += ["No storyline records yet.", ""]
    else:
        lines += ["| Storyline | Publisher | Issues | Story beats (verified or better) | Idea cards | Channels |", "|---|---|---:|---:|---:|---|"]
        for rec in records:
            good = sum(1 for b in rec["story_beats"] if b["verification"] in SCRIPTABLE)
            channels = sorted({i["channel"] for i in rec.get("ideas", [])})
            lines.append(
                f"| [{md_escape(rec['title'])}]({rec['id']}.md) | {rec['publisher']} | {len(rec['issues'])} | "
                f"{len(rec['story_beats'])} ({good}) | {len(rec.get('ideas', []))} | {', '.join(channels) or '-'} |"
            )
        lines.append("")
    lines += ["## Idea cards by channel", ""]
    pairs = ordered_ideas(records)
    if not pairs:
        lines += ["No idea cards yet.", ""]
    for slug, info in CHANNELS.items():
        rows = [(r, i) for r, i in pairs if i["channel"] == slug]
        mirrored = [(r, i) for r, i in pairs if slug in mirror_channels(i)]
        if not rows and not mirrored:
            continue
        lines += [f"### {info['name']} (`{slug}`)", "", "| Idea | Title | Frame | Pairs with | Storyline |", "|---|---|---|---|---|"]

        def pairs_with(idea: dict[str, Any]) -> str:
            if idea.get("source_clt_episode"):
                return idea["source_clt_episode"]
            return f"part {idea['clt_part']}" if idea.get("clt_part") is not None else "-"

        for rec, idea in rows:
            lines.append(f"| {idea['idea_id']} | {md_escape(idea['title_en'])} | {idea['frame']} | {pairs_with(idea)} | [{md_escape(rec['title'])}]({rec['id']}.md) |")
        for rec, idea in mirrored:
            lines.append(f"| {idea['idea_id']} (mirror) | {md_escape(idea['title_es'])} | {idea['frame']} | {pairs_with(idea)} | [{md_escape(rec['title'])}]({rec['id']}.md) |")
        lines.append("")
    return "\n".join(lines)


def render_outputs(records: list[dict[str, Any]]) -> dict[str, str]:
    """Every generated file, from the valid records alone (deterministic)."""
    records = sorted(records, key=lambda r: r["id"])
    outputs = {
        DOCS_FEED: json.dumps(build_feed(records), indent=1, ensure_ascii=False) + "\n",
        f"{WIKI_DIR}/index.md": render_index(records),
    }
    known = frozenset(rec["id"] for rec in records)
    spinoffs: dict[str, list[dict[str, Any]]] = {}
    for _, idea in ordered_ideas(records):
        if idea.get("source_clt_episode"):
            spinoffs.setdefault(idea["source_clt_episode"], []).append(idea)
    for rec in records:
        outputs[f"{WIKI_DIR}/{rec['id']}.md"] = render_page(rec, known, spinoffs)
    return outputs


def stale_outputs(outputs: dict[str, str], root: Path) -> list[str]:
    problems = []
    for rel, text in sorted(outputs.items()):
        path = root / rel
        if not path.exists():
            problems.append(f"{rel} is missing")
        elif path.read_text(encoding="utf-8") != text:
            problems.append(f"{rel} is stale")
    wiki = root / WIKI_DIR
    if wiki.is_dir():
        for path in sorted(wiki.glob("*.md")):
            rel = path.relative_to(root).as_posix()
            if rel not in outputs:
                problems.append(f"{rel} has no record (delete it or add the record)")
    return problems


def write_outputs(outputs: dict[str, str], root: Path) -> list[str]:
    written = []
    for rel, text in sorted(outputs.items()):
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_text(encoding="utf-8") != text:
            path.write_text(text, encoding="utf-8")
            written.append(rel)
    wiki = root / WIKI_DIR
    if wiki.is_dir():
        for path in sorted(wiki.glob("*.md")):
            rel = path.relative_to(root).as_posix()
            if rel not in outputs:
                path.unlink()
                written.append(f"{rel} (removed)")
    return written


# --------------------------------------------------------------------------
# Search


TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokens(text: str) -> list[str]:
    out = []
    for token in TOKEN_RE.findall(fold(text)):
        if len(token) == 1 and not token.isdigit():
            continue
        if len(token) > 3 and token.endswith("s") and not token.endswith("ss"):
            token = token[:-1]
        out.append(token)
    return out


@dataclass
class Doc:
    kind: str
    id: str
    record: dict[str, Any]
    heading: str
    text: str
    verification: str | None = None
    cast_ids: frozenset[str] = frozenset()
    channel: str | None = None
    frame: str | None = None
    mirrors: tuple[str, ...] = ()


DOC_KINDS = ("storyline", "issue", "beat", "cast", "rule", "caution", "film", "part", "idea", "ruled_out")


def make_docs(records: list[dict[str, Any]]) -> list[Doc]:
    docs: list[Doc] = []
    for rec in sorted(records, key=lambda r: r["id"]):
        maps = record_maps(rec)
        labels = {k: issue_label(i) for k, i in maps["issues"].items()}
        cast = maps["cast"]

        def names(ids: Iterable[str]) -> str:
            out = []
            for cid in ids:
                member = cast.get(cid, {})
                out += [member.get("on_air_name", ""), member.get("household_name") or ""] + member.get("aliases", [])
            return " ".join(out)

        docs.append(Doc("storyline", rec["id"], rec, rec["title"], " ".join([rec["title"], rec["title"], rec["logline"], rec["continuity"], rec["publisher"]]), cast_ids=frozenset(cast)))
        for issue in rec["issues"]:
            text = " ".join([labels[str(issue["key"])], issue.get("issue_title", ""), " ".join(issue.get("writers", [])), " ".join(issue.get("artists", [])), issue["role"]])
            docs.append(Doc("issue", f"{rec['id']}:{issue['key']}", rec, labels[str(issue["key"])], text, issue["verification"]))
        for beat in rec["story_beats"]:
            text = " ".join(
                [beat["text"], beat.get("picture", ""), labels.get(str(beat["issue"]), ""), names(beat.get("cast", [])), " ".join(beat["kinds"]), beat.get("counterpoint", ""), beat.get("safe_framing", "")]
            )
            docs.append(Doc("beat", beat["id"], rec, labels.get(str(beat["issue"]), ""), text, beat["verification"], frozenset(beat.get("cast", []))))
        for member in rec["cast"]:
            text = " ".join(
                [names([member["id"]]), member.get("version", ""), member.get("wants", ""), member.get("look", ""), member.get("note", ""), member["kind"]]
            )
            docs.append(Doc("cast", f"{rec['id']}:{member['id']}", rec, member["on_air_name"], text, cast_ids=frozenset([member["id"]])))
        for rule in rec.get("world_rules", []):
            docs.append(Doc("rule", rule["id"], rec, labels.get(str(rule["issue"]), ""), rule["rule"] + " " + labels.get(str(rule["issue"]), ""), rule["verification"]))
        for n, item in enumerate(rec["canon_cautions"]["items"], start=1):
            text = " ".join([item["risk"], item["what_the_issues_show"], item.get("do_not_say", "")] + [labels.get(str(k), "") for k in item.get("issues", [])])
            docs.append(Doc("caution", f"{rec['id']}:caution-{n}", rec, "Canon caution", text, item["verification"]))
        for link in rec.get("screen_links", []):
            docs.append(Doc("film", link["id"], rec, link["film"], link["film"] + " " + link["fact"], link["verification"]))
        for part in rec.get("clt_parts", []):
            cl = part["checklist"]
            label = labels.get(str(part["issue"]), "")
            text = " ".join(
                [f"Comics Lane Truth part {part['part']}", label, cl.get("stakes_aloud", ""), part["cold_open"]["why_strangest"], as_dict(part.get("cliffhanger")).get("tease", ""), names([cl["title_character"]])]
            )
            ids = {cl["title_character"]}
            for bid in part["short_beats"]:
                ids |= set(maps["beats"].get(bid, {}).get("cast", []))
            docs.append(Doc("part", f"{rec['id']}:part-{part['part']}", rec, f"Part {part['part']}: {label}", text, cast_ids=frozenset(ids)))
        for idea in rec.get("ideas", []):
            ids: set[str] = set()
            refs = [p for p in idea["set_pieces"] if isinstance(p, str)] + list(idea["facts_used"])
            refs += [idea["twist"].get("beat"), idea.get("canon_beat_id")]
            for bid in refs:
                ids |= set(maps["beats"].get(bid or "", {}).get("cast", []))
            pieces = " ".join(p["picture"] for p in idea["set_pieces"] if isinstance(p, dict))
            text = " ".join(
                [
                    idea["title_en"],
                    idea["title_en"],
                    idea.get("title_es", ""),
                    idea["opening_line"],
                    idea["hero_threat_stakes"],
                    idea["twist"]["flip"],
                    idea["closer"]["line"],
                    idea.get("what_if_premise", ""),
                    idea.get("canon_vs_twist", ""),
                    " ".join(as_dict(idea.get("versus")).get("fighters", [])),
                    pieces,
                    CHANNELS[idea["channel"]]["name"],
                    idea["frame"].replace("_", " "),
                ]
            )
            docs.append(Doc("idea", idea["idea_id"], rec, idea["title_en"], text, None, frozenset(ids), idea["channel"], idea["frame"], tuple(mirror_channels(idea))))
        for n, item in enumerate(rec["ruled_out"]["items"], start=1):
            text = " ".join([item["pitch"], item["evidence"], " ".join(r.replace("_", " ") for r in item["reasons"])])
            docs.append(Doc("ruled_out", f"{rec['id']}:ruled-out-{n}", rec, "Ruled out", text))
    return docs


def snippet(doc: Doc, limit: int = 220) -> str:
    rec = doc.record
    local = doc.id.split(":", 1)[-1]
    if doc.kind == "beat":
        text = next(b["text"] for b in rec["story_beats"] if b["id"] == doc.id)
    elif doc.kind == "idea":
        idea = next(i for i in rec["ideas"] if i["idea_id"] == doc.id)
        text = f"{idea['title_en']} | {idea['opening_line']} | twist: {idea['twist']['flip']}"
    elif doc.kind == "storyline":
        text = rec["logline"]
    elif doc.kind == "cast":
        member = next(c for c in rec["cast"] if c["id"] == local)
        text = f"{member['on_air_name']} ({member['kind']})" + (f": {member['version']}" if member.get("version") else "")
        if member.get("aliases"):
            text += f". Also: {', '.join(member['aliases'])}"
    elif doc.kind == "issue":
        issue = next(i for i in rec["issues"] if str(i["key"]) == local)
        text = f"{issue_label(issue)}" + (f": {issue['issue_title']}" if issue.get("issue_title") else "") + f" ({issue['role']}, on sale {issue['on_sale']})"
    elif doc.kind == "rule":
        text = next(r["rule"] for r in rec.get("world_rules", []) if r["id"] == doc.id)
    elif doc.kind == "film":
        link = next(f for f in rec.get("screen_links", []) if f["id"] == doc.id)
        text = f"{link['film']}: {link['fact']}"
    elif doc.kind == "caution":
        item = rec["canon_cautions"]["items"][int(local.rsplit("-", 1)[-1]) - 1]
        text = f"{item['risk']} Truth: {item['what_the_issues_show']}"
    elif doc.kind == "ruled_out":
        item = rec["ruled_out"]["items"][int(local.rsplit("-", 1)[-1]) - 1]
        text = f"{item['pitch']} ({', '.join(item['reasons'])}): {item['evidence']}"
    elif doc.kind == "part":
        part = next(p for p in rec.get("clt_parts", []) if f"part-{p['part']}" == local)
        text = f"{doc.heading}. Cold open: {part['cold_open']['why_strangest']}"
    else:
        text = doc.text
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def matching_cast(rec: dict[str, Any], name: str) -> set[str]:
    needle = fold(name).strip()
    found = set()
    for member in rec["cast"]:
        fields = [member["id"], member["on_air_name"], member.get("household_name") or ""] + member.get("aliases", [])
        if any(needle and needle in fold(f) for f in fields):
            found.add(member["id"])
    return found


def search(records: list[dict[str, Any]], query: str, *, channel: str | None = None, character: str | None = None, publisher: str | None = None, frame: str | None = None, kind: str | None = None, storyline: str | None = None, verified_only: bool = False, limit: int = 10) -> list[dict[str, Any]]:
    docs = make_docs(records)
    doc_tokens = [tokens(d.text + " " + d.heading + " " + d.id) for d in docs]
    n_docs = len(docs)
    avgdl = (sum(len(t) for t in doc_tokens) / n_docs) if n_docs else 1.0
    df: dict[str, int] = {}
    for toks in doc_tokens:
        for tok in set(toks):
            df[tok] = df.get(tok, 0) + 1
    query_tokens = tokens(query)
    phrase = " ".join(fold(query).split())
    hits = []
    for doc, toks in zip(docs, doc_tokens):
        if publisher and fold(doc.record["publisher"]) != fold(publisher):
            continue
        if storyline and doc.record["id"] != storyline:
            continue
        if kind and doc.kind != kind:
            continue
        if (channel or frame) and doc.kind != "idea":
            continue
        if channel and doc.channel != channel and channel not in doc.mirrors:
            continue
        if frame and doc.frame != frame:
            continue
        if verified_only and doc.verification is not None and doc.verification not in SCRIPTABLE:
            continue
        if character:
            ids = matching_cast(doc.record, character)
            if not (doc.cast_ids & ids) and not name_in_text(character, doc.text):
                continue
        score = 0.0
        if query_tokens:
            counts: dict[str, int] = {}
            for tok in toks:
                counts[tok] = counts.get(tok, 0) + 1
            length = len(toks) or 1
            for tok in query_tokens:
                freq = counts.get(tok, 0)
                if not freq:
                    continue
                idf = math.log((n_docs - df[tok] + 0.5) / (df[tok] + 0.5) + 1.0)
                score += idf * (freq * 2.5) / (freq + 1.5 * (0.25 + 0.75 * length / avgdl))
            if score and len(query_tokens) > 1 and phrase in " ".join(fold(doc.text).split()):
                score += 2.0
            if score <= 0:
                continue
        hits.append((score, doc))
    hits.sort(key=lambda h: (-h[0], DOC_KINDS.index(h[1].kind), h[1].record["id"], h[1].id))
    out = []
    for rank, (score, doc) in enumerate(hits[: max(limit, 0)], start=1):
        out.append(
            {
                "rank": rank,
                "score": round(score, 4),
                "kind": doc.kind,
                "id": doc.id,
                "heading": doc.heading,
                "storyline_id": doc.record["id"],
                "storyline_title": doc.record["title"],
                "publisher": doc.record["publisher"],
                "verification": doc.verification,
                "channel": doc.channel,
                "frame": doc.frame,
                "snippet": snippet(doc),
                "wiki_page": f"{WIKI_DIR}/{doc.record['id']}.md",
            }
        )
    return out


# --------------------------------------------------------------------------
# Ideas listing


def list_ideas(records: list[dict[str, Any]], *, channel: str | None = None, frame: str | None = None, storyline: str | None = None) -> list[dict[str, Any]]:
    cards = []
    for rec, idea in ordered_ideas(sorted(records, key=lambda r: r["id"])):
        mirrors = mirror_channels(idea)
        if channel and idea["channel"] != channel and channel not in mirrors:
            continue
        if frame and idea["frame"] != frame:
            continue
        if storyline and rec["id"] != storyline:
            continue
        card = copy.deepcopy(idea)
        card["storyline_id"] = rec["id"]
        card["storyline_title"] = rec["title"]
        card["publisher"] = rec["publisher"]
        card["mirror"] = bool(channel) and channel in mirrors
        beats = {b["id"]: b for b in rec["story_beats"]}
        card["set_piece_pictures"] = [
            p["picture"] if isinstance(p, dict) else beats.get(p, {}).get("picture") or beats.get(p, {}).get("text", p) for p in idea["set_pieces"]
        ]
        cards.append(card)
    return cards


def format_card(card: dict[str, Any]) -> str:
    lines = [f"{card['idea_id']}  {card['channel']}{' (mirror)' if card.get('mirror') else ''}  {card['frame']}  [{card['storyline_title']}]"]
    titles = f"  EN: {card['title_en']} ({len(card['title_en'])})"
    if card.get("title_es"):
        titles += f"   ES: {card['title_es']} ({len(card['title_es'])})"
    lines.append(titles)
    if card.get("source_clt_episode"):
        lines.append(f"  Spins off: {card['source_clt_episode']} (publishes after it)")
    elif card.get("clt_part") is not None:
        lines.append(f"  Comics Lane Truth part: {card['clt_part']}")
    lines.append(f"  Open: {card['opening_line']}")
    lines.append(f"  Stakes: {card['hero_threat_stakes']}")
    if card.get("canon_vs_twist"):
        lines.append(f"  {card['canon_vs_twist']}")
    pictures = card.get("set_piece_pictures") or [None] * len(card["set_pieces"])
    pieces = [f"invented: {p['picture']}" if isinstance(p, dict) else f"{p} ({pic})" if pic else p for p, pic in zip(card["set_pieces"], pictures)]
    lines.append(f"  Set pieces: {'; '.join(pieces)}")
    lines.append(f"  Twist: {card['twist']['flip']}")
    if card.get("doom_ending"):
        lines.append(f"  Doom ending ({card['doom_ending']['kind']}): {card['doom_ending']['how']}")
    lines.append(f"  Closer ({card['closer']['type']}): {card['closer']['line']}")
    lines.append(
        f"  Pass ({card['success']['format']}, public views): {windows_text(card['success']['pass_views'])}"
        + (f"   plus {card['success']['eval_id']} in docs/evals.json" if card["success"].get("eval_id") else "")
        + ("   DOOMSDAY SPOILER" if card["doomsday_spoiler"] else "")
    )
    if card.get("mirror"):
        lines.append("  Mirror: a separate upload, judged on its own lane's line in docs/MEASURES_OF_SUCCESS.md, not the pass line above")
    if card.get("notes"):
        lines.append(f"  Notes: {card['notes']}")
    lines.append(f"  Full card: {WIKI_DIR}/{card['storyline_id']}.md")
    return "\n".join(lines)


# --------------------------------------------------------------------------
# CLI


def load_bank(args: argparse.Namespace, root: Path, ctx: RepoContext) -> list[dict[str, Any]]:
    """Valid records for search and ideas. Broken records are skipped with a warning."""
    paths = expand_paths(args.records) if getattr(args, "records", None) else None
    report = validate(paths, root, ctx)
    if report.errors:
        broken = sorted({line.split(":", 1)[0] for line in report.errors})
        print(
            f"warning: skipped {len(broken)} record(s) with errors ({', '.join(broken)}); "
            "run python3 scripts/storylines.py validate",
            file=sys.stderr,
        )
    return report.records


def cmd_validate(args: argparse.Namespace, root: Path, ctx: RepoContext) -> int:
    paths = expand_paths(args.paths) if args.paths else None
    report = validate(paths, root, ctx)
    for line in report.warnings:
        print(f"warning: {line}", file=sys.stderr)
    for line in report.errors:
        print(line, file=sys.stderr)
    if report.errors or (args.strict and report.warnings):
        print(f"{len(report.errors)} storyline error(s), {len(report.warnings)} warning(s)", file=sys.stderr)
        return 1
    if report.checked == 0:
        print(f"no storyline records in {RECORDS_DIR}/ (nothing to validate)")
        return 0
    beats = sum(len(r.get("story_beats", [])) for r in report.records)
    ideas = sum(len(r.get("ideas", [])) for r in report.records)
    print(f"validated {report.checked} storyline record(s) ({beats} story beats, {ideas} idea cards, {len(report.warnings)} warning(s))")
    return 0


def cmd_build(args: argparse.Namespace, root: Path, ctx: RepoContext) -> int:
    report = validate(None, root, ctx)
    if report.errors:
        for line in report.errors:
            print(line, file=sys.stderr)
        print(f"{len(report.errors)} storyline error(s); nothing built", file=sys.stderr)
        return 1
    outputs = render_outputs(report.records)
    if args.check:
        problems = stale_outputs(outputs, root)
        if problems:
            for line in problems:
                print(line, file=sys.stderr)
            print("generated storyline files are stale; run python3 scripts/storylines.py build", file=sys.stderr)
            return 1
        print(f"storyline outputs fresh ({len(report.records)} record(s), {len(outputs)} file(s))")
        return 0
    written = write_outputs(outputs, root)
    print(f"built {len(outputs)} file(s) from {len(report.records)} record(s); changed: {', '.join(written) if written else 'none'}")
    return 0


def cmd_search(args: argparse.Namespace, root: Path, ctx: RepoContext) -> int:
    records = load_bank(args, root, ctx)
    hits = search(
        records,
        args.query,
        channel=args.channel,
        character=args.character,
        publisher=args.publisher,
        frame=args.frame,
        kind=args.kind,
        storyline=args.storyline,
        verified_only=args.verified_only,
        limit=args.limit,
    )
    if args.json:
        payload = {
            "query": args.query,
            "filters": {k: getattr(args, k) for k in ("channel", "character", "publisher", "frame", "kind", "storyline", "verified_only")},
            "hits": hits,
        }
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    if not hits:
        print("no hits")
        return 0
    for hit in hits:
        level = f"  [{hit['verification']}]" if hit["verification"] else ""
        extra = f"  {hit['channel']} / {hit['frame']}" if hit["kind"] == "idea" else ""
        print(f"{hit['rank']:>2}. {hit['score']:.2f}  {hit['kind']:<9} {hit['id']}  ({hit['heading']}){level}{extra}")
        print(f"    {hit['snippet']}")
    return 0


def cmd_ideas(args: argparse.Namespace, root: Path, ctx: RepoContext) -> int:
    records = load_bank(args, root, ctx)
    cards = list_ideas(records, channel=args.channel, frame=args.frame, storyline=args.storyline)
    if args.json:
        print(json.dumps({"filters": {"channel": args.channel, "frame": args.frame, "storyline": args.storyline}, "ideas": cards}, indent=2, ensure_ascii=False))
        return 0
    if not cards:
        print("no idea cards")
        return 0
    print("\n\n".join(format_card(card) for card in cards))
    print(f"\n{len(cards)} idea card(s)")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Storyline bank: validate, build, search, and list idea cards.")
    parser.add_argument("--root", type=Path, default=None, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)

    p_validate = sub.add_parser("validate", help="validate storyline records (default: every file in storylines/)")
    p_validate.add_argument("paths", nargs="*", help="record files or folders")
    p_validate.add_argument("--strict", action="store_true", help="treat warnings as errors")

    p_build = sub.add_parser("build", help="write docs/storylines.json and wiki/storylines/*.md")
    p_build.add_argument("--check", action="store_true", help="fail if the generated files are stale; write nothing")

    p_search = sub.add_parser("search", help="ranked plain-text search over storylines, beats, cast and idea cards")
    p_search.add_argument("query", help="words to look for")
    p_search.add_argument("--channel", choices=sorted(CHANNELS), help="idea cards for this channel (Multiverso includes mirrored cards)")
    p_search.add_argument("--character", help="only results involving this cast name or alias")
    p_search.add_argument("--publisher", help="Marvel or DC")
    p_search.add_argument("--frame", choices=FRAMES, help="idea cards with this frame")
    p_search.add_argument("--kind", choices=DOC_KINDS, help="only this kind of result")
    p_search.add_argument("--storyline", help="only this storyline id")
    p_search.add_argument("--verified-only", action="store_true", help="drop single-source and unverified facts")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--json", action="store_true", help="print JSON hits")
    p_search.add_argument("--records", nargs="*", help=argparse.SUPPRESS)

    p_ideas = sub.add_parser("ideas", help="list idea cards")
    p_ideas.add_argument("--channel", choices=sorted(CHANNELS))
    p_ideas.add_argument("--frame", choices=FRAMES)
    p_ideas.add_argument("--storyline")
    p_ideas.add_argument("--json", action="store_true", help="print JSON cards")
    p_ideas.add_argument("--records", nargs="*", help=argparse.SUPPRESS)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve() if args.root else REPO_ROOT
    ctx = load_repo_context()
    handlers = {"validate": cmd_validate, "build": cmd_build, "search": cmd_search, "ideas": cmd_ideas}
    return handlers[args.command](args, root, ctx)


if __name__ == "__main__":
    sys.exit(main())
