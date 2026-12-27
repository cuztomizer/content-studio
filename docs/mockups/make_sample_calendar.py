#!/usr/bin/env python3
"""Make the sample calendar data for the release calendar mock-up.

Past days (Dec 20-26, 2026) are the real public uploads from docs/data.json, matched to the channels' slot rules the
way the design describes. The days after the data's refresh time are SAMPLE entries (marked "sample": true): titles
come from the paired ledger and the weekly plan, and their statuses are made up to show every state. This is a
mock-up helper, not the builder; the real builder is scripts/release_calendar.py in a later PR.

usage: python3 docs/mockups/make_sample_calendar.py DATA_JSON > sample-calendar.json
"""
from __future__ import annotations

import json
import sys
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
WINDOW_FROM = date(2026, 12, 20)
WINDOW_TO = date(2027, 1, 2)
NOW = datetime(2026, 12, 26, 21, 20, tzinfo=ET)  # docs/data.json "refreshed": Dec 26, 2026 9:20 PM ET
MISSED_GRACE = timedelta(hours=6)
OFF_SLOT_MIN = 30
MARVEL_SLOTS = {"shorts": ["07:00", "17:00"], "long_per_day": 1, "min_gap_hours": 8, "from": "2026-12-22"}
# "from": the week plan in docs/data.json weekly_schedule starts Tue Dec 22; slots count from that day.

# slug, name, short, group, platforms, status, status note, slots (None = no slot rule), youtube id known
CHANNELS = [
    ("multiverse-what-ifs", "Multiverse What Ifs", "MWI", "marvel", ["youtube"], "active", "", MARVEL_SLOTS),
    ("comics-lane-truth", "Comics Lane Truth", "CLT", "marvel", ["youtube"], "active", "", MARVEL_SLOTS),
    ("multiverso-que-pasaria-si", "Multiverso ¿Qué Pasaría Si?", "MQPS", "marvel", ["youtube"], "active",
     "Spanish mirror of each What-If", MARVEL_SLOTS),
    ("crossover-clash", "Crossover Clash", "CC", "marvel", ["youtube"], "halted",
     "Halted Dec 23 for a format overhaul", None),
    ("nuvo-cuts", "Nuvo Cuts", "NUVO", "originals", ["youtube", "x"], "active", "Rebranded Dec 26; no slot rule yet",
     None),
    ("what-if-you", "What If You", "WIY", "originals", ["youtube"], "planned", "Planned: Mon, Wed, Fri at noon", None),
    ("streamer-clips", "Streamer Clips", "SC", "originals", ["youtube", "tiktok", "instagram"], "planned", "Planned",
     None),
    ("untold-files", "Untold Files", "UF", "originals", ["instagram", "x"], "active", "No confirmed schedule", None),
    ("stillwater-after-dark", "StillWaterAfterDark", "SWAD", "ambience", ["youtube"], "launching",
     "Slot rule unclear: channel.json says 2 Shorts a day, the README says Shorts point to the long videos", None),
    ("melodic", "Melodic Sessions", "MEL", "ambience", ["youtube"], "launching", "Launching (PR #37)", None),
    ("serene-serenity-sounds", "Serene Serenity Sounds", "SSS", "ambience", ["youtube"], "launching",
     "Launching (PR #38)", None),
    ("timeless-nocturne", "Timeless Nocturne", "TN", "ambience", ["youtube"], "paused", "Paused", None),
    ("synapse", "Synapse", "SYN", "ambience", ["youtube"], "paused", "Paused", None),
    ("mystic-retreat", "Mystic Retreat", "MR", "ambience", ["youtube"], "paused", "Paused", None),
    ("mythic-sanctums", "Mythic Sanctums", "MS", "ambience", ["youtube"], "planned", "On hold, not created yet", None),
    ("flipped-classics", "Flipped Classics", "FC", "ambience", ["youtube"], "terminated", "Terminated", None),
    ("history-after-dark", "History After Dark with Scarlett", "HAD", "history",
     ["youtube", "instagram", "tiktok", "x"], "paused", "Paused; evening slot proposed, not confirmed", None),
    ("dumbest-day-in-history", "Dumbest Day in History", "DDH", "history", ["youtube"], "planned", "Planned", None),
    ("unsolved-history", "Unsolved History", "UH", "history", ["youtube"], "planned", "Planned", None),
    ("miami-moms", "Miami Moms", "MM", "brands", ["instagram"], "onboarding", "Weekly events roundup planned", None),
]

GROUPS = [
    {"id": "marvel", "label": "Marvel"},
    {"id": "originals", "label": "Originals"},
    {"id": "ambience", "label": "Ambience and music"},
    {"id": "history", "label": "History"},
    {"id": "brands", "label": "Brands"},
]

