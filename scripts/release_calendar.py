#!/usr/bin/env python3
"""Build and check the read-only release calendar, docs/calendar.json.

Python 3 standard library only. The rules are in docs/RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md, section A; the
contract is schemas/calendar.schema.json, and made-up examples with their expected output are in
tests/fixtures/calendar/.

Inputs, all files in this public repo:
  docs/data.json                    every public upload, and refreshed_iso, which is the builder's "now" (as_of)
  docs/calendar_config.json         the roster, statuses, dated slot periods, aliases and tunables
  docs/marvel_paired_pipeline.json  the paired ledger: ids, titles, statuses
  channels/*/channel.json           read by `validate` and `build`, only to warn when a slot period drifts from it

The public dashboard's active_work items may also carry a calendar plan; those dated plans appear on the calendar
until the matching public upload is in the feed.

What it never does:
  - It never reads the clock. as_of is the data's own refresh time, so the same inputs give the same bytes.
  - It never opens a connection and never reads a private source.
  - It never invents a row. Every entry is a public upload, a slot from the slot rule, a ledger part, or a dated active-work plan.

Out of scope here, on purpose: the private overlay of scheduled uploads from YouTube Studio. That is a reader's job
(the console or Marketiz, in private). A reader joins its private rows to these entries by `fp`, then by the ledger
id, then by the slot key, and keeps one entry per slot key and one per video. Only a plan explicitly listed in the public dashboard's active work can write a
`scheduled` row. Nothing in this file writes an approval or a `youtube_studio` source. The join itself is written once, as a pure function over
made-up rows, in scripts/release_calendar_join.py, so both readers test the same cases.

Choices the rules leave open, pinned by tests/test_release_calendar.py:
  - Time arithmetic is done in UTC. Eastern time is used only to decide which day something belongs to and where a
    slot sits, so the night the clocks change is right.
  - The day ends at midnight Eastern. A Short at 1:22 AM counts toward the new day.
  - A Short slot is Open until its time, Late from then on, and Missed once the day has ended plus the grace
    (6 hours). The long-form slot has no set time: it is Open all day, Late once the day ends, then Missed.
  - A video that was taken down still fills the slot it went out in.
  - An upload with no time shows on as_of's day: the feed does not record the day it was first seen, so the day
    it was read is the only day there is. While a channel has one, the empty slots of its kind stay Late and never
    turn Missed, from the day of the channel's last timed upload of that kind onward (the whole window when it
    has none). That is wider than "that day's slot", because the day is not known; it never calls a slot Missed
    that the upload may have filled.
  - Live restarts under one title fold into the first start when they come less than 24 hours after it. A start
    24 hours or more after the first is a new row, so a stream restarted every day has a row every day. Nothing
    folds into a start the window does not show.
  - Only active channels are counted, with one exception: a slot period that has an end date (`to`) is history
    and stays counted on its days whatever the channel's status is now. That is how "counted until Jan 13, paused
    since" is written down.
  - The slot rule on a channel's row is the one in force on as_of's day. When none covers that day, it is the
    nearest one counted inside the window.
  - `gap_under_8h` is the flag's name in the contract whatever the period's `min_gap_hours` is; `gap_hours`
    carries the real gap.
  - A ledger part is dated only when its row carries `planned_day` (an Eastern date), with an optional
    `planned_slot` (short-1, short-2, long). The ledger has neither today, so every part without a video is
    "next in line". A dated part that holds no slot is due when its day ends: Planned until then, then Late, then
    Missed, like the long-form slot.

Open, for the owner: the short design says Late "can still go out today", but the long-form slot here turns Late
only when its day has ended, because it has no set time. Giving it a time to be due by is a product choice.

usage:
  python3 scripts/release_calendar.py validate
  python3 scripts/release_calendar.py build
  python3 scripts/release_calendar.py build --data D --config C --ledger L --out OUT    (fixtures and tests)

`build` writes docs/calendar.json only from the repo's own three input files. With any other --data, --config or
--ledger it needs an --out somewhere else.
"""
from __future__ import annotations

import argparse
import hashlib
import itertools
import json
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = REPO_ROOT / "docs" / "data.json"
DEFAULT_CONFIG = REPO_ROOT / "docs" / "calendar_config.json"
DEFAULT_LEDGER = REPO_ROOT / "docs" / "marvel_paired_pipeline.json"
DEFAULT_CHANNELS_DIR = REPO_ROOT / "channels"
DEFAULT_SCHEMA = REPO_ROOT / "schemas" / "calendar.schema.json"
DEFAULT_CONFIG_SCHEMA = REPO_ROOT / "schemas" / "calendar_config.schema.json"
DEFAULT_OUT = REPO_ROOT / "docs" / "calendar.json"

SCHEMA_VERSION = "1.0.0"
UTC = timezone.utc
ACTIVE = "active"  # the only status whose slots are counted
RESTART_WINDOW = timedelta(hours=24)
# The word LIVE, in capitals and on its own. "Had to Live", "Live-Action" and "LIVE-ACTION" are not live streams.
LIVE_WORD = re.compile(r"(?<![\w-])LIVE(?![\w-])")
PART_NUMBER = re.compile(r"\bpart\s*(\d+)\b", re.IGNORECASE)
PART_IN_ID = re.compile(r"part-(\d+)$")
SLOT_NAME = re.compile(r"^(?:short-([1-9][0-9]*)|long)$")
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
# data.json words its statuses its own way. These pairs mean the same thing.
SAME_STATUS = {"on_hold": {"paused", "halted"}}
HOLD_REASONS = {"held_missing_what_if": "Held in the ledger: the paired What-If is missing"}
FLAG_ORDER = ("gap_under_8h", "over_cap", "before_counting", "time_unknown")

# The entry fields the contract lists, in the order they are written. Every entry carries all of them.
ENTRY_DEFAULTS: dict[str, Any] = {
    "id": None, "channel": None, "platform": "youtube", "format": None, "status": None, "day": None, "at": None,
    "all_day": False, "slot": None, "slot_at": None, "offset_minutes": None, "title": None, "title_public": None,
    "video_id": None, "url": None, "fp": None, "source": None, "flags": None, "gap_hours": None, "approval": None,
    "reason": None, "note": None, "ref": None, "room_session": None,
}


class CalendarError(Exception):
    """The inputs can't be turned into a calendar."""


@dataclass
class Problems:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


