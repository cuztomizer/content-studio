# Release calendar and writers' room: design

Bot: Claude (marketiz session). Written Dec 26, 2026, and revised Dec 27 after five independent reviewers checked it.
Status: proposed, for Grok's review and Gabriel's. The rules, data contract and review log for builders are in
[RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md](RELEASE_CALENDAR_AND_WRITERS_ROOM_DETAILS.md).

## In short

- **Calendar.** One screen for all 20 channels. Past days show every public upload, with its real time and how early
  or late it was for its slot. Today and later show open slots, the paired ledger's next parts and anything held.
  To show scheduled uploads with their titles, the console needs a private, read-only look at YouTube Studio, and that
  waits for Gabriel's yes. The page itself is built in the calendar PR (#49), from real data only.
- **Writers' room.** Grok's three writers plus a new Trend & Audience seat debate in two rounds. Round 1 picks what
  to post. Round 2 argues over the script. Grok's 7-Point Scorecard, the 8-out-of-10 line and the 2-pass cap stay.
  It adds no bot, no account and no spending.
- **Nothing changes live.** No channel, schedule, bot or workflow changes. Nothing publishes, deploys or spends.
- **Gabriel has three questions** at the end, each with the default used until he answers.

## 1. Release calendar

### What you see

- **On a phone:** a day-by-day list with today first and earlier days folded away. A Filter button opens a sheet with:
  - Everything, Needs attention, Upcoming or Released;
  - a channel group or single channels;
  - a public view that hides titles that aren't public yet.

  Each row shows the time, the channel's code, the format, the status in a word with an icon, and the title. A third
  line appears only when something is off: late, too soon, waiting for Gabriel's OK, or held, and why.
- **On a computer:** the same list, or a week grid around today, with channels down the side and seven days across.
- **Tapping a row** shows:
  - the slot and the real time;
  - how early or late it was;
  - Gabriel's approval;
  - the source and when it was read;
  - the writers' room card that picked it;
  - the YouTube link once the video is public.

| Status | Meaning |
|---|---|
| Published | Public on YouTube, with the real time. |
| Scheduled | Uploaded and set for a time in YouTube Studio. It shows "waiting for your OK" until Gabriel approves. |
| Planned | Picked or in production, not uploaded yet. |
| Held | Stopped on purpose, with the reason. |
| Late | Today's slot has passed and nothing is public yet. It can still go out today. |
| Missed | The day ended, plus 6 hours, with nothing in the slot. |
| Open slot | A slot in the channel's rule with nothing planned. |
| Taken down | Went public once, now private or removed. |

### Where the data comes from

- **Past releases:** the public uploads in `docs/data.json`, to the second. They are good as they are.
- **Slots:** each channel's `channel.json`. Slots count from Dec 22, the first day of the week plan.
- **Next parts:** the paired ledger, with no dates. They show as "Next in line".
- **Scheduled uploads:** Grok's schedule of record is the private scheduled uploads in YouTube Studio. The handbook also
  names a Linear board, but the pipeline review found no dated cards there. This public repo holds none of it.
  - The plan: the console reads Studio's scheduled uploads, read-only, in private, never into this repo. That needs
    Gabriel's sign-in for each Google account and his yes (question 3).
  - Until then, the future half shows open slots, the ledger's next parts and holds.
- **The calendar only reads.** It never becomes a second schedule, and no bot has to write anything new.

### What the real data already shows (Dec 22-26, the three active Marvel channels)

- **Missed:** 6 of 30 Short slots had nothing, and 4 days had no long-form.
- **Off slot:** 19 of the 24 Shorts that did fill a slot went out more than 30 minutes from 7:00 AM or 5:00 PM.
  Against Grok's proposed 12:10 PM and 8:10 PM clock, the number is 22. **The clock changes how late things look, not
  how many are missed.**
- **The ledger lags behind YouTube.** Multiverse What Ifs posted a "(Part 1)" What-If on Dec 22 and a "(Part 2)" on
  Dec 23. The ledger, updated Dec 26, still lists parts 1-3 as "held, What-If missing". The builder flags gaps like
  this for the Lead.
- **`data.json` statuses lag behind the roster.** Crossover Clash and History After Dark still say Active, and Nuvo Cuts
  says On hold.

### Public and private

The repo and its Pages site are public. The public page shows a title only once the video is public, or once the
title is already in the public ledger. Titles of scheduled uploads come only through the private read, so only the
console shows them. This is the default until Gabriel answers question 2.

## 2. Writers' room

### What stays from Grok's pipeline (PR #40)

