# Release calendar and writers' room: details for builders

Bot: Claude (marketiz session). Dec 27, 2026. This file holds the rules behind
[RELEASE_CALENDAR_AND_WRITERS_ROOM.md](RELEASE_CALENDAR_AND_WRITERS_ROOM.md):
- the calendar's inputs, contract and builder rules;
- the screen;
- the writers' room rubric, protocol, record and runner;
- the review log.

Where the two files disagree, the short design wins and this file gets fixed.

## A. Calendar data

### A1. Inputs

| Input | Owner | Used for |
|---|---|---|
| `docs/data.json` `analytics.uploads[]` | the refresh bot | Every public upload: id, channel slug, format, `duration_s`, title, URL, `published_at_et` (with its offset) |
| `docs/data.json` `refreshed_iso` | the refresh bot | **as_of**, the builder's "now" |
| `channels/*/channel.json` `cadence` | Grok | The slot rule in force today (`short_slots_et`, `long_form_per_day_min`, `min_hours_between_shorts`) |
| `docs/calendar_config.json` (new) | the Lead, by PR | What no other file holds: theme group, short code, slug aliases, the platforms and whether each is tracked, status with its date and source, and dated slot periods |
| `docs/marvel_paired_pipeline.json` | Grok | Ledger ids, titles, statuses and paired order. Undated parts become "Next in line" |
| Studio scheduled uploads | the console or Marketiz, private | Scheduled rows with titles and times. **Never in this repo.** Needs Gabriel's yes (question 3) |

`calendar_config.json` notes:
- It is the calendar's single source for status and slot periods. `channel.json` seeds the current period.
- `validate` warns when the current period disagrees with `channel.json`, or a status disagrees with `data.json`. It
  only warns, so Grok's own edits never fail CI.
- Each slot period is `{from, to?, short_slots_local[], long_per_day, min_gap_hours, reason}`. Past days keep the clock
  they were counted against.
- Groups are themes (Marvel, Originals, Ambience and music, History, Brands), never Google accounts.
  `docs/ACCOUNT_GROUPINGS.md` is never read.
- Aliases map other slugs onto the channel key. For example, `comic-panel-recaps` (the channel folder) maps to
  `comics-lane-truth` (the `data.json` slug). `validate` fails on any upload slug it can't resolve.

### A2. Contract: `docs/calendar.json`

**Schema.** The schema is `schemas/calendar.schema.json`, and fixtures live in `tests/fixtures/calendar/`.

**Versions.** `schema_version` uses semver:
- a new optional field is a minor version;
- a renamed or removed field is a major version.

**Readers.**
- Readers ignore fields they don't know and refuse a major version they don't know.
- Each reader's CI checks its parser against the fixtures at a pinned content-studio commit, using the schema's sha256.
  A copy can't drift silently, which the hand-copied `console_feed.py` schema already did.
- When a second app uses the shared TypeScript types, they move to Cidadel.

**Top level:**
- `schema_version`, and `as_of` (UTC, ending in Z);
- `time_zone`: `America/New_York`;
- `window` (`{from, to}`, Eastern dates) and `sources[]` (`{id, label, as_of}`);
- `groups[]` and `channels[]`:
  - `key`, `code`, `name`, `group`, `status`, `status_note`;
  - `platforms[{platform, tracked: public_feed|api|none}]`;
  - `slot_rule` or null;
- `entries[]` and `next_in_line[]` (`{channel, ref, title, ledger_status}`).

**Entry fields:**

| Field | Meaning |
|---|---|
| `id` | `yt:<video id>` once public, `slot:<channel>:<date>:<slot>`, or `plan:<ref>` |
| `channel`, `format` | The format is `short`, `long` or `live` |
| `status` | `published`, `scheduled`, `planned`, `held`, `late`, `missed`, `open` or `taken_down` |
| `day` | The Eastern date the entry belongs to |
| `at` | UTC time: when it went public, is set for, or the slot time |
| `all_day` | True for the day's long-form slot, which has no set time |
| `slot`, `slot_at` | `short-1`, `short-2`, `long` or null, and the slot's UTC time |
| `offset_minutes` | Minutes from the slot; positive is late, negative is early |
| `title`, `title_public` | The public file sets the title to null when `title_public` is false |
| `video_id`, `url` | Only once the video is public |
| `fp` | The first 16 hex characters of sha256(video id), for joining private rows without exposing them |
| `source` | `youtube_public`, `slot_rule`, `ledger`, `active_work` (dated plans listed on the public dashboard) or `youtube_studio` (private readers only) |
| `flags[]` | `gap_under_8h` (with `gap_hours`), `over_cap`, `before_counting`, `time_unknown` |
| `approval` | `{state: awaiting\|approved\|held\|not_needed\|unknown, by, at}` or null |
| `reason`, `note`, `ref` | The hold reason, a free note, and the ledger id |
| `room_session` | `{id, points, score_10, runner_up}`. The public file drops `runner_up` until release |