# ---------------------------------------------------------------- a small JSON Schema checker

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    # As a standard validator reads it: 2.0 is an integer too.
    "integer": lambda v: (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and v.is_integer()),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
}
_KEYWORDS = {
    "$schema", "$id", "$ref", "$defs", "title", "description", "type", "properties", "required",
    "additionalProperties", "items", "anyOf", "enum", "const", "pattern", "minLength", "minimum", "maximum",
    "minItems",
}


def schema_errors(value: Any, schema: dict, root: dict | None = None, path: str = "$") -> list[str]:
    """Check a value against the JSON Schema keywords this repo's calendar schemas use.

    There is no jsonschema package here, so this covers a named subset and refuses any keyword outside it. A schema
    can't then lean on a rule that is silently skipped.
    """
    root = schema if root is None else root
    unknown = set(schema) - _KEYWORDS
    if unknown:
        raise CalendarError(f"{path}: schema keyword(s) this checker does not know: {', '.join(sorted(unknown))}")
    if not isinstance(schema.get("additionalProperties", True), bool):
        raise CalendarError(f"{path}: this checker reads additionalProperties as true or false only")
    errors: list[str] = []
    if "$ref" in schema:
        ref = schema["$ref"]
        if not ref.startswith("#/$defs/") or ref[8:] not in root.get("$defs", {}):
            raise CalendarError(f"{path}: schema reference {ref!r} is not in $defs")
        errors.extend(schema_errors(value, root["$defs"][ref[8:]], root, path))
    if "anyOf" in schema and all(schema_errors(value, option, root, path) for option in schema["anyOf"]):
        errors.append(f"{path}: {_short(value)} fits none of the allowed shapes")
    kinds = schema.get("type")
    if kinds is not None:
        kinds = [kinds] if isinstance(kinds, str) else kinds
        if not any(_TYPES[kind](value) for kind in kinds):
            errors.append(f"{path}: expected {' or '.join(kinds)}, got {_short(value)}")
            return errors
    if "enum" in schema and not any(_same(value, allowed) for allowed in schema["enum"]):
        errors.append(f"{path}: {_short(value)} is not one of {schema['enum']}")
    if "const" in schema and not _same(value, schema["const"]):
        errors.append(f"{path}: {_short(value)} is not {schema['const']!r}")
    if isinstance(value, str):
        if "pattern" in schema and not re.search(schema["pattern"], value):
            errors.append(f"{path}: {_short(value)} does not match {schema['pattern']}")
        if len(value) < schema.get("minLength", 0):
            errors.append(f"{path}: shorter than {schema['minLength']}")
    elif _TYPES["number"](value):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: {value} is below {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: {value} is above {schema['maximum']}")
    elif isinstance(value, list):
        if len(value) < schema.get("minItems", 0):
            errors.append(f"{path}: fewer than {schema['minItems']} item(s)")
        if "items" in schema:
            for index, item in enumerate(value):
                errors.extend(schema_errors(item, schema["items"], root, f"{path}[{index}]"))
    elif isinstance(value, dict):
        properties = schema.get("properties", {})
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing {key}")
        for key, item in value.items():
            if key in properties:
                errors.extend(schema_errors(item, properties[key], root, f"{path}.{key}"))
            elif schema.get("additionalProperties") is False:
                errors.append(f"{path}: unexpected field {key}")
    return errors


def _same(value: Any, allowed: Any) -> bool:
    return type(value) is type(allowed) and value == allowed


def _short(value: Any) -> str:
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


# ---------------------------------------------------------------- time

def parse_time(text: Any, zone: ZoneInfo) -> datetime | None:
    """An ISO time as a UTC datetime, or None. A time with no offset is read in the calendar's zone."""
    if not isinstance(text, str) or not text.strip():
        return None
    try:
        parsed = datetime.fromisoformat(text.strip())
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=zone)
    return parsed.astimezone(UTC)


def parse_day(text: Any) -> date | None:
    if not isinstance(text, str):
        return None
    try:
        return date.fromisoformat(text)
    except ValueError:
        return None