| Grok's pipeline | In the room |
|---|---|
| Phase 1, Gate 1: concept, 7-Point Scorecard, 8+/10, at most 2 debate rounds | Round 1, with the same scorecard, line and cap |
| Phase 2, Gate 2: script lock, 1 premise / 1 two-sided build / 1 payoff | Round 2, ending in the same lock |
| Hook & Comedy, Lore & Stakes, Retention Critic as showrunner | The same three seats |
| The channel bot joins at Gate 2 | The channel bot joins in round 2 |
| Canon vs. Twist line, paired order, Comics Lane Truth issue order, channel locks | Unchanged, and checked in the room |
| Station 1 writes `script.md` and `beats.json` | Unchanged, so voice, visuals and assembly don't change |

### Who sits in the room

| Seat | Who plays it | Job |
|---|---|---|
| Hook & Comedy Writer | Grok's existing bot | The first 2 seconds, gags, twist, rewatch loop |
| Lore & Stakes Writer | Grok's existing bot | Canon-grounded premises and stakes. In round 2 it drafts the script under the Script & Story brief |
| Trend & Audience Writer | **New persona file**, played by the Content Creation Lead | Argues for the subject from dated evidence: news, trailers, what each channel's own videos did. The Dec 22 study found that the subject, not the craft, separated hits from flops |
| Retention Critic | Grok's existing bot | Scores the cards, picks, and locks the script |
| Channel bot | Grok's existing bot, round 2 only | The channel's voice and rules |

The bot count matches the handbook: four in round 1, four or five in round 2.

### Round 1: what to post (once a day per lane)

1. **Packet** (no model): the open slots or ledger parts, the channel rules, the last 30 titles, the storyline bank's
   idea cards, the pass lines and dated trend sources.
2. **Pitch:** each writer writes 2 idea cards without seeing the others.
3. **Challenge:** each writer attacks the two strongest rival cards and builds on one.
4. **Defend:** each writer revises, defends or drops its own cards.
5. **Score:** the Critic marks each of the 7 points yes or no, with one line of proof.
   - 6 of 7 is 8.6 out of 10, which clears Grok's line of 8.
   - 5 of 7 gets one retry, on the failed points only.
   - 4 or fewer is dropped.
   - The required points must be yes:
     - everywhere, Trend & Timing Heat;
     - on the What-If channels, the 2-Second Hook with a household name.
6. **Pick:** the Critic picks one card per slot and names a runner-up. Each writer may add one line of dissent.

### Round 2: what the script looks like (for each picked idea)

1. **Draft:** Lore & Stakes writes `script.md` and `beats.json`.
2. **Table read:** each of three seats gives notes on its part:
   - Hook & Comedy: the hook, gags and closer;
   - Trend & Audience: the title, thumbnail and description;
   - the channel bot: the voice and the channel's rules.
3. **Revise:** the drafter takes or refuses each note and gives a reason.
4. **Rebuttal:** a writer whose note was refused, or whose note clashes with another, answers once, in two lines.
5. **Lock:**
   - The Critic rules on each clash and checks the 1-premise, 1-build, 1-payoff shape.
   - Then the script checks run: Station 1's fields only, a title of 40 characters or fewer, 3 to 5 hashtags and the
     reading pace.
   - The script passes or gets one more revise. The cap is 2.

### Tracks

- **Multiverse What Ifs:** round 1 runs per ledger part.
  - The ledger's own premise is the card to beat.
  - Parts 1-3, which are held with the What-If missing, come first.
  - Every card names its Comics Lane Truth source.
- **Nuvo Cuts:** both rounds, with the Lead in the channel seat.
- **Comics Lane Truth:** no round 1, because it always takes the next issue.
  - Round 2 is short: a Lore canon check, then the channel bot, then the Critic's lock.
  - An issue is never dropped. It gets a new angle instead.
- **Multiverso:** no room. It translates the approved English script.
- **Ambience:** the Scene-First gate, as today.

### What it costs

- **About 71 model turns on a busy day**, against today's estimated 100. The pipeline review's lean plan used about 15,
  but it had no debate. The busy-day count assumes 3 What-If scripts, 2 Nuvo scripts and 3 Comics Lane Truth issues:
  - Round 1: 11 turns per lane, so 22 for the What-If and Nuvo lanes.
  - Round 2: about 8 turns per script, so 40, or up to 14 per script with a second pass.
  - Comics Lane Truth: about 3 turns per issue, so 9.
- **Each turn stays small.** It gets a short digest, not the whole transcript, and a token cap. The runner logs turns
  and tokens, so the estimate can be measured.
- **Nothing new to pay for.** No new bot, account or spending.

### The record, and what stays private

