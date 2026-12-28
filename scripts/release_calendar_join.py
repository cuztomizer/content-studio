"""Join a private reader's scheduled rows to a built release calendar.

Python 3 standard library only. The rule is in docs/RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md, section A3,
"Joining a private scheduled row to its public upload". The console and Marketiz each overlay their own private read
of scheduled uploads on docs/calendar.json. This file is that join written once, as one pure function, so both
readers can test the same cases: tests/fixtures/calendar/join/ holds made-up private rows and the calendar each set
must give.

What it never does:
  - It never reads a private source, a file, the network or the clock. The caller passes the rows in. "Now" is the
    calendar's own as_of.
  - It never changes the calendar it is given. It returns a new one.
  - It is never run on this repo's own docs/calendar.json for publishing. The result holds titles that are not
    public (`title_public` false), so it belongs on a private screen only.

A private row is a dict the reader fills from its own read:
  video_id      the video's id. Required. It is never written to the result; only its fingerprint (`fp`) is.
  channel       the calendar's channel key. Required. A row for a channel that isn't on the roster shows nothing.
  scheduled_at  the time it is set for, in UTC, ending in Z. Required.
  format        "short" (the default) or "long".
  title         the title as the private source has it, or null.
  approval      {"state": awaiting|approved|held|not_needed|unknown, "by", "at"}, or null for "awaiting".
  hold_reason   why it is held, or null when it is not.
  ref           the ledger id, when the reader knows it. Otherwise it is looked up in `ledger_refs`.

The join, in A3's order. Each row is tried against the calendar's entries by:
  1. fingerprint: an upload whose `fp` is the row's video id, fingerprinted. That upload is the row, now public.
  2. the ledger id: `ledger_refs` maps a video id to a ledger id (the ledger's own `youtube_id`). An upload that
     carries that `ref` is the row, now public. A part still listed in `next_in_line` leaves that list, because it
     is on the calendar now.
  3. the slot key (channel, day and slot): the slot of the row's kind nearest its time on its day.

What then happens to the row:
  - Its upload is public (by 1 or 2, or by 3 when the row's time has passed and an upload sits in its slot): the
    upload absorbs it. The upload keeps its own public title and gains the note "Was scheduled for 7:00 AM". The
    scheduled row is not written. One entry per video.
  - Its slot is empty and its time is still ahead: it takes the slot's entry over as `scheduled`. One entry per
    slot key. Screens word an approval that is not recorded as "waiting for your OK".
  - Its slot is empty and its time has passed: it takes the slot's entry over and keeps the slot's own clock, Late
    until the builder calls the slot Missed, with "Was scheduled for 7:00 AM; never went public". Held if a hold
    exists, whatever the time.
  - No slot is free for it (the channel counts none, or they are taken): it stands on its day with no slot.

Left out on purpose: several scheduled rows on one day are each tied to the nearest free slot in time order, not
paired the way the builder pairs public Shorts (`release_calendar.assign`). A dated ledger part (`plan:`) is joined
by its slot key only.
"""
from __future__ import annotations

import copy
import sys
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release_calendar as rc  # noqa: E402


SOURCE_ID = "youtube_studio"
SOURCE_LABEL = "Scheduled uploads (private read)"
ROW_FORMATS = ("short", "long")
OPEN_APPROVAL = {"state": "awaiting", "by": None, "at": None}


def _utc(text: Any, what: str) -> datetime:
    if not isinstance(text, str) or not text.endswith("Z"):
        raise rc.CalendarError(f"{what} must be a UTC time ending in Z, not {text!r}")
    try:
        return datetime.fromisoformat(text[:-1] + "+00:00")
    except ValueError:
        raise rc.CalendarError(f"{what} is not a time: {text!r}") from None


def _clock(moment: datetime, zone: ZoneInfo, against: date) -> str:
    """7:00 AM, or Jan 11, 7:00 AM when the day is not the one the entry sits on."""
    local = moment.astimezone(zone)
    words = f"{local.hour % 12 or 12}:{local.minute:02d} {'AM' if local.hour < 12 else 'PM'}"
    return words if local.date() == against else f"{rc.MONTHS[local.month - 1]} {local.day}, {words}"


def _is_public(entry: dict) -> bool:
    return bool(entry.get("video_id"))


def _slot_of_kind(entry: dict, kind: str) -> bool:
    slot = entry.get("slot") or ""
    return slot == "long" if kind == "long" else slot.startswith("short-")


def _prefix(words: str, note: Any) -> str:
    return f"{words}. {note}" if note else words


