#!/usr/bin/env python3
"""Tests for the release calendar builder (scripts/release_calendar.py).

One test per rule in docs/RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md, section A3, plus the contract in A2. The inputs
are made up. Small ones are written inline; the three in tests/fixtures/calendar/ also have expected outputs that
readers in other repos test their parsers against.
"""
from __future__ import annotations

import contextlib
import copy
import hashlib
import io
import json
import random
import re
import sys
import tempfile
import unittest
import warnings
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import release_calendar as rc  # noqa: E402


FIXTURES = REPO_ROOT / "tests" / "fixtures" / "calendar"
CASES = ("week", "edge", "clock_change")
SCHEMA = json.loads((REPO_ROOT / "schemas" / "calendar.schema.json").read_text(encoding="utf-8"))
CONFIG_SCHEMA = json.loads((REPO_ROOT / "schemas" / "calendar_config.schema.json").read_text(encoding="utf-8"))
UTC = timezone.utc

# The contract's listed fields (DETAILS A2). Written out here, not imported, so the builder can't quietly grow one.
TOP_FIELDS = {"schema_version", "as_of", "time_zone", "window", "sources", "groups", "channels", "entries",
              "next_in_line"}
CHANNEL_FIELDS = {"key", "code", "name", "group", "status", "status_note", "platforms", "slot_rule",
                  "youtube_channel_id"}
SLOT_RULE_FIELDS = {"short_slots_local", "long_per_day", "min_gap_hours", "counting_from", "reason"}
ENTRY_FIELDS = {"id", "channel", "platform", "format", "status", "day", "at", "all_day", "slot", "slot_at",
                "offset_minutes", "title", "title_public", "video_id", "url", "fp", "source", "flags", "gap_hours",
                "approval", "reason", "note", "ref", "room_session"}
NEXT_FIELDS = {"channel", "ref", "title", "ledger_status"}
FORBIDDEN_WORDING = ("auto-publish", "goes public", "will go public")
# The one input error CI lives with for a while (see RealRepoTests): a channel the roster doesn't know yet.
UNKNOWN_SLUG = "no channel or alias in calendar_config resolves the upload slug"


# ---------------------------------------------------------------- made-up inputs

def period(frm="2027-01-11", slots=("07:00", "17:00"), long=1, gap=8, to=None):
    out = {"from": frm, "short_slots_local": list(slots), "long_per_day": long, "min_gap_hours": gap,
           "reason": "Made-up rule."}
    if to:
        out["to"] = to
    return out


def chan(key="alpha", status="active", periods=None, aliases=(), yt=None):
    return {"key": key, "code": key[:3].upper(), "name": key.title(), "group": "stories", "status": status,
            "status_as_of": "2027-01-01", "status_source": "made up", "note": "", "youtube_channel_id": yt,
            "aliases": list(aliases), "platforms": [{"platform": "youtube", "tracked": "public_feed"}],
            "slot_periods": [period()] if periods is None else periods}


def cfg(channels=None, back=3, ahead=1, grace=6, max_bytes=409600, lanes=(), taken_down=()):
    return {"schema_version": "1.0.0", "time_zone": "America/New_York",
            "tunables": {"window_days_back": back, "window_days_ahead": ahead, "missed_grace_hours": grace,
                         "off_slot_minutes": 30, "max_calendar_bytes": max_bytes},
            "groups": [{"id": "stories", "label": "Stories"}], "ledger_lanes": list(lanes),
            "taken_down": list(taken_down), "channels": channels if channels is not None else [chan()]}


def up(vid, when, slug="alpha", fmt="Short", title=None, duration=45, **extra):
    kind = "shorts/" if fmt == "Short" else "watch?v="
    return {"id": vid, "channel_slug": slug, "title": title or f"Title of {vid}", "format": fmt,
            "published_at_et": when, "duration_s": duration, "url": f"https://www.youtube.com/{kind}{vid}", **extra}


def data(as_of, uploads=(), channels=()):
    return {"refreshed_iso": as_of, "channels": list(channels), "analytics": {"uploads": list(uploads)}}


def build(as_of, uploads=(), config=None, ledger=None):
    return rc.build_calendar(data(as_of, uploads), config or cfg(), ledger or {})


def by_id(calendar, entry_id):
    found = [e for e in calendar["entries"] if e["id"] == entry_id]
    if len(found) != 1:
        raise AssertionError(f"expected one entry {entry_id!r}, found {len(found)}: "
                             f"{[e['id'] for e in calendar['entries']]}")
    return found[0]


def ids(calendar):
    return [e["id"] for e in calendar["entries"]]


def strings(value, skip=()):
    """Every string in a JSON value, keys included. `skip` names fields whose values are left out."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():
            yield key
            if key not in skip:
                yield from strings(item, skip)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item, skip)


def only_new_slugs(errors):
    """True when every input error is an upload slug the roster can't resolve, and there is at least one."""
    return bool(errors) and all(UNKNOWN_SLUG in error for error in errors)


NEW_SLUG_NOTICE = ("docs/data.json has uploads from a channel that docs/calendar_config.json does not list, so the "
                   "release calendar can't be rebuilt until the channel gets a roster row or an alias there "
                   "(README.md, 'Rebuild the release calendar'). `release_calendar.py build` and `validate` fail "
                   "on it by design; this test run only skips the checks that need a build. ")


def cli(*args):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = rc.main([str(a) for a in args])
    return code, out.getvalue(), err.getvalue()


def case_args(case):
    folder = FIXTURES / case
    return ["--data", folder / "data.json", "--config", folder / "calendar_config.json",
            "--ledger", folder / "ledger.json", "--channels-dir", folder / "channels"]


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def write_inputs(folder, data_obj, config_obj, ledger_obj=None):
    folder = Path(folder)
    (folder / "data.json").write_text(json.dumps(data_obj), encoding="utf-8")
    (folder / "calendar_config.json").write_text(json.dumps(config_obj), encoding="utf-8")
    (folder / "ledger.json").write_text(json.dumps(ledger_obj or {}), encoding="utf-8")
    return ["--data", folder / "data.json", "--config", folder / "calendar_config.json",
            "--ledger", folder / "ledger.json", "--channels-dir", folder / "channels"]


# ---------------------------------------------------------------- matching Shorts to slots

class SlotMatchingTests(unittest.TestCase):
    """For each channel and Eastern day: fill the most slots, then keep the total distance smallest."""

    def test_optimal_assignment_beats_nearest_first(self):
        # The greedy trap: taken in time order, 12:30 grabs its nearest slot (5 PM, 4 h 30 min away) and leaves
        # 1:00 PM with 7 AM, 10 h 30 min in all. The best pairing is 9 h 30 min: 12:30 to 7 AM, 1:00 PM to 5 PM.
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidA", "2027-01-12T12:30:00-05:00"),
            up("vidB", "2027-01-12T13:00:00-05:00"),
        ])
        self.assertEqual((by_id(cal, "yt:vidA")["slot"], by_id(cal, "yt:vidA")["offset_minutes"]), ("short-1", 330))
        self.assertEqual((by_id(cal, "yt:vidB")["slot"], by_id(cal, "yt:vidB")["offset_minutes"]), ("short-2", -240))

    def test_two_shorts_near_one_slot_still_fill_both_slots(self):
        # Both are nearest to 5 PM. Filling the most slots comes first, so neither is left over.
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidA", "2027-01-12T16:00:00-05:00"),
            up("vidB", "2027-01-12T18:00:00-05:00"),
        ])
        self.assertEqual(by_id(cal, "yt:vidA")["slot"], "short-1")
        self.assertEqual(by_id(cal, "yt:vidB")["slot"], "short-2")
        self.assertEqual([i for i in ids(cal) if i.startswith("slot:alpha:2027-01-12:short")], [])

    def test_one_evening_short_takes_the_evening_slot(self):
        cal = build("2027-01-12T23:00:00-05:00", [up("vidA", "2027-01-12T17:30:00-05:00")])
        entry = by_id(cal, "yt:vidA")
        self.assertEqual((entry["slot"], entry["offset_minutes"]), ("short-2", 30))
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-1")["status"], "late")

    def test_assign_tries_every_pairing(self):
        def at(hhmm):
            hour, minute = (int(x) for x in hhmm.split(":"))
            return datetime(2027, 1, 12, hour, minute, tzinfo=UTC)

        slots = [at("07:00"), at("17:00")]
        self.assertEqual(rc.assign([at("12:30"), at("13:00")], slots), {0: 0, 1: 1})
        self.assertEqual(rc.assign([at("17:30")], slots), {0: 1})
        self.assertEqual(rc.assign([at("06:50"), at("16:30"), at("18:00")], slots), {0: 0, 1: 1})
        self.assertEqual(rc.assign([at("18:00"), at("16:30"), at("06:50")], slots), {2: 0, 1: 1})
        self.assertEqual(rc.assign([], slots), {})
        self.assertEqual(rc.assign([at("08:00")], []), {})

    def test_leftover_short_gets_over_cap(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidA", "2027-01-12T06:50:00-05:00"),
            up("vidB", "2027-01-12T16:30:00-05:00"),
            up("vidC", "2027-01-12T18:00:00-05:00"),
        ])
        self.assertEqual(by_id(cal, "yt:vidA")["slot"], "short-1")
        self.assertEqual(by_id(cal, "yt:vidB")["slot"], "short-2")
        extra = by_id(cal, "yt:vidC")
        self.assertIsNone(extra["slot"])
        self.assertIsNone(extra["slot_at"])
        self.assertIsNone(extra["offset_minutes"])
        self.assertIn("over_cap", extra["flags"])
        self.assertNotIn("over_cap", by_id(cal, "yt:vidA")["flags"])

    def test_offset_minutes_is_signed_and_slot_at_is_utc(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidA", "2027-01-12T06:40:00-05:00"),
            up("vidB", "2027-01-12T20:18:00-05:00"),
        ])
        early, late = by_id(cal, "yt:vidA"), by_id(cal, "yt:vidB")
        self.assertEqual((early["offset_minutes"], early["slot_at"]), (-20, "2027-01-12T12:00:00Z"))
        self.assertEqual((late["offset_minutes"], late["slot_at"]), (198, "2027-01-12T22:00:00Z"))
        self.assertEqual(late["at"], "2027-01-13T01:18:00Z")
        self.assertEqual(late["day"], "2027-01-12")


class DayBoundaryTests(unittest.TestCase):
    def test_a_short_at_1_22_am_counts_toward_the_new_day(self):
        # The day ends at midnight Eastern: 5 h 38 min early for 7:00 AM, not a fill for yesterday's 5:00 PM.
        cal = build("2027-01-13T12:00:00-05:00", [up("vidA", "2027-01-13T01:22:24-05:00")])
        entry = by_id(cal, "yt:vidA")
        self.assertEqual(entry["day"], "2027-01-13")
        self.assertEqual(entry["slot"], "short-1")
        self.assertEqual(entry["slot_at"], "2027-01-13T12:00:00Z")
        self.assertEqual(entry["offset_minutes"], -338)
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-2")["status"], "missed")

    def test_today_and_the_window_follow_the_eastern_day_not_the_utc_day(self):
        # 9:00 PM Eastern on Jan 12 is already Jan 13 in UTC. Today is still Jan 12.
        cal = build("2027-01-12T21:00:00-05:00")
        self.assertEqual(cal["as_of"], "2027-01-13T02:00:00Z")
        self.assertEqual(cal["window"], {"from": "2027-01-09", "to": "2027-01-13"})
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-2")["status"], "late")
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:long")["status"], "open")
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-13:short-1")["status"], "open")
        self.assertNotIn("slot:alpha:2027-01-14:short-1", ids(cal))


