# Release calendar fixtures

Made-up inputs for `scripts/release_calendar.py`, and the `calendar.json` each one must build. Nothing here is a real
channel, video or plan.

Readers in other repos (the console, Marketiz) test their parsers against these files at a pinned commit, together
with `schemas/calendar.schema.json`. Keep them small and stable. Change one only with the rule it shows, and say so in
the PR.

Each case folder holds:

| File | What it is |
|---|---|
| `data.json` | The upload feed, cut down to what the builder reads. `refreshed_iso` is the builder's "now". |
| `calendar_config.json` | The roster, slot periods and tunables. |
| `ledger.json` | The ledger, cut down to what the builder reads. |
| `expected_calendar.json` | What `build` must write, byte for byte. |

Rebuild an expected file after a deliberate rule change:

```bash
python3 scripts/release_calendar.py build \
  --data tests/fixtures/calendar/week/data.json \
  --config tests/fixtures/calendar/week/calendar_config.json \
  --ledger tests/fixtures/calendar/week/ledger.json \
  --channels-dir tests/fixtures/calendar/week/channels \
  --out tests/fixtures/calendar/week/expected_calendar.json
```

`tests/test_release_calendar.py` also holds each case's key facts written by hand (`FixtureFactsTests`), so a rebuilt
file can't quietly change what a row means.

## `week/`: the slot rules

One active channel with two Short slots (7:00 AM and 5:00 PM Eastern) and one long-form a day, counted from Jan 11.
"Now" is Thursday Jan 14, 2027, 2:00 PM Eastern.

| Day | What it shows |
|---|---|
| Jan 10 | A Short from before counting began: `before_counting`, and no slots for the day. |
| Jan 11 | A Short 2 minutes late for `short-1`. The 5:00 PM slot and the long-form slot are `missed`. |
| Jan 12 | A Short 20 minutes early. A Short at 11:10 PM that still fills `short-2`, 370 minutes late. The day's first long-form fills the `long` slot, and a second long-form holds no slot. |
| Jan 13 | A Short at 1:22 AM counts toward the new day: `short-1`, 338 minutes early, and `gap_under_8h` because the last Short was 2.2 hours before, across midnight. Of the two evening Shorts, 4:30 PM fills `short-2` and 6:00 PM is `over_cap` and too soon. No long-form: `missed`. |
| Jan 14 | Today. `short-1` is `late`, and `short-2` and the long-form slot are `open`. |
| Jan 15 | Three `open` slots. |

Also: the feed calls the channel `alpha-folder` once, and an alias maps it to `alpha`. A paused channel's Short shows
with no slot and no flag. A planned channel with no tracked platform has no entries.

## `edge/`: everything that isn't a plain upload

"Now" is Wednesday Feb 3, 2027, noon Eastern.

- **Taken down:** `edGone00001` is in the settings' `taken_down` list. Its entry has status `taken_down`, no URL, and
  still fills the slot it went out in.
- **Ledger id on an upload:** the ledger's part 1 names `edPartOne02`, so that entry carries `ref` and no separate
  ledger entry exists.