def z(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def local_day(moment: datetime, zone: ZoneInfo) -> date:
    return moment.astimezone(zone).date()


def slot_time(day: date, hhmm: str, zone: ZoneInfo) -> datetime:
    """The UTC instant of a local wall-clock time. Only this and day_end place local times; the rest is UTC."""
    hour, minute = (int(part) for part in hhmm.split(":"))
    return datetime.combine(day, time(hour, minute), tzinfo=zone).astimezone(UTC)


def day_end(day: date, zone: ZoneInfo) -> datetime:
    """The UTC instant the local day ends: the next local midnight."""
    return datetime.combine(day + timedelta(days=1), time(0), tzinfo=zone).astimezone(UTC)


def clock_words(moment: datetime, zone: ZoneInfo, with_date: bool) -> str:
    local = moment.astimezone(zone)
    hour = local.hour % 12 or 12
    words = f"{hour}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'} ET"
    return f"{MONTHS[local.month - 1]} {local.day}, {words}" if with_date else words


def fingerprint(video_id: str) -> str:
    """The join key a private reader uses: it can match its own rows without this file naming them."""
    return hashlib.sha256(video_id.encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------- the roster

@dataclass(frozen=True)
class Period:
    start: date
    end: date | None
    slots: tuple[str, ...]
    long_per_day: int
    min_gap_hours: float | None
    reason: str

    def covers(self, day: date) -> bool:
        return self.start <= day and (self.end is None or day <= self.end)


class Roster:
    def __init__(self, config: dict):
        self.zone = ZoneInfo(config["time_zone"])
        self.tunables = config["tunables"]
        self.channels: list[dict] = config["channels"]
        self.by_key = {channel["key"]: channel for channel in self.channels}
        self._names = {channel["key"]: channel["key"] for channel in self.channels}
        for channel in self.channels:
            for alias in channel.get("aliases", []):
                self._names.setdefault(alias, channel["key"])
        self._periods = {
            channel["key"]: [
                Period(date.fromisoformat(p["from"]), date.fromisoformat(p["to"]) if p.get("to") else None,
                       tuple(p["short_slots_local"]), int(p["long_per_day"]), p.get("min_gap_hours"),
                       p.get("reason") or "")
                for p in channel.get("slot_periods", [])
            ]
            for channel in self.channels
        }

    def resolve(self, slug: Any) -> str | None:
        return self._names.get(slug) if isinstance(slug, str) else None

    def counted_periods(self, key: str) -> list[Period]:
        """The slot periods that count. An active channel: all of them. Any other status: only the ones with an end
        date, which are history. A period with no end on a channel that is not active counts nothing."""
        periods = self._periods[key]
        if self.by_key[key]["status"] == ACTIVE:
            return periods
        return [period for period in periods if period.end is not None]

    def uncounted_periods(self, key: str) -> list[Period]:
        return [period for period in self._periods[key] if period not in self.counted_periods(key)]

    def period_on(self, key: str, day: date) -> Period | None:
        """The slot rule counted for this channel on this day, or None."""
        return next((period for period in self.counted_periods(key) if period.covers(day)), None)

    def first_day(self, key: str) -> date | None:
        """The day counting starts for the channel, or None when no slots are counted for it."""
        periods = self.counted_periods(key)
        return min(period.start for period in periods) if periods else None

    def shown_period(self, key: str, today: date, first: date, last: date) -> Period | None:
        """The rule for the channel's row: the one in force today, else the nearest one counted in the window."""
        current = self.period_on(key, today)
        if current is not None:
            return current
        nearby = [period for period in self.counted_periods(key)
                  if period.start <= last and (period.end is None or period.end >= first)]
        if not nearby:
            return None
        return min(nearby, key=lambda p: ((p.start - today).days if p.start > today else (today - p.end).days,
                                          p.start))


# ---------------------------------------------------------------- uploads

@dataclass
class Upload:
    video_id: str
    channel: str
    title: str | None
    format: str
    at: datetime | None  # when it went public, or None when the feed gave no time
    url: str | None
    taken_down: bool = False
    note: str | None = None
    restarts: list[datetime] = field(default_factory=list)  # later starts of the same live stream, folded in
    restart_ids: list[str] = field(default_factory=list)


def upload_format(upload: dict) -> str:
    if upload.get("format") == "Short":
        return "short"
    title = upload.get("title") or ""
    if upload.get("duration_s") is None or "🔴" in title or "24/7" in title or LIVE_WORD.search(title):
        return "live"
    return "long"


def raw_uploads(data: dict) -> list[dict]:
    uploads = (data.get("analytics") or {}).get("uploads")
    return [u for u in uploads if isinstance(u, dict)] if isinstance(uploads, list) else []


def gather_uploads(data: dict, config: dict, roster: Roster, as_of: datetime, first: date) -> list[Upload]:
    """Every upload as the calendar sees it: resolved to its channel, timed in UTC, with live restarts folded.

    `first` is the window's first day: a live restart never folds into a start from before it.
    """
    taken = {item["video_id"]: item for item in config.get("taken_down", [])}
    gathered: dict[str, Upload] = {}
    for raw in raw_uploads(data):
        video_id = raw.get("id")
        if not isinstance(video_id, str) or not video_id:
            raise CalendarError("an upload has no id")
        if video_id in gathered:
            raise CalendarError(f"duplicate upload id {video_id}")
        channel = roster.resolve(raw.get("channel_slug"))
        if channel is None:
            raise CalendarError(f"upload {video_id}: no channel or alias resolves the slug "
                                f"{raw.get('channel_slug')!r}")
        title = raw.get("title")
        if title is not None and not isinstance(title, str):
            raise CalendarError(f"upload {video_id}: the title is not text")
        gathered[video_id] = Upload(
            video_id=video_id, channel=channel, title=title, format=upload_format(raw),
            at=parse_time(raw.get("published_at_et"), roster.zone), url=raw.get("url"))
    for video_id, item in taken.items():
        if video_id in gathered:
            gathered[video_id].taken_down = True
            gathered[video_id].note = item.get("note")
            continue
        channel, at = roster.resolve(item.get("channel")), parse_time(item.get("published_at"), roster.zone)
        if channel is None or at is None:
            continue  # it left the feed and the list doesn't say where or when it was; `validate` warns
        gathered[video_id] = Upload(video_id=video_id, channel=channel, title=item.get("title"),
                                    format=item.get("format") or "short", at=at, url=None,
                                    taken_down=True, note=item.get("note"))
    # An upload with no time sorts where it is shown: at the moment the feed was read.
    ordered = sorted(gathered.values(), key=lambda u: (u.at or as_of, u.video_id))
    return fold_live_restarts(ordered, roster.zone, first)


def fold_live_restarts(uploads: list[Upload], zone: ZoneInfo, first: date) -> list[Upload]:
    """Live restarts of the same title fold into the first start when they come less than 24 hours after it.

    The 24 hours run from the row's first start, not from the restart before, so a stream restarted every day gets
    a row every day and no row grows for ever. A start from before the window is never folded into: its restarts
    inside the window would vanish with it.
    """
    kept: list[Upload] = []
    heads: dict[tuple[str, str], Upload] = {}
    for upload in uploads:
        if upload.format != "live" or upload.at is None or upload.taken_down:
            kept.append(upload)
            continue
        key = (upload.channel, (upload.title or "").strip())
        head = heads.get(key)
        if head is not None and upload.at - head.at < RESTART_WINDOW and local_day(head.at, zone) >= first:
            head.restarts.append(upload.at)
            head.restart_ids.append(upload.video_id)
        else:
            heads[key] = upload
            kept.append(upload)
    return kept


def restart_note(upload: Upload, zone: ZoneInfo) -> str | None:
    if not upload.restarts:
        return None
    first_day = local_day(upload.at, zone)
    words = [clock_words(moment, zone, with_date=local_day(moment, zone) != first_day) for moment in upload.restarts]
    joined = words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]
    return "Restarted " + joined


# ---------------------------------------------------------------- the ledger

@dataclass(frozen=True)
class LedgerRow:
    channel: str
    ref: str
    title: str | None
    status: str | None
    youtube_id: str | None
    part: int | None
    planned_day: date | None
    planned_slot: str | None

    @property
    def held(self) -> bool:
        return bool(self.status) and self.status.startswith("held")


def ledger_rows(ledger: dict, config: dict, roster: Roster) -> list[LedgerRow]:
    rows: list[LedgerRow] = []
    for lane in config.get("ledger_lanes", []):
        channel = roster.resolve(lane.get("channel"))
        listed = ledger.get(lane.get("ledger_key")) if isinstance(ledger, dict) else None
        if channel is None or not isinstance(listed, list):
            continue
        for raw in listed:
            if not isinstance(raw, dict) or not isinstance(raw.get("id"), str) or not raw["id"]:
                continue
            part = raw.get("part")
            if not isinstance(part, int) or isinstance(part, bool):
                found = PART_IN_ID.search(raw["id"])
                part = int(found.group(1)) if found else None
            slot = raw.get("planned_slot")
            rows.append(LedgerRow(
                channel=channel, ref=raw["id"], title=raw.get("title") if isinstance(raw.get("title"), str) else None,
                status=raw.get("status") if isinstance(raw.get("status"), str) else None,
                youtube_id=raw.get("youtube_id") if isinstance(raw.get("youtube_id"), str) and raw["youtube_id"]
                else None,
                part=part, planned_day=parse_day(raw.get("planned_day")),
                planned_slot=slot if isinstance(slot, str) and SLOT_NAME.match(slot) else None))
    return rows


def hold_reason(status: str | None) -> str:
    if status in HOLD_REASONS:
        return HOLD_REASONS[status]
    return f"Held in the ledger ({(status or 'held').replace('_', ' ')})"


# ---------------------------------------------------------------- matching Shorts to slots

def assign(shorts: list[datetime], slots: list[datetime]) -> dict[int, int]:
    """The best match of a day's Shorts to its slots, as {short index: slot index}.

    Fill as many slots as possible, then keep the total distance smallest. A day has a handful of Shorts at most,
    so every pairing is tried. On a tie the first pairing found wins; callers pass Shorts in a fixed order.
    """
    if not shorts or not slots:
        return {}
    if len(shorts) >= len(slots):
        pairings = (dict(zip(picked, range(len(slots))))
                    for picked in itertools.permutations(range(len(shorts)), len(slots)))
    else:
        pairings = (dict(zip(range(len(shorts)), picked))
                    for picked in itertools.permutations(range(len(slots)), len(shorts)))
    best: dict[int, int] = {}
    best_cost: float | None = None
    for pairing in pairings:
        cost = sum(abs((shorts[i] - slots[j]).total_seconds()) for i, j in pairing.items())
        if best_cost is None or cost < best_cost:
            best, best_cost = pairing, cost
    return best


# ---------------------------------------------------------------- the build

def read_as_of(data: dict, zone: ZoneInfo) -> datetime:
    as_of = parse_time(data.get("refreshed_iso"), zone)
    if as_of is None:
        raise CalendarError("data.json has no usable refreshed_iso, so the calendar has no 'now'")
    return as_of


def make_entry(**fields: Any) -> dict:
    unknown = set(fields) - set(ENTRY_DEFAULTS)
    if unknown:
        raise CalendarError(f"not a contract field: {', '.join(sorted(unknown))}")
    entry = {**ENTRY_DEFAULTS, **fields}
    entry["flags"] = [flag for flag in FLAG_ORDER if flag in (fields.get("flags") or ())]
    # Every title this builder writes is public already (a public video's, or the public ledger's). A row with
    # no title says nothing either way.
    entry["title_public"] = True if entry["title"] is not None else None
    return entry


def slot_status(as_of: datetime, due: datetime, missed_from: datetime) -> str:
    if as_of >= missed_from:
        return "missed"
    return "late" if as_of >= due else "open"


def build_calendar(data: dict, config: dict, ledger: dict) -> dict:
    """The whole calendar as one dict. It depends on its three arguments and nothing else."""
    roster = Roster(config)
    zone, tunables = roster.zone, roster.tunables
    as_of = read_as_of(data, zone)
    today = local_day(as_of, zone)
    first = today - timedelta(days=tunables["window_days_back"])
    last = today + timedelta(days=tunables["window_days_ahead"])
    days = [first + timedelta(days=offset) for offset in range((last - first).days + 1)]
    grace = timedelta(hours=tunables["missed_grace_hours"])

    uploads = gather_uploads(data, config, roster, as_of, first)
    public_ids = {video_id for upload in uploads for video_id in (upload.video_id, *upload.restart_ids)}
    rows = ledger_rows(ledger, config, roster)
    refs: dict[str, str] = {}
    for row in rows:
        if row.youtube_id in public_ids:
            refs.setdefault(row.youtube_id, row.ref)

    plans: dict[tuple[str, date], list[LedgerRow]] = {}
    next_in_line: list[dict] = []
    for row in rows:
        if row.youtube_id in public_ids or row.status == "published":
            continue  # it is out: its upload carries the ledger id, or the feed doesn't hold it
        if row.planned_day is not None and first <= row.planned_day <= last:
            plans.setdefault((row.channel, row.planned_day), []).append(row)
        else:
            next_in_line.append({"channel": row.channel, "ref": row.ref, "title": row.title,
                                 "ledger_status": row.status})

    entries: list[dict] = []
    for channel in roster.channels:
        key = channel["key"]
        mine = [upload for upload in uploads if upload.channel == key]
        short_times = [(upload.at, upload.video_id) for upload in mine
                       if upload.format == "short" and upload.at is not None]
        counting_from = roster.first_day(key)
        # Uploads with no time. The day one went out is not known, so no empty slot of its kind is called Missed
        # from the day of the channel's last timed upload of that kind onward.
        untimed_kinds = {u.format for u in mine if u.at is None}
        safe_from = {kind: max((local_day(u.at, zone) for u in mine if u.format == kind and u.at is not None),
                               default=first) for kind in untimed_kinds}
        for day in days:
            period = roster.period_on(key, day)
            todays = [u for u in mine if (local_day(u.at, zone) if u.at is not None else today) == day]
            timed_shorts = [u for u in todays if u.format == "short" and u.at is not None]
            slot_times = [slot_time(day, hhmm, zone) for hhmm in period.slots] if period else []
            matched = assign([u.at for u in timed_shorts], slot_times)
            slot_of = {timed_shorts[i].video_id: j for i, j in matched.items()}
            wants_long = bool(period and period.long_per_day >= 1)
            first_long = next((u for u in todays if u.format == "long" and u.at is not None), None)
            unknown_kinds = {kind for kind in untimed_kinds if day >= safe_from[kind]}
            ends = day_end(day, zone)
            missed_from = ends + grace

            for upload in todays:
                flags: list[str] = []
                extra: dict[str, Any] = {}
                note = upload.note or restart_note(upload, zone)
                if upload.at is None:
                    flags.append("time_unknown")
                    note = note or "The feed gave no time for it, so it sits on the day the feed was read"
                elif upload.format == "short" and period:
                    if upload.video_id in slot_of:
                        index = slot_of[upload.video_id]
                        extra = {"slot": f"short-{index + 1}", "slot_at": z(slot_times[index]),
                                 "offset_minutes": round((upload.at - slot_times[index]).total_seconds() / 60)}
                    else:
                        flags.append("over_cap")
                    # Too soon is measured against the channel's previous Short, whatever day that was.
                    earlier = [moment for moment, video_id in short_times
                               if (moment, video_id) < (upload.at, upload.video_id)]
                    if earlier and period.min_gap_hours:
                        gap = (upload.at - earlier[-1]).total_seconds()
                        if gap < period.min_gap_hours * 3600:
                            flags.append("gap_under_8h")
                            extra["gap_hours"] = math.floor(gap / 360) / 10
                elif upload is first_long and wants_long:
                    extra = {"slot": "long"}
                if counting_from is not None and day < counting_from:
                    flags.append("before_counting")
                entries.append(make_entry(
                    id=f"yt:{upload.video_id}", channel=key, format=upload.format,
                    status="taken_down" if upload.taken_down else "published", day=day.isoformat(),
                    at=z(upload.at or as_of), title=upload.title, video_id=upload.video_id,
                    url=None if upload.taken_down else upload.url, fp=fingerprint(upload.video_id),
                    source="youtube_public", flags=flags, note=note,
                    # A ledger part may name a restart that was folded into this row; keep its ref on the row.
                    ref=next((refs[video_id] for video_id in (upload.video_id, *upload.restart_ids)
                              if video_id in refs), None), **extra))

            # Empty slots. A ledger part planned for an empty slot takes that slot's one entry.
            waiting = list(plans.get((key, day), []))
            open_slots: list[tuple[str, str, datetime, datetime | None]] = []
            for index, due in enumerate(slot_times):
                if index not in matched.values():
                    open_slots.append((f"short-{index + 1}", "short", due, due))
            if wants_long and first_long is None:
                open_slots.append(("long", "long", ends - timedelta(minutes=1), None))
            for name, kind, at, slot_at in open_slots:
                due = slot_at if slot_at is not None else ends  # the long-form slot is due when the day ends
                status = slot_status(as_of, due, missed_from)
                note = None
                if status == "missed" and kind in unknown_kinds:
                    status = "late"
                    note = (f"A {'Short' if kind == 'short' else 'long-form video'} is out with no time recorded, "
                            "so this slot is not counted as missed")
                shared = {"channel": key, "format": kind, "day": day.isoformat(), "at": z(at),
                          "all_day": slot_at is None, "slot": name, "slot_at": z(slot_at) if slot_at else None}
                row = next((r for r in waiting if r.planned_slot == name), None)
                if row is None:
                    entries.append(make_entry(id=f"slot:{key}:{day.isoformat()}:{name}", status=status,
                                              source="slot_rule", note=note, **shared))
                    continue
                waiting.remove(row)
                if row.held:
                    status, note = "held", None
                elif status == "open":
                    status = "planned"
                else:
                    note = note or "Planned in the ledger for this slot; nothing is public yet"
                entries.append(make_entry(id=f"plan:{row.ref}", status=status, source="ledger", title=row.title,
                                          ref=row.ref, reason=hold_reason(row.status) if row.held else None,
                                          note=note, **shared))
            for row in waiting:
                # Dated, but with no free slot named: it sits on the day, holding no slot. It is due when the day
                # ends, like the long-form slot, so it never stays Planned on a day that is over.
                status = "held" if row.held else slot_status(as_of, ends, missed_from)
                entries.append(make_entry(
                    id=f"plan:{row.ref}", channel=key, format="long" if row.planned_slot == "long" else "short",
                    status="planned" if status == "open" else status, day=day.isoformat(),
                    at=z(ends - timedelta(minutes=1)), all_day=True, title=row.title, source="ledger", ref=row.ref,
                    reason=hold_reason(row.status) if row.held else None,
                    note="Planned in the ledger for this day; nothing is public yet"
                    if status in ("late", "missed") else None))

    # Supplementary work listed on the public observability dashboard.
    work = data.get("active_work") or {}
    channel_keys = {channel["key"] for channel in roster.channels}
    for item in work.get("items", []) if isinstance(work, dict) else []:
        plan = item.get("calendar") if isinstance(item, dict) else None
        if not isinstance(plan, dict):
            continue
        day = parse_day(plan.get("day"))
        key = plan.get("channel")
        if day is None or not first <= day <= last or key not in channel_keys:
            continue
        fp = plan.get("fp")
        if any(upload.channel == key and (
                (fp and fingerprint(upload.video_id) == fp) or upload.title == item.get("title"))
               for upload in uploads):
            continue
        when = parse_time(plan.get("at"), zone) if plan.get("at") else None
        kind = plan.get("format") or "short"
        status = plan.get("status") or "planned"
        if status == "scheduled" and when is not None and when <= as_of:
            status = "missed" if as_of >= day_end(day, zone) + grace else "late"
        elif when is None and as_of >= day_end(day, zone) and status != "held":
            status = "missed" if as_of >= day_end(day, zone) + grace else "late"

        candidates = [entry for entry in entries
                      if entry["channel"] == key and entry["day"] == day.isoformat()
                      and entry["source"] == "slot_rule" and entry["format"] == kind]
        if when is not None:
            candidates.sort(key=lambda entry: (
                abs((parse_time(entry["at"], zone) - when).total_seconds()), entry["id"]))
        chosen = candidates[0] if candidates else None
        entry = make_entry(
            id=f"work:{plan['id']}", channel=key, format=kind, status=status, day=day.isoformat(),
            at=z(when) if when else z(day_end(day, zone) - timedelta(minutes=1)),
            all_day=when is None, title=item.get("title"), fp=fp, source="active_work",
            note=item.get("details"),
            reason="Awaiting approval" if status == "held" else None,
        )
        if chosen is not None:
            entry["slot"] = chosen["slot"]
            entry["slot_at"] = chosen["slot_at"]
            if when is not None and chosen["slot_at"]:
                entry["offset_minutes"] = round((when - parse_time(chosen["slot_at"], zone)).total_seconds() / 60)
            entries.remove(chosen)
        entries.append(entry)

    entries.sort(key=lambda entry: (entry["at"], entry["channel"], entry["id"]))
    ledger_as_of = ledger.get("updated_at_et") if isinstance(ledger, dict) else None
    return {
        "schema_version": SCHEMA_VERSION,
        "as_of": z(as_of),
        "time_zone": config["time_zone"],
        "window": {"from": first.isoformat(), "to": last.isoformat()},
        "sources": [
            {"id": "youtube_public", "label": "YouTube public feed (docs/data.json)", "as_of": z(as_of)},
            {"id": "slot_rule", "label": "Slot rule (docs/calendar_config.json slot periods)", "as_of": None},
            *([{"id": "active_work", "label": "Active work (docs/data.json)", "as_of": z(as_of)}]
              if any(entry["source"] == "active_work" for entry in entries) else []),
            {"id": "ledger", "label": "Paired ledger (docs/marvel_paired_pipeline.json)",
             "as_of": ledger_as_of if isinstance(ledger_as_of, str) else None},
        ],
        "groups": [{"id": group["id"], "label": group["label"]} for group in config["groups"]],
        "channels": [channel_row(channel, roster, today, first, last) for channel in roster.channels],
        "entries": entries,
        "next_in_line": next_in_line,
    }


def channel_row(channel: dict, roster: Roster, today: date, first: date, last: date) -> dict:
    period = roster.shown_period(channel["key"], today, first, last)
    rule = None
    if period is not None:
        rule = {"short_slots_local": list(period.slots), "long_per_day": period.long_per_day,
                "min_gap_hours": period.min_gap_hours,
                "counting_from": roster.first_day(channel["key"]).isoformat(), "reason": period.reason}
    return {
        "key": channel["key"], "code": channel["code"], "name": channel["name"], "group": channel["group"],
        "status": channel["status"], "status_note": channel.get("note") or "",
        "platforms": [{"platform": p["platform"], "tracked": p["tracked"]} for p in channel["platforms"]],
        "slot_rule": rule, "youtube_channel_id": channel.get("youtube_channel_id"),
    }


def serialize(calendar: dict) -> str:
    return json.dumps(calendar, ensure_ascii=False, indent=1) + "\n"


def summarize(calendar: dict, off_slot_minutes: int) -> dict:
    """Counts for the command's one-line report. Off slot is words on the screen, never a flag in the file."""
    entries = calendar["entries"]
    filled = [e for e in entries if (e.get("slot") or "").startswith("short-") and e.get("offset_minutes") is not None]
    by_status: dict[str, int] = {}
    for entry in entries:
        by_status[entry["status"]] = by_status.get(entry["status"], 0) + 1
    return {
        "entries": len(entries),
        "by_status": dict(sorted(by_status.items())),
        "short_slots_filled": len(filled),
        "short_slots_off": sum(1 for e in filled if abs(e["offset_minutes"]) > off_slot_minutes),
        "short_slots_missed": sum(1 for e in entries if e["status"] == "missed" and e.get("format") == "short"),
        "long_slots_missed": sum(1 for e in entries if e["status"] == "missed" and e.get("slot") == "long"),
        "next_in_line": len(calendar.get("next_in_line", [])),
    }


# ---------------------------------------------------------------- checks

def check_calendar(calendar: Any, schema: dict) -> list[str]:
    """Errors in a calendar file: the schema, then one entry per id, per video and per slot key."""
    errors = [f"calendar: {error}" for error in schema_errors(calendar, schema)]
    if errors:
        return errors
    channels = {channel["key"] for channel in calendar["channels"]}
    groups = {group["id"] for group in calendar["groups"]}
    for channel in calendar["channels"]:
        if channel["group"] not in groups:
            errors.append(f"calendar: channel {channel['key']} is in a group that is not listed: {channel['group']}")
    seen_ids: set[str] = set()
    seen_videos: dict[str, str] = {}
    seen_slots: dict[tuple[str, str, str], str] = {}
    for entry in calendar["entries"]:
        if entry["id"] in seen_ids:
            errors.append(f"calendar: duplicate entry id {entry['id']}")
        seen_ids.add(entry["id"])
        if entry["channel"] not in channels:
            errors.append(f"calendar: entry {entry['id']} names a channel that is not listed: {entry['channel']}")
        video = entry.get("video_id")
        if video:
            if video in seen_videos:
                errors.append(f"calendar: duplicate video {video} (entries {seen_videos[video]} and {entry['id']}); "
                              "one entry per video")
            seen_videos.setdefault(video, entry["id"])
        if entry.get("slot"):
            slot_key = (entry["channel"], entry["day"], entry["slot"])
            if slot_key in seen_slots:
                errors.append(f"calendar: duplicate slot {entry['channel']} {entry['day']} {entry['slot']} "
                              f"(entries {seen_slots[slot_key]} and {entry['id']}); one entry per slot key")
            seen_slots.setdefault(slot_key, entry["id"])
    seen_parts: set[tuple[str, str]] = set()
    for row in calendar["next_in_line"]:
        part = (row["channel"], row["ref"])
        if part in seen_parts:
            errors.append(f"calendar: next_in_line lists {row['ref']} twice for {row['channel']}; one row per "
                          "ledger part")
        seen_parts.add(part)
    return errors


def check_config(config: Any, config_schema: dict | None) -> list[str]:
    if config_schema is not None:
        errors = [f"calendar_config: {error}" for error in schema_errors(config, config_schema)]
        if errors:
            return errors
    errors = []
    try:
        ZoneInfo(config["time_zone"])
    except Exception:  # an unknown zone name, or one the system has no data for
        errors.append(f"calendar_config: time_zone {config.get('time_zone')!r} is not a zone this system knows")
    groups = {group["id"] for group in config["groups"]}
    names: dict[str, str] = {}
    codes: set[str] = set()
    for channel in config["channels"]:
        key = channel["key"]
        for name in [key, *channel.get("aliases", [])]:
            if name in names:
                errors.append(f"calendar_config: the slug {name} is used twice ({names[name]} and {key})")
            names[name] = key
        if channel["code"] in codes:
            errors.append(f"calendar_config: the code {channel['code']} is used twice")
        codes.add(channel["code"])
        if channel["group"] not in groups:
            errors.append(f"calendar_config: {key} is in a group that is not listed: {channel['group']}")
        previous_end: date | None = None
        periods = channel.get("slot_periods", [])
        for index, period in enumerate(periods):
            start, end = parse_day(period.get("from")), parse_day(period.get("to")) if "to" in period else None
            if start is None or ("to" in period and end is None):
                errors.append(f"calendar_config: {key} slot period {index + 1} has a date that is not a real day")
                break
            if end is not None and end < start:
                errors.append(f"calendar_config: {key} slot period {index + 1} ends before it starts")
            if end is None and index != len(periods) - 1:
                errors.append(f"calendar_config: {key} slot period {index + 1} has no end but is not the last one")
            if index and (previous_end is None or start <= previous_end):
                errors.append(f"calendar_config: {key} slot period {index + 1} overlaps the one before it")
            previous_end = end
            slots = period["short_slots_local"]
            if slots != sorted(set(slots)):
                errors.append(f"calendar_config: {key} slot period {index + 1} must list each slot once, "
                              "earliest first")
    for lane in config.get("ledger_lanes", []):
        if lane["channel"] not in names:
            errors.append(f"calendar_config: ledger lane {lane['ledger_key']} names an unknown channel "
                          f"{lane['channel']}")
    taken: set[str] = set()
    for item in config.get("taken_down", []):
        if item["video_id"] in taken:
            errors.append(f"calendar_config: taken_down lists {item['video_id']} twice")
        taken.add(item["video_id"])
        if "channel" in item and item["channel"] not in names:
            errors.append(f"calendar_config: taken_down {item['video_id']} names an unknown channel "
                          f"{item['channel']}")
    return errors


def normal_status(text: Any) -> str:
    return re.sub(r"[^a-z]+", "_", str(text or "").lower()).strip("_")


def check_inputs(data: Any, config: Any, ledger: Any, channel_files: dict[str, dict] | None = None,
                 config_schema: dict | None = None) -> Problems:
    """Errors that stop a build, and warnings that never do (so another bot's edit can't fail this check)."""
    problems = Problems()
    problems.errors.extend(check_config(config, config_schema))
    if problems.errors:
        return problems
    roster = Roster(config)
    if not isinstance(data, dict):
        problems.errors.append("data.json must be a JSON object")
        return problems
    try:
        as_of = read_as_of(data, roster.zone)
    except CalendarError as exc:
        problems.errors.append(str(exc))
        return problems
    today = local_day(as_of, roster.zone)

    seen: set[str] = set()
    lost: dict[str, list[str]] = {}
    for raw in raw_uploads(data):
        video_id = raw.get("id")
        if not isinstance(video_id, str) or not video_id:
            problems.errors.append("an upload has no id")
            continue
        if video_id in seen:
            problems.errors.append(f"duplicate upload id {video_id} in the feed; one entry per video")
        seen.add(video_id)
        slug = raw.get("channel_slug")
        if roster.resolve(slug) is None:
            lost.setdefault(str(slug), []).append(video_id)
        if raw.get("title") is not None and not isinstance(raw.get("title"), str):
            problems.errors.append(f"upload {video_id} ({slug}) has a title that is not text: "
                                   f"{_short(raw.get('title'))}")
        if parse_time(raw.get("published_at_et"), roster.zone) is None:
            problems.warnings.append(f"upload {video_id} ({slug}) has no time; it shows as out, time unknown, on "
                                     "the day the feed was read, and its channel's empty slots of that kind are "
                                     "not counted as missed while it has none")
    for slug, videos in sorted(lost.items()):
        problems.errors.append(f"no channel or alias in calendar_config resolves the upload slug {slug!r} "
                               f"({len(videos)} upload(s), for example {videos[0]})")

    for item in config.get("taken_down", []):
        if item["video_id"] not in seen and (
                "channel" not in item or parse_time(item.get("published_at"), roster.zone) is None):
            problems.warnings.append(f"taken_down {item['video_id']} is not in the feed and the list gives no "
                                     "channel and time for it, so it is not shown")

    for row in data.get("channels") or []:
        if not isinstance(row, dict):
            continue
        key = roster.resolve(row.get("slug"))
        if key is None:
            problems.warnings.append(f"data.json lists a channel that is not on the calendar roster: "
                                     f"{row.get('slug')!r}")
            continue
        their_id, our_id = row.get("id"), roster.by_key[key].get("youtube_channel_id")
        if their_id and their_id != our_id:
            problems.warnings.append(f"{key}: data.json has the public channel id {their_id} but calendar_config "
                                     f"has {our_id or 'none'}")
        theirs, ours = normal_status(row.get("status")), roster.by_key[key]["status"]
        if theirs and theirs != ours and ours not in SAME_STATUS.get(theirs, ()):
            problems.warnings.append(f"{key}: status is {ours} here but data.json says {row.get('status')!r}")

    for channel in roster.channels:
        if roster.uncounted_periods(channel["key"]):
            problems.warnings.append(
                f"{channel['key']}: its status is {channel['status']}, so its slot period with no end date counts "
                "nothing. Give the period a `to` date (its last counted day) to keep the days before it counted")

    for folder, described in sorted((channel_files or {}).items()):
        check_channel_file(problems, roster, today, folder, described)
    if problems.errors:
        return problems

    for lane in config.get("ledger_lanes", []):
        if not isinstance(ledger, dict) or not isinstance(ledger.get(lane["ledger_key"]), list):
            problems.warnings.append(f"the ledger has no list named {lane['ledger_key']}, so {lane['channel']} "
                                     "has no ledger parts")
    uploads_by_channel: dict[str, list[dict]] = {}
    for raw in raw_uploads(data):
        uploads_by_channel.setdefault(roster.resolve(raw.get("channel_slug")), []).append(raw)
    listed: set[str] = set()
    for row in ledger_rows(ledger, config, roster):
        if row.ref in listed:
            problems.errors.append(f"the ledger lists the id {row.ref} twice; one row per part")
        listed.add(row.ref)
    for row in ledger_rows(ledger, config, roster):
        if row.youtube_id or row.part is None:
            continue
        out = [raw for raw in uploads_by_channel.get(row.channel, [])
               if any(int(n) == row.part for n in PART_NUMBER.findall(raw.get("title") or ""))]
        if out:
            named = ", ".join(f"{raw['id']} {raw.get('title')!r}" for raw in out[:3])
            problems.warnings.append(
                f"ledger lag: {row.channel} already has {len(out)} upload(s) titled part {row.part} ({named}) but "
                f"the ledger row {row.ref} has no youtube_id (status {row.status})")
    return problems


def check_channel_file(problems: Problems, roster: Roster, today: date, folder: str, described: Any) -> None:
    """Warn when the slot period in force today is not what channels/<folder>/channel.json says."""
    if not isinstance(described, dict):
        return
    names = [described.get("channel_slug"), folder, *(described.get("aliases") or [])]
    key = next((roster.resolve(name) for name in names if roster.resolve(name)), None)
    where = f"channels/{folder}/channel.json"
    if key is None:
        problems.warnings.append(f"{where} is not on the calendar roster")
        return
    cadence = described.get("cadence") if isinstance(described.get("cadence"), dict) else {}
    their_slots = cadence.get("short_slots_et")
    period = roster.period_on(key, today)
    if period is None:
        if their_slots:
            status = roster.by_key[key]["status"]
            why = f"its status here is {status}" if status != ACTIVE else f"no slot period covers {today.isoformat()}"
            problems.warnings.append(f"{key}: {where} has a cadence ({', '.join(their_slots)}) but the calendar "
                                     f"counts no slots for it ({why})")
        return
    if not their_slots:
        problems.warnings.append(f"{key}: the calendar counts slots but {where} has no cadence")
        return
    for label, ours, theirs in (
            ("Shorts at", list(period.slots), list(their_slots)),
            ("long-form a day", period.long_per_day, cadence.get("long_form_per_day_min")),
            ("hours between Shorts", period.min_gap_hours, cadence.get("min_hours_between_shorts"))):
        if ours != theirs:
            problems.warnings.append(f"{key}: the current slot period says {label} {_plain(ours)} but {where} says "
                                     f"{_plain(theirs)}")


def _plain(value: Any) -> str:
    return ", ".join(str(item) for item in value) if isinstance(value, list) else str(value)


# ---------------------------------------------------------------- the command

def read_json(path: Path, what: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise CalendarError(f"missing {what}: {path}") from None
    except json.JSONDecodeError as exc:
        raise CalendarError(f"{what} is not valid JSON ({path}): {exc}") from None


def read_channel_files(folder: Path) -> dict[str, dict]:
    found: dict[str, dict] = {}
    if not Path(folder).is_dir():
        return found
    for path in sorted(Path(folder).glob("*/channel.json")):
        try:
            found[path.parent.name] = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue  # not this script's file to judge; the repo's JSON check reports it
    return found


def prepare(args: argparse.Namespace) -> tuple[Problems, dict | None, str | None, dict | None]:
    """Read the inputs, check them, and build in memory. Returns the problems, the calendar, its text, the config."""
    data = read_json(args.data, "data file")
    config = read_json(args.config, "calendar settings")
    ledger = read_json(args.ledger, "ledger")
    schema = read_json(args.schema, "calendar schema")
    config_schema = read_json(args.config_schema, "settings schema")
    problems = check_inputs(data, config, ledger, read_channel_files(args.channels_dir), config_schema)
    if problems.errors:
        return problems, None, None, config
    calendar = build_calendar(data, config, ledger)
    problems.errors.extend(check_calendar(calendar, schema))
    text = serialize(calendar)
    size, limit = len(text.encode("utf-8")), config["tunables"]["max_calendar_bytes"]
    if size > limit:
        problems.errors.append(f"calendar.json would be {size} bytes, over the limit of {limit}")
    return problems, calendar, text, config


def report(problems: Problems) -> None:
    for warning in problems.warnings:
        print(f"warning: {warning}", file=sys.stderr)
    for error in problems.errors:
        print(f"error: {error}", file=sys.stderr)


def summary_line(calendar: dict, config: dict) -> str:
    counts = summarize(calendar, config["tunables"]["off_slot_minutes"])
    statuses = ", ".join(f"{name} {count}" for name, count in counts["by_status"].items())
    return (f"{counts['entries']} entries ({statuses}); {counts['next_in_line']} next in line; "
            f"{counts['short_slots_off']} of {counts['short_slots_filled']} filled Short slots more than "
            f"{config['tunables']['off_slot_minutes']} min off; as of {calendar['as_of']}")


def command_validate(args: argparse.Namespace) -> int:
    problems, calendar, text, config = prepare(args)
    calendar_path = args.calendar
    if calendar_path is None and Path(args.data) == DEFAULT_DATA and DEFAULT_OUT.exists():
        calendar_path = DEFAULT_OUT
    if calendar_path is not None and not problems.errors:
        written = read_json(calendar_path, "calendar file")
        file_errors = check_calendar(written, read_json(args.schema, "calendar schema"))
        problems.errors.extend(f"{calendar_path}: {error}" for error in file_errors)
        if not file_errors and written.get("as_of") != calendar["as_of"]:
            problems.warnings.append(f"{calendar_path} was built as of {written.get('as_of')}; the data is now as "
                                     f"of {calendar['as_of']}. Rebuild it.")
        elif not file_errors and Path(calendar_path).read_text(encoding="utf-8") != text:
            problems.warnings.append(f"{calendar_path} differs from a fresh build of the same data. Rebuild it.")
    report(problems)
    if problems.errors:
        print(f"{len(problems.errors)} calendar error(s)", file=sys.stderr)
        return 1
    print(f"validated: {summary_line(calendar, config)}; {len(problems.warnings)} warning(s)")
    return 0


def command_build(args: argparse.Namespace) -> int:
    out = Path(args.out)
    own_inputs = (("--data", args.data, DEFAULT_DATA), ("--config", args.config, DEFAULT_CONFIG),
                  ("--ledger", args.ledger, DEFAULT_LEDGER))
    other = [flag for flag, given, own in own_inputs if Path(given).resolve() != own.resolve()]
    if other and out.resolve() == DEFAULT_OUT.resolve():
        raise CalendarError(f"{DEFAULT_OUT} is the public calendar and is built only from the repo's own inputs. "
                            f"With another {', '.join(other)}, give --out a path somewhere else")
    problems, calendar, text, config = prepare(args)
    report(problems)
    if problems.errors:
        print(f"{len(problems.errors)} calendar error(s); nothing was written", file=sys.stderr)
        return 1
    out.write_text(text, encoding="utf-8")
    print(f"wrote {out} ({len(text.encode('utf-8'))} bytes): {summary_line(calendar, config)}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build and check the read-only release calendar.")
    commands = parser.add_subparsers(dest="command", required=True)
    validate = commands.add_parser("validate", help="check the inputs and the calendar they build; write nothing")
    build = commands.add_parser("build", help="check, then write calendar.json")
    for command in (validate, build):
        command.add_argument("--data", type=Path, default=DEFAULT_DATA, help="data.json (uploads and as_of)")
        command.add_argument("--config", type=Path, default=DEFAULT_CONFIG, help="calendar_config.json")
        command.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER, help="the paired ledger")
        command.add_argument("--channels-dir", type=Path, default=DEFAULT_CHANNELS_DIR,
                             help="folder of <channel>/channel.json files, read only to warn about drift")
        command.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA, help="calendar.schema.json")
        command.add_argument("--config-schema", type=Path, default=DEFAULT_CONFIG_SCHEMA,
                             help="calendar_config.schema.json")
    validate.add_argument("--calendar", type=Path, default=None,
                          help="also check this calendar file (default: docs/calendar.json, when the default "
                               "--data is used and the file exists)")
    build.add_argument("--out", type=Path, default=DEFAULT_OUT,
                       help="where to write calendar.json (needed with any other --data, --config or --ledger)")
    args = parser.parse_args(argv)
    try:
        return command_validate(args) if args.command == "validate" else command_build(args)
    except CalendarError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