**What the console and Marketiz plans need, taken into 1.0.0.** Both plans are written (console 0ba70ac, Marketiz
432e955). No file has been published yet, so their asks go into the first version instead of a later minor one:
- **Versions:** `schema_version` starts at `1.0.0`. Its first number is always the major, with no `0.x` exception. The
  mock-up's `0.2.0-mockup` is not a contract version.
- **Platform and format:**
  - each entry may carry `platform` (`youtube`, `instagram`, `tiktok`, `x`);
  - `format` also allows `post`, for anything that isn't a video.
- **Time zone:**
  - `time_zone` may be any IANA zone, with `day` and `window` in that zone. content-studio's own file stays
    `America/New_York`.
  - An optional `time_zone_source` (`workspace` or `default`) lets a screen say the zone was assumed.
- **Open strings:** `source` and `id` are open strings.
  - The values above are content-studio's own. Readers show a source they don't know as it is.
  - Marketiz adds `marketiz`, `by_hand` and `youtube_api`, and `mk:` ids.
- **Extra fields:** the schema accepts fields it doesn't list, so Marketiz's `workspace_id`, `content_item_id`,
  `post_id` and `unavailable` fit. content-studio's own builder test checks that its file writes only the fields
  above.
- **Channel id:** each channel may carry `youtube_channel_id`, the public channel id that `data.json` `channels[].id`
  already holds. The console links its private YouTube Studio read by this id alone. A connection to a channel that
  isn't on the roster shows nothing.
- **Session index:** `docs/writers_room/index.json` lists the room's sessions (id, lane, date, targets, pick card id,
  released video id).
- **Size:** the builder fails if `calendar.json` passes 400 KiB. The console refuses a file over 512 KiB.

Wording rule: no screen says a video "will go public" or "auto-publishes". On main, Gabriel approves every video.
- A scheduled row reads "waiting for your OK" until an approval is recorded.
- A test fails if "auto" or "goes public" appears on an entry with no recorded approval.

### A3. Builder rules (`scripts/release_calendar.py validate|build`)

**Now and time:**
- **Now is an input.** `as_of` is `data.json` `refreshed_iso`, so the same inputs always give the same output. Screens
  never use the device clock to decide Late or Missed. They show "checked <as_of>".
- **All arithmetic is in UTC,** and only the display is in Eastern time, so the night the clocks change is right. A
  test covers Mar 14, 2027.

**Format:**
- **Format** is `short` when `format` is `Short`.
- An upload is `live` when `duration_s` is null, or the title has 🔴, 24/7 or the word LIVE.
- Live restarts of the same title within 24 hours fold into one row ("restarted 2:12 PM").
- A live stream never fills the long-form slot.

**Counting:**
- **Counting starts** on the period's `from` date (Dec 22 for the three Marvel channels). Uploads before then carry
  `before_counting`, and no slot is counted.
- Halted, paused, planned, launching and terminated channels have no slots, so they never show a miss.
- StillWaterAfterDark stays without slots until its rule is settled: `channel.json` says 2 Shorts a day, but the
  README says its Shorts only point to the long videos.

**Matching Shorts to slots,** for each channel and Eastern day:
1. Choose the assignment that fills the most slots, then has the smallest total distance from them. A day has a
   handful of Shorts at most, so every assignment is tried.
2. Shorts left over get `over_cap`.
3. The day ends at midnight Eastern. A Short at 1:22 AM counts toward that new day, 5 h 38 min early for 7:00 AM, and
   not toward yesterday's empty 5:00 PM slot. This is a choice, written down so tests can pin it.

**Long-form:** the day's first long-form upload fills the `long` slot. The row reads "Counted as the day's long-form".

**Slot status:**
- **Late:** a slot whose time has passed, with nothing in it, while the day is not over.
- **Missed:** the same, once the Eastern day has ended plus 6 hours.
- **Open:** a future slot with nothing planned.

