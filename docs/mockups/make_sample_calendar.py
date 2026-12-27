#!/usr/bin/env python3
"""Make the sample data for the release calendar mock-up, and optionally the filled mock-up page.

What is real and what is sample:
- Real: every public upload in docs/data.json (analytics.uploads), with its exact time, matched to the slot rule the
  way the design describes. The data's own refresh time is "now" (as_of), so the output never depends on the clock.
- Sample: everything dated after as_of, marked "sample": true. Scheduled rows stand in for the private read of
  YouTube Studio's scheduled uploads, which needs Gabriel's yes. Planned and held rows use the paired ledger.

This is a mock-up helper, not the builder. The real builder (scripts/release_calendar.py) comes in the calendar PR,
with tests; the rules here are the ones the design describes, so the mock-up shows what the builder would show.

usage:
  python3 docs/mockups/make_sample_calendar.py docs/data.json > sample-calendar.json
  python3 docs/mockups/make_sample_calendar.py docs/data.json --html docs/mockups/release-calendar.html
"""
from __future__ import annotations

import hashlib
import itertools
import json
import sys
from datetime import date, datetime, time, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
UTC = timezone.utc
WINDOW_DAYS_BACK = 6
WINDOW_DAYS_AHEAD = 7
MISSED_GRACE = timedelta(hours=6)  # a slot is Missed 6 h after its Eastern day ends; until then it is Late
FAR_OFF_MIN = 30  # a release more than 30 minutes from its slot shows how far off it was
GAP_HOURS = 8

# Slot periods. Today the rule lives in channels/*/channel.json (cadence.short_slots_et). The calendar keeps the
# dates each rule was in force, so past days keep the clock they were counted against. Counting starts Tue Dec 22,
# the first day of the week plan in docs/data.json weekly_schedule.
MARVEL_PERIOD = {"from": "2026-12-22", "short_slots_local": ["07:00", "17:00"], "long_per_day": 1,
                 "min_gap_hours": GAP_HOURS, "source": "channel.json cadence (main)"}
ALT_CLOCK = ["12:10", "20:10"]  # the clock PR #40's handbook proposes; used only for the comparison numbers

# key, code, name, theme group, status, status note, platforms (platform, tracked), slot period, aliases
# Groups are themes, never Google accounts.
CHANNELS = [
    ("multiverse-what-ifs", "MWI", "Multiverse What Ifs", "marvel", "active", "",
     [("youtube", "public_feed")], MARVEL_PERIOD, []),
    ("comics-lane-truth", "CLT", "Comics Lane Truth", "marvel", "active", "",
     [("youtube", "public_feed")], MARVEL_PERIOD, ["comic-panel-recaps"]),
    ("multiverso-que-pasaria-si", "MQPS", "Multiverso ¿Qué Pasaría Si?", "marvel", "active",
     "Spanish version of each What-If, after the English one is out", [("youtube", "public_feed")], MARVEL_PERIOD, []),
    ("crossover-clash", "CC", "Crossover Clash", "marvel", "halted",
     "Halted for a format overhaul (Dec 25 roster); data.json still says Active", [("youtube", "public_feed")],
     None, []),
    ("nuvo-cuts", "NUVO", "Nuvo Cuts", "originals", "active",
     "Rebranded Dec 26 (handbook); data.json still says On hold; no slot rule yet", [("youtube", "public_feed")],
     None, []),
    ("what-if-you", "WIY", "What If You", "originals", "planned", "Planned: Mon, Wed and Fri at noon",
     [("youtube", "none")], None, []),
    ("streamer-clips", "SC", "Streamer Clips", "originals", "planned", "Planned",
     [("youtube", "none"), ("tiktok", "none"), ("instagram", "none")], None, []),
    ("untold-files", "UF", "Untold Files", "originals", "active", "No confirmed schedule",
     [("instagram", "none"), ("x", "none")], None, []),
    ("stillwater-after-dark", "SWAD", "StillWaterAfterDark", "ambience", "launching",
     "No slots counted yet: channel.json says 2 Shorts a day, the README says the Shorts only point to the long videos",
     [("youtube", "public_feed")], None, []),
    ("melodic", "MEL", "Melodic Sessions", "ambience", "launching", "Launching (PR #37)", [("youtube", "none")],
     None, []),
    ("serene-serenity-sounds", "SSS", "Serene Serenity Sounds", "ambience", "launching", "Launching (PR #38)",
     [("youtube", "none")], None, []),
    ("timeless-nocturne", "TN", "Timeless Nocturne", "ambience", "paused", "Paused", [("youtube", "none")], None, []),
    ("synapse", "SYN", "Synapse", "ambience", "paused", "Paused", [("youtube", "none")], None, []),
    ("mystic-retreat", "MR", "Mystic Retreat", "ambience", "paused", "Paused", [("youtube", "none")], None, []),
    ("mythic-sanctums", "MS", "Mythic Sanctums", "ambience", "planned", "Not created yet", [("youtube", "none")],
     None, []),
    ("flipped-classics", "FC", "Flipped Classics", "ambience", "terminated", "Terminated",
     [("youtube", "public_feed")], None, []),
    ("history-after-dark", "HAD", "History After Dark with Scarlett", "history", "paused",
     "Paused (Dec 25 roster); data.json still says Active",
     [("youtube", "public_feed"), ("instagram", "none"), ("tiktok", "none"), ("x", "none")], None, []),
    ("dumbest-day-in-history", "DDH", "Dumbest Day in History", "history", "planned", "Planned",
     [("youtube", "none")], None, []),
    ("unsolved-history", "UH", "Unsolved History", "history", "planned", "Planned", [("youtube", "none")], None, []),
    ("miami-moms", "MM", "Miami Moms", "brands", "onboarding", "Weekly events roundup planned",
     [("instagram", "none")], None, []),
]