# SAMPLE future entries: (day offset from Dec 27, slot HH:MM or None, channel, format, status, title, extra)
SAMPLE = [
    (0, "07:00", "comics-lane-truth", "short", "scheduled", "Secret Wars #7", {"ref": "clt-sw2015-part-7"}),
    (0, "17:00", "comics-lane-truth", "short", "planned", "Secret Wars #8", {"ref": "clt-sw2015-part-8"}),
    (0, None, "comics-lane-truth", "long", "planned", "Secret Wars (2015): Parts 1-5 in one sitting",
     {"note": "Sunday long-form compilation from the week plan"}),
    (0, "07:00", "multiverse-what-ifs", "short", "scheduled", "What If the Phoenix Unseated Doom?",
     {"ref": "mwi-sw2015-part-4"}),
    (0, "17:00", "multiverse-what-ifs", "short", "planned", "What If Molecule Man Switched Sides?",
     {"ref": "mwi-sw2015-part-5", "room": {"id": "room-2026-12-26-mwi-01", "score": "6 of 7",
                                           "runner_up": "What If the Thing Reached Doom?"}}),
    (0, "07:00", "multiverso-que-pasaria-si", "short", "scheduled", "¿Y si el Fénix derrocara a Doom?",
     {"note": "Mirror of What If the Phoenix Unseated Doom?"}),
    (0, "17:00", "multiverso-que-pasaria-si", "short", "planned", "¿Y si el Hombre Molécula cambiara de bando?",
     {"note": "Mirror of What If Molecule Man Switched Sides?"}),
    (1, "07:00", "comics-lane-truth", "short", "planned", "Secret Wars #9: Reed Takes the Power",
     {"ref": "clt-sw2015-part-9"}),
    (1, "07:00", "multiverse-what-ifs", "short", "planned", "What If the Maker Reached Doom First?",
     {"ref": "mwi-sw2015-part-6"}),
    (1, "17:00", "multiverse-what-ifs", "short", "held", "What If Maestro Merged With Destroyer?",
     {"ref": "mwi-sw2015-part-7", "reason": "Waiting for its Comics Lane Truth source (paired order)"}),
    (1, "07:00", "multiverso-que-pasaria-si", "short", "planned", "¿Y si el Hacedor llegara primero a Doom?",
     {"note": "Mirror of What If the Maker Reached Doom First?"}),
    (1, "17:00", "multiverso-que-pasaria-si", "short", "held", "¿Y si Maestro se fusionara con el Destructor?",
     {"reason": "Held with its English What-If (paired order)"}),
    (1, "12:00", "nuvo-cuts", "short", "planned", "Nuvo Cuts 2D test Short, arm A",
     {"note": "EVAL-003 test; no slot rule yet"}),
    (2, "07:00", "multiverse-what-ifs", "short", "planned", "What If the Thing Reached Doom?",
     {"ref": "mwi-sw2015-part-8"}),
]


def at(day: date, hhmm: str) -> datetime:
    h, m = (int(x) for x in hhmm.split(":"))
    return datetime.combine(day, time(h, m), tzinfo=ET)


def iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def fmt_of(upload: dict) -> str:
    if upload.get("format") == "Short":
        return "short"
    title = upload.get("title", "")
    if "24/7" in title or "LIVE" in title.upper().split():
        return "live"
    return "long"


