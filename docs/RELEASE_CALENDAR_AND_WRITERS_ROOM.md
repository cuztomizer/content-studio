# Release calendar and writers' room: design

Bot: Claude (marketiz session). Written Dec 26, 2026. Status: proposed, for Grok's review and Gabriel's.

## What Gabriel asked for

- **One release calendar across all channels** (about 20): the channel, the video and the time. Past days show what
  went out and when. Today and later show what is scheduled. It reads the real data where it already lives.
- **A writers' room at the front of the pipeline:** several writers who talk to each other and debate, in two rounds.
  Round 1 decides what to post. Round 2, once an idea is picked, decides what the script looks like.
- **Where it goes:**
  - content-studio is the interim home.
  - Gabriel's console shows both first, for his own channels.
  - Marketiz offers both to its users later, on the web and the phone.
  - The data stays separate from the screens. For the console and Marketiz, this is a plan only.

Nothing here changes a channel, Grok's live schedule or the bots. Nothing publishes, deploys or spends money.

## 1. Release calendar

### What it shows

| Status | Meaning | Comes from |
|---|---|---|
| Published | Went public. Shows the real time, and how far it was from its slot. | The YouTube public feed in `docs/data.json` |
| Scheduled | Uploaded and set to go public at a set time. | The release plan (below) |
| Planned | Picked or in production, not uploaded yet. | The release plan, or the paired ledger |
| Held | Stopped by Gabriel or blocked at a gate. Carries the reason. | The release plan |
| Open | A slot in the channel's rule with nothing assigned to it. | The channel's slot rule |
| Missed | A past slot with no upload, counted 6 hours after the Eastern day ends. | The slot rule and the feed |

Any entry can also carry a flag:
- off slot: it went public more than 30 minutes from its slot;
- under 8 hours: it came less than 8 hours after the channel's previous Short;
- over the cap: it was more than the day's Shorts limit;
- live: it is a live stream.

### Where the data lives today

- **Past releases.** `docs/data.json` lists every public upload with its time to the second in Eastern time
  (`analytics.uploads[].published_at_et`). That is 107 uploads from Nov 20 to Dec 26, and it is good enough as it is.