GROUPS = [
    {"id": "marvel", "label": "Marvel"},
    {"id": "originals", "label": "Originals"},
    {"id": "ambience", "label": "Ambience and music"},
    {"id": "history", "label": "History"},
    {"id": "brands", "label": "Brands"},
]

# SAMPLE future rows: (days after as_of's day, "HH:MM" or None, channel, format, status, title, title_public, extra)
# title_public: True only when the title is already public (the ledger is in this public repo). Titles that would
# come from the private Studio read are False, so the public page hides them.
SAMPLE = [
    (1, "07:00", "comics-lane-truth", "short", "scheduled", "Secret Wars #4: Even a Phoenix Can Die", True,
     {"ref": "clt-sw2015-part-4", "source": "youtube_studio",
      "approval": {"state": "approved", "by": "Gabriel", "at": "2026-12-26T20:05:00-05:00"}}),
    (1, "17:00", "comics-lane-truth", "short", "scheduled", "Secret Wars #5: Owen Reece Died", True,
     {"ref": "clt-sw2015-part-5", "source": "youtube_studio", "approval": {"state": "awaiting"}}),
    (1, None, "comics-lane-truth", "long", "planned", "Secret Wars (2015): the story so far", False,
     {"note": "Sunday long-form from the week plan", "source": "youtube_studio"}),
    (1, "07:00", "multiverse-what-ifs", "short", "scheduled", "What If Galactus Said No to Doom?", False,
     {"ref": "mwi-sw2015-part-2", "source": "youtube_studio", "approval": {"state": "awaiting"},
      "room": {"id": "room-2026-12-26-what-if-lane", "points": 6, "score_10": 8.6,
               "runner_up": "What If Galactus Turned on Doom?",
               "runner_up_note": "the ledger's own premise for part 2, which the pick beat"}}),
    (1, "17:00", "multiverse-what-ifs", "short", "planned", "What If the Phoenix Unseated Doom?", True,
     {"ref": "mwi-sw2015-part-4", "source": "ledger",
      "note": "Can go out only after Comics Lane Truth part 4 (7:00 AM)"}),
    (1, "07:00", "multiverso-que-pasaria-si", "short", "scheduled", "¿Y si Cíclope Fénix matara a Doom?",
     False, {"source": "youtube_studio", "approval": {"state": "awaiting"},
             "note": "Spanish version of the Dec 26 What-If, which is already out"}),
    (1, "12:00", "nuvo-cuts", "short", "planned", "Nuvo Cuts 2D test Short, arm A", False,
     {"note": "EVAL-003 test; no slot rule yet", "source": "youtube_studio"}),
    (2, "07:00", "comics-lane-truth", "short", "planned", "Secret Wars #6", True,
     {"ref": "clt-sw2015-part-6", "source": "ledger"}),
    (2, "07:00", "multiverse-what-ifs", "short", "planned", "What If Molecule Man Switched Sides?", True,
     {"ref": "mwi-sw2015-part-5", "source": "ledger", "note": "Waits for Comics Lane Truth part 5"}),
    (2, "17:00", "multiverse-what-ifs", "short", "held", "What If the Maker Reached Doom First?", True,
     {"ref": "mwi-sw2015-part-6", "source": "ledger",
      "reason": "Comics Lane Truth part 6 is only planned; the What-If waits until it is out (paired order)"}),
    (2, "17:00", "multiverso-que-pasaria-si", "short", "held", None, False,
     {"source": "ledger", "reason": "Held with its English What-If (paired order)"}),
]