**Flags:**
- **Off slot:** shown only as words ("3 h 18 min late", "5 h 38 min early") when more than 30 minutes off. There is no
  warning chip, because most rows are off slot under either clock.
- **Too soon:** `gap_under_8h` is measured against the channel's previous Short across days, not only within one day.

**Uploads with no time:** shown as "Out, time unknown" on the day they were first seen. They never let that day's
slot count as Missed, and `validate` reports them.

**Taken down:** a list of ids that were public and are not any more. Listing them exposes nothing new. A watch-page
check in the refresh can supply it later, in its own PR.

**Joining a private scheduled row to its public upload,** in this order:
1. fingerprint (`fp`);
2. the ledger id, using the ledger's `youtube_id`;
3. the slot key (channel, date and slot).

Rules for the join:
- One entry per slot key, and one per video.
- A published upload absorbs its scheduled row ("was scheduled for 7:00 AM").
- A scheduled row whose slot has passed with no upload becomes Missed ("was scheduled, never went public"), or Held if
  a hold exists.

`validate` fails on duplicates. Tests cover:
- published in the same slot;
- published on another day;
- a changed title;
- never published.

**Ledger checks.** `validate` warns when the channel already has an upload titled "(Part N)" but the ledger still has
no `youtube_id` for that part. Today that covers Multiverse What Ifs parts 1 and 2: "(Part 1)" went out Dec 22 as a
long-form, and "(Part 2)" Dec 23 as a Short, while the ledger, updated Dec 26, says "held, What-If missing".

**Coverage.** Every channel lists its platforms and whether each is tracked. The screen says "not tracked yet"
instead of showing an empty row. Today 8 of the 20 channels have a public YouTube feed, and no Instagram, TikTok or X
account is read.

### A4. Freshness

`calendar.json` should be rebuilt after each observability refresh, which runs about 4 times a day.
- Pushes from the refresh carry `[skip ci]`, so the rebuild has to be its own small workflow triggered by
  `workflow_run` of `refresh-observability`.
- It commits on its own, so it needs Grok's agreement and Gabriel's yes.
- Until then, `calendar.json` is rebuilt in PRs and the page shows how old it is.

### A5. The clock comparison (Dec 22-26, from the mock-up's generator)