- **Slot rules.** Five channels set `cadence.short_slots_et` to `["07:00","17:00"]` in their `channels/*/channel.json`.
- **Future releases.** No machine-readable schedule exists.
  - The handbook (PR #40) names the Linear board and the private scheduled uploads in YouTube Studio as the schedule
    of record.
  - In this repo the plan is prose: `weekly_schedule`, `routines` and `channels[].schedule` in `docs/data.json`.
  - The paired ledger lists parts in order, without dates.
- **Channels.** `docs/data.json` has 10. Counting the planned channel folders, PRs #37 and #38, and the handbook's
  roster, there are about 20.
- **Real times against both clocks.** From Dec 20 to Dec 26, 50 of 59 uploads went public away from both the
  7:00 AM/5:00 PM clock and the 12:10/8:10 PM clock. So the calendar shows the real time, and names the slot each
  upload was counted against.

### Design: three files, with the data apart from the screens

1. **`docs/release_plan.json`: the input, kept by hand by the Lead.** It has two parts.
   - `channels`: each channel's calendar status (active, launching, paused, halted, planned or terminated), its
     group, its slot rule, and the day its slots start counting. It is seeded from `channel.json` and the statuses in
     the channel READMEs.
   - `queue`: one line per upcoming video the bots have planned, scheduled or held. Each line has the channel, slot
     time, title and status, plus a ledger id or card key (never a link).
   - The queue is a copy the bots write after they act in Linear or YouTube Studio. It is not a second board, and the
     bots keep scheduling exactly as they do today. Until they write to it, the future shows open slots plus the
     ledger's next parts, undated.
2. **`scripts/release_calendar.py`: the builder.** Standard library only, with `validate` and `build`. It joins
   `docs/data.json`, the plan, the slot rules and the ledger into `docs/calendar.json`. The same inputs always give the
   same output, because no "now" is baked in.
3. **`docs/calendar.json`: the output.** It is the one contract every screen reads: the content-studio page, the
   console and, later, Marketiz. Its schema lives in `schemas/`.

**Rules the builder follows:**
- **Matching.** For each channel and Eastern day, the day's Shorts, in time order, fill the Shorts slots in order. A
  Short beyond the day's slots gets the over-the-cap flag.
- **Missed slots.** A slot counts as missed only once its Eastern day has ended and 6 more hours have passed, because
  the refresh runs about 4 times a day.
- **Channels without slots.** Halted, paused and planned channels have no slots, so they never show a miss.
- **Time zones.** Times are stored with their offset and shown in Eastern time, so the switch to daylight time on
  Mar 14, 2027 needs no change.

**Refresh.** The builder should run after each observability refresh. Adding it to `refresh-observability.yml`
changes a bot, so that comes as a separate small PR for Grok and Gabriel. Until then, `docs/calendar.json` is rebuilt
in PRs.

### The screen: `docs/calendar.html`

A new page next to the dashboard, with one link from `index.html`. It uses the same look as the dashboard and the
storylines page, and loads no outside scripts.

- **Phone (the default under 720 px): Agenda.**
  - Today comes first, under sticky day headers. Earlier days fold into "Earlier this week".
  - Each row shows the time, the channel's short name in text, the title, the format, and a status in words with an
    icon. Colour is never the only signal, because 20 channels can't each get a colour you can tell apart.
  - A strip of seven days on top, each with a count such as "4 of 6 out", jumps between days.
  - Channel groups appear as chips (All, Marvel, Ambience and music, History, Other), with a picker for single
    channels.
  - Rows are at least 44 px tall.
- **Computer: Week.** Channels are the rows and seven days are the columns. Each cell holds that day's slots and
  releases. Channels with nothing in the week fold into one line.
- **Tapping a row** shows:
  - the slot it was counted against;
  - when it went live, and how late;
  - the source, and when it was last read;
  - the video link once it is public;
  - the writers' room record that picked it.
- **A summary on top:** today's releases out of today's slots, the next release, and this week's misses and holds.

### Public or private (the default until Gabriel decides)

The repo and its Pages site are public. The calendar shows only what the repo already shows: channel names and
handles, public titles and links, and real publish times.

Upcoming titles follow current practice, since the approval queue and the ledger already list them. Ids and links of
videos that aren't public yet stay out until the video is public. No YouTube Studio numbers appear.

## 2. Writers' room

### What to keep from Grok's pipeline (PR #40)

- **The room's seats:** the Hook & Comedy Writer, the Lore & Stakes Writer, and the Retention Critic as showrunner.
- **The two gates:** Gate 1 (the concept) and Gate 2 (the script lock) are the two rounds Gabriel described.
  - Keep the 7-Point Scorecard and the 8+/10 line.
  - Keep the cap of 2 debate passes per round.
- **The script lock:** 1 premise, 1 two-sided build and 1 payoff.
  - Every What-If keeps its Canon vs. Twist line.
  - The channel locks stay: titles of 40 characters or fewer with no hashtags, 3 to 5 hashtags in the description,
    the story-specific closer with no call to subscribe, a household name in the first 2 seconds, and Doom's last
    word.
- **The paired order:** Comics Lane Truth, then the What-If, then the Multiverso dub.
- **Station 1's output:** `script.md` and `beats.json` in today's format, so voice, visuals and assembly don't change.

### What's new

**1. Seats: four writers plus the showrunner.**
- **Hook & Comedy Writer** (existing): the first 2 seconds, the gags, the twist and the rewatch loop.
- **Lore & Stakes Writer** (existing): canon-grounded premises, stakes, accuracy and citations.
- **Trend & Audience Writer** (new): argues from evidence.
  - What is in the news and the trailers now.
  - What each channel's own videos did at 72 hours against their pass lines.
  - Which repeats to avoid.
  - The Dec 22 study found that the subject, not the craft, separates the hits from the flops, so one seat argues for
    the subject.
- **Script & Story** (the existing Station 1 persona): drafts in round 2 and owns `beats.json`, the length and the
  citations.
- **The channel bot** joins in round 2, as the handbook already has it, for the channel's voice and rules.
- **The Retention Critic** runs the room, scores the cards and locks the script.
- Persona files for the room seats that have none go in `personas/writers-room/`.

**2. A fixed order of turns,** so the writers really answer each other and the room stays short.

Round 1, what to post. One session per channel per day covers that channel's open slots.

| Step | Who | What happens |
|---|---|---|
| 1. Packet | no model | Collects the open slots, the channel's rules, the last 30 titles and premises, the storyline bank's idea cards, the ledger's next parts, the pass lines and any duplicate warnings. |
| 2. Pitch | Hook, Lore, Trend | Each pitches 2 cards in the storyline bank's idea-card format, without seeing the others. |
| 3. Challenge | each writer | Reads every card, challenges the two strongest rival cards and builds on one. |
| 4. Defend | each writer | Answers the challenges to its own cards: revises, defends or withdraws each one. |
| 5. Score | Critic | Scores each card that survived on the 7 points, yes or no, each with a one-line proof. The topic points are required. 6 of 7 passes. 5 of 7 gets one more Defend and Score pass, on the failed points only. Below 5, the card is dropped. |
| 6. Pick | Critic | Picks one card per open slot and names the runner-up. Each writer may add a one-line dissent. |

Round 2, what the script looks like. One session per picked card.

| Step | Who | What happens |
|---|---|---|
| 1. Draft | Script & Story | Writes `script.md` and `beats.json` from the card. |
| 2. Table read | Hook, Lore, Trend, channel bot | Each gives line notes on its part: the hook and closer; the canon and stakes; the title, thumbnail and description; the channel's voice and rules. |
| 3. Revise | Script & Story | Takes or refuses each note, with a reason. |
| 4. Lock | Critic, then the validators | The Critic checks the lock, then `validate_beats.py`, the title and hashtag rules and the words-per-minute check run. The script passes or gets one more revise. The cap is 2. |

That comes to about 12 turns for round 1 and about 7 per script: roughly 26 turns for a channel's day with two Shorts.

**3. Tracks.**
- Comics Lane Truth skips round 1, because it always takes the next issue in the ledger. Round 2 still debates the
  angle, title, opening and canon.
- Multiverso has no room. It translates the approved English script.
- Ambience keeps its Scene-First gate.

**4. A record.**
- Each session is saved as one JSON file in `docs/writers_room/`, with a schema. It holds:
  - the seats and their persona versions;
  - the packet's sources;
  - every turn (who, what kind, and a short text);
  - every card with its scorecard;
  - the pick and any dissent;
  - the final script and its lock checks.
- No raw chat is kept. A short Markdown summary is generated from the file.
- This is the missing record the pipeline review asked for. After 20 videos, it lets us check whether the score
  predicts the 72-hour result.

**5. A runner that spends nothing.**
- `scripts/writers_room.py` builds each turn's prompt from the persona, the packet and the turns so far, then takes
  the reply, checks it and records it.
- It calls no model and holds no keys. Grok's bots, a Claude session, or later Marketiz can drive it.
- Its commands are `packet`, `next`, `add`, `validate`, `render` and `export`.

**6. The pick doesn't publish anything.** The room only proposes a card for a slot. The card shows on the calendar as
Planned and goes through the same review and approval as today.

## 3. The shared contract

`docs/calendar.json` and the room session files are the only things the screens read. Their schemas live in
content-studio for now. The console and Marketiz copy them as test fixtures and check that the copies still match,
the way `console_feed.py` already checks the console's content schema.

## 4. Console (plan only)

The plan lives in the console repo, at `docs/plans/2026-12-27-content-calendar-and-room.md`. In short:

- **Slice 0:** the existing content feed sends each video's exact publish time (`publishedAt`). The console already
  accepts that field, so this is a content-studio change only.
- **Slice 1:** a calendar feed with its own snapshot key and route, plus a Calendar screen under Content Studio. It
  shows the agenda on a phone and the week on a computer.
- **Slice 2:** a writers' room feed and a read-only room screen.
- **Needs Gabriel's yes:** letting the content token write the two new keys, which is a token-scope change. Each
  console deploy also needs his yes, after the data-lock steps.

## 5. Marketiz (plan only)

The plan lives in the marketiz repo, at `docs/plans/2026-12-27-release-calendar-and-writers-room.md`. In short:

- **P1:** a calendar per brand, built from Marketiz's own posts, content items and slots, past and future. It covers
  the web and a phone screen.
- **P2:** all brands at once.
- **P3:** YouTube uploads and scheduled videos, read with the `youtube.readonly` scope Marketiz already asks for.
- **P4:** the room's round 1 as a background workflow. Each turn is one model call through the arbiter, and the pick
  waits for the owner's approval.
- **P5:** round 2 seeds the YouTube lane's script step, which keeps its own validator and QA.
- **P6:** the room learns from results.
- **On the phone:**
  - The calendar is an agenda with a day strip, and the channel filter sits in a sheet.
  - The room reads like a conversation with a speaker on each bubble, and the pick opens a decision sheet.

## 6. Questions

**For Gabriel:**
1. Which clock does the calendar count against? Either 7:00 AM and 5:00 PM ET with your approval, or 12:10 and 8:10
   PM ET with auto-publish. This is the same question as in PR #40's review. Until you answer, the calendar uses 7:00
   and 5:00, the rule on main.
2. May upcoming titles show on the public page? The default is yes, as the approval queue and the ledger already
   show them. Links to private videos stay out until the video is public.

**For Grok:**
1. Will the bots write `docs/release_plan.json` after they plan, schedule or hold a video?
2. Where does the Writers' Room chat run, and which model runs each seat?
3. Does Hook & Comedy replace the Comedy Studio punch-up?

## 7. Build order

1. This design and the calendar mock-up (`docs/mockups/release-calendar.html`, sample data).
2. A calendar PR: the plan file, builder, schema, tests and page.
3. A room PR: the personas, protocol, schema, runner and tests, plus one real session as an example.
4. A small bot PR that runs the builder in the refresh workflow, for Grok and Gabriel.
5. The console slices, each deployed only with Gabriel's yes. The Marketiz phases come after.