def main(argv: list[str]) -> int:
    data = json.loads(open(argv[1], encoding="utf-8").read())
    channels = {c[0]: c for c in CHANNELS}
    uploads = [u for u in data["analytics"]["uploads"]
               if WINDOW_FROM <= datetime.fromisoformat(u["published_at_et"]).astimezone(ET).date() <= WINDOW_TO]
    entries: list[dict] = []
    by_day: dict[tuple[str, date], list[dict]] = {}
    for u in uploads:
        t = datetime.fromisoformat(u["published_at_et"]).astimezone(ET)
        by_day.setdefault((u["channel_slug"], t.date()), []).append({**u, "_t": t, "_f": fmt_of(u)})

    day = WINDOW_FROM
    while day <= WINDOW_TO:
        for slug, name, short, group, plats, status, note, slots in CHANNELS:
            todays = sorted(by_day.get((slug, day), []), key=lambda x: x["_t"])
            shorts = [u for u in todays if u["_f"] == "short"]
            longs = [u for u in todays if u["_f"] != "short"]
            counting = status == "active" and slots is not None and day >= date.fromisoformat(slots["from"])
            slot_times = slots["shorts"] if counting else []
            prev_short = None
            for i, u in enumerate(shorts):
                e = {"id": f"yt:{u['id']}", "channel": slug, "format": "short", "status": "published",
                     "at": iso(u["_t"]), "published_at": iso(u["_t"]), "title": u["title"], "video_id": u["id"],
                     "url": u["url"], "source": "youtube_public", "flags": []}
                if i < len(slot_times):
                    s = at(day, slot_times[i])
                    e["slot"] = f"short-{i + 1}"
                    e["slot_at"] = iso(s)
                    e["late_minutes"] = round((u["_t"] - s).total_seconds() / 60)
                    if abs(e["late_minutes"]) > OFF_SLOT_MIN:
                        e["flags"].append("off_slot")
                elif slot_times:
                    e["flags"].append("over_cap")
                if prev_short is not None and (u["_t"] - prev_short) < timedelta(hours=8):
                    e["flags"].append("gap_under_8h")
                prev_short = u["_t"]
                entries.append(e)
            for j, u in enumerate(longs):
                e = {"id": f"yt:{u['id']}", "channel": slug, "format": u["_f"], "status": "published",
                     "at": iso(u["_t"]), "published_at": iso(u["_t"]), "title": u["title"],
                     "video_id": u["id"], "url": u["url"], "source": "youtube_public",
                     "flags": ["live"] if u["_f"] == "live" else []}
                if j == 0 and counting and slots.get("long_per_day"):
                    e["slot"] = "long"  # the day's long-form slot has no set time
                entries.append(e)
            # slots with nothing published
            planned_here = [s for s in SAMPLE if WINDOW_FROM + timedelta(days=7 + s[0]) == day and s[2] == slug]
            for i in range(len(shorts), len(slot_times)):
                hhmm = slot_times[i]
                if any(s[1] == hhmm and s[3] == "short" for s in planned_here):
                    continue
                s_at = at(day, hhmm)
                day_end = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=ET)
                if NOW >= day_end + MISSED_GRACE:
                    st, flags = "missed", []
                elif NOW >= s_at:
                    st, flags = "open", ["not_out_yet"]
                else:
                    st, flags = "open", []
                entries.append({"id": f"slot:{slug}:{day.isoformat()}:short-{i + 1}", "channel": slug,
                                "format": "short", "status": st, "slot": f"short-{i + 1}", "at": iso(s_at), "slot_at": iso(s_at),
                                "source": "slot_rule", "flags": flags, **({"sample": True} if day > NOW.date() else {})})
            if counting and slots.get("long_per_day") and not longs:
                if not any(s[3] == "long" for s in planned_here):
                    day_end = datetime.combine(day + timedelta(days=1), time(0, 0), tzinfo=ET)
                    st = "missed" if NOW >= day_end + MISSED_GRACE else "open"
                    entries.append({"id": f"slot:{slug}:{day.isoformat()}:long-1", "channel": slug, "format": "long",
                                    "status": st, "slot": "long", "at": iso(at(day, "23:59")), "all_day": True,
                                    "source": "slot_rule", "flags": [],
                                    **({"sample": True} if day > NOW.date() else {})})
            for off, hhmm, ch, fmt, st, title, extra in planned_here:
                when = at(day, hhmm) if hhmm else at(day, "23:59")
                e = {"id": f"plan:{ch}:{day.isoformat()}:{fmt}-{hhmm or 'day'}", "channel": ch, "format": fmt,
                     "status": st, "at": iso(when), "title": title, "source": "release_plan", "flags": [],
                     "sample": True}
                if hhmm and slots and hhmm in slots.get("shorts", []):
                    e["slot"] = f"short-{slots['shorts'].index(hhmm) + 1}"
                    e["slot_at"] = iso(when)
                if fmt == "long" and slots and slots.get("long_per_day"):
                    e["slot"] = "long"
                if not hhmm:
                    e["all_day"] = True
                for k in ("ref", "note", "reason"):
                    if k in extra:
                        e[k] = extra[k]
                if "room" in extra:
                    e["room_session"] = extra["room"]
                entries.append(e)
        day += timedelta(days=1)

    entries.sort(key=lambda e: (e["at"], e["channel"], e["id"]))
    out = {
        "schema_version": "0.1.0-mockup",
        "generated_at": iso(NOW),
        "now_for_mockup": iso(NOW),
        "time_zone": "America/New_York",
        "window": {"from": WINDOW_FROM.isoformat(), "to": WINDOW_TO.isoformat()},
        "sources": [
            {"id": "youtube_public", "label": "YouTube public feed (docs/data.json)", "as_of": data["refreshed_iso"]},
            {"id": "slot_rule", "label": "Channel slot rules (channel.json cadence)"},
            {"id": "release_plan", "label": "Release plan (sample entries in this mock-up)"},
        ],
        "groups": GROUPS,
        "channels": [{"slug": s, "name": n, "short": sh, "group": g, "platforms": p, "status": st, "note": nt,
                      "slots": ({"shorts": sl["shorts"], "long_per_day": sl["long_per_day"], "from": sl["from"],
                                 "source": "channel.json cadence"} if sl else None)}
                     for s, n, sh, g, p, st, nt, sl in CHANNELS],
        "entries": entries,
    }
    json.dump(out, sys.stdout, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