- **Time unknown:** `edNoTime003` has no publish time. The feed doesn't say when it was first seen, so it shows on
  Feb 3, the day the feed was read, with `time_unknown`. The channel's last timed Short was on Feb 1, so the empty
  Short slots from then on (Feb 2's two) stay `late` instead of turning `missed`: the upload may have filled one.
  Feb 2's long-form slot is `missed`, because a Short can't be the long-form.
- **Dated ledger parts:** part 2 is `planned` in Feb 4's `short-1`. Part 3 is `held` in `short-2`, with a reason. Each
  takes its slot's one entry.
- **Next in line:** parts 4 and 5 have no date.
- **Live:** two starts of one live stream 13 hours apart fold into one `live` entry with the note
  "Restarted Feb 2, 9:15 AM ET". The channel is launching, so it has no slots, and its long video holds none.

The ledger here uses two optional row fields the real ledger doesn't have yet: `planned_day` and `planned_slot`.

## `clock_change/`: the night the clocks go forward

Mar 14, 2027. Eastern time is UTC-5 on Saturday and UTC-4 on Sunday. "Now" is Monday Mar 15, 6:30 AM daylight time.

- Saturday's slots are at 12:00 and 22:00 UTC. Sunday's are at 11:00 and 21:00 UTC.
- A Short at 10:30 PM Saturday and one at 7:15 AM Sunday are 7 hours 45 minutes apart in real time
  (`gap_under_8h`, `gap_hours` 7.7), though the wall clocks read 8 hours 45 minutes.
- Sunday is 23 hours long. Its 6-hour grace ends at 10:00 UTC, so at 10:30 UTC Sunday's empty 5:00 PM slot is
  `missed`. Arithmetic on Eastern wall-clock times would still call it late.

## `join/`: a private reader's scheduled rows, joined

The public calendar never holds a scheduled upload. The console and Marketiz each lay their own private read of
scheduled uploads over it. The rule for that join is in DETAILS A3 and is written once, as a pure function, in
`scripts/release_calendar_join.py`. Each case here is a pair that both readers test their own join against:

- `<case>.private.json`: made-up private rows, the public calendar they are joined to (`calendar`, one of the
  expected files above), when the private source was read (`read_at`), and the ledger's video ids (`ledger_refs`).
- `<case>.expected.json`: the calendar the join must give, byte for byte.

Nothing here was read from a private source. The video ids, titles and approvals are invented.

| Case | What it shows |
|---|---|
| `same_slot` | Published in the same slot. One row is the upload itself, found by its fingerprint: the upload gains "Was scheduled for 7:00 AM" and the approval, and no scheduled row is left beside it. The other row's video was uploaded again under a new id, so only its slot key finds the upload that sits in its slot. |
| `another_day` | Published on another day. The row was set for Jan 11, 5:00 PM and the video went out on Jan 13. The upload says "Was scheduled for Jan 11, 5:00 PM". Jan 11's slot stays `missed`. |
| `changed_title` | A changed title. The row carries a working title and the video is public under another. The fingerprint joins them, the public title stays, and the working title is written nowhere. |
| `never_published` | Never published. A row whose slot day is over is `missed` ("never went public"). One whose slot passed this morning is `late`, on the slot's own clock. A row with a hold is `held`. A row set for this evening is `scheduled` with the approval `awaiting`, which screens word as "waiting for your OK". A scheduled long-form takes the day's `long` slot. A row for a channel that isn't on the roster shows nothing. |
| `ledger_id` | The ledger id. The public ledger's `youtube_id` names the row's video as part 4, so the row carries `ref` and part 4 leaves `next_in_line`. A row on a channel with no slots stands on its day with an `fp:` id and no slot. |

In every result a video that isn't public is named by `fp` only, with `video_id` null and `title_public` false. A
joined calendar holds private titles, so it is for a private screen and never for `docs/`.

Rebuild an expected file after a deliberate change to the join (run from the repo root):

```bash
python3 - <<'PY'
import json, sys
from pathlib import Path
sys.path.insert(0, "scripts")
import release_calendar as rc, release_calendar_join as rj
folder = Path("tests/fixtures/calendar/join")
for private in sorted(folder.glob("*.private.json")):
    case = json.loads(private.read_text(encoding="utf-8"))
    calendar = json.loads((folder / case["calendar"]).read_text(encoding="utf-8"))
    joined = rj.join_private_rows(calendar, case["rows"], case["read_at"], case["ledger_refs"])
    private.with_name(private.name.replace(".private.", ".expected.")).write_text(rc.serialize(joined), encoding="utf-8")
PY
```

## `contract/`: files a reader must accept or refuse

These are written by hand, not built. They show the parts of the contract that content-studio's own builder never
writes.

| File | What a reader should do |
|---|---|
| `reader_overlay_example.json` | Accept. A file as a private reader or Marketiz would write it: a later minor version (`1.2.0`), another time zone with `time_zone_source`, a `scheduled` row with an approval and a room session, `post` entries on other platforms, `mk:` ids, sources this repo doesn't write, and extra fields at every level. |
| `invalid_major_version.json` | Refuse: `schema_version` is `2.0.0`, a major version the reader doesn't know. |
| `invalid_bad_status.json` | Refuse: a status that isn't in the contract. |
| `invalid_local_time.json` | Refuse: `at` carries a local offset. Times are UTC and end in `Z`. |
| `invalid_duplicate_slot.json` | Refuse: the schema passes, but two entries hold one slot key. `release_calendar.py validate --calendar <file>` reports it. |
