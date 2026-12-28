#!/usr/bin/env python3
"""Checks for the release calendar page on the observability site (docs/calendar.html).

These are static checks of the page's house rules: what it loads, what it may never do, and the names it reads
from docs/calendar.json. How the page looks and behaves is checked in a browser, by hand, when it changes.
Rules: docs/RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md, section B.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
PAGE_PATH = REPO_ROOT / "docs" / "calendar.html"
DASHBOARD_PATH = REPO_ROOT / "docs" / "index.html"
FEED_PATH = REPO_ROOT / "docs" / "calendar.json"
SCHEMA_PATH = REPO_ROOT / "schemas" / "calendar.schema.json"

# Ways a page can turn text into markup or code. The page builds every node with textContent, so none of these
# may appear in its script. (Split so that code scanners don't mistake the list itself for a use.)
HTML_SINKS = (
    "inner" "HTML", "outer" "HTML", "insertAdjacent" "HTML", "document" ".write", "set" "HTML", "DOM" "Parser",
    "parseFrom" "String", "createContextual" "Fragment", "src" "doc", "new " "Function", "ev" "al(",
    "setTimeout(\"", "setTimeout('", "setInterval(\"", "setInterval('", "javascript" ":",
)
# Ways to reach the network other than the one fetch of calendar.json.
OTHER_LOADERS = ("XMLHttp" "Request", "WebSocket", "EventSource", "sendBeacon", "import(", "importScripts", "new Image")
# No screen says a video is going out by itself: Gabriel approves every video (DETAILS, A2).
RELEASE_PROMISES = ("will go public", "goes public", "go public", "auto-publish", "auto publish", "autopublish",
                    "automatically", "publishes itself")
# What only made sense in the mock-up.
MOCKUP_LEFTOVERS = ("mock-up", "mockup", "sample", "public view", "publicview", "__calendar_data__", "clock_compare",
                    "calendar-data")
AA = 4.5  # WCAG AA contrast for normal text


def css_rules(css: str) -> list[tuple[str | None, str, str]]:
    """Every rule as (media query or None, selector list, declarations)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    rules: list[tuple[str | None, str, str]] = []

    def walk(text: str, media: str | None) -> None:
        pos = 0
        while True:
            start = text.find("{", pos)
            if start == -1:
                return
            head = " ".join(text[pos:start].split())
            depth, end = 1, start + 1
            while depth:
                depth += {"{": 1, "}": -1}.get(text[end], 0)
                end += 1
            body = text[start + 1:end - 1]
            if head.startswith("@media"):
                walk(body, head)
            else:
                rules.append((media, head, body))
            pos = end

    walk(css, None)
    return rules


