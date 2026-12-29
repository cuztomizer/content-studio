#!/usr/bin/env python3
"""Tests for the private-row join (scripts/release_calendar_join.py).

DETAILS A3, "Joining a private scheduled row to its public upload", names four cases: published in the same slot,
published on another day, a changed title, never published. Each is a fixture pair in tests/fixtures/calendar/join/
(made-up private rows, and the calendar they must give), so the console and Marketiz test their own join against the
same files. No private source is read anywhere: every row here is made up.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import release_calendar as rc  # noqa: E402
import release_calendar_join as rj  # noqa: E402


JOIN = REPO_ROOT / "tests" / "fixtures" / "calendar" / "join"
CASES = ("same_slot", "another_day", "changed_title", "never_published", "ledger_id")
SCHEMA = json.loads((REPO_ROOT / "schemas" / "calendar.schema.json").read_text(encoding="utf-8"))
FORBIDDEN_WORDING = ("auto-publish", "goes public", "will go public")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def fp(video_id):
    return hashlib.sha256(video_id.encode("utf-8")).hexdigest()[:16]


def case(name):
    """A fixture pair: (the public calendar, the private file, the joined result)."""
    private = load(JOIN / f"{name}.private.json")
    calendar = load(JOIN / private["calendar"])
    return calendar, private, rj.join_private_rows(calendar, private["rows"], private["read_at"],
                                                   private["ledger_refs"])


def by_id(calendar, entry_id):
    found = [e for e in calendar["entries"] if e["id"] == entry_id]
    if len(found) != 1:
        raise AssertionError(f"expected one entry {entry_id!r}, found {len(found)}")
    return found[0]


def changed(before, after):
    """The ids of the entries the join touched or added."""
    old = {e["id"]: e for e in before["entries"]}
    return sorted(e["id"] for e in after["entries"] if old.get(e["id"]) != e)


def row(video_id, when, channel="alpha", fmt="short", title="A private title", **extra):
    return {"video_id": video_id, "channel": channel, "format": fmt, "scheduled_at": when, "title": title,
            "approval": None, "hold_reason": None, **extra}


class JoinFixtureTests(unittest.TestCase):
    """What each expected file must say, written by hand."""

    def test_each_case_joins_to_its_expected_file_byte_for_byte(self):
        for name in CASES:
            with self.subTest(case=name):
                _calendar, _private, joined = case(name)
                self.assertEqual(rc.serialize(joined), (JOIN / f"{name}.expected.json").read_text(encoding="utf-8"))

    def test_every_joined_calendar_keeps_the_contract(self):
        # The schema, one entry per id, one per video and one per slot key.
        for name in CASES:
            with self.subTest(case=name):
                calendar, private, joined = case(name)
                self.assertEqual(rc.check_calendar(joined, SCHEMA), [])
                fps = [e["fp"] for e in joined["entries"] if e["fp"]]
                self.assertEqual(len(fps), len(set(fps)))
                self.assertEqual(joined["sources"][-1], {"id": "youtube_studio", "as_of": private["read_at"],
                                                         "label": "Scheduled uploads (private read)"})
                for key in ("schema_version", "as_of", "time_zone", "window", "groups", "channels"):
                    self.assertEqual(joined[key], calendar[key], key)

    def test_published_in_the_same_slot(self):
        calendar, _private, joined = case("same_slot")
        self.assertEqual(changed(calendar, joined), ["yt:wkNight0006", "yt:wkOnTime002"])
        self.assertEqual(len(joined["entries"]), len(calendar["entries"]))  # no scheduled row beside the upload
        by_fingerprint = by_id(joined, "yt:wkOnTime002")
        self.assertEqual((by_fingerprint["status"], by_fingerprint["slot"], by_fingerprint["offset_minutes"]),
                         ("published", "short-1", 2))
        self.assertEqual(by_fingerprint["note"], "Was scheduled for 7:00 AM")
        self.assertEqual(by_fingerprint["approval"], {"state": "approved", "by": "owner", "at": "2027-01-10T23:30:00Z"})
        self.assertEqual(by_fingerprint["source"], "youtube_public")
        # The second row's video id is not in the feed. Its time has passed and an upload sits in its slot.
        by_slot_key = by_id(joined, "yt:wkNight0006")
        self.assertEqual((by_slot_key["slot"], by_slot_key["note"]), ("short-2", "Was scheduled for 5:00 PM"))
        self.assertIsNone(by_slot_key["approval"])
        self.assertNotIn(fp("jnOldUpload1"), json.dumps(joined))

    def test_published_on_another_day(self):
        calendar, _private, joined = case("another_day")
        self.assertEqual(changed(calendar, joined), ["yt:wkEvening08"])
        upload = by_id(joined, "yt:wkEvening08")
        self.assertEqual((upload["day"], upload["slot"]), ("2027-01-13", "short-2"))
        self.assertEqual(upload["note"], "Was scheduled for Jan 11, 5:00 PM")
        # The slot it was set for keeps the builder's count: nothing went out in it.
        self.assertEqual(by_id(joined, "slot:alpha:2027-01-11:short-2"), by_id(calendar, "slot:alpha:2027-01-11:short-2"))
        self.assertEqual(by_id(joined, "slot:alpha:2027-01-11:short-2")["status"], "missed")

    def test_a_changed_title(self):
        calendar, private, joined = case("changed_title")
        self.assertEqual(changed(calendar, joined), ["yt:wkEarly0003"])
        upload = by_id(joined, "yt:wkEarly0003")
        self.assertEqual(upload["title"], by_id(calendar, "yt:wkEarly0003")["title"])  # the public title stays
        self.assertIs(upload["title_public"], True)
        self.assertEqual(upload["note"], "Was scheduled for 7:00 AM")
        self.assertNotEqual(private["rows"][0]["title"], upload["title"])
        self.assertNotIn(private["rows"][0]["title"], json.dumps(joined))

    def test_never_published(self):
        calendar, private, joined = case("never_published")
        self.assertEqual(changed(calendar, joined), [
            "slot:alpha:2027-01-11:short-2", "slot:alpha:2027-01-14:short-1", "slot:alpha:2027-01-14:short-2",
            "slot:alpha:2027-01-15:long", "slot:alpha:2027-01-15:short-1"])
        self.assertEqual(len(joined["entries"]), len(calendar["entries"]))  # one entry per slot key
        facts = {e["id"]: (e["status"], e["note"], e["approval"]["state"], e["reason"])
                 for e in joined["entries"] if e["source"] == "youtube_studio"}
        self.assertEqual(facts, {
            "slot:alpha:2027-01-11:short-2": ("missed", "Was scheduled for 5:00 PM; never went public", "approved",
                                              None),
            "slot:alpha:2027-01-14:short-1": ("late", "Was scheduled for 7:00 AM; nothing is public yet", "awaiting",
                                              None),
            "slot:alpha:2027-01-14:short-2": ("scheduled", None, "awaiting", None),
            "slot:alpha:2027-01-15:short-1": ("held", None, "held", "Waiting for the trailer"),
            "slot:alpha:2027-01-15:long": ("scheduled", None, "approved", None),
        })
        evening = by_id(joined, "slot:alpha:2027-01-14:short-2")
        self.assertEqual((evening["at"], evening["slot_at"], evening["offset_minutes"]),
                         ("2027-01-14T22:10:00Z", "2027-01-14T22:00:00Z", 10))
        self.assertEqual((evening["title"], evening["title_public"]), ("Set for this evening", False))
        self.assertEqual((evening["video_id"], evening["url"], evening["fp"]), (None, None, fp("jnSoon000004")))
        long_form = by_id(joined, "slot:alpha:2027-01-15:long")
        self.assertEqual((long_form["slot"], long_form["slot_at"], long_form["all_day"], long_form["offset_minutes"]),
                         ("long", None, False, None))
        # A video that is not public is named by its fingerprint only, and the other account's row shows nothing.
        text = json.dumps(joined)
        for private_row in private["rows"]:
            self.assertNotIn(private_row["video_id"], text)
        self.assertNotIn(fp("jnOther00006"), text)
        self.assertNotIn("Another account's video", text)

    def test_the_ledger_id(self):
        calendar, _private, joined = case("ledger_id")
        self.assertEqual(changed(calendar, joined), ["fp:" + fp("jnDelta00008"), "slot:alpha:2027-02-05:short-1"])
        part = by_id(joined, "slot:alpha:2027-02-05:short-1")
        self.assertEqual((part["status"], part["ref"], part["source"]), ("scheduled", "alpha-saga-part-4",
                                                                         "youtube_studio"))
        self.assertEqual([p["ref"] for p in calendar["next_in_line"]], ["alpha-saga-part-4", "alpha-saga-part-5"])
        self.assertEqual([p["ref"] for p in joined["next_in_line"]], ["alpha-saga-part-5"])
        # delta counts no slots, so its scheduled long-form stands on its day and holds none.
        loose = by_id(joined, "fp:" + fp("jnDelta00008"))
        self.assertEqual((loose["channel"], loose["day"], loose["slot"], loose["status"]),
                         ("delta", "2027-02-04", None, "scheduled"))
        self.assertEqual(loose["approval"], {"state": "not_needed"})

    def test_wording_never_promises_a_release(self):
        for name in CASES:
            _calendar, _private, joined = case(name)
            for entry in joined["entries"]:
                for field in ("status", "source", "note", "reason"):
                    for phrase in FORBIDDEN_WORDING:
                        self.assertNotIn(phrase, str(entry[field] or "").lower())
        source = (REPO_ROOT / "scripts" / "release_calendar_join.py").read_text(encoding="utf-8").lower()
        for phrase in FORBIDDEN_WORDING:
            self.assertNotIn(phrase, source)

    def test_the_readme_names_every_case(self):
        readme = (JOIN.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn("`join/`", readme)
        self.assertEqual(sorted(p.name for p in JOIN.iterdir()),
                         sorted(f"{name}.{kind}.json" for name in CASES for kind in ("private", "expected")))
        for name in CASES:
            self.assertIn(f"`{name}`", readme)


class JoinRuleTests(unittest.TestCase):
    """The week fixture: one channel, Shorts at 7:00 AM and 5:00 PM, as of Thursday Jan 14, 2027, 2:00 PM Eastern."""

    def setUp(self):
        self.calendar = load(JOIN.parent / "week" / "expected_calendar.json")

    def join(self, *rows, **kw):
        return rj.join_private_rows(self.calendar, list(rows), **kw)

    def test_it_changes_nothing_it_was_given(self):
        before = copy.deepcopy(self.calendar)
        rows = [row("jnSoon000004", "2027-01-14T22:10:00Z", approval={"state": "approved", "by": "owner", "at": None})]
        kept = copy.deepcopy(rows)
        joined = self.join(*rows)
        self.assertEqual(self.calendar, before)
        self.assertEqual(rows, kept)
        joined["entries"][0]["approval"] = "changed afterwards"
        by_id(joined, "slot:alpha:2027-01-14:short-2")["approval"]["state"] = "changed afterwards"
        self.assertEqual(self.calendar, before)
        self.assertEqual(rows, kept)

    def test_no_rows_gives_the_calendar_back_as_it_was(self):
        self.assertEqual(self.join(), self.calendar)

    def test_the_fingerprint_comes_before_the_slot_key(self):
        # Set for Jan 12, 5:00 PM, where another upload sits. Its own upload went out on Jan 12 at 6:40 AM.
        joined = self.join(row("wkEarly0003", "2027-01-12T22:00:00Z"))
        self.assertEqual(changed(self.calendar, joined), ["yt:wkEarly0003"])
        self.assertEqual(by_id(joined, "yt:wkEarly0003")["note"], "Was scheduled for 5:00 PM")

    def test_an_upload_absorbs_one_row_only(self):
        # Two rows were set for Jan 12, 5:00 PM and neither id is in the feed. The upload in that slot takes the
        # first. The second finds the morning slot's upload next nearest.
        joined = self.join(row("jnTwinA00001", "2027-01-12T22:00:00Z"), row("jnTwinB00002", "2027-01-12T22:00:00Z"))
        self.assertEqual(changed(self.calendar, joined), ["yt:wkEarly0003", "yt:wkNight0006"])
        self.assertEqual(by_id(joined, "yt:wkNight0006")["note"], "Was scheduled for 5:00 PM")

    def test_two_rows_ahead_take_the_two_free_slots_nearest_first(self):
        joined = self.join(row("jnNoon000001", "2027-01-15T17:00:00Z"), row("jnNoon000002", "2027-01-15T17:30:00Z"),
                           row("jnNoon000003", "2027-01-15T18:00:00Z"))
        first, second = by_id(joined, "slot:alpha:2027-01-15:short-1"), by_id(joined, "slot:alpha:2027-01-15:short-2")
        self.assertEqual((first["fp"], first["offset_minutes"]), (fp("jnNoon000001"), 300))
        self.assertEqual((second["fp"], second["offset_minutes"]), (fp("jnNoon000002"), -270))
        third = by_id(joined, "fp:" + fp("jnNoon000003"))  # no slot left: it stands on the day with none
        self.assertEqual((third["status"], third["slot"], third["day"]), ("scheduled", None, "2027-01-15"))
        self.assertEqual(rc.check_calendar(joined, SCHEMA), [])

    def test_a_row_ahead_never_takes_a_slot_an_upload_filled(self):
        # As of 2:00 PM on Jan 14 nothing is out today. Put an upload in the evening slot, then schedule another.
        evening = by_id(self.calendar, "slot:alpha:2027-01-14:short-2")
        evening.update({"id": "yt:early0000001", "status": "published", "video_id": "early0000001",
                        "fp": fp("early0000001"), "source": "youtube_public", "at": "2027-01-14T18:30:00Z"})
        joined = self.join(row("jnSoon000004", "2027-01-14T22:00:00Z"))
        self.assertIsNone(by_id(joined, "yt:early0000001")["note"])  # set for later: not the same release
        self.assertEqual(by_id(joined, "slot:alpha:2027-01-14:short-1")["fp"], fp("jnSoon000004"))  # the free slot

    def test_a_row_outside_the_window_shows_nothing(self):
        joined = self.join(row("jnFar0000001", "2027-03-01T12:00:00Z"))
        self.assertEqual(joined["entries"], self.calendar["entries"])

    def test_one_row_per_video_and_times_in_utc(self):
        with self.assertRaises(rc.CalendarError) as caught:
            self.join(row("jnTwice00001", "2027-01-15T12:00:00Z"), row("jnTwice00001", "2027-01-15T22:00:00Z"))
        self.assertNotIn("jnTwice00001", str(caught.exception))  # an error never names a private video
        for bad in ("2027-01-15T07:00:00-05:00", "2027-01-15 12:00", None, "soon"):
            with self.subTest(bad=bad), self.assertRaises(rc.CalendarError):
                self.join(row("jnBadTime001", bad))
        with self.assertRaises(rc.CalendarError):
            self.join(dict(row("jnBadKind001", "2027-01-15T12:00:00Z"), format="live"))
        with self.assertRaises(rc.CalendarError):
            self.join({"channel": "alpha", "scheduled_at": "2027-01-15T12:00:00Z"})

    def test_the_join_reads_no_file_clock_or_network(self):
        source = (REPO_ROOT / "scripts" / "release_calendar_join.py").read_text(encoding="utf-8")
        for banned in ("open(", "read_text", "urllib", "http.client", "socket", "requests", "subprocess",
                       "datetime.now", "utcnow", "date.today", "time.time", "os.environ"):
            self.assertNotIn(banned, source, banned)

    def test_the_builder_never_runs_the_join(self):
        # The public file is built without it: nothing in docs/calendar.json comes from a private row.
        builder = (REPO_ROOT / "scripts" / "release_calendar.py").read_text(encoding="utf-8")
        self.assertNotIn("import release_calendar_join", builder)
        self.assertNotIn("join_private_rows", builder)
        public = load(REPO_ROOT / "docs" / "calendar.json")
        self.assertNotIn("youtube_studio", json.dumps(public))
        self.assertEqual([e["id"] for e in public["entries"] if e["title_public"] is False], [])


if __name__ == "__main__":
    unittest.main()