def at(day: date, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=ET)


def z(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def minutes_between(a: datetime, b: datetime) -> int:
    """a - b in whole minutes, computed in UTC so the night the clocks change is right."""
    return round((a.astimezone(UTC) - b.astimezone(UTC)).total_seconds() / 60)


def fmt_of(u: dict) -> str:
    if u.get("format") == "Short":
        return "short"
    title = u.get("title", "")
    if "24/7" in title or "🔴" in title or "LIVE" in title.upper().split():
        return "live"
    return "long"


def assign(shorts: list[datetime], slots: list[datetime]) -> dict[int, int]:
    """Best match of Shorts to slots: fill as many slots as possible, then keep the total distance smallest.
    Returns {short index: slot index}. Days have at most a handful of Shorts, so trying every way is cheap."""
    best: tuple[int, int, dict[int, int]] | None = None
    k = min(len(shorts), len(slots))
    for picked in itertools.permutations(range(len(shorts)), k):
        mapping = dict(zip(picked, range(k)))
        cost = sum(abs(minutes_between(shorts[i], slots[j])) for i, j in mapping.items())
        key = (-len(mapping), cost)
        if best is None or key < best[:2]:
            best = (key[0], key[1], mapping)
    return best[2] if best else {}


def fingerprint(video_id: str) -> str:
    return hashlib.sha256(video_id.encode()).hexdigest()[:16]


def build(data: dict, ledger: dict) -> dict:
    as_of = datetime.fromisoformat(data["refreshed_iso"])
    today = as_of.astimezone(ET).date()
    win_from, win_to = today - timedelta(days=WINDOW_DAYS_BACK), today + timedelta(days=WINDOW_DAYS_AHEAD)
    chans = {c[0]: c for c in CHANNELS}
    alias = {a: c[0] for c in CHANNELS for a in c[8]}

    all_shorts: dict[str, list[datetime]] = {}
    by_day: dict[tuple[str, date], list[dict]] = {}
    for u in data["analytics"]["uploads"]:
        slug = alias.get(u["channel_slug"], u["channel_slug"])
        if not u.get("published_at_et"):
            continue  # the builder shows these as "Out, time unknown"; none exist in today's data
        t = datetime.fromisoformat(u["published_at_et"])
        f = fmt_of(u)
        if f == "short":
            all_shorts.setdefault(slug, []).append(t)
        d = t.astimezone(ET).date()
        if win_from <= d <= win_to:
            by_day.setdefault((slug, d), []).append({**u, "_t": t, "_f": f, "_slug": slug})
    for v in all_shorts.values():
        v.sort()

    def prev_short_gap(slug: str, t: datetime) -> float | None:
        earlier = [x for x in all_shorts.get(slug, []) if x < t]
        return (minutes_between(t, earlier[-1]) / 60) if earlier else None

    entries: list[dict] = []
    compare = {"main": {"missed": 0, "far_off": 0, "slots": 0}, "alt": {"missed": 0, "far_off": 0, "slots": 0}}
    day = win_from
    while day <= win_to:
        for key, code, name, group, status, note, plats, period, _aliases in CHANNELS:
            todays = sorted(by_day.get((key, day), []), key=lambda x: x["_t"])
            shorts = [u for u in todays if u["_f"] == "short"]
            longs = [u for u in todays if u["_f"] != "short"]
            counting = status == "active" and period is not None and day >= date.fromisoformat(period["from"])
            slot_dts = [at(day, s) for s in period["short_slots_local"]] if counting else []
            mapping = assign([u["_t"] for u in shorts], slot_dts) if counting and day <= today else {}
            planned_here = [s for s in SAMPLE if today + timedelta(days=s[0]) == day and s[2] == key]

            if counting and day <= today:  # the clock comparison for the design (past and today only)
                for label, times in (("main", period["short_slots_local"]), ("alt", ALT_CLOCK)):
                    sd = [at(day, s) for s in times]
                    m = assign([u["_t"] for u in shorts], sd)
                    compare[label]["slots"] += len(sd)
                    day_over = as_of >= datetime.combine(day + timedelta(days=1), time(0), tzinfo=ET) + MISSED_GRACE
                    compare[label]["missed"] += (len(sd) - len(m)) if day_over else 0
                    compare[label]["far_off"] += sum(
                        1 for i, j in m.items() if abs(minutes_between(shorts[i]["_t"], sd[j])) > FAR_OFF_MIN)

            for i, u in enumerate(shorts):
                e = {"id": f"yt:{u['id']}", "channel": key, "format": "short", "status": "published",
                     "day": day.isoformat(), "at": z(u["_t"]), "title": u["title"], "title_public": True,
                     "video_id": u["id"], "url": u["url"], "fp": fingerprint(u["id"]), "source": "youtube_public",
                     "flags": []}
                if i in mapping:
                    j = mapping[i]
                    e["slot"] = f"short-{j + 1}"
                    e["slot_at"] = z(slot_dts[j])
                    e["offset_minutes"] = minutes_between(u["_t"], slot_dts[j])
                elif counting:
                    e["flags"].append("over_cap")
                elif period is not None and status == "active" and day < date.fromisoformat(period["from"]):
                    e["flags"].append("before_counting")
                gap = prev_short_gap(key, u["_t"])
                if counting and gap is not None and gap < GAP_HOURS:
                    e["flags"].append("gap_under_8h")
                    e["gap_hours"] = round(gap, 1)
                entries.append(e)
            for j, u in enumerate(longs):
                e = {"id": f"yt:{u['id']}", "channel": key, "format": u["_f"], "status": "published",
                     "day": day.isoformat(), "at": z(u["_t"]), "title": u["title"], "title_public": True,
                     "video_id": u["id"], "url": u["url"], "fp": fingerprint(u["id"]), "source": "youtube_public",
                     "flags": []}
                if j == 0 and counting and period.get("long_per_day") and u["_f"] == "long":
                    e["slot"] = "long"
                elif period is not None and status == "active" and day < date.fromisoformat(period["from"]):
                    e["flags"].append("before_counting")
                entries.append(e)

            filled = set(mapping.values())
            for j, s_at in enumerate(slot_dts):
                if j in filled or any(s[1] == period["short_slots_local"][j] and s[3] == "short"
                                      for s in planned_here):
                    continue
                day_end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=ET)
                if as_of >= day_end + MISSED_GRACE:
                    st = "missed"
                elif as_of >= s_at:
                    st = "late"
                else:
                    st = "open"
                entries.append({"id": f"slot:{key}:{day.isoformat()}:short-{j + 1}", "channel": key,
                                "format": "short", "status": st, "day": day.isoformat(), "at": z(s_at),
                                "slot": f"short-{j + 1}", "slot_at": z(s_at), "title": None, "title_public": True,
                                "source": "slot_rule", "flags": []})
            if counting and period.get("long_per_day") and not any(u["_f"] == "long" for u in longs):
                if not any(s[3] == "long" for s in planned_here):
                    day_end = datetime.combine(day + timedelta(days=1), time(0), tzinfo=ET)
                    st = "missed" if as_of >= day_end + MISSED_GRACE else ("late" if day == today else "open")
                    entries.append({"id": f"slot:{key}:{day.isoformat()}:long", "channel": key, "format": "long",
                                    "status": st, "day": day.isoformat(), "at": z(day_end - timedelta(minutes=1)),
                                    "all_day": True, "slot": "long", "title": None, "title_public": True,
                                    "source": "slot_rule", "flags": []})

            for _off, hhmm, ch, fmt, st, title, title_public, extra in planned_here:
                when = at(day, hhmm) if hhmm else datetime.combine(day, time(23, 59), tzinfo=ET)
                e = {"id": f"plan:{ch}:{day.isoformat()}:{fmt}-{hhmm or 'day'}", "channel": ch, "format": fmt,
                     "status": st, "day": day.isoformat(), "at": z(when), "title": title,
                     "title_public": title_public, "source": extra.get("source", "ledger"), "flags": [],
                     "sample": True}
                if hhmm and period and hhmm in period["short_slots_local"]:
                    e["slot"] = f"short-{period['short_slots_local'].index(hhmm) + 1}"
                    e["slot_at"] = z(when)
                if fmt == "long" and period and period.get("long_per_day"):
                    e["slot"] = "long"
                if not hhmm:
                    e["all_day"] = True
                for k in ("ref", "note", "reason", "approval"):
                    if k in extra:
                        e[k] = extra[k]
                if st == "scheduled" and "approval" not in e:
                    e["approval"] = {"state": "unknown"}
                if "room" in extra:
                    e["room_session"] = extra["room"]
                entries.append(e)
        day += timedelta(days=1)

    # Next in line: ledger parts that have no date yet.
    placed = {e.get("ref") for e in entries if e.get("ref")}
    next_in_line = []
    for led_key, ch in (("comics_lane_truth", "comics-lane-truth"), ("multiverse_what_ifs", "multiverse-what-ifs")):
        for p in ledger[led_key]:
            if p["id"] in placed or p.get("status") == "published":
                continue
            next_in_line.append({"channel": ch, "ref": p["id"], "title": p.get("title"),
                                 "ledger_status": p.get("status")})
    entries.sort(key=lambda e: (e["at"], e["channel"], e["id"]))

    return {
        "schema_version": "0.2.0-mockup",
        "as_of": z(as_of),
        "time_zone": "America/New_York",
        "window": {"from": win_from.isoformat(), "to": win_to.isoformat()},
        "sources": [
            {"id": "youtube_public", "label": "YouTube public feed (docs/data.json)", "as_of": z(as_of)},
            {"id": "slot_rule", "label": "Slot rule (channel.json cadence, counted from Dec 22)"},
            {"id": "ledger", "label": "Paired ledger (docs/marvel_paired_pipeline.json)",
             "as_of": ledger.get("updated_at_et")},
            {"id": "youtube_studio", "label": "Scheduled uploads in YouTube Studio (private read; sample here)"},
        ],
        "groups": GROUPS,
        "channels": [{"key": k, "code": c, "name": n, "group": g, "status": st, "status_note": nt,
                      "platforms": [{"platform": p, "tracked": t} for p, t in pl],
                      "slot_rule": ({"short_slots_local": pr["short_slots_local"], "long_per_day": pr["long_per_day"],
                                     "min_gap_hours": pr["min_gap_hours"], "counting_from": pr["from"],
                                     "source": pr["source"]} if pr and st == "active" else None)}
                     for k, c, n, g, st, nt, pl, pr, _a in CHANNELS],
        "entries": entries,
        "next_in_line": next_in_line,
        "clock_compare": {"days": f"{(win_from if win_from > date(2026, 12, 22) else date(2026, 12, 22)).isoformat()}"
                                  f" to {today.isoformat()}", "main_7_17": compare["main"],
                          "pr40_1210_2010": compare["alt"]},
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(__doc__, file=sys.stderr)
        return 2
    data_path = Path(argv[1])
    data = json.loads(data_path.read_text(encoding="utf-8"))
    ledger = json.loads((data_path.parent / "marvel_paired_pipeline.json").read_text(encoding="utf-8"))
    out = build(data, ledger)
    if "--html" in argv:
        dest = Path(argv[argv.index("--html") + 1])
        template = (Path(__file__).parent / "release-calendar.template.html").read_text(encoding="utf-8")
        blob = json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
        dest.write_text(template.replace("__CALENDAR_DATA__", blob), encoding="utf-8")
        print(f"wrote {dest} ({len(out['entries'])} entries)", file=sys.stderr)
    else:
        json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
        print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