def luminance(colour: str) -> float:
    channels = [int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    light, dark = sorted((luminance(one), luminance(other)), reverse=True)
    return (light + 0.05) / (dark + 0.05)


class CalendarPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = PAGE_PATH.read_text(encoding="utf-8")
        cls.css = cls.html.split("<style>", 1)[1].split("</style>", 1)[0]
        cls.script = cls.html.split("<script>", 1)[1].split("</script>", 1)[0]
        cls.markup = cls.html.replace(cls.css, "").replace(cls.script, "")
        cls.rules = css_rules(cls.css)
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
        cls.feed = json.loads(FEED_PATH.read_text(encoding="utf-8"))

    # ---------------------------------------------------------------- helpers
    def variables(self, selector: str, media: str | None = None) -> dict[str, str]:
        found = [body for rule_media, head, body in self.rules
                 if head == selector and (rule_media or "") == (media or "")]
        self.assertEqual(len(found), 1, f"{selector} ({media})")
        return dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})\b", found[0]))

    def min_height(self, selector: str, media: str | None = None) -> int:
        best = 0
        for rule_media, head, body in self.rules:
            if selector not in [part.strip() for part in head.split(",")]:
                continue
            if media is not None and rule_media != media:
                continue
            match = re.search(r"min-height:\s*(\d+)px", body)
            if match:
                best = max(best, int(match.group(1)))
        return best

    def read_names(self, variable: str) -> set[str]:
        """The property names the script reads from a variable, such as e.status -> status."""
        return set(re.findall(r"(?<![\w$.])" + re.escape(variable) + r"\.([a-z_][a-z0-9_]*)", self.script))

    # ---------------------------------------------------------------- the document
    def test_page_is_a_full_document(self):
        self.assertTrue(self.html.startswith("<!doctype html>\n<html lang=\"en\">"))
        self.assertIn('<meta charset="utf-8">', self.html)
        self.assertRegex(self.html, r'<meta name="viewport" content="width=device-width, initial-scale=1[^"]*">')
        title = re.search(r"<title>([^<]+)</title>", self.html).group(1)
        self.assertLessEqual(len(title), 30, title)
        self.assertEqual(self.html.count("<h1>"), 1)
        self.assertTrue(self.html.rstrip().endswith("</html>"))

    def test_page_has_one_inline_script_and_loads_nothing_from_elsewhere(self):
        self.assertEqual(len(re.findall(r"<script\b", self.html)), 1)
        self.assertIsNone(re.search(r"<script[^>]+src=", self.html))
        self.assertIsNone(re.search(r"(?i)<(?:iframe|object|embed|img|video|audio|base)\b", self.html))
        self.assertIsNone(re.search(r"(?i)<link[^>]+rel=\"?stylesheet", self.html))
        self.assertNotIn("@import", self.css)
        self.assertNotIn("url(", self.css)
        # The only absolute address in the file is the SVG namespace, which is a name and is never fetched.
        self.assertEqual(set(re.findall(r"https?://[^\s\"')]+", self.html)), {"http://www.w3.org/2000/svg"})

    def test_page_never_reads_file_text_as_markup_or_code(self):
        for sink in HTML_SINKS:
            self.assertNotIn(sink, self.script, sink)
        # No inline handlers in the markup either, so nothing runs outside the one script.
        self.assertIsNone(re.search(r"<[^>]+\son[a-z]+\s*=", self.markup))
        # Text goes in through textContent. The one createTextNode call makes an empty node that is then filled
        # the same way.
        self.assertIn("textContent", self.script)
        self.assertEqual(self.script.count("createTextNode"), 1)
        self.assertIn('document.createTextNode(""); t.textContent = String(s);', self.script)

    def test_page_loads_only_calendar_json_by_a_relative_url(self):
        self.assertEqual(self.script.count("fetch("), 1)
        self.assertIn('fetch("calendar.json"', self.script)
        for loader in OTHER_LOADERS:
            self.assertNotIn(loader, self.script, loader)
        # The data is fetched, not pasted into the page.
        self.assertNotIn("application/json", self.html)

    def test_page_holds_no_rows_of_its_own(self):
        # Everything the page shows comes from the file: none of the file's videos, parts or channel ids is in
        # the page. (Ids only, so that a new title made of everyday words can never fail this.)
        for entry in self.feed["entries"]:
            for key in ("video_id", "fp"):
                if entry.get(key):
                    self.assertNotIn(entry[key], self.html, f"{entry['id']}: {key}")
        for part in self.feed["next_in_line"]:
            self.assertNotIn(part["ref"], self.html)
        for channel in self.feed["channels"]:
            if channel.get("youtube_channel_id"):
                self.assertNotIn(channel["youtube_channel_id"], self.html)
        self.assertNotIn("youtube_channel_id", self.html)
        for leftover in MOCKUP_LEFTOVERS:
            self.assertNotIn(leftover, self.html.lower(), leftover)

    # ---------------------------------------------------------------- the clock and the file's age
    def test_the_device_clock_only_says_how_old_the_file_is(self):
        # Late, Missed and Today come from the file's as_of. The device clock is read in one place, for the age.
        self.assertEqual(self.script.count("Date.now("), 1)
        self.assertIn("const AGE_MS = Date.now() - AS_OF.getTime();", self.script)
        self.assertNotIn("new Date()", self.script)
        self.assertNotIn("performance.now", self.script)
        self.assertIn("const AS_OF = new Date(DATA.as_of);", self.script)
        self.assertIn("const TODAY = fmtDay.format(AS_OF);", self.script)
        # No status is ever worked out on the page: the status words are only read from the file.
        self.assertIsNone(re.search(r"\.status\s*=[^=]", self.script))

    def test_page_says_when_it_was_checked_and_when_that_is_too_long_ago(self):
        self.assertIn("const STALE_AFTER_HOURS = 26;", self.script)
        self.assertIn("const STALE = AGE_MS > STALE_AFTER_HOURS * HOUR;", self.script)
        self.assertIn('"Checked " + stamp(AS_OF)', self.script)
        self.assertIn("Out of date. ", self.script)
        self.assertIn('"Last checked " + stamp(AS_OF)', self.script)
        # An old file's day is not called Today.
        self.assertIn('const NOW_WORD = STALE ? "Day checked" : "Today";', self.script)

    # ---------------------------------------------------------------- when the file can't be shown
    def test_page_shows_a_plain_message_when_the_file_cannot_be_used(self):
        self.assertIn("const SUPPORTED_MAJOR = 1;", self.script)
        self.assertIn("Number(v[1]) !== SUPPORTED_MAJOR", self.script)
        self.assertIn("The calendar can't be shown right now", self.script)
        for kind, words in (("load", "could not be loaded"), ("json", "is not valid JSON"),
                            ("shape", "is missing parts this page needs")):
            self.assertRegex(self.script, kind + r': "[^"]*' + re.escape(words))
            self.assertIn(f'fail("{kind}")' if kind != "shape" else 'kind: "shape"', self.script)
        self.assertIn("This page reads version ", self.script)
        self.assertIn("if (!res.ok) throw", self.script)
        self.assertIn("try { data = JSON.parse(text); } catch (err) { fail(\"json\"); return; }", self.script)
        # A reader ignores fields it doesn't know, so the page never checks for extra keys.
        self.assertNotIn("Object.keys(data)", self.script)

    # ---------------------------------------------------------------- the contract's names
    def test_page_reads_only_names_the_contract_has(self):
        defs = self.schema["$defs"]
        self.assertLessEqual(self.read_names("DATA"), set(self.schema["properties"]))
        entry_names = self.read_names("e") - {"_d"}  # _d is the page's own parsed copy of `at`
        self.assertLessEqual(entry_names, set(defs["entry"]["properties"]))
        # ...and it does read the fields the screen is built on.
        for name in ("id", "channel", "format", "status", "day", "at", "all_day", "slot", "slot_at", "offset_minutes",
                     "title", "title_public", "url", "source", "flags", "gap_hours", "approval", "reason", "note",
                     "ref", "room_session", "platform"):
            self.assertIn(name, entry_names)
        self.assertLessEqual(self.read_names("c"), set(defs["channel"]["properties"]))
        rule_names = set(re.findall(r"\bslot_rule\.([a-z_]+)", self.script))
        self.assertTrue(rule_names)
        self.assertLessEqual(rule_names, set(defs["slot_rule"]["properties"]))
        self.assertLessEqual(self.read_names("r"), set(defs["room_session"]["properties"]))
        for name in ("ledger_status", "next_in_line", "time_zone", "time_zone_source", "window", "sources", "groups"):
            self.assertIn(name, self.script)

    def test_every_status_is_a_word_and_its_own_icon_shape(self):
        statuses = self.schema["$defs"]["entry"]["properties"]["status"]["enum"]
        shapes = {}
        for status in statuses:
            match = re.search(status + r': \{ label: "([^"]+)", icon: "i-' + status + '"', self.script)
            self.assertIsNotNone(match, status)
            self.assertTrue(match.group(1).strip())
            symbol = re.search(r'<symbol id="i-' + status + r'"[^>]*>(.*?)</symbol>', self.html, flags=re.S)
            self.assertIsNotNone(symbol, status)
            shapes[status] = symbol.group(1)
        self.assertEqual(len(set(shapes.values())), len(statuses), "two statuses share one icon shape")
        # A status the page doesn't know is still a word and a shape.
        self.assertIn('<symbol id="i-other"', self.html)
        self.assertIn('icon: "i-other"', self.script)
        # Wherever a status is drawn, the icon and the word are drawn together.
        self.assertIn('el("span", { class: "pill " + statusClass(st) }, icon(statusOf(st).icon), statusOf(st).label)',
                      self.script)
        self.assertRegex(self.script, r'class: "mini " \+ statusClass\(e\.status\)[^\n]*\n\s*icon\(statusOf\(e\.status\)\.icon\)')
        self.assertIn('el("span", { class: "sr", text: statusOf(e.status).label })', self.script)

    def test_page_names_every_format_flag_and_approval_state(self):
        entry = self.schema["$defs"]["entry"]["properties"]
        for name in entry["format"]["enum"]:
            self.assertRegex(self.script, r"\b" + name + r': "[A-Z]')
        for flag in entry["flags"]["items"]["enum"]:
            self.assertIn(f'"{flag}"', self.script)
        for state in self.schema["$defs"]["approval"]["properties"]["state"]["enum"]:
            if state != "unknown":  # anything else reads "Not recorded"
                self.assertIn(f'"{state}"', self.script)

    def test_wording_never_promises_a_release(self):
        text = self.html.lower()
        for phrase in RELEASE_PROMISES:
            self.assertNotIn(phrase, text, phrase)
        self.assertIn("waiting for your OK", self.script)
        self.assertIn("Gabriel approves every video", self.script)

    # ---------------------------------------------------------------- what the screen keeps
    def test_page_has_the_parts_of_the_screen(self):
        for part in ('id="today-btn"', 'id="filter-btn"', 'id="summary"', 'id="agenda"', 'id="weekview"',
                     'id="v-agenda"', 'id="v-week"', 'id="sheet"', 'id="legend"', 'id="fresh"'):
            self.assertIn(part, self.html)
        # A single-choice Show, in this order.
        self.assertEqual(re.findall(r'^      (\w+): \{ label: "([^"]+)", m: ', self.script, flags=re.M),
                         [("all", "Everything"), ("attention", "Needs attention"), ("upcoming", "Upcoming"),
                          ("released", "Released")])
        for part in ('id: "next-in-line"', "Next in line, no date yet", 'id: "not-tracked"', "tracked yet",
                     '"data-key": "earlier"', '"data-key": "show:" + k', '"Earlier: "', "open slot",
                     'class: "week"', '"wk-prev"', '"wk-next"', "Counted as the day's long-form"):
            self.assertIn(part, self.script, part)
        # +3h and −6h on the week grid, from the file's offset.
        self.assertIn('(e.offset_minutes > 0 ? "+" : "−") + Math.round(Math.abs(e.offset_minutes) / 60) + "h"',
                      self.script)
        # The week starts two days before the checked day; a computer with a mouse opens on it.
        self.assertIn("weekStart: clampWeek(addDays(TODAY, -2))", self.script)
        self.assertIn('matchMedia("(min-width: 900px) and (pointer: fine)").matches ? "week" : "agenda"', self.script)
        # The phone header is static and the computer's is sticky.
        self.assertIn("@media (min-width: 721px) { header.top { position: sticky;", self.css)

    def test_the_writers_room_card_needs_a_room_session(self):
        self.assertEqual(self.script.count('"roomcard"'), 1)
        before = self.script.split('"roomcard"', 1)[0]
        self.assertTrue(before.rstrip().endswith('kids.push(el("div", { class:'))
        self.assertIn("if (e.room_session && e.room_session.id) {", before[-400:])

    def test_a_link_out_is_https_only_and_opens_safely(self):
        self.assertEqual(self.script.count('el("a",'), 1)
        self.assertIn(r'/^https:\/\//.test(e.url) && e.status === "published"', self.script)
        self.assertIn('target: "_blank", rel: "noopener noreferrer"', self.script)
        self.assertGreaterEqual(self.html.count('href="index.html"'), 1)

    # ---------------------------------------------------------------- access
    def test_rows_are_real_buttons_inside_list_items(self):
        self.assertIn('return el("li", null, el("button", { type: "button", class: "rowbtn"', self.script)
        # Only buttons and the one link take a click, and every button says it is a button.
        self.assertIsNone(re.search(r'el\("(?!button")[a-z0-9]+",\s*\{[^}]*\bonclick', self.script))
        made = re.findall(r'el\("button",\s*(\{ type: "button"|Object\.assign\(\{ type: "button" \})?', self.script)
        self.assertTrue(made)
        self.assertNotIn("", made)
        buttons = re.findall(r"<button\b[^>]*>", self.markup)
        self.assertTrue(buttons)
        for tag in buttons:
            self.assertIn('type="button"', tag)
        self.assertNotIn("tabindex", self.html)
        self.assertNotIn('role="button"', self.html)
        self.assertNotIn('role: "button"', self.script)

    def test_sheets_are_modal(self):
        self.assertRegex(self.markup, r'<aside class="sheet" id="sheet" role="dialog" aria-modal="true" '
                                      r'aria-labelledby="sheet-title" hidden>')
        self.assertIn('id: "sheet-title"', self.script)
        # The page behind is inert and doesn't scroll; the sheet and its scrim sit outside it.
        self.assertIn("page.inert = true;", self.script)
        self.assertIn("page.inert = false;", self.script)
        page = self.markup.split('<div id="page">', 1)[1]
        self.assertLess(page.index("</footer>"), page.index('id="scrim"'))
        self.assertLess(page.index("</footer>\n</div>"), page.index('id="sheet"'))
        self.assertIn('document.body.classList.add("locked");', self.script)
        self.assertIn('document.body.classList.remove("locked");', self.script)
        self.assertIn("body.locked { overflow: hidden; }", self.css)
        # Escape closes it, and focus goes back to the control that opened it.
        self.assertIn('if (ev.key === "Escape") closeSheet();', self.script)
        self.assertIn('lastOpener = opener ? opener.getAttribute("data-key") : null;', self.script)
        self.assertIn("if (back) back.focus();", self.script)
        # After a re-render, focus returns to the control that was used.
        self.assertIn("if (n) n.focus({ preventScroll: true });", self.script)

    def test_tap_targets_are_at_least_44_px_on_touch(self):
        for selector in (".rowbtn", ".radio button", ".chlist button", ".openrow button", ".active-filter button",
                         ".earlier > button", "footer.foot a", ".daybtn"):
            self.assertGreaterEqual(self.min_height(selector), 44, selector)
        touch = "@media (max-width: 720px), (pointer: coarse)"
        for selector in (".btn", ".chip", ".seg button", ".mini", ".daybtn", ".tile"):
            self.assertGreaterEqual(self.min_height(selector, touch), 44, selector)
        for selector in (".btn", ".chip", ".openrow button", ".active-filter button"):
            widths = [int(w) for media, head, body in self.rules if selector in [p.strip() for p in head.split(",")]
                      for w in re.findall(r"min-width:\s*(\d+)px", body)]
            self.assertTrue(widths and max(widths) >= 44, selector)

    def test_reduced_motion_is_respected(self):
        calm = [body for media, head, body in self.rules if media == "@media (prefers-reduced-motion: reduce)"]
        self.assertEqual(len(calm), 1)
        self.assertIn("transition: none !important", calm[0])
        self.assertIn("scroll-behavior: auto !important", calm[0])
        self.assertIn('const CALM = matchMedia("(prefers-reduced-motion: reduce)");', self.script)
        self.assertEqual(self.script.count('"smooth"'), self.script.count('behavior: CALM.matches ? "auto" : "smooth"'))

    def test_light_and_dark_themes_pass_aa_contrast(self):
        dark = self.variables(":root")
        light = self.variables(':root[data-theme="light"]')
        system_light = self.variables(':root:not([data-theme="dark"])', "@media (prefers-color-scheme: light)")
        self.assertEqual(light, system_light, "the two light themes drifted apart")
        self.assertEqual(set(dark), set(light))
        # DETAILS, section B: Published text #0f7542 on #e3f5ea in the light theme.
        self.assertEqual((light["ok"], light["ok-bg"]), ("#0f7542", "#e3f5ea"))
        pairs = [(name, name + "-bg") for name in ("ok", "sched", "plan", "hold", "late", "miss", "open")]
        pairs += [("text", "bg"), ("text", "panel"), ("text", "panel2"), ("muted", "bg"), ("muted", "panel"),
                  ("muted", "panel2"), ("link", "bg"), ("link", "panel"), ("accent-ink", "accent"), ("hold", "bg"),
                  ("hold", "panel"), ("miss", "panel")]
        for theme, colours in (("dark", dark), ("light", light)):
            for ink, paper in pairs:
                ratio = contrast(colours[ink], colours[paper])
                self.assertGreaterEqual(ratio, AA, f"{theme}: {ink} on {paper} is {ratio:.2f}")
        # Each status has its own class, and the theme follows the dashboard's saved choice or the device.
        for status in self.schema["$defs"]["entry"]["properties"]["status"]["enum"]:
            self.assertIn(f".s-{status}", self.css)
        self.assertIn('localStorage.getItem("cs-theme")', self.script)

    # ---------------------------------------------------------------- the rest of the site
    def test_dashboard_links_to_the_page_once(self):
        html = DASHBOARD_PATH.read_text(encoding="utf-8")
        self.assertEqual(html.count('href="calendar.html"'), 1)

    def test_feed_has_what_the_page_needs_to_draw(self):
        self.assertTrue(self.feed["schema_version"].startswith("1."))
        for key in ("as_of", "time_zone", "window", "sources", "groups", "channels", "entries", "next_in_line"):
            self.assertIn(key, self.feed)
        keys = {channel["key"] for channel in self.feed["channels"]}
        for entry in self.feed["entries"]:
            self.assertIn(entry["channel"], keys, entry["id"])
        for part in self.feed["next_in_line"]:
            self.assertIn(part["channel"], keys, part["ref"])
        sources = {source["id"] for source in self.feed["sources"]}
        self.assertLessEqual({entry["source"] for entry in self.feed["entries"]}, sources)


if __name__ == "__main__":
    unittest.main()