def join_private_rows(calendar: dict, rows: list[dict], read_at: str | None = None,
                      ledger_refs: dict[str, str] | None = None) -> dict:
    """The calendar with the private scheduled rows joined in. See the module's notes for the rule.

    `read_at` is when the private source was read (UTC, ending in Z), for the source line. `ledger_refs` maps a
    video id to its ledger id, from the public ledger's `youtube_id`.
    """
    joined = copy.deepcopy(calendar)
    zone = ZoneInfo(joined["time_zone"])
    as_of = _utc(joined["as_of"], "the calendar's as_of")
    first, last = date.fromisoformat(joined["window"]["from"]), date.fromisoformat(joined["window"]["to"])
    roster = {channel["key"] for channel in joined["channels"]}
    entries: list[dict] = joined["entries"]
    by_fp = {entry["fp"]: entry for entry in entries if entry.get("fp") and _is_public(entry)}
    ledger_refs = ledger_refs or {}
    if read_at is not None:
        _utc(read_at, "read_at")

    seen: set[str] = set()
    timed: list[tuple[datetime, str, dict]] = []
    for row in rows:
        video_id = row.get("video_id")
        if not isinstance(video_id, str) or not video_id:
            raise rc.CalendarError("a private row has no video_id")
        if video_id in seen:
            raise rc.CalendarError(f"two private rows name the video {rc.fingerprint(video_id)} (fp); one per video")
        seen.add(video_id)
        if row.get("format", "short") not in ROW_FORMATS:
            raise rc.CalendarError(f"a private row's format must be one of {', '.join(ROW_FORMATS)}")
        timed.append((_utc(row.get("scheduled_at"), "a private row's scheduled_at"), video_id, row))
    timed.sort(key=lambda item: (item[0], item[1]))

    taken: set[str] = set()  # ids of the entries a private row has taken over or been absorbed into by slot key
    placed_refs: set[str] = set()
    for when, video_id, row in timed:
        if row.get("channel") not in roster:
            continue  # a connection to a channel that isn't on the roster shows nothing
        channel, kind = row["channel"], row.get("format", "short")
        fp = rc.fingerprint(video_id)
        ref = row.get("ref") or ledger_refs.get(video_id)
        day = when.astimezone(zone).date()

        public = by_fp.get(fp)
        if public is None and ref:
            public = next((entry for entry in entries
                           if entry.get("ref") == ref and _is_public(entry) and entry["channel"] == channel), None)
        own = None
        if public is None:
            # The slots of its kind on its day, nearest in time first. The long-form slot has no time of its own.
            nearby = sorted(
                (entry for entry in entries if entry["channel"] == channel and entry["day"] == day.isoformat()
                 and _slot_of_kind(entry, kind) and entry["id"] not in taken),
                key=lambda entry: (abs((_utc(entry["slot_at"], "slot_at") - when).total_seconds())
                                   if entry.get("slot_at") else 0, entry["slot"]))
            for entry in nearby:
                if _is_public(entry):
                    if when <= as_of:
                        public = entry
                        break
                    continue  # that slot went to another upload; the row's own time is still ahead
                own = entry
                taken.add(entry["id"])
                break

        if public is not None:
            taken.add(public["id"])  # one scheduled row per upload
            words = "Was scheduled for " + _clock(when, zone, date.fromisoformat(public["day"]))
            public["note"] = _prefix(words, public.get("note"))
            if public.get("approval") is None and row.get("approval"):
                public["approval"] = copy.deepcopy(row["approval"])
            if ref and not public.get("ref"):
                public["ref"] = ref
            if ref:
                placed_refs.add(ref)
            continue
        if own is None and not first <= day <= last:
            continue  # nothing of it is inside the window

        held = bool(row.get("hold_reason")) or (own is not None and own["status"] == "held")
        told = "Was scheduled for " + _clock(when, zone, day)
        if held:
            status, note = "held", None
        elif when > as_of:
            status, note = "scheduled", None
        elif own is not None and own["status"] != "missed":
            status, note = "late", told + "; nothing is public yet"
        else:
            status, note = "missed", told + "; never went public"
        entry = own if own is not None else {**rc.ENTRY_DEFAULTS, "id": f"fp:{fp}", "channel": channel,
                                             "format": kind, "day": day.isoformat(), "flags": []}
        slot_at = _utc(entry["slot_at"], "slot_at") if entry.get("slot_at") else None
        entry.update({
            "status": status, "at": rc.z(when), "all_day": False,
            "offset_minutes": round((when - slot_at).total_seconds() / 60) if slot_at else None,
            "title": row.get("title"), "title_public": False if row.get("title") else None,
            "video_id": None, "url": None, "fp": fp, "source": SOURCE_ID,
            "approval": copy.deepcopy(row.get("approval") or OPEN_APPROVAL),
            "reason": (row.get("hold_reason") or entry.get("reason")) if held else None,
            "note": note, "ref": ref or entry.get("ref"),
        })
        if own is None:
            entries.append(entry)
        if entry["ref"]:
            placed_refs.add(entry["ref"])

    joined["next_in_line"] = [part for part in joined["next_in_line"] if part["ref"] not in placed_refs]
    if timed and not any(source.get("id") == SOURCE_ID for source in joined["sources"]):
        joined["sources"].append({"id": SOURCE_ID, "label": SOURCE_LABEL, "as_of": read_at})
    entries.sort(key=lambda entry: (entry["at"], entry["channel"], entry["id"]))
    return joined