| Clock | Short slots | Missed | Filled more than 30 min off |
|---|---|---|---|
| 7:00 AM / 5:00 PM (`channel.json` on main) | 30 | 6 | 19 of 24 |
| 12:10 PM / 8:10 PM (handbook, PR #40) | 30 | 6 | 22 of 24 |

Long-form: 4 days with none, on either clock.

## B. The screen

**Layout:**
- **Phone (720 px and under):**
  - The header is static: title, Today and Filter.
  - The Filter sheet holds Show (Everything, Needs attention, Upcoming, Released), the group, single channels and
    Public view.
  - The summary is one scrolling line of four chips.
  - Rows are two lines, with a third only for something that is off.
  - Earlier days fold into one box.
  - Open slots fold into one line per day, with a Show button.
- **Computer:**
  - The header is sticky.
  - The agenda or a week grid of 7 days, starting 2 days before today; ‹ and › move a week.
  - The default is Week on a computer with a mouse, and Agenda on touch.
  - Late or early shows as "+3h" or "−6h" on the cell.
- **Needs attention** shows missed, late, held, waiting for Gabriel's OK, more than 30 minutes from the slot, too soon
  and over the cap.

**Accessibility:**
- Each status is a word plus its own icon shape, never colour alone.
- Group colours are gone, because they clashed with the status colours.
- Light-theme greens pass the WCAG AA contrast level (Published text `#0f7542` on `#e3f5ea`).
- Each row is a real button inside a list item.
- Focus returns to the control that was used after a re-render, and to the opener when a sheet closes.
- While a sheet is open, the page behind it is inert and doesn't scroll. Escape closes the sheet.
- Every tap target is at least 44 px on touch.

**House rules,** as for the storylines page (PR #41):
- no external `<script src>`;
- no HTML-string insertion and no `eval`;
- every text node set with `textContent`;
- one link from `index.html`.

**The mock-up:**
- The first drafts of this PR carried a mock-up page with sample data in `docs/mockups/` (the page, its template and
  its generator `make_sample_calendar.py`). It was taken out on Dec 28, once the real page was built in #49; it is
  in this branch's history at commit `9bc20cb`.
- It was checked in headless Chromium at 320, 390 and 1360 px, light and dark, through the filter, detail, Needs
  attention, Earlier, week and public-view states: no console errors, no sideways scroll, and no touch target under
  44 px on the phone.

## C. Writers' room

### C1. The 7-Point Scorecard as yes or no

Grok's seven points (handbook Phase 1), each with a yes test:

| # | Point | Yes when |
|---|---|---|
| 1 | Trend & Timing Heat | A dated public source from the last 14 days shows the subject is hot now (news, a trailer, a release, a chart), or the channel's own age-matched views on the subject beat its baseline. No dated source means no. |
| 2 | 2-Second Scroll-Stop Hook | The first line names a household character and the conflict, in about 5 words. |
| 3 | One-Breath Simplicity | The premise fits one sentence of 20 words or fewer, with one premise, one build and one payoff, and no third faction. |
| 4 | Visible Escalation / Counter | The stakes rise in a way you can see: a counter, a timer, or a bigger threat each beat. Provisional in round 1, and checked again at the lock. |
| 5 | Mute Test Visual Motion | The story reads with the sound off, because the card names the picture for each beat. Provisional in round 1, and checked again at the lock. |
| 6 | Twist & Rewatch Loop | A named twist changes what the opening meant, so the last line loops back to the first. |
| 7 | Natural Comment Bait | It ends on a call viewers will argue about: who wins, or whether it was right. |

**Score:** the yes count × 10 ÷ 7.
- 7 of 7 is 10, and 6 of 7 is 8.6, which passes Grok's 8+ line.
- 5 of 7 is 7.1, which earns one retry on the failed points.
- 4 of 7 or fewer is 5.7 or less, and the card is dropped.

**Required points:**
- Point 1 everywhere.
- Point 2 on Multiverse What Ifs and Nuvo Cuts.
- A failed required point means a retry, whatever the total.
- Comics Lane Truth keeps its own checklist (`channels/comic-panel-recaps/STYLE_GUIDE.md`, with points 1 and 2
  required) for the angle in round 2.

**On screen:** "8.6 out of 10 (6 of 7)".

**Calibration:** after 20 videos, rank-correlate each point and the total with the 72-hour result. Use every scored
card, not only the ones that were made.

**A proposed rule change:** yes or no per point, instead of a free 1-10 grade, keeps Grok's line but changes how it is
reached. It is Grok's question 4.

### C2. Round 1, per lane per day

- **Who:** Hook, Lore, Trend (the Lead) and the Critic.
- **Lanes:** What-If (Multiverse What Ifs), and Nuvo Cuts once its slots exist.
- **One session covers all the lane's open slots or ledger parts,** and each card names its channel. That brings back
  the handbook's Phase 1 output of an "assigned channel".

**Steps:**

| Step | Who | Turns | Limit per turn |
|---|---|---|---|
| Packet | runner, no model | 0 | Built from files: slots or ledger parts, channel rules, the last 30 titles and premises, bank cards, pass lines, and dated trend sources (each SEEN, MEASURED or INFERENCE) |
| Pitch | Hook, Lore, Trend | 3 | 2 cards each, in the storyline bank's card format, about 120 words a card, blind |
| Challenge | each writer | 3 | Attacks the two strongest rival cards and builds on one, in 80 words or fewer per card |
| Defend | each writer | 3 | Revises, defends or withdraws each own card |
| Score | Critic | 1 (+1 retry) | One scorecard per card, as in C1 |
| Pick | Critic | 1 | A pick per slot, a runner-up, and one-line dissents (part of the same turn) |

**Paired What-If rule:**
- Round 1 runs per ledger part.
- The ledger's `what_if_premise` is the incumbent card that rival pitches must beat.
- Parts in `held_missing_what_if` come first.
- Every card must name `source_clt_episode` equal to the target part.
- Before scoring, the runner checks the bank's card rules without a model: the source episode, a `canon_beat_id` from
  that issue, and the title rules.

**No card passes after the retry:**
- The slot stays Open with the note "room: no pass".
- The Lead is told.
- There is no third debate.

### C3. Round 2, per picked card

| Step | Who | Turns |
|---|---|---|
| Draft | Lore & Stakes, under `personas/script-and-story.md` | 1 |
| Table read | Hook (hook, gags, closer), Trend (title, thumbnail, description), the channel bot (voice and rules) | 3 |
| Revise | the drafter: take or refuse each note, with a reason | 1 |
| Rebuttal | each writer with a refused note, or with notes that clash (tagged hook-vs-lore, trend-vs-lore and so on), replies once in 2 lines | 0-2 |
| Lock | the Critic rules on each clash, then the lock checks below | 1 |

**Comics Lane Truth's short form:** a Lore canon check, then the channel bot, then the Critic's lock (3 turns).

**Lock checks.** These cover only what Station 1 owns, and are run by `writers_room.py lock-check`. `validate_beats.py`
stays where it is, in Phases 3 and 4.
- The `schemas/beats.schema.json` shape, with 1 to 3 sentences per beat and a unique planned `tts_audio` path.
- Comic beats have a page plus a panel or region. Clip beats have a planned `clip_path` or source and a
  `visual_subject`.
- **The room never sets `frames_verified` or `sync_qa_verified`.** Visuals sets them after looking at the frames in
  Phase 3. Today `validate_beats.py` fails any clip beat without `frames_verified: true`
  (`scripts/beat_sync.py:396`), so running it at the lock would fail every honest What-If script.
- The title is within the channel's `max_title_chars` (40), and there are no hashtags in the title. The description
  has 3 to 5 hashtags. The rules come from each `channel.json`'s metadata, and `check_hashtags` in
  `scripts/preflight_check.py` is reused for the hashtag count.
- **Reading pace** is new code. It fails above 210 words per minute at the planned voice speed. EVAL-001 v1 was
  rejected at 225 WPM, and v2 passed at 174 (`docs/evals.json`).
- The locks load per channel from `channel.json` and the channel persona, never from one global list. A household
  name in the first 2 seconds and Doom's last word apply to the What-If channels only. Comics Lane Truth forbids a
  Doom closer.

**Failure at the cap:**
- Multiverse What Ifs or Nuvo Cuts: the runner-up gets one round 2.
- Comics Lane Truth: the part shows Held with "script lock failed" and goes to the Lead. The issue is never skipped.

### C4. Budget (a busy day)

| Part | Turns |
|---|---|
| Round 1: What-If lane and Nuvo lane, 11 each | 22 |
| Round 2: 3 What-If and 2 Nuvo scripts at about 8 each | 40 (70 if every script needs a second pass) |
| Comics Lane Truth: 3 issues at 3 each | 9 |
| **Total** | **about 71 (worst case about 101)** |

For comparison:
- The handbook's seat counts give about 100 turns a day today, an estimate because no turn log exists.
- The pipeline review's batch plan gives about 15, with no debate.

The runner records turns and tokens per session, and a session stops at its token cap.

### C5. The record

The schema is `schemas/writers_room_session.schema.json`. A record holds:
- the session id, lane, date and targets (channel and slot, or ledger part);
- the seats, each with its persona slug, version and who played it;
- the packet's sources;
- the turns (number, seat, kind, card refs, text);
- the cards (id, author, channel, scorecard, outcome);
- the pick, runner-up and dissents;
- the lock checks and passes used;
- tokens, and the released video id.

**Public (stripped) until release:**
- turn kinds and seats, card ids, yes or no per point with no proof text, scores, the pick's card id, dissent count,
  and lock pass or fail.
- The packet carries public numbers only: views, likes, comments and publish times. No Studio-only figures.
- `check_privacy.py`'s per-video Studio key check extends to `docs/writers_room/`.

**Full after release:** the text, proofs and script go in once the picked video is public. Pitches that were killed
stay out unless Gabriel says otherwise.

Each session also writes `writers_room/<id>.md`, a short readable summary of the stripped record.

### C6. Persona files

- **Location:** at the top level, as `personas/<slug>.md` with `lane: writers-room`, so `scripts/load_persona.py`
  (which doesn't search subfolders) can load them:
  - `hook-and-comedy-writer`;
  - `lore-and-stakes-writer`;
  - `retention-critic`;
  - `trend-and-audience-writer`.
- **Tests:** the room PR updates `tests/test_load_persona.py`'s `EXPECTED_SLUGS`, its versions and the allowed lanes,
  plus the `personas/README.md` catalog. `REQUIRED_PHRASES` pin the locks: 8+/10, the 2-pass cap, and 1 premise /
  1 build / 1 payoff.
- **Conflicts:** coordinate with PR #34, which edits the same test.

### C7. The runner

`scripts/writers_room.py` uses only the standard library:
- `packet` builds the packet;
- `next` prints the next seat's prompt from its persona, the packet and a digest of the turns so far;
- `add` checks and records a reply;
- `import` files a session that was held freely in the chat as one validated record;
- `lock-check` runs the C3 checks;
- `validate` checks a record against the schema;
- `render` writes the summary;
- `export` writes the pick to the calendar, and proposes the ledger update as a PR the Lead merges.

**Who drives it:** the Content Creation Lead chairs and drives it in Grok's setup. It posts each prompt to the named
seat in the Writers' Room chat and commits one stripped record per session, one PR a day or a daily `[skip ci]`
commit, as Grok chooses. Claude sessions and Marketiz drive the same commands.

**Order of PRs:** the room PR follows PR #40 (seats, scorecard, gates; mirrors handbook commit 407cf18) and PR #41
(the card format and `storylines.py`). If Grok changes #40, the room PR follows. Duplicate warnings come from the
bank's title warning until the pipeline review's duplicate check lands.

**First run:**
- **What:** a dry run of round 1 for Multiverse What Ifs part 1 (`mwi-sw2015-part-1`, held with the What-If missing).
- **Packet:** from `storylines.py ideas --channel multiverse-what-ifs`.
- **Driver:** a Claude session playing the seats through the runner, labelled as a dry run that doesn't feed a real
  slot.
- **Measured:** turns, tokens and time.
- **Public:** only the stripped record. It is judged by Grok and Gabriel, not by views.

## D. Review log (Dec 27)

Five independent reviewers checked the first draft and the mock-up, each through one lens:
- the room against Grok's pipeline;
- calendar data;
- phone layout;
- rules, privacy and plans;
- completeness.

**Applied:**
- **The room:**
  - The lock checks only Station 1's fields and never sets `frames_verified`.
  - The paired What-If rule, and the room's privacy (a stripped record until release).
  - Persona files at the top level.
  - A rebuttal step, so round 2 is a debate.
  - Lane-day sessions and a budget table.
  - The yes-or-no rubric mapped onto 8+/10.
  - A named chair and driver.
  - Trend evidence labels and failure paths.
  - A seat table showing no new bot.
  - Explicit targets until the calendar has a queue.
  - Lock checks named as new or reused code.
  - Per-channel locks, a Nuvo row, and the order of PRs.
- **Calendar data:**
  - No hand-kept queue: Studio stays the schedule of record and is read privately.
  - The fingerprint join, and as_of as the builder's now.
  - Nearest-slot matching, and one source for status and slot periods, with aliases.
  - Coverage per platform, a Taken down status, live detection, and uploads with no time.
  - Late and Open as separate words.
  - Off slot shown as words, not a warning chip.
  - The gap measured across days, and time arithmetic in UTC.
  - The mock-up rebuilt from the branch.
- **The phone layout:**
  - A static header and a Filter sheet, with a single-choice Show.
  - Two-line rows, and a week around today.
  - Consistent count words, and long-form and before-counting wording.
  - No group colours, and fixed modal sheets.
  - Light-theme contrast, 44 px touch targets, and summary tiles that follow the filter.
- **Rules, privacy and plans:**
  - An approval field, and no auto-publish wording.
  - The console plan rewritten to read keyless public files on the box.
  - Room-record privacy, and Studio's queue as the read source.
  - One contract with a version rule, in UTC.
  - Marketiz seats as lane-step personas (R7), with no sixth tab.
  - The rubric listed as a proposed rule change, groups as themes, the console plan path, and a handoff note for Grok.
- **Completeness:**
  - The future half reads where Grok's schedule lives.
  - Titles private by default, and "think 20" handled with coverage.
  - The mock-up filled and openable, and a short design up front.
  - The cost stated plainly, and no new bot.
  - Plans written before the PR.
  - A named first run, the freshness path, and schema drift guarded by hash.

**Changed from the reviewers' wording:**
- **"Merge Challenge and Defend into one reply"** was not taken. Gabriel asked for writers who talk to each other, so
  both turns stay, with word limits and lane-day batching instead.
- **"A release day ending at 06:00"** was not taken. The calendar's days are calendar days. A 1:22 AM Short shows on
  the day it went out, and the choice is written down in A3.
- **"The queue file as an opt-in event log"** is left for Grok (question 1 for Grok), not built.