class SlotStatusTests(unittest.TestCase):
    """Late: the slot's time has passed with nothing in it. Missed: the day has ended, plus 6 hours. Open: future."""

    def status(self, as_of, slot="short-1", day="2027-01-12"):
        return by_id(build(as_of), f"slot:alpha:{day}:{slot}")["status"]

    def test_open_until_the_slot_time_then_late(self):
        self.assertEqual(self.status("2027-01-12T06:59:59-05:00"), "open")
        self.assertEqual(self.status("2027-01-12T07:00:00-05:00"), "late")
        self.assertEqual(self.status("2027-01-12T07:00:00-05:00", "short-2"), "open")
        self.assertEqual(self.status("2027-01-12T23:59:59-05:00", "short-2"), "late")

    def test_late_until_six_hours_after_the_day_ends_then_missed(self):
        self.assertEqual(self.status("2027-01-13T05:59:59-05:00"), "late")
        self.assertEqual(self.status("2027-01-13T06:00:00-05:00"), "missed")
        self.assertEqual(self.status("2027-01-13T05:59:59-05:00", "short-2"), "late")
        self.assertEqual(self.status("2027-01-13T06:00:00-05:00", "short-2"), "missed")

    def test_the_grace_comes_from_the_settings(self):
        cal = rc.build_calendar(data("2027-01-13T02:00:00-05:00"), cfg(grace=2), {})
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-1")["status"], "missed")

    def test_future_days_are_open(self):
        cal = build("2027-01-12T09:00:00-05:00")
        for slot in ("short-1", "short-2", "long"):
            self.assertEqual(by_id(cal, f"slot:alpha:2027-01-13:{slot}")["status"], "open")
        self.assertNotIn("slot:alpha:2027-01-14:short-1", ids(cal))  # the window ends one day ahead

    def test_slot_entries_carry_no_title_or_video(self):
        entry = by_id(build("2027-01-12T09:00:00-05:00"), "slot:alpha:2027-01-12:short-1")
        self.assertEqual(entry["source"], "slot_rule")
        self.assertEqual(entry["format"], "short")
        self.assertEqual((entry["at"], entry["slot_at"]), ("2027-01-12T12:00:00Z", "2027-01-12T12:00:00Z"))
        for field in ("title", "title_public", "video_id", "url", "fp", "offset_minutes", "approval"):
            self.assertIsNone(entry[field], field)


class LongFormTests(unittest.TestCase):
    def test_the_days_first_long_form_fills_the_long_slot(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidLate", "2027-01-12T15:00:00-05:00", fmt="Long-form", duration=700),
            up("vidFirst", "2027-01-12T10:00:00-05:00", fmt="Long-form", duration=600),
        ])
        first, second = by_id(cal, "yt:vidFirst"), by_id(cal, "yt:vidLate")
        self.assertEqual(first["format"], "long")
        self.assertEqual(first["slot"], "long")
        self.assertIsNone(first["slot_at"])
        self.assertIsNone(first["offset_minutes"])
        self.assertIsNone(second["slot"])
        self.assertEqual(second["flags"], [])  # one long-form a day is a floor, not a cap
        self.assertNotIn("slot:alpha:2027-01-12:long", ids(cal))

    def test_a_live_stream_never_fills_the_long_slot(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidLive", "2027-01-12T08:00:00-05:00", fmt="Long-form", duration=None),
        ])
        self.assertEqual(by_id(cal, "yt:vidLive")["format"], "live")
        self.assertIsNone(by_id(cal, "yt:vidLive")["slot"])
        self.assertIn("slot:alpha:2027-01-12:long", ids(cal))

    def test_a_long_form_with_the_everyday_word_live_fills_the_long_slot(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidLong", "2027-01-12T10:00:00-05:00", fmt="Long-form", duration=600,
               title="What If Tony Stark Had to Live Without the Suit?"),
        ])
        self.assertEqual((by_id(cal, "yt:vidLong")["format"], by_id(cal, "yt:vidLong")["slot"]), ("long", "long"))
        self.assertNotIn("slot:alpha:2027-01-12:long", ids(cal))

    def test_a_taken_down_long_form_still_fills_the_long_slot(self):
        cal = rc.build_calendar(data("2027-01-12T23:00:00-05:00", [
            up("vidLong", "2027-01-12T10:00:00-05:00", fmt="Long-form", duration=600),
        ]), cfg(taken_down=[{"video_id": "vidLong"}]), {})
        self.assertEqual((by_id(cal, "yt:vidLong")["status"], by_id(cal, "yt:vidLong")["slot"]),
                         ("taken_down", "long"))
        self.assertNotIn("slot:alpha:2027-01-12:long", ids(cal))

    def test_the_empty_long_slot_is_all_day(self):
        # The long-form slot has no set time: it is open all day, late once the day ends, and missed 6 hours on.
        def long_slot(as_of):
            return by_id(build(as_of), "slot:alpha:2027-01-12:long")

        entry = long_slot("2027-01-12T23:00:00-05:00")
        self.assertEqual((entry["status"], entry["all_day"], entry["format"]), ("open", True, "long"))
        self.assertEqual(entry["at"], "2027-01-13T04:59:00Z")  # 11:59 PM Eastern
        self.assertIsNone(entry["slot_at"])
        self.assertEqual(long_slot("2027-01-13T00:00:00-05:00")["status"], "late")
        self.assertEqual(long_slot("2027-01-13T05:59:59-05:00")["status"], "late")
        self.assertEqual(long_slot("2027-01-13T06:00:00-05:00")["status"], "missed")

    def test_no_long_slot_when_the_rule_asks_for_none(self):
        cal = rc.build_calendar(data("2027-01-12T23:00:00-05:00", [
            up("vidLong", "2027-01-12T10:00:00-05:00", fmt="Long-form", duration=600),
        ]), cfg([chan(periods=[period(long=0)])]), {})
        self.assertIsNone(by_id(cal, "yt:vidLong")["slot"])
        self.assertEqual([i for i in ids(cal) if i.endswith(":long")], [])


class GapTests(unittest.TestCase):
    def test_gap_is_measured_across_midnight(self):
        # 10:30 PM and 5:00 AM the next day are 6 h 30 min apart, on two different Eastern days.
        cal = build("2027-01-13T12:00:00-05:00", [
            up("vidA", "2027-01-12T22:30:00-05:00"),
            up("vidB", "2027-01-13T05:00:00-05:00"),
        ])
        first, second = by_id(cal, "yt:vidA"), by_id(cal, "yt:vidB")
        self.assertEqual((first["at"], second["at"]), ("2027-01-13T03:30:00Z", "2027-01-13T10:00:00Z"))
        self.assertEqual(second["day"], "2027-01-13")
        self.assertIn("gap_under_8h", second["flags"])
        self.assertEqual(second["gap_hours"], 6.5)
        self.assertEqual(first["flags"], [])
        self.assertIsNone(first["gap_hours"])

    def test_exactly_eight_hours_is_fine(self):
        cal = build("2027-01-13T12:00:00-05:00", [
            up("vidA", "2027-01-12T22:30:00-05:00"),
            up("vidB", "2027-01-13T06:30:00-05:00"),
            up("vidC", "2027-01-13T14:29:59-05:00"),
        ])
        self.assertEqual(by_id(cal, "yt:vidB")["flags"], [])
        self.assertIn("gap_under_8h", by_id(cal, "yt:vidC")["flags"])
        self.assertEqual(by_id(cal, "yt:vidC")["gap_hours"], 7.9)  # cut, not rounded: it never reads "8.0"

    def test_the_previous_short_counts_even_when_it_is_outside_the_window(self):
        cal = build("2027-01-20T12:00:00-05:00", [
            up("vidOld", "2027-01-16T23:30:00-05:00"),
            up("vidNew", "2027-01-17T06:00:00-05:00"),
        ])
        self.assertEqual(cal["window"], {"from": "2027-01-17", "to": "2027-01-21"})
        self.assertNotIn("yt:vidOld", ids(cal))
        self.assertIn("gap_under_8h", by_id(cal, "yt:vidNew")["flags"])
        self.assertEqual(by_id(cal, "yt:vidNew")["gap_hours"], 6.5)

    def test_the_gap_line_comes_from_the_period(self):
        # B is 7 hours after A; C, just after midnight, is 5 h 30 min after B.
        uploads = [up("vidA", "2027-01-11T12:00:00-05:00"), up("vidB", "2027-01-11T19:00:00-05:00"),
                   up("vidC", "2027-01-12T00:30:00-05:00")]
        six = rc.build_calendar(data("2027-01-12T23:00:00-05:00", uploads), cfg([chan(periods=[period(gap=6)])]), {})
        self.assertEqual(by_id(six, "yt:vidB")["flags"], [])  # 7 hours is fine when the rule says 6
        # The flag keeps its contract name whatever the rule's hours are; gap_hours carries the real gap.
        self.assertEqual((by_id(six, "yt:vidC")["flags"], by_id(six, "yt:vidC")["gap_hours"]),
                         (["gap_under_8h"], 5.5))
        eight = rc.build_calendar(data("2027-01-12T23:00:00-05:00", uploads), cfg(), {})
        self.assertEqual((by_id(eight, "yt:vidB")["flags"], by_id(eight, "yt:vidB")["gap_hours"]),
                         (["gap_under_8h"], 7.0))
        none = rc.build_calendar(data("2027-01-12T23:00:00-05:00", uploads),
                                 cfg([chan(periods=[period(gap=None)])]), {})
        self.assertEqual((by_id(none, "yt:vidB")["flags"], by_id(none, "yt:vidC")["flags"]), ([], []))

    def test_long_form_does_not_count_as_the_previous_short(self):
        cal = build("2027-01-12T23:00:00-05:00", [
            up("vidLong", "2027-01-12T06:00:00-05:00", fmt="Long-form", duration=600),
            up("vidShort", "2027-01-12T07:00:00-05:00"),
        ])
        self.assertEqual(by_id(cal, "yt:vidShort")["flags"], [])