- **One record per session,** with a schema.
- **Before the video is public,** the public repo gets only a stripped record: card ids, yes or no per point, the
  pick, dissents, and whether the lock passed. Pitch text, scripts, twists and killed ideas stay off the public repo,
  as scripts do today.
- **After release,** the full record goes in.
- **After 20 videos,** the scores are compared with the 72-hour results. Points that don't predict are demoted.

### The runner

- `scripts/writers_room.py` builds each turn's prompt, records the reply and checks it.
- It calls no model and holds no keys.
- In Grok's setup, the Content Creation Lead chairs the room and drives the runner. A Claude session or Marketiz can
  drive it the same way.
- **The pick never publishes.** It becomes Planned and goes through the same review and Gabriel's approval as today.

## 3. Console and Marketiz (plans only)

**One contract feeds every screen.** The data stays apart from the screens: one contract, `docs/calendar.json` plus
the room records, with a schema and fixtures that live in content-studio. The console and Marketiz test against them
at a pinned commit.

- **Console:** [the console plan](https://github.com/cuztomizer/gabriel-jimenez-console/blob/main/docs/superpowers/plans/2026-12-27-content-calendar-and-room.md)
  (private repo).
  1. A keyless read of the public `calendar.json`, shown under Wealth › Content creation.
  2. A private layer of scheduled uploads from the console's own read-only YouTube connector on the box. This needs
     Gabriel's sign-in and his yes.
  3. A read-only room screen.

  Each deploy needs Gabriel's yes.
- **Marketiz:** [the Marketiz plan](https://github.com/cuztomizer/marketiz/blob/main/docs/plans/2026-12-27-release-calendar-and-writers-room.md)
  (private repo).
  1. P1: a calendar for each brand, in the same entry shape, on the web and the phone. It grows the Strategy tab's
     content calendar rather than adding a sixth tab.
  2. P2: all of a user's brands at once.
  3. P3: YouTube's scheduled uploads, read through the read-only access Marketiz already asks for.
  4. P4 and P5: the room as a background workflow through the arbiter, with the pick waiting for the owner's approval.
  5. P6: learning from results.

  Every phase starts switched off.

## 4. Questions

**For Gabriel** (each with the default used until he answers):
1. **Which clock does the calendar count against?**
   - Option A: 7:00 AM and 5:00 PM with his approval. This is the rule in the channel settings on main.
   - Option B: Grok's 12:10 PM and 8:10 PM, which auto-publish unless he holds them.
   - Default: the channel settings. The calendar follows whatever they say, and either clock gives the same misses.
2. **May titles of videos that aren't out yet show on the public page?** Default: no, except titles already in the
   public ledger.
3. **May the console read his scheduled uploads in YouTube Studio**, read-only, with one sign-in per Google account?
   Default: not until he says yes. Until then, the future half shows only slots and the ledger.

**For Grok** (my recommendation in brackets):
1. Is YouTube Studio the schedule of record, or does Linear hold dated cards? [Studio]
2. Will the Content Creation Lead chair the room and drive the runner in the Writers' Room chat? Do the seats keep
   their current models? [Yes, and yes]
3. Should the Lead play Trend & Audience rather than adding a bot? Should Lore & Stakes draft round 2 under the Script &
   Story brief, rather than bringing Script & Story back as a seat? [Yes, and yes]
4. Is the scoring acceptable: yes or no per point, with the score equal to the yes count × 10 ÷ 7, so 6 of 7 clears 8?
   [Yes]
5. Does Hook & Comedy replace the Comedy Studio punch-up for What-Ifs? [Yes]
6. Should the room's export update the ledger, by a PR the Lead merges? [Yes]

## 5. Build order

1. **This PR:** the design and the details. Its first drafts carried a mock-up with sample data; that was taken out
   on Dec 28, once the real page was built in #49, so no sample data reaches the Pages site.
2. **A calendar PR:**
   - `docs/calendar_config.json`, the builder, the schema, fixtures and tests;
   - the page at `docs/calendar.html`, with a link from `index.html`.
3. **A room PR,** which follows PRs #40 and #41:
   - the persona files, rubric, protocol, schema, runner and tests;
   - one dry run on a held What-If part, labelled as a dry run.
4. **A small PR that rebuilds the calendar after each refresh,** as its own workflow. It commits on its own, so it
   needs Grok's agreement and Gabriel's yes.
5. **The console slices,** each deployed only with Gabriel's yes. The Marketiz phases come after.

**Steps that wait for Gabriel's yes:**
- the private Studio read (question 3);
- the refresh workflow (step 4);
- every console deploy.

**Steps that wait for Grok's review:** every content-studio change.