class CountingTests(unittest.TestCase):
    def test_uploads_before_the_first_period_carry_before_counting(self):
        config = cfg([chan(periods=[period(frm="2027-01-12")])], back=3)
        cal = rc.build_calendar(data("2027-01-13T12:00:00-05:00", [
            up("vidShort", "2027-01-11T09:00:00-05:00"),
            up("vidLong", "2027-01-11T10:00:00-05:00", fmt="Long-form", duration=600),
            up("vidSoon", "2027-01-11T09:30:00-05:00"),
        ]), config, {})
        for entry_id in ("yt:vidShort", "yt:vidLong", "yt:vidSoon"):
            entry = by_id(cal, entry_id)
            self.assertEqual(entry["flags"], ["before_counting"], entry_id)
            self.assertIsNone(entry["slot"], entry_id)
        self.assertEqual([i for i in ids(cal) if i.startswith("slot:alpha:2027-01-11")], [])
        self.assertEqual([i for i in ids(cal) if i.startswith("slot:alpha:2027-01-10")], [])
        self.assertIn("slot:alpha:2027-01-12:short-1", ids(cal))
        self.assertEqual(cal["channels"][0]["slot_rule"]["counting_from"], "2027-01-12")

    def test_channels_that_are_not_active_have_no_slots(self):
        for status in ("halted", "paused", "planned", "launching", "terminated", "onboarding"):
            with self.subTest(status=status):
                cal = rc.build_calendar(data("2027-01-13T12:00:00-05:00", [
                    up("vidA", "2027-01-12T09:00:00-05:00"),
                    up("vidB", "2027-01-12T09:30:00-05:00"),
                    up("vidC", "2027-01-12T09:45:00-05:00"),
                ]), cfg([chan(status=status)]), {})
                self.assertEqual(ids(cal), ["yt:vidA", "yt:vidB", "yt:vidC"])
                for entry in cal["entries"]:
                    self.assertIsNone(entry["slot"])
                    self.assertEqual(entry["flags"], [])
                self.assertIsNone(cal["channels"][0]["slot_rule"])

    def test_a_channel_that_stopped_keeps_the_days_its_dated_period_counted(self):
        # "Counted until Jan 12, paused since": the period has an end date, so it is history and stays.
        uploads = [up("vidA", "2027-01-11T07:05:00-05:00"), up("vidB", "2027-01-13T07:05:00-05:00")]
        for status in ("paused", "halted", "terminated"):
            with self.subTest(status=status):
                config = cfg([chan(status=status, periods=[period(frm="2027-01-11", to="2027-01-12")])])
                cal = rc.build_calendar(data("2027-01-14T12:00:00-05:00", uploads), config, {})
                self.assertEqual((by_id(cal, "yt:vidA")["slot"], by_id(cal, "yt:vidA")["offset_minutes"]),
                                 ("short-1", 5))
                self.assertEqual(by_id(cal, "slot:alpha:2027-01-11:short-2")["status"], "missed")
                self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-1")["status"], "missed")
                self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:long")["status"], "missed")
                self.assertIsNone(by_id(cal, "yt:vidB")["slot"])  # after the period: no slots, so no miss
                self.assertEqual([i for i in ids(cal) if i.startswith("slot:alpha:2027-01-13")], [])
                self.assertEqual([i for i in ids(cal) if i.startswith("slot:alpha:2027-01-14")], [])
                rule = cal["channels"][0]["slot_rule"]
                self.assertEqual((rule["short_slots_local"], rule["counting_from"]), (["07:00", "17:00"], "2027-01-11"))

    def test_a_stopped_channel_with_an_open_ended_period_is_a_warning(self):
        problems = rc.check_inputs(data("2027-01-13T12:00:00-05:00"), cfg([chan(status="paused")]), {})
        self.assertEqual(problems.errors, [])
        self.assertTrue(any("alpha" in w and "paused" in w and "`to`" in w for w in problems.warnings),
                        problems.warnings)
        closed = cfg([chan(status="paused", periods=[period(frm="2027-01-11", to="2027-01-12")])])
        self.assertEqual(rc.check_inputs(data("2027-01-13T12:00:00-05:00"), closed, {}).warnings, [])
        self.assertEqual(rc.check_inputs(data("2027-01-13T12:00:00-05:00"), cfg(), {}).warnings, [])

    def test_the_channel_row_names_the_nearest_rule_when_none_covers_today(self):
        def rule(periods, as_of="2027-01-12T12:00:00-05:00"):
            cal = rc.build_calendar(data(as_of), cfg([chan(periods=periods)]), {})
            return cal, cal["channels"][0]["slot_rule"]

        cal, starts_tomorrow = rule([period(frm="2027-01-13", slots=("09:00",))])
        self.assertIn("slot:alpha:2027-01-13:short-1", ids(cal))
        self.assertEqual((starts_tomorrow["short_slots_local"], starts_tomorrow["counting_from"]),
                         (["09:00"], "2027-01-13"))
        cal, ended_yesterday = rule([period(frm="2027-01-09", to="2027-01-11")])
        self.assertIn("slot:alpha:2027-01-11:short-1", ids(cal))
        self.assertEqual(ended_yesterday["counting_from"], "2027-01-09")
        _cal, between = rule([period(frm="2027-01-09", to="2027-01-10", slots=("08:00",)),
                              period(frm="2027-01-13", slots=("09:00",))])
        self.assertEqual(between["short_slots_local"], ["09:00"])  # one day ahead beats two days back
        cal, long_gone = rule([period(frm="2026-12-01", to="2026-12-05")])
        self.assertIsNone(long_gone)  # nothing of it is inside the window
        self.assertEqual([i for i in ids(cal) if i.startswith("slot:")], [])

    def test_an_active_channel_with_no_period_has_no_slots(self):
        cal = rc.build_calendar(data("2027-01-13T12:00:00-05:00", [up("vidA", "2027-01-12T09:00:00-05:00")]),
                                cfg([chan(periods=[])]), {})
        self.assertEqual(ids(cal), ["yt:vidA"])
        self.assertEqual(by_id(cal, "yt:vidA")["flags"], [])
        self.assertIsNone(cal["channels"][0]["slot_rule"])

    def test_past_days_keep_the_clock_they_were_counted_against(self):
        config = cfg([chan(periods=[
            period(frm="2027-01-10", to="2027-01-11"),
            period(frm="2027-01-12", slots=("12:10", "20:10"), long=0),
        ])])
        cal = rc.build_calendar(data("2027-01-12T09:00:00-05:00", [up("vidA", "2027-01-11T07:05:00-05:00")]),
                                config, {})
        self.assertEqual(by_id(cal, "yt:vidA")["slot_at"], "2027-01-11T12:00:00Z")
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-11:short-2")["slot_at"], "2027-01-11T22:00:00Z")
        self.assertIn("slot:alpha:2027-01-11:long", ids(cal))
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-1")["slot_at"], "2027-01-12T17:10:00Z")
        self.assertNotIn("slot:alpha:2027-01-12:long", ids(cal))
        rule = cal["channels"][0]["slot_rule"]
        self.assertEqual(rule["short_slots_local"], ["12:10", "20:10"])  # the rule in force on as_of's day
        self.assertEqual(rule["counting_from"], "2027-01-10")


class FormatTests(unittest.TestCase):
    def fmt(self, **kw):
        cal = build("2027-01-12T23:00:00-05:00", [up("vid", "2027-01-12T09:00:00-05:00", **kw)])
        return by_id(cal, "yt:vid")["format"]

    def test_short_when_the_feed_says_short(self):
        self.assertEqual(self.fmt(fmt="Short"), "short")
        self.assertEqual(self.fmt(fmt="Short", duration=None), "short")
        self.assertEqual(self.fmt(fmt="Short", title="He Died So They Could Live"), "short")

    def test_live_when_there_is_no_duration_or_the_title_says_so(self):
        self.assertEqual(self.fmt(fmt="Long-form", duration=None), "live")
        self.assertEqual(self.fmt(fmt="Long-form", duration=3600, title="🔴 Rain"), "live")
        self.assertEqual(self.fmt(fmt="Long-form", duration=3600, title="24/7 Rain"), "live")
        self.assertEqual(self.fmt(fmt="Long-form", duration=3600, title="Cozy Ambience LIVE: Piano"), "live")
        self.assertEqual(self.fmt(fmt="Long-form", duration=3600, title="RAIN LIVE"), "live")

    def test_long_otherwise(self):
        self.assertEqual(self.fmt(fmt="Long-form", duration=600), "long")
        self.assertEqual(self.fmt(fmt="Long-form", duration=600, title="Nine Lives of Doom"), "long")
        self.assertEqual(self.fmt(fmt="Long-form", duration=600, title="Doom Is Alive"), "long")
        self.assertEqual(self.fmt(fmt="Long-form", duration=600, title="Delivered: 24 / 7"), "long")
        # The rule says the word LIVE, in capitals. The everyday word is not a live stream.
        for title in ("What If Tony Stark Had to Live Without the Suit?",
                      "Spider-Man: The Live-Action Timeline Explained", "Cozy Ambience Live: Piano",
                      "THE LIVE-ACTION TIMELINE", "A NON-LIVE CUT", "DELIVERED LIVESTOCK"):
            self.assertEqual(self.fmt(fmt="Long-form", duration=600, title=title), "long", title)

    def test_live_restarts_within_24_hours_fold_into_one_row(self):
        cal = build("2027-01-13T12:00:00-05:00", [
            up("live2", "2027-01-12T14:12:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live1", "2027-01-12T04:45:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live3", "2027-01-13T04:44:59-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
        ])
        self.assertEqual([i for i in ids(cal) if i.startswith("yt:")], ["yt:live1"])
        row = by_id(cal, "yt:live1")
        self.assertEqual(row["at"], "2027-01-12T09:45:00Z")
        self.assertEqual(row["note"], "Restarted 2:12 PM ET and Jan 13, 4:44 AM ET")

    def test_the_24_hours_are_measured_from_the_first_start(self):
        # live3 is 18 h 48 min after live2 but 28 h 15 min after live1: it starts a new row, not a longer chain.
        cal = build("2027-01-13T12:00:00-05:00", [
            up("live1", "2027-01-12T04:45:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live2", "2027-01-12T14:12:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live3", "2027-01-13T09:00:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
        ])
        self.assertEqual([i for i in ids(cal) if i.startswith("yt:")], ["yt:live1", "yt:live3"])
        self.assertEqual(by_id(cal, "yt:live1")["note"], "Restarted 2:12 PM ET")
        self.assertIsNone(by_id(cal, "yt:live3")["note"])

    def test_a_stream_restarted_every_day_has_a_row_every_day(self):
        # Seven starts, one a day at 10:00 AM, Jan 8 to Jan 14. The window is Jan 11 to Jan 15.
        uploads = [up(f"fire{day:02d}", f"2027-01-{day:02d}T10:00:00-05:00", fmt="Long-form", duration=None,
                      title="🔴 24/7 Fireplace") for day in range(8, 15)]
        cal = build("2027-01-14T12:00:00-05:00", uploads)
        self.assertEqual(cal["window"], {"from": "2027-01-11", "to": "2027-01-15"})
        self.assertEqual([(e["id"], e["day"], e["note"]) for e in cal["entries"] if e["id"].startswith("yt:")],
                         [(f"yt:fire{day}", f"2027-01-{day}", None) for day in (11, 12, 13, 14)])

    def test_a_restart_never_folds_into_a_start_the_window_does_not_show(self):
        # The first start is the evening before the window opens. Its restart 11 hours later is inside the
        # window, so it keeps a row: a public upload never disappears from the calendar.
        cal = build("2027-01-14T12:00:00-05:00", [
            up("liveOld", "2027-01-10T22:00:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("liveNew", "2027-01-11T09:00:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("liveNext", "2027-01-11T15:00:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
        ])
        self.assertEqual([i for i in ids(cal) if i.startswith("yt:")], ["yt:liveNew"])
        self.assertEqual((by_id(cal, "yt:liveNew")["day"], by_id(cal, "yt:liveNew")["note"]),
                         ("2027-01-11", "Restarted 3:00 PM ET"))

    def test_a_restart_after_24_hours_or_under_another_title_is_its_own_row(self):
        cal = build("2027-01-13T12:00:00-05:00", [
            up("live1", "2027-01-12T04:45:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live2", "2027-01-13T04:45:01-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live3", "2027-01-13T05:00:00-05:00", fmt="Long-form", duration=None, title="🔴 Snow"),
        ])
        self.assertEqual([i for i in ids(cal) if i.startswith("yt:")], ["yt:live1", "yt:live2", "yt:live3"])
        self.assertIsNone(by_id(cal, "yt:live1")["note"])

    def test_a_restart_on_another_channel_does_not_fold(self):
        config = cfg([chan(), chan("beta", periods=[])])
        cal = rc.build_calendar(data("2027-01-13T12:00:00-05:00", [
            up("live1", "2027-01-12T04:45:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live2", "2027-01-12T06:00:00-05:00", "beta", fmt="Long-form", duration=None, title="🔴 Rain"),
        ]), config, {})
        self.assertIn("yt:live1", ids(cal))
        self.assertIn("yt:live2", ids(cal))


class TimeUnknownTests(unittest.TestCase):
    """The feed records when a video went public and nothing else about when it was seen. So an upload with no time
    sits on the day the feed was read, and the slots it may have filled are never counted as missed."""

    def test_an_upload_with_no_time_shows_on_as_of_day_with_the_flag(self):
        cal = build("2027-01-13T12:00:00-05:00", [up("vidA", None)])
        entry = by_id(cal, "yt:vidA")
        self.assertEqual(entry["status"], "published")
        self.assertEqual(entry["flags"], ["time_unknown"])
        self.assertEqual(entry["day"], "2027-01-13")
        self.assertEqual(entry["at"], "2027-01-13T17:00:00Z")  # when it was read, since no time is known
        self.assertIsNone(entry["slot"])
        self.assertIsNone(entry["offset_minutes"])
        self.assertIn("no time", entry["note"].lower())

    def test_the_builder_reads_no_field_the_feed_does_not_have(self):
        # The refresh writes no first-seen time, so the rule below may not lean on one.
        cal = build("2027-01-13T12:00:00-05:00", [up("vidA", None, first_seen_et="2027-01-12T09:00:00-05:00")])
        self.assertEqual(by_id(cal, "yt:vidA")["day"], "2027-01-13")
        self.assertNotIn("first_seen", (REPO_ROOT / "scripts" / "release_calendar.py").read_text(encoding="utf-8"))

    def test_it_never_lets_a_slot_count_as_missed_on_any_rebuild(self):
        # The real feed's shape: no time, and nothing that says when it was first seen. Two rebuilds, two days apart.
        feed = [up("vidOld", "2027-01-11T07:00:00-05:00"), up("vidA", None)]
        first = build("2027-01-12T23:00:00-05:00", feed)
        later = build("2027-01-14T12:00:00-05:00", feed)
        for cal, slots in ((first, ("2027-01-11:short-2", "2027-01-12:short-1", "2027-01-12:short-2")),
                           (later, ("2027-01-11:short-2", "2027-01-12:short-1", "2027-01-12:short-2",
                                    "2027-01-13:short-1", "2027-01-13:short-2", "2027-01-14:short-1"))):
            for slot in slots:
                entry = by_id(cal, f"slot:alpha:{slot}")
                self.assertEqual(entry["status"], "late", slot)
        for slot in ("2027-01-11:short-2", "2027-01-12:short-1", "2027-01-13:short-2"):
            self.assertIn("no time", by_id(later, f"slot:alpha:{slot}")["note"])
        self.assertIsNone(by_id(later, "slot:alpha:2027-01-14:short-1")["note"])  # late anyway: it is today
        self.assertEqual(by_id(later, "slot:alpha:2027-01-12:long")["status"], "missed")  # a Short can't be the long-form
        without = build("2027-01-14T12:00:00-05:00", feed[:1])
        self.assertEqual(by_id(without, "slot:alpha:2027-01-12:short-1")["status"], "missed")

    def test_days_before_the_channels_last_timed_upload_are_counted_as_usual(self):
        # Whatever went out with no time, the feed's later, timed Short shows where the count is whole again.
        cal = build("2027-01-14T12:00:00-05:00", [up("vidNew", "2027-01-13T07:00:00-05:00"), up("vidA", None)])
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-11:short-1")["status"], "missed")
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-2")["status"], "missed")
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-13:short-2")["status"], "late")

    def test_only_slots_of_its_kind_are_kept_from_missed(self):
        cal = build("2027-01-14T12:00:00-05:00", [up("vidL", None, fmt="Long-form", duration=600)])
        entry = by_id(cal, "slot:alpha:2027-01-12:long")
        self.assertEqual(entry["status"], "late")
        self.assertIn("long-form", entry["note"])
        self.assertEqual(by_id(cal, "slot:alpha:2027-01-12:short-1")["status"], "missed")
        self.assertIsNone(by_id(cal, "yt:vidL")["slot"])  # with no time it holds no slot itself

    def test_it_does_not_count_as_the_previous_short(self):
        cal = build("2027-01-13T12:00:00-05:00", [up("vidA", None), up("vidB", "2027-01-13T07:00:00-05:00")])
        self.assertEqual(by_id(cal, "yt:vidB")["flags"], [])

    def test_validate_reports_it_as_a_warning(self):
        problems = rc.check_inputs(data("2027-01-13T12:00:00-05:00", [up("vidA", None)]), cfg(), {})
        self.assertEqual(problems.errors, [])
        self.assertTrue(any("vidA" in w and "no time" in w for w in problems.warnings), problems.warnings)


class TakenDownTests(unittest.TestCase):
    def test_a_listed_video_still_in_the_feed_shows_as_taken_down(self):
        config = cfg(taken_down=[{"video_id": "vidGone", "note": "Made private"}])
        cal = rc.build_calendar(data("2027-01-12T23:00:00-05:00", [
            up("vidGone", "2027-01-12T07:05:00-05:00", title="Once public"),
        ]), config, {})
        entry = by_id(cal, "yt:vidGone")
        self.assertEqual(entry["status"], "taken_down")
        self.assertEqual(entry["video_id"], "vidGone")
        self.assertIsNone(entry["url"])
        self.assertEqual(entry["title"], "Once public")  # it was public once, so this exposes nothing new
        self.assertEqual(entry["note"], "Made private")
        self.assertEqual(entry["fp"], hashlib.sha256(b"vidGone").hexdigest()[:16])
        self.assertEqual((entry["slot"], entry["offset_minutes"]), ("short-1", 5))  # it did go out in that slot
        self.assertNotIn("slot:alpha:2027-01-12:short-1", ids(cal))

    def test_a_listed_video_that_left_the_feed_needs_its_channel_and_time(self):
        config = cfg(taken_down=[
            {"video_id": "vidGone", "channel": "alpha", "published_at": "2027-01-12T17:10:00-05:00",
             "title": "Once public"},
            {"video_id": "vidNowhere"},
        ])
        cal = rc.build_calendar(data("2027-01-12T23:00:00-05:00"), config, {})
        entry = by_id(cal, "yt:vidGone")
        self.assertEqual((entry["status"], entry["slot"], entry["format"]), ("taken_down", "short-2", "short"))
        self.assertNotIn("yt:vidNowhere", ids(cal))
        problems = rc.check_inputs(data("2027-01-12T23:00:00-05:00"), config, {})
        self.assertEqual(problems.errors, [])
        self.assertTrue(any("vidNowhere" in w for w in problems.warnings), problems.warnings)


class LedgerTests(unittest.TestCase):
    LANES = [{"ledger_key": "parts", "channel": "alpha"}]

    def ledger(self, *rows):
        return {"updated_at_et": "2027-01-12", "parts": list(rows)}

    @staticmethod
    def row(n, status, youtube_id=None, **extra):
        return {"id": f"saga-part-{n}", "part": n, "title": f"Saga, part {n}", "status": status,
                "youtube_id": youtube_id, **extra}

    def build(self, as_of, uploads, *rows):
        return rc.build_calendar(data(as_of, uploads), cfg(lanes=self.LANES), self.ledger(*rows))

    def test_a_published_upload_absorbs_the_ledger_row_that_names_it(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [up("vidP1", "2027-01-12T07:00:00-05:00")],
                         self.row(1, "published", "vidP1"))
        self.assertEqual(by_id(cal, "yt:vidP1")["ref"], "saga-part-1")
        self.assertNotIn("plan:saga-part-1", ids(cal))
        self.assertEqual(cal["next_in_line"], [])

    def test_undated_parts_are_next_in_line(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [],
                         self.row(1, "published", "notInTheFeed"),
                         self.row(2, "held_missing_what_if"),
                         self.row(3, "queued"),
                         self.row(4, "planned", planned_day="2027-03-01"))
        self.assertEqual(cal["next_in_line"], [
            {"channel": "alpha", "ref": "saga-part-2", "title": "Saga, part 2",
             "ledger_status": "held_missing_what_if"},
            {"channel": "alpha", "ref": "saga-part-3", "title": "Saga, part 3", "ledger_status": "queued"},
            {"channel": "alpha", "ref": "saga-part-4", "title": "Saga, part 4", "ledger_status": "planned"},
        ])
        self.assertEqual([i for i in ids(cal) if i.startswith("plan:")], [])

    def test_a_dated_part_is_a_planned_entry_in_its_slot(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [],
                         self.row(2, "planned", planned_day="2027-01-13", planned_slot="short-2"))
        entry = by_id(cal, "plan:saga-part-2")
        self.assertEqual((entry["status"], entry["source"], entry["ref"]), ("planned", "ledger", "saga-part-2"))
        self.assertEqual((entry["day"], entry["slot"]), ("2027-01-13", "short-2"))
        self.assertEqual((entry["at"], entry["slot_at"]), ("2027-01-13T22:00:00Z", "2027-01-13T22:00:00Z"))
        self.assertEqual((entry["title"], entry["title_public"]), ("Saga, part 2", True))
        self.assertEqual((entry["format"], entry["video_id"], entry["fp"], entry["url"]), ("short", None, None, None))
        self.assertNotIn("slot:alpha:2027-01-13:short-2", ids(cal))  # one entry per slot key
        self.assertIn("slot:alpha:2027-01-13:short-1", ids(cal))
        self.assertEqual(cal["next_in_line"], [])

    def test_a_dated_held_part_is_a_held_entry_with_its_reason(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [],
                         self.row(3, "held_missing_what_if", planned_day="2027-01-13"))
        entry = by_id(cal, "plan:saga-part-3")
        self.assertEqual((entry["status"], entry["all_day"], entry["slot"]), ("held", True, None))
        self.assertEqual(entry["at"], "2027-01-14T04:59:00Z")
        self.assertTrue(entry["reason"])
        self.assertIn("slot:alpha:2027-01-13:short-1", ids(cal))  # with no slot named, it holds none

    def test_a_planned_part_whose_slot_passes_empty_turns_late_then_missed(self):
        rows = [self.row(2, "planned", planned_day="2027-01-12", planned_slot="short-1"),
                self.row(3, "held_missing_what_if", planned_day="2027-01-12", planned_slot="short-2")]
        before = self.build("2027-01-12T06:00:00-05:00", [], *rows)
        late = self.build("2027-01-12T18:00:00-05:00", [], *rows)
        missed = self.build("2027-01-13T06:00:00-05:00", [], *rows)
        self.assertEqual(by_id(before, "plan:saga-part-2")["status"], "planned")
        self.assertEqual(by_id(late, "plan:saga-part-2")["status"], "late")
        self.assertEqual(by_id(missed, "plan:saga-part-2")["status"], "missed")
        self.assertEqual(by_id(missed, "plan:saga-part-3")["status"], "held")  # a hold is never a miss
        self.assertNotIn("slot:alpha:2027-01-12:short-1", ids(missed))

    def test_an_upload_in_the_planned_slot_keeps_the_slot(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [up("vidA", "2027-01-12T07:03:00-05:00")],
                         self.row(2, "planned", planned_day="2027-01-12", planned_slot="short-1"))
        self.assertEqual(by_id(cal, "yt:vidA")["slot"], "short-1")
        plan = by_id(cal, "plan:saga-part-2")
        self.assertEqual((plan["status"], plan["slot"], plan["all_day"]), ("planned", None, True))

    def test_a_part_whose_video_is_public_is_out_whatever_the_ledger_calls_it(self):
        cal = self.build("2027-01-12T12:00:00-05:00", [up("vidP3", "2027-01-12T07:00:00-05:00")],
                         self.row(3, "queued", "vidP3"), self.row(4, "queued", "notInTheFeed"))
        self.assertEqual(by_id(cal, "yt:vidP3")["ref"], "saga-part-3")
        self.assertEqual([row["ref"] for row in cal["next_in_line"]], ["saga-part-4"])

    def test_a_part_that_names_a_folded_live_restart_is_out(self):
        cal = self.build("2027-01-12T23:00:00-05:00", [
            up("live1", "2027-01-12T04:45:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
            up("live2", "2027-01-12T14:12:00-05:00", fmt="Long-form", duration=None, title="🔴 Rain"),
        ], self.row(5, "queued", "live2"))
        self.assertNotIn("yt:live2", ids(cal))
        self.assertEqual(cal["next_in_line"], [])
        # The part is not lost: the row the restart folded into carries its ref, so a reader can still join on it.
        self.assertEqual(by_id(cal, "yt:live1")["ref"], "saga-part-5")

    def test_a_repeated_ledger_id_is_an_error(self):
        ledger = self.ledger(self.row(2, "queued"), self.row(3, "queued"), self.row(2, "queued"))
        base = data("2027-01-12T12:00:00-05:00")
        problems = rc.check_inputs(base, cfg(lanes=self.LANES), ledger)
        self.assertTrue(any("saga-part-2" in e and "twice" in e for e in problems.errors), problems.errors)
        # The calendar check catches the same thing in a file: one "next in line" row per ledger part.
        errors = rc.check_calendar(rc.build_calendar(base, cfg(lanes=self.LANES), ledger), SCHEMA)
        self.assertTrue(any("saga-part-2" in e and "next_in_line" in e for e in errors), errors)
        with tempfile.TemporaryDirectory() as tmp:
            args = write_inputs(tmp, base, cfg(lanes=self.LANES), ledger)
            self.assertEqual(cli("validate", *args)[0], 1)

    def test_a_dated_part_that_holds_no_slot_turns_late_then_missed_too(self):
        # No slot named: it is due when its day ends, like the long-form slot. It never stays Planned for ever.
        rows = [self.row(2, "planned", planned_day="2027-01-12"),
                self.row(3, "held_missing_what_if", planned_day="2027-01-12")]

        def part(as_of, n=2, uploads=(), ledger_rows=rows):
            return by_id(self.build(as_of, list(uploads), *ledger_rows), f"plan:saga-part-{n}")

        self.assertEqual(part("2027-01-12T23:59:59-05:00")["status"], "planned")
        late = part("2027-01-13T00:00:00-05:00")
        self.assertEqual((late["status"], late["slot"], late["all_day"]), ("late", None, True))
        self.assertIn("nothing is public", late["note"])
        self.assertEqual(part("2027-01-13T05:59:59-05:00")["status"], "late")
        self.assertEqual(part("2027-01-13T06:00:00-05:00")["status"], "missed")
        self.assertEqual(part("2027-01-13T06:00:00-05:00", 3)["status"], "held")  # a hold is never a miss
        # The same end for a part whose named slot went to another upload.
        taken = [self.row(2, "planned", planned_day="2027-01-12", planned_slot="short-1")]
        entry = part("2027-01-13T06:00:00-05:00", uploads=[up("vidA", "2027-01-12T07:03:00-05:00")], ledger_rows=taken)
        self.assertEqual((entry["status"], entry["slot"]), ("missed", None))

    def test_ledger_lag_is_a_warning(self):
        uploads = [up("vidX", "2027-01-12T07:00:00-05:00", title="The Maker vs Doom (Part 2)"),
                   up("vidY", "2027-01-12T17:00:00-05:00", title="SAGA PART 3: The Raft")]
        ledger = self.ledger(self.row(1, "published", "vidP1"), self.row(2, "held_missing_what_if"),
                             self.row(3, "queued"), self.row(4, "queued"))
        problems = rc.check_inputs(data("2027-01-12T23:00:00-05:00", uploads), cfg(lanes=self.LANES), ledger)
        self.assertEqual(problems.errors, [])
        lag = [w for w in problems.warnings if "saga-part-" in w]
        self.assertEqual(len(lag), 2, problems.warnings)
        self.assertTrue(any("saga-part-2" in w and "vidX" in w for w in lag), lag)
        self.assertTrue(any("saga-part-3" in w and "vidY" in w for w in lag), lag)

    def test_a_lane_the_ledger_does_not_hold_is_a_warning(self):
        problems = rc.check_inputs(data("2027-01-12T23:00:00-05:00"), cfg(lanes=self.LANES), {"other": []})
        self.assertEqual(problems.errors, [])
        self.assertTrue(any("parts" in w for w in problems.warnings), problems.warnings)
        self.assertEqual(rc.build_calendar(data("2027-01-12T23:00:00-05:00"), cfg(lanes=self.LANES),
                                           {"other": []})["next_in_line"], [])

    def test_no_lag_warning_once_the_ledger_names_the_video(self):
        uploads = [up("vidX", "2027-01-12T07:00:00-05:00", title="The Maker vs Doom (Part 2)")]
        ledger = self.ledger(self.row(2, "published", "vidX"))
        problems = rc.check_inputs(data("2027-01-12T23:00:00-05:00", uploads), cfg(lanes=self.LANES), ledger)
        self.assertEqual([w for w in problems.warnings if "saga-part-" in w], [])


class ClockChangeTests(unittest.TestCase):
    """The clocks go forward at 2:00 AM on Sunday Mar 14, 2027. Eastern is UTC-5 before and UTC-4 after."""

    CONFIG = staticmethod(lambda: cfg([chan(periods=[period(frm="2027-03-01", long=0)])], back=2, ahead=1))

    def build(self, as_of, uploads=()):
        return rc.build_calendar(data(as_of, uploads), self.CONFIG(), {})

    def test_slot_times_follow_the_change(self):
        cal = self.build("2027-03-13T06:00:00-05:00")
        self.assertEqual(by_id(cal, "slot:alpha:2027-03-13:short-1")["slot_at"], "2027-03-13T12:00:00Z")
        self.assertEqual(by_id(cal, "slot:alpha:2027-03-13:short-2")["slot_at"], "2027-03-13T22:00:00Z")
        self.assertEqual(by_id(cal, "slot:alpha:2027-03-14:short-1")["slot_at"], "2027-03-14T11:00:00Z")
        self.assertEqual(by_id(cal, "slot:alpha:2027-03-14:short-2")["slot_at"], "2027-03-14T21:00:00Z")

    def test_the_gap_is_real_hours_not_wall_clock_hours(self):
        # 10:30 PM Saturday to 7:15 AM Sunday reads as 8 h 45 min on the wall, but only 7 h 45 min pass.
        cal = self.build("2027-03-14T12:00:00-04:00", [
            up("vidA", "2027-03-13T22:30:00-05:00"),
            up("vidB", "2027-03-14T07:15:00-04:00"),
        ])
        entry = by_id(cal, "yt:vidB")
        self.assertIn("gap_under_8h", entry["flags"])
        self.assertEqual(entry["gap_hours"], 7.7)
        self.assertEqual(entry["offset_minutes"], 15)

    def test_the_six_hour_grace_is_real_hours(self):
        # Saturday ends at 05:00 UTC, so its grace ends at 11:00 UTC, which is 7:00 AM daylight time.
        self.assertEqual(by_id(self.build("2027-03-14T10:59:59+00:00"), "slot:alpha:2027-03-13:short-1")["status"],
                         "late")
        self.assertEqual(by_id(self.build("2027-03-14T11:00:00+00:00"), "slot:alpha:2027-03-13:short-1")["status"],
                         "missed")
        # Sunday is 23 hours long and ends at 04:00 UTC, so its grace ends at 10:00 UTC.
        self.assertEqual(by_id(self.build("2027-03-15T09:59:59+00:00"), "slot:alpha:2027-03-14:short-1")["status"],
                         "late")
        self.assertEqual(by_id(self.build("2027-03-15T10:00:00+00:00"), "slot:alpha:2027-03-14:short-1")["status"],
                         "missed")

    def test_the_day_boundary_follows_the_change(self):
        cal = self.build("2027-03-15T12:00:00-04:00", [
            up("vidA", "2027-03-14T04:30:00+00:00"),  # 11:30 PM Saturday, standard time
            up("vidB", "2027-03-14T05:10:00+00:00"),  # 12:10 AM Sunday
            up("vidC", "2027-03-15T03:30:00+00:00"),  # 11:30 PM Sunday, daylight time
            up("vidD", "2027-03-15T04:10:00+00:00"),  # 12:10 AM Monday
        ])
        self.assertEqual([by_id(cal, f"yt:vid{x}")["day"] for x in "ABCD"],
                         ["2027-03-13", "2027-03-14", "2027-03-14", "2027-03-15"])


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.built = {case: rc.build_calendar(load(FIXTURES / case / "data.json"),
                                              load(FIXTURES / case / "calendar_config.json"),
                                              load(FIXTURES / case / "ledger.json")) for case in CASES}

    def test_as_of_is_the_data_refresh_time_in_utc(self):
        cal = build("2027-01-12T13:37:23.629537-05:00")
        self.assertEqual(cal["as_of"], "2027-01-12T18:37:23Z")
        self.assertEqual(cal["schema_version"], "1.0.0")
        self.assertEqual(cal["time_zone"], "America/New_York")
        self.assertEqual(cal["window"], {"from": "2027-01-09", "to": "2027-01-13"})

    def test_built_output_passes_the_schema(self):
        for case, cal in self.built.items():
            with self.subTest(case=case):
                self.assertEqual(rc.check_calendar(cal, SCHEMA), [])

    def test_the_builder_writes_only_listed_fields(self):
        for case, cal in self.built.items():
            with self.subTest(case=case):
                self.assertEqual(set(cal), TOP_FIELDS)
                self.assertEqual(set(cal["window"]), {"from", "to"})
                for source in cal["sources"]:
                    self.assertEqual(set(source), {"id", "label", "as_of"})
                for group in cal["groups"]:
                    self.assertEqual(set(group), {"id", "label"})
                for channel in cal["channels"]:
                    self.assertEqual(set(channel), CHANNEL_FIELDS)
                    for platform in channel["platforms"]:
                        self.assertEqual(set(platform), {"platform", "tracked"})
                    if channel["slot_rule"] is not None:
                        self.assertEqual(set(channel["slot_rule"]), SLOT_RULE_FIELDS)
                for entry in cal["entries"]:
                    self.assertEqual(set(entry), ENTRY_FIELDS, entry["id"])
                for row in cal["next_in_line"]:
                    self.assertEqual(set(row), NEXT_FIELDS)

    def test_the_builder_never_writes_private_reader_values(self):
        # The scheduled-upload overlay is a private reader's job. Nothing here reads YouTube Studio.
        for case, cal in self.built.items():
            with self.subTest(case=case):
                self.assertTrue({s["id"] for s in cal["sources"]} <= {"youtube_public", "slot_rule", "ledger"})
                for entry in cal["entries"]:
                    self.assertIn(entry["source"], ("youtube_public", "slot_rule", "ledger"))
                    self.assertNotEqual(entry["status"], "scheduled")
                    self.assertIsNone(entry["approval"])
                    self.assertIsNone(entry["room_session"])
                    self.assertNotIn("sample", entry)

    def test_fp_is_the_first_16_hex_of_sha256_of_the_video_id(self):
        self.assertEqual(rc.fingerprint("dQw4w9WgXcQ"), hashlib.sha256(b"dQw4w9WgXcQ").hexdigest()[:16])
        seen = 0
        for cal in self.built.values():
            for entry in cal["entries"]:
                if entry["video_id"]:
                    seen += 1
                    self.assertEqual(entry["fp"], hashlib.sha256(entry["video_id"].encode()).hexdigest()[:16])
                    self.assertEqual(entry["id"], "yt:" + entry["video_id"])
                else:
                    self.assertIsNone(entry["fp"])
        self.assertGreater(seen, 10)

    def test_entries_are_sorted_by_time_then_channel_then_id(self):
        for case, cal in self.built.items():
            with self.subTest(case=case):
                keys = [(e["at"], e["channel"], e["id"]) for e in cal["entries"]]
                self.assertEqual(keys, sorted(keys))

    def test_one_entry_per_id_per_video_and_per_slot_key(self):
        for case, cal in self.built.items():
            with self.subTest(case=case):
                entry_ids = ids(cal)
                self.assertEqual(len(entry_ids), len(set(entry_ids)))
                videos = [e["video_id"] for e in cal["entries"] if e["video_id"]]
                self.assertEqual(len(videos), len(set(videos)))
                slots = [(e["channel"], e["day"], e["slot"]) for e in cal["entries"] if e["slot"]]
                self.assertEqual(len(slots), len(set(slots)))

    def test_wording_never_promises_a_release(self):
        files = [REPO_ROOT / "docs" / "calendar_config.json", *sorted(FIXTURES.rglob("*.json"))]
        values = [load(path) for path in files] + list(self.built.values())
        self.assertGreater(len(values), 10)
        for value in values:
            for text in strings(value):
                for phrase in FORBIDDEN_WORDING:
                    self.assertNotIn(phrase, text.lower())
        # No approval is recorded in this repo, so nothing the builder words itself may say "auto" either.
        # Titles are left out: they are the videos' own words.
        for cal in self.built.values():
            for entry in cal["entries"]:
                self.assertIsNone(entry["approval"])
                for name in ("status", "source", "note", "reason", "slot", "format"):
                    self.assertIsNone(re.search(r"\bauto", str(entry[name] or ""), re.IGNORECASE), entry["id"])

    def test_reader_example_and_invalid_examples(self):
        good = load(FIXTURES / "contract" / "reader_overlay_example.json")
        self.assertEqual(rc.check_calendar(good, SCHEMA), [])
        for name in ("invalid_major_version", "invalid_bad_status", "invalid_local_time"):
            with self.subTest(name=name):
                self.assertTrue(rc.schema_errors(load(FIXTURES / "contract" / f"{name}.json"), SCHEMA))
        duplicate = load(FIXTURES / "contract" / "invalid_duplicate_slot.json")
        self.assertEqual(rc.schema_errors(duplicate, SCHEMA), [])  # the shape is fine
        errors = rc.check_calendar(duplicate, SCHEMA)  # the rule is not: one entry per slot key
        self.assertTrue(any("short-1" in e and "slot" in e for e in errors), errors)

    def test_schema_takes_the_plans_additions(self):
        cal = copy.deepcopy(self.built["week"])
        entry = cal["entries"][0]
        entry.update({"platform": "tiktok", "format": "post", "source": "by_hand", "id": "mk:1",
                      "workspace_id": "ws_1", "content_item_id": "ci_1", "post_id": None, "unavailable": True})
        cal.update({"time_zone": "Asia/Tokyo", "time_zone_source": "default", "schema_version": "1.4.2"})
        cal["channels"][0]["youtube_channel_id"] = "UC" + "x" * 22
        self.assertEqual(rc.schema_errors(cal, SCHEMA), [])
        for field, bad in (("platform", "myspace"), ("format", "podcast"), ("status", "auto"),
                           ("day", "Jan 12"), ("at", "2027-01-12 07:00"), ("fp", "XYZ"), ("flags", ["shiny"])):
            broken = copy.deepcopy(cal)
            broken["entries"][0][field] = bad
            self.assertTrue(rc.schema_errors(broken, SCHEMA), field)
        for field, bad in (("schema_version", "0.2.0-mockup"), ("schema_version", "2.0.0"),
                           ("as_of", "2027-01-12T07:00:00-05:00"), ("time_zone_source", "guess")):
            broken = copy.deepcopy(cal)
            broken[field] = bad
            self.assertTrue(rc.schema_errors(broken, SCHEMA), field)
        missing = copy.deepcopy(cal)
        del missing["entries"][0]["status"]
        self.assertTrue(rc.schema_errors(missing, SCHEMA))

    def test_schema_checker_refuses_keywords_it_does_not_know(self):
        with self.assertRaises(rc.CalendarError):
            rc.schema_errors({}, {"type": "object", "patternProperties": {}})
        # additionalProperties is checked as true or false only. A schema there would be a rule silently skipped.
        with self.assertRaises(rc.CalendarError):
            rc.schema_errors({"extra": 5}, {"type": "object", "additionalProperties": {"type": "string"}})
        self.assertEqual(rc.schema_errors({"extra": 5}, {"type": "object", "additionalProperties": True}), [])
        self.assertTrue(rc.schema_errors({"extra": 5}, {"type": "object", "additionalProperties": False}))

    def test_schema_checker_reads_whole_number_floats_as_integers(self):
        # As a standard validator does: 2.0 is an integer, 2.5 and true are not.
        self.assertEqual(rc.schema_errors(2.0, {"type": "integer"}), [])
        self.assertEqual(rc.schema_errors(2, {"type": "integer", "minimum": 2}), [])
        self.assertTrue(rc.schema_errors(2.5, {"type": "integer"}))
        self.assertTrue(rc.schema_errors(True, {"type": "integer"}))
        self.assertTrue(rc.schema_errors(float("inf"), {"type": "integer"}))

    def test_title_public_is_true_only_where_there_is_a_title(self):
        # A row with no title says nothing about whether a title is public: null, never true.
        for case, cal in self.built.items():
            with self.subTest(case=case):
                for entry in cal["entries"]:
                    self.assertIs(entry["title_public"], True if entry["title"] is not None else None, entry["id"])

    def test_duplicates_fail_the_calendar_check(self):
        cal = copy.deepcopy(self.built["week"])
        video = next(e for e in cal["entries"] if e["video_id"])
        twin = dict(video, id=video["id"] + "-again", slot=None)
        cal["entries"].append(twin)
        errors = rc.check_calendar(cal, SCHEMA)
        self.assertTrue(any(video["video_id"] in e for e in errors), errors)
        cal = copy.deepcopy(self.built["week"])
        cal["entries"].append(dict(cal["entries"][0]))
        self.assertTrue(any("duplicate" in e for e in rc.check_calendar(cal, SCHEMA)))


class ValidateTests(unittest.TestCase):
    def test_an_upload_slug_no_alias_resolves_is_an_error(self):
        bad = data("2027-01-12T12:00:00-05:00", [up("vidA", "2027-01-12T07:00:00-05:00", "ghost-channel")])
        problems = rc.check_inputs(bad, cfg(), {})
        self.assertTrue(any("ghost-channel" in e for e in problems.errors), problems.errors)
        with self.assertRaises(rc.CalendarError):
            rc.build_calendar(bad, cfg(), {})
        with tempfile.TemporaryDirectory() as tmp:
            args = write_inputs(tmp, bad, cfg())
            code, _out, err = cli("validate", *args)
            self.assertEqual(code, 1)
            self.assertIn("ghost-channel", err)
            code, _out, _err = cli("build", *args, "--out", Path(tmp) / "calendar.json")
            self.assertEqual(code, 1)
            self.assertFalse((Path(tmp) / "calendar.json").exists())

    def test_an_alias_resolves_the_slug(self):
        config = cfg([chan(aliases=["alpha-folder"])])
        good = data("2027-01-12T12:00:00-05:00", [up("vidA", "2027-01-12T07:00:00-05:00", "alpha-folder")])
        self.assertEqual(rc.check_inputs(good, config, {}).errors, [])
        self.assertEqual(by_id(rc.build_calendar(good, config, {}), "yt:vidA")["channel"], "alpha")

    def test_a_duplicate_upload_is_an_error(self):
        twice = data("2027-01-12T12:00:00-05:00", [up("vidA", "2027-01-12T07:00:00-05:00"),
                                                    up("vidA", "2027-01-12T17:00:00-05:00")])
        problems = rc.check_inputs(twice, cfg(), {})
        self.assertTrue(any("vidA" in e and "duplicate" in e for e in problems.errors), problems.errors)

    def test_settings_that_break_their_schema_are_errors(self):
        for change in ({"tunables": {"window_days_back": 3}}, {"surprise": True}, {"time_zone": "Mars/Olympus"}):
            with self.subTest(change=change):
                problems = rc.check_inputs(data("2027-01-12T12:00:00-05:00"), {**cfg(), **change}, {},
                                           config_schema=CONFIG_SCHEMA)
                self.assertTrue(problems.errors)
        twins = cfg([chan(), chan()])
        self.assertTrue(rc.check_inputs(data("2027-01-12T12:00:00-05:00"), twins, {}).errors)
        lost = cfg([dict(chan(), group="nowhere")])
        self.assertTrue(rc.check_inputs(data("2027-01-12T12:00:00-05:00"), lost, {}).errors)
        overlap = cfg([chan(periods=[period(frm="2027-01-01"), period(frm="2027-01-05")])])
        self.assertTrue(rc.check_inputs(data("2027-01-12T12:00:00-05:00"), overlap, {}).errors)

    def test_two_channels_sharing_only_an_alias_is_an_error(self):
        clash = cfg([chan("alpha", aliases=["shared"]), chan("beta", aliases=["shared"])])
        errors = rc.check_inputs(data("2027-01-12T12:00:00-05:00"), clash, {}).errors
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("shared", errors[0])

    def test_more_than_one_long_form_slot_a_day_is_refused(self):
        # The builder counts one long-form slot a day, so the settings may not ask for two and get one.
        config = cfg([chan(periods=[period(long=2)])])
        errors = rc.check_inputs(data("2027-01-12T12:00:00-05:00"), config, {}, config_schema=CONFIG_SCHEMA).errors
        self.assertTrue(any("long_per_day" in e for e in errors), errors)
        for fine in (0, 1):
            config = cfg([chan(periods=[period(long=fine)])])
            self.assertEqual(rc.check_inputs(data("2027-01-12T12:00:00-05:00"), config, {},
                                             config_schema=CONFIG_SCHEMA).errors, [])

    def test_a_title_that_is_not_text_is_an_error_not_a_crash(self):
        for fmt in ("Short", "Long-form"):
            with self.subTest(fmt=fmt), tempfile.TemporaryDirectory() as tmp:
                bad = data("2027-01-12T12:00:00-05:00",
                           [dict(up("vidA", "2027-01-12T07:00:00-05:00", fmt=fmt, title="(Part 2)"), title=123)])
                problems = rc.check_inputs(bad, cfg(lanes=[{"ledger_key": "parts", "channel": "alpha"}]),
                                           {"parts": [{"id": "saga-part-2", "part": 2, "status": "queued"}]})
                self.assertTrue(any("vidA" in e and "title" in e for e in problems.errors), problems.errors)
                code, _out, err = cli("build", *write_inputs(tmp, bad, cfg()), "--out", Path(tmp) / "calendar.json")
                self.assertEqual(code, 1)
                self.assertIn("vidA", err)
                self.assertFalse((Path(tmp) / "calendar.json").exists())
        nameless = data("2027-01-12T12:00:00-05:00", [dict(up("vidA", "2027-01-12T07:00:00-05:00"), title=None)])
        self.assertEqual(rc.check_inputs(nameless, cfg(), {}).errors, [])  # no title at all is allowed

    def test_long_form_and_gap_drift_from_channel_json_are_warnings(self):
        files = {"alpha": {"channel_slug": "alpha", "cadence": {
            "short_slots_et": ["07:00", "17:00"], "min_hours_between_shorts": 6, "long_form_per_day_min": 0}}}
        problems = rc.check_inputs(data("2027-01-12T12:00:00-05:00"), cfg(), {}, channel_files=files)
        self.assertEqual(problems.errors, [])
        self.assertEqual(len(problems.warnings), 2, problems.warnings)
        self.assertTrue(any("long-form a day 1" in w and "says 0" in w for w in problems.warnings), problems.warnings)
        self.assertTrue(any("hours between Shorts 8" in w and "says 6" in w for w in problems.warnings),
                        problems.warnings)

    def test_a_data_json_channel_that_is_not_on_the_roster_is_a_warning(self):
        base = data("2027-01-12T12:00:00-05:00", channels=[{"slug": "ghost-channel", "status": "Active"}])
        problems = rc.check_inputs(base, cfg(), {})
        self.assertEqual(problems.errors, [])  # only an upload from it is an error
        self.assertTrue(any("ghost-channel" in w and "roster" in w for w in problems.warnings), problems.warnings)

    def test_a_slot_period_that_disagrees_with_channel_json_is_a_warning(self):
        def channel_json(slots, status="active"):
            return {"alpha-folder": {"channel_slug": "alpha", "status": status,
                                     "cadence": {"short_slots_et": slots, "min_hours_between_shorts": 8,
                                                 "long_form_per_day_min": 1}}}

        base = data("2027-01-12T12:00:00-05:00")
        agree = rc.check_inputs(base, cfg(), {}, channel_files=channel_json(["07:00", "17:00"]))
        self.assertEqual((agree.errors, agree.warnings), ([], []))
        differ = rc.check_inputs(base, cfg(), {}, channel_files=channel_json(["12:10", "20:10"]))
        self.assertEqual(differ.errors, [])
        self.assertTrue(any("alpha" in w and "12:10" in w for w in differ.warnings), differ.warnings)
        uncounted = rc.check_inputs(base, cfg([chan(status="halted")]), {},
                                    channel_files=channel_json(["07:00", "17:00"]))
        self.assertEqual(uncounted.errors, [])
        self.assertTrue(any("alpha" in w and "halted" in w for w in uncounted.warnings), uncounted.warnings)

    def test_a_status_that_disagrees_with_data_json_is_a_warning(self):
        def check(config_status, data_status):
            base = data("2027-01-12T12:00:00-05:00", channels=[{"slug": "alpha", "status": data_status}])
            problems = rc.check_inputs(base, cfg([chan(status=config_status, periods=[])]), {})
            self.assertEqual(problems.errors, [])
            return problems.warnings

        self.assertEqual(check("active", "Active"), [])
        self.assertEqual(check("paused", "On hold"), [])
        self.assertEqual(check("terminated", "Terminated"), [])
        self.assertEqual(len(check("halted", "Active")), 1)
        self.assertEqual(len(check("active", "On hold")), 1)

    def test_warnings_do_not_fail_the_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            args = write_inputs(tmp, data("2027-01-12T12:00:00-05:00", [up("vidA", None)],
                                          channels=[{"slug": "alpha", "status": "On hold"}]), cfg())
            code, out, err = cli("validate", *args)
            self.assertEqual(code, 0, err)
            self.assertIn("warning", err)
            self.assertIn("2 warning", out)

    def test_validate_checks_a_calendar_file(self):
        code, _out, err = cli("validate", *case_args("week"), "--calendar",
                              FIXTURES / "contract" / "invalid_duplicate_slot.json")
        self.assertEqual(code, 1)
        self.assertIn("short-1", err)
        code, _out, err = cli("validate", *case_args("week"), "--calendar",
                              FIXTURES / "week" / "expected_calendar.json")
        self.assertEqual((code, err), (0, ""))

    def test_a_calendar_file_older_than_the_data_is_a_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            later = load(FIXTURES / "week" / "data.json")
            later["refreshed_iso"] = "2027-01-14T20:00:00-05:00"
            args = write_inputs(tmp, later, load(FIXTURES / "week" / "calendar_config.json"))
            code, _out, err = cli("validate", *args, "--calendar", FIXTURES / "week" / "expected_calendar.json")
        self.assertEqual(code, 0, err)
        self.assertIn("Rebuild", err)

    def test_a_public_channel_id_that_drifts_from_data_json_is_a_warning(self):
        def check(config_id, data_id):
            base = data("2027-01-12T12:00:00-05:00", channels=[{"slug": "alpha", "status": "Active", "id": data_id}])
            problems = rc.check_inputs(base, cfg([chan(yt=config_id)]), {})
            self.assertEqual(problems.errors, [])
            return problems.warnings

        same = "UC" + "a" * 22
        self.assertEqual(check(same, same), [])
        self.assertEqual(check(same, None), [])
        self.assertEqual(len(check(None, same)), 1)
        self.assertEqual(len(check(same, "UC" + "b" * 22)), 1)


class BuildCommandTests(unittest.TestCase):
    def test_fixtures_build_to_their_expected_files_byte_for_byte(self):
        for case in CASES:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                out = Path(tmp) / "calendar.json"
                code, _stdout, err = cli("build", *case_args(case), "--out", out)
                self.assertEqual(code, 0, err)
                self.assertEqual(out.read_bytes(), (FIXTURES / case / "expected_calendar.json").read_bytes())

    def test_build_refuses_to_write_the_public_file_from_other_inputs(self):
        # docs/calendar.json is the public calendar. A fixture or a scratch feed may only be built to --out.
        public = REPO_ROOT / "docs" / "calendar.json"
        before = public.read_bytes()
        folder = FIXTURES / "week"
        swaps = (case_args("week"), ["--data", folder / "data.json"], ["--config", folder / "calendar_config.json"],
                 ["--ledger", folder / "ledger.json"])
        for swap in swaps:
            with self.subTest(swap=[str(part) for part in swap][:2]):
                code, out, err = cli("build", *swap)
                self.assertEqual(code, 1)
                self.assertIn("--out", err)
                self.assertNotIn("wrote", out)
                self.assertEqual(public.read_bytes(), before)
        self.assertEqual(cli("build", *case_args("week"), "--out", public)[0], 1)  # naming it doesn't help
        self.assertEqual(public.read_bytes(), before)

    def test_same_inputs_same_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "a.json", Path(tmp) / "b.json"
            self.assertEqual(cli("build", *case_args("edge"), "--out", first)[0], 0)
            self.assertEqual(cli("build", *case_args("edge"), "--out", second)[0], 0)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertTrue(first.read_bytes().endswith(b"\n"))

    def test_the_order_of_the_feed_does_not_change_the_bytes(self):
        base = load(FIXTURES / "week" / "data.json")
        config = load(FIXTURES / "week" / "calendar_config.json")
        expected = rc.serialize(rc.build_calendar(base, config, {}))
        shuffler = random.Random(7)
        for _ in range(5):
            mixed = copy.deepcopy(base)
            shuffler.shuffle(mixed["analytics"]["uploads"])
            self.assertEqual(rc.serialize(rc.build_calendar(mixed, config, {})), expected)

    def test_the_build_fails_past_the_size_limit(self):
        config = load(FIXTURES / "week" / "calendar_config.json")
        config["tunables"]["max_calendar_bytes"] = 2000
        with tempfile.TemporaryDirectory() as tmp:
            args = write_inputs(tmp, load(FIXTURES / "week" / "data.json"), config)
            out = Path(tmp) / "calendar.json"
            code, _stdout, err = cli("build", *args, "--out", out)
            self.assertEqual(code, 1)
            self.assertIn("2000", err)
            self.assertFalse(out.exists())
            self.assertEqual(cli("validate", *args)[0], 1)

    def test_the_report_counts_slots_against_the_off_slot_line(self):
        cal = rc.build_calendar(load(FIXTURES / "week" / "data.json"),
                                load(FIXTURES / "week" / "calendar_config.json"), {})
        counts = rc.summarize(cal, 30)
        self.assertEqual(counts["entries"], 19)
        self.assertEqual(counts["by_status"], {"late": 1, "missed": 3, "open": 5, "published": 10})
        self.assertEqual((counts["short_slots_filled"], counts["short_slots_off"]), (5, 2))  # 370 and 338 min off
        self.assertEqual((counts["short_slots_missed"], counts["long_slots_missed"]), (1, 2))
        self.assertEqual(rc.summarize(cal, 20)["short_slots_off"], 3)  # exactly 20 minutes is not "more than"
        with tempfile.TemporaryDirectory() as tmp:
            code, out, _err = cli("build", *case_args("week"), "--out", Path(tmp) / "calendar.json")
        self.assertEqual(code, 0)
        self.assertIn("2 of 5 filled Short slots more than 30 min off", out)

    def test_the_real_limit_is_400_kib(self):
        self.assertEqual(load(REPO_ROOT / "docs" / "calendar_config.json")["tunables"]["max_calendar_bytes"],
                         400 * 1024)

    def test_the_builder_reads_no_clock_and_no_network(self):
        source = (REPO_ROOT / "scripts" / "release_calendar.py").read_text(encoding="utf-8")
        for banned in ("urllib", "http.client", "socket", "requests", "subprocess", "datetime.now", "utcnow",
                       "date.today", "time.time", "os.environ"):
            self.assertNotIn(banned, source)


class FixtureFactsTests(unittest.TestCase):
    """What the expected files must say, written by hand: id -> (status, slot, offset_minutes, flags)."""

    WEEK = {
        "yt:wkBefore001": ("published", None, None, ["before_counting"]),
        "yt:wkOnTime002": ("published", "short-1", 2, []),
        "slot:alpha:2027-01-11:short-2": ("missed", "short-2", None, []),
        "slot:alpha:2027-01-11:long": ("missed", "long", None, []),
        "yt:wkEarly0003": ("published", "short-1", -20, []),
        "yt:wkLong00004": ("published", "long", None, []),
        "yt:wkLong00005": ("published", None, None, []),
        "yt:wkNight0006": ("published", "short-2", 370, []),
        "yt:wkOneAm0007": ("published", "short-1", -338, ["gap_under_8h"]),
        "yt:wkEvening08": ("published", "short-2", -30, []),
        "yt:wkExtra0009": ("published", None, None, ["gap_under_8h", "over_cap"]),
        "slot:alpha:2027-01-13:long": ("missed", "long", None, []),
        "slot:alpha:2027-01-14:short-1": ("late", "short-1", None, []),
        "slot:alpha:2027-01-14:short-2": ("open", "short-2", None, []),
        "slot:alpha:2027-01-14:long": ("open", "long", None, []),
        "slot:alpha:2027-01-15:short-1": ("open", "short-1", None, []),
        "slot:alpha:2027-01-15:short-2": ("open", "short-2", None, []),
        "slot:alpha:2027-01-15:long": ("open", "long", None, []),
        "yt:wkPaused010": ("published", None, None, []),
    }
    EDGE = {
        "yt:edGone00001": ("taken_down", "short-1", 5, []),
        "yt:edPartOne02": ("published", "short-2", 0, []),
        "slot:alpha:2027-02-01:long": ("missed", "long", None, []),
        "yt:edNoTime003": ("published", None, None, ["time_unknown"]),
        "slot:alpha:2027-02-02:short-1": ("late", "short-1", None, []),
        "slot:alpha:2027-02-02:short-2": ("late", "short-2", None, []),
        "slot:alpha:2027-02-02:long": ("missed", "long", None, []),
        "slot:alpha:2027-02-03:short-1": ("late", "short-1", None, []),
        "slot:alpha:2027-02-03:short-2": ("open", "short-2", None, []),
        "slot:alpha:2027-02-03:long": ("open", "long", None, []),
        "plan:alpha-saga-part-2": ("planned", "short-1", None, []),
        "plan:alpha-saga-part-3": ("held", "short-2", None, []),
        "slot:alpha:2027-02-04:long": ("open", "long", None, []),
        "slot:alpha:2027-02-05:short-1": ("open", "short-1", None, []),
        "slot:alpha:2027-02-05:short-2": ("open", "short-2", None, []),
        "slot:alpha:2027-02-05:long": ("open", "long", None, []),
        "yt:edLive00004": ("published", None, None, []),
        "yt:edLong00006": ("published", None, None, []),
    }
    CLOCK_CHANGE = {
        "yt:ccMorning01": ("published", "short-1", 0, []),
        "yt:ccNight0002": ("published", "short-2", 330, []),
        "yt:ccMorning03": ("published", "short-1", 15, ["gap_under_8h"]),
        "slot:alpha:2027-03-14:short-2": ("missed", "short-2", None, []),
        "slot:alpha:2027-03-15:short-1": ("open", "short-1", None, []),
        "slot:alpha:2027-03-15:short-2": ("open", "short-2", None, []),
    }

    def check(self, case, facts):
        cal = load(FIXTURES / case / "expected_calendar.json")
        self.assertEqual(rc.check_calendar(cal, SCHEMA), [])
        got = {e["id"]: (e["status"], e["slot"], e["offset_minutes"], e["flags"]) for e in cal["entries"]}
        self.assertEqual(got, facts)
        return cal

    def test_week(self):
        cal = self.check("week", self.WEEK)
        self.assertEqual(cal["as_of"], "2027-01-14T19:00:00Z")
        self.assertEqual(cal["window"], {"from": "2027-01-10", "to": "2027-01-15"})
        self.assertEqual(by_id(cal, "yt:wkOneAm0007")["gap_hours"], 2.2)
        self.assertEqual(by_id(cal, "yt:wkExtra0009")["gap_hours"], 1.5)
        self.assertEqual(by_id(cal, "yt:wkEarly0003")["channel"], "alpha")  # the feed called it alpha-folder
        self.assertEqual([c["key"] for c in cal["channels"]], ["alpha", "beta", "gamma"])
        self.assertEqual([c["slot_rule"] is None for c in cal["channels"]], [False, True, True])
        self.assertEqual(cal["next_in_line"], [])

    def test_edge(self):
        cal = self.check("edge", self.EDGE)
        self.assertEqual(by_id(cal, "yt:edPartOne02")["ref"], "alpha-saga-part-1")
        self.assertIsNone(by_id(cal, "yt:edGone00001")["url"])
        self.assertEqual(by_id(cal, "yt:edNoTime003")["day"], "2027-02-03")  # the day the feed was read
        self.assertEqual(by_id(cal, "yt:edNoTime003")["at"], cal["as_of"])
        self.assertIn("no time", by_id(cal, "slot:alpha:2027-02-02:short-1")["note"])
        self.assertEqual(by_id(cal, "yt:edLive00004")["format"], "live")
        self.assertEqual(by_id(cal, "yt:edLive00004")["note"], "Restarted Feb 2, 9:15 AM ET")
        self.assertTrue(by_id(cal, "plan:alpha-saga-part-3")["reason"])
        self.assertEqual([row["ref"] for row in cal["next_in_line"]], ["alpha-saga-part-4", "alpha-saga-part-5"])
        self.assertEqual([s["id"] for s in cal["sources"]], ["youtube_public", "slot_rule", "ledger"])

    def test_clock_change(self):
        cal = self.check("clock_change", self.CLOCK_CHANGE)
        self.assertEqual(cal["as_of"], "2027-03-15T10:30:00Z")
        self.assertEqual(by_id(cal, "yt:ccNight0002")["slot_at"], "2027-03-13T22:00:00Z")
        self.assertEqual(by_id(cal, "yt:ccMorning03")["slot_at"], "2027-03-14T11:00:00Z")
        self.assertEqual(by_id(cal, "yt:ccMorning03")["gap_hours"], 7.7)
        self.assertEqual(by_id(cal, "slot:alpha:2027-03-14:short-2")["slot_at"], "2027-03-14T21:00:00Z")

    def test_the_readme_names_every_fixture(self):
        readme = (FIXTURES / "README.md").read_text(encoding="utf-8")
        for folder in sorted(p.name for p in FIXTURES.iterdir() if p.is_dir()):
            self.assertIn(f"`{folder}/`", readme)
        for path in sorted((FIXTURES / "contract").glob("*.json")):
            self.assertIn(path.name, readme)


class RealRepoTests(unittest.TestCase):
    """The settings and a fresh build, checked against the real files in this repo.

    docs/data.json changes four times a day in commits that skip CI. One thing in it may stop a build with nothing
    wrong in the pull request under test: the first upload from a channel the roster doesn't list yet. The command
    fails on that, as DETAILS A1 asks. Here the checks that need a build are skipped with a loud notice, so the
    red build lands on whoever adds the channel and not on every open pull request. Any other error still fails.
    """

    @classmethod
    def setUpClass(cls):
        cls.data = load(REPO_ROOT / "docs" / "data.json")
        cls.config = load(REPO_ROOT / "docs" / "calendar_config.json")
        cls.ledger = load(REPO_ROOT / "docs" / "marvel_paired_pipeline.json")
        cls.problems = rc.check_inputs(cls.data, cls.config, cls.ledger, config_schema=CONFIG_SCHEMA)
        cls.built = None if cls.problems.errors else rc.build_calendar(cls.data, cls.config, cls.ledger)

    @property
    def calendar(self):
        if only_new_slugs(self.problems.errors):
            notice = NEW_SLUG_NOTICE + " | ".join(self.problems.errors)
            warnings.warn(notice)
            self.skipTest(notice)
        self.assertEqual(self.problems.errors, [])
        return self.built

    def test_only_an_unknown_slug_is_lived_with(self):
        bad = data("2027-01-12T12:00:00-05:00", [up("vidA", "2027-01-12T07:00:00-05:00", "ghost-channel")])
        errors = rc.check_inputs(bad, cfg(), {}).errors
        self.assertTrue(only_new_slugs(errors), errors)
        self.assertFalse(only_new_slugs(errors + ["duplicate upload id vidA in the feed; one entry per video"]))
        self.assertFalse(only_new_slugs([]))

    def test_settings_pass_their_schema(self):
        self.assertEqual(rc.schema_errors(self.config, CONFIG_SCHEMA), [])

    ROSTER = (
        "multiverse-what-ifs", "comics-lane-truth", "multiverso-que-pasaria-si", "crossover-clash", "nuvo-cuts",
        "what-if-you", "streamer-clips", "untold-files", "stillwater-after-dark", "melodic",
        "serene-serenity-sounds", "timeless-nocturne", "synapse", "mystic-retreat", "mythic-sanctums",
        "flipped-classics", "history-after-dark", "dumbest-day-in-history", "unsolved-history", "miami-moms",
    )

    def test_the_roster_holds_the_20_channels_in_theme_groups(self):
        channels = self.config["channels"]
        self.assertEqual(len(self.ROSTER), 20)
        self.assertTrue(set(self.ROSTER) <= {c["key"] for c in channels})
        self.assertEqual(len({c["code"] for c in channels}), len(channels))
        self.assertTrue({"marvel", "originals", "ambience", "history", "brands"}
                        <= {g["id"] for g in self.config["groups"]})
        self.assertIsInstance(self.config["taken_down"], list)
        tunables = self.config["tunables"]
        self.assertEqual((tunables["missed_grace_hours"], tunables["off_slot_minutes"]), (6, 30))
        text = json.dumps(self.config).lower()
        self.assertNotIn("account", text.replace("never accounts", ""))  # groups are themes

    def test_public_channel_ids_are_the_ones_in_data_json(self):
        public = {c["slug"]: c["id"] for c in self.data["channels"] if c.get("id")}
        listed = {c["key"]: c["youtube_channel_id"] for c in self.config["channels"] if c["youtube_channel_id"]}
        self.assertGreaterEqual(len(listed), 8)
        for key, channel_id in listed.items():
            if key in public:  # a drift is `validate`'s warning; a wrong id is this test's failure
                self.assertEqual(channel_id, public[key], key)

    def test_the_marvel_clock_counts_from_dec_22(self):
        # The first period is history: later clocks are added as new periods and this one keeps its dates.
        for key in ("multiverse-what-ifs", "comics-lane-truth", "multiverso-que-pasaria-si"):
            first = next(c for c in self.config["channels"] if c["key"] == key)["slot_periods"][0]
            self.assertEqual((first["from"], first["short_slots_local"]), ("2026-12-22", ["07:00", "17:00"]), key)
            self.assertEqual((first["long_per_day"], first["min_gap_hours"]), (1, 8), key)
        aliases = next(c for c in self.config["channels"] if c["key"] == "comics-lane-truth")["aliases"]
        self.assertIn("comic-panel-recaps", aliases)

    def test_stillwater_after_dark_has_no_slots(self):
        channel = next(c for c in self.calendar["channels"] if c["key"] == "stillwater-after-dark")
        self.assertIsNone(channel["slot_rule"])
        for entry in self.calendar["entries"]:
            if entry["channel"] == "stillwater-after-dark":
                self.assertEqual(entry["source"], "youtube_public")
                self.assertIsNone(entry["slot"])

    def test_the_real_calendar_has_no_invented_rows(self):
        # A video the Lead lists as taken down may have left the feed; it was public, so it is not invented.
        uploads = ({u["id"] for u in self.data["analytics"]["uploads"]}
                   | {item["video_id"] for item in self.config["taken_down"]})
        ledger_ids = {row["id"] for key in ("comics_lane_truth", "multiverse_what_ifs") for row in self.ledger[key]}
        self.assertEqual(rc.check_calendar(self.calendar, SCHEMA), [])
        work_ids = {f"work:{item['calendar']['id']}"
                    for item in (self.data.get("active_work") or {}).get("items", [])
                    if isinstance(item.get("calendar"), dict)}
        for entry in self.calendar["entries"]:
            if entry["source"] != "active_work":
                self.assertNotEqual(entry["status"], "scheduled")
            self.assertNotIn("sample", entry)
            if entry["source"] == "youtube_public":
                self.assertIn(entry["video_id"], uploads)
            elif entry["source"] == "ledger":
                self.assertIn(entry["ref"], ledger_ids)
            elif entry["source"] == "active_work":
                self.assertIn(entry["id"], work_ids)
                self.assertIsNone(entry["video_id"])
            else:
                self.assertEqual(entry["source"], "slot_rule")
                self.assertIsNone(entry["title"])
            if entry["ref"]:
                self.assertIn(entry["ref"], ledger_ids)
        for row in self.calendar["next_in_line"]:
            self.assertIn(row["ref"], ledger_ids)
        self.assertEqual(len(self.calendar["channels"]), len(self.config["channels"]))

    def test_validate_passes_on_the_real_inputs(self):
        code, out, err = cli("validate")
        errors = [line[len("error: "):] for line in err.splitlines() if line.startswith("error: ")]
        if only_new_slugs(errors):
            self.assertEqual(code, 1)  # the command itself must fail on it
            notice = NEW_SLUG_NOTICE + " | ".join(errors)
            warnings.warn(notice)
            self.skipTest(notice)
        self.assertEqual(code, 0, err)
        self.assertIn("validated", out)


class CommittedCalendarTests(unittest.TestCase):
    """docs/calendar.json as committed. Its own workflow rebuilds it after a refresh, so it may be older than docs/data.json."""

    def test_the_committed_calendar_passes_the_contract(self):
        committed = load(REPO_ROOT / "docs" / "calendar.json")
        self.assertEqual(rc.check_calendar(committed, SCHEMA), [])
        self.assertEqual(committed["schema_version"], "1.0.0")
        self.assertEqual(committed["time_zone"], "America/New_York")
        self.assertEqual(set(committed), TOP_FIELDS)
        for entry in committed["entries"]:
            self.assertEqual(set(entry), ENTRY_FIELDS)
            if entry["source"] == "active_work":
                self.assertTrue(entry["id"].startswith("work:"))
                self.assertIsNone(entry["video_id"])
                self.assertIsNone(entry["url"])
            else:
                self.assertNotEqual(entry["status"], "scheduled")
            self.assertIn(entry["source"], ("youtube_public", "slot_rule", "ledger", "active_work"))
            self.assertIsNone(entry["approval"])
        self.assertTrue(re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", committed["as_of"]))

    def test_the_committed_calendar_is_under_the_size_limit(self):
        size = (REPO_ROOT / "docs" / "calendar.json").stat().st_size
        self.assertLessEqual(size, 400 * 1024)

    def test_the_committed_calendar_never_promises_a_release(self):
        # Only the words the builder writes. A title is the video's own words (a What-If may well be called
        # "...Goes Public?"), so titles are left out, as in the fixture test.
        committed = load(REPO_ROOT / "docs" / "calendar.json")
        self.assertTrue(any("title" in entry for entry in committed["entries"]))
        for text in strings(committed, skip=("title",)):
            for phrase in FORBIDDEN_WORDING:
                self.assertNotIn(phrase, text.lower())
        with_title = {"entries": [{"title": "What If Spider-Man's Identity Goes Public?", "note": None}],
                      "next_in_line": [{"title": "What If It Goes Public?", "ref": "part-1"}]}
        self.assertFalse(any("goes public" in text.lower() for text in strings(with_title, skip=("title",))))
        self.assertTrue(any("goes public" in text.lower() for text in strings({"note": "It goes public at 7"},
                                                                              skip=("title",))))

    def test_the_committed_calendar_holds_the_real_roster_and_ledger(self):
        # These hold however old the file is. They fail for a calendar built from a fixture or another repo.
        committed = load(REPO_ROOT / "docs" / "calendar.json")
        config = load(REPO_ROOT / "docs" / "calendar_config.json")
        ledger = load(REPO_ROOT / "docs" / "marvel_paired_pipeline.json")
        self.assertEqual([c["key"] for c in committed["channels"]], [c["key"] for c in config["channels"]])
        self.assertEqual(committed["groups"], config["groups"])
        ledger_ids = {row["id"] for lane in config["ledger_lanes"] for row in ledger[lane["ledger_key"]]}
        with_periods = {c["key"] for c in config["channels"] if c["slot_periods"]}
        for row in committed["next_in_line"]:
            self.assertIn(row["ref"], ledger_ids)
        for entry in committed["entries"]:
            if entry["ref"] or entry["source"] == "ledger" or entry["id"].startswith("plan:"):
                self.assertIn(entry["ref"], ledger_ids, entry["id"])
            if entry["slot"] or entry["source"] == "slot_rule":
                self.assertIn(entry["channel"], with_periods, entry["id"])
            if entry["source"] == "slot_rule":
                self.assertTrue(entry["id"].startswith("slot:"), entry["id"])
                self.assertIsNone(entry["title"])
                self.assertIsNone(entry["video_id"])

    def test_the_committed_calendar_is_a_build_of_the_real_feed(self):
        # No row by hand. Built from today's feed, the file must be that build to the byte. When the feed has moved
        # on (refresh commits don't rebuild it), every upload in it must still be one the feed or the taken-down
        # list holds.
        path = REPO_ROOT / "docs" / "calendar.json"
        committed = load(path)
        feed = load(REPO_ROOT / "docs" / "data.json")
        config = load(REPO_ROOT / "docs" / "calendar_config.json")
        ledger = load(REPO_ROOT / "docs" / "marvel_paired_pipeline.json")
        known = ({u["id"] for u in feed["analytics"]["uploads"]} | {item["video_id"] for item in config["taken_down"]})
        for entry in committed["entries"]:
            if entry["source"] == "youtube_public":
                self.assertIn(entry["video_id"], known, entry["id"])
                self.assertEqual(entry["id"], "yt:" + entry["video_id"])
            else:
                self.assertIsNone(entry["video_id"], entry["id"])
        problems = rc.check_inputs(feed, config, ledger, config_schema=CONFIG_SCHEMA)
        if only_new_slugs(problems.errors):
            notice = NEW_SLUG_NOTICE + " | ".join(problems.errors)
            warnings.warn(notice)
            self.skipTest(notice)
        self.assertEqual(problems.errors, [])
        fresh = rc.build_calendar(feed, config, ledger)
        if committed["as_of"] == fresh["as_of"]:
            self.assertEqual(path.read_text(encoding="utf-8"), rc.serialize(fresh),
                             "docs/calendar.json is not what the builder writes from docs/data.json. "
                             "Rebuild it: python3 scripts/release_calendar.py build")

    def test_a_row_added_by_hand_fails_the_committed_file_checks(self):
        # The check above, on a copy with one row nobody uploaded.
        committed = load(REPO_ROOT / "docs" / "calendar.json")
        feed = load(REPO_ROOT / "docs" / "data.json")
        known = {u["id"] for u in feed["analytics"]["uploads"]}
        committed["entries"].append(dict(committed["entries"][0], id="yt:INVENTED0001", video_id="INVENTED0001",
                                         source="youtube_public", title="A row nobody uploaded"))
        self.assertEqual([e["id"] for e in committed["entries"]
                          if e["source"] == "youtube_public" and e["video_id"] not in known], ["yt:INVENTED0001"])


if __name__ == "__main__":
    unittest.main()
