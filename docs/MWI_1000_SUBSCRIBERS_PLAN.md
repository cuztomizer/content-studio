# Multiverse What Ifs: the plan to 1,000 subscribers

Written Dec 27, 2026, about 1:30 AM ET, by Claude (arbiter side) for Gabriel and the Content Creation Lead.

- **Sources:** public YouTube pages read with `yt-dlp --no-cookies --skip-download` (metadata only) between 12:54 and 1:04 AM ET on Dec 27, and the 32 refreshes of [`docs/data.json`](data.json) from Dec 18 to 26. Nothing here comes from YouTube Studio. Claude's full review notes (strategy, pipeline and bots, reference material, scripts, takeover map) sit in a private research folder and use public numbers only.
- **Marks:** (guess) is a guess; (inferred) is Claude's own judgment.
- **Locks:** nothing in this file changes one of Gabriel's locks. Every change to a lock is listed in section 6 as **"Proposal: needs Gabriel's yes"**, with its evidence. Until Gabriel answers, the lock holds.

## The answer in short

1. **Where the channel is:** 443 public subscribers at 12:56 AM ET on Dec 27. 338 of them came between 9:23 AM on Dec 26 and that read, while one 18-second Short, "What If Chipmunks Entered Battleworld?!", went from 1,216 to 160,992 views. That Short holds 71% of the channel's lifetime views.
2. **At the pace before it, 1,000 arrives about Jun 8, 2027** (3.4 subscribers a day, Dec 22-26). Reaching it by Mar 31 takes 5.9 a day; by Jan 31, 15.9 a day.
3. **Subscribers come from breakouts, not from volume.** The burst lasted hours: per 1,000 new views the channel gained 8.3, 3.7, 1.4, then 0.04 subscribers across consecutive refreshes. Nothing saw it coming, and no follow-up shipped while it lasted.
4. **The plan:** see a breakout within hours, have a follow-up packet within 24 hours, give the breakout's viewers a next video, set a pass line before every upload, and time film-clip hybrids to dated film moments. All of this fits the current locks, and this pull request writes it into the channel's Runbook, Style Guide, pilot and `channel.json`.
5. **Target (inferred, for Gabriel to confirm):** 1,000 by Mar 31, 2027, with a checkpoint of 650 on Jan 31. Gabriel's goal has no date; these dates are Claude's. Jan 31 itself needs another hit the size of the chipmunk Short within about four weeks.
6. **Six proposals need Gabriel's yes** (section 6). The most urgent is P1: follow-ups that keep the chipmunk Short's own frame. Funny Doom What-Ifs are already allowed by Gabriel's Dec 25 lock ([README](../channels/multiverse-what-ifs/README.md), [Runbook step 1](../channels/multiverse-what-ifs/RUNBOOK.md)), so follow-ups inside the rules can start now. But the chipmunk Short also broke three standing rules: Doom's still mask, full-bleed 9:16, and YouTube Audio Library music only. About three quarters of the channel's subscribers arrived while it spread (inferred: about 99% of the new views in that window were this one Short).

## 1. The goal and the bars

- **Goal:** 1,000 subscribers on [@MultiverseWhatIfs](https://www.youtube.com/channel/UCRbYHjbJT5u35Bpfda4BSUA). YouTube shows the exact count below 1,000 and a rounded one above it, so the last stretch needs Gabriel's Studio count.
- **Partner Program bars** ([`STUDIO_STRATEGY.md:23`](STUDIO_STRATEGY.md)): 1,000 subscribers plus 4,000 public long-form watch hours in 12 months or 10M Shorts views in 90 days, until Jan 31, 2027. From Feb 1, 2027: 8,000 hours or 20M Shorts views.
- **The other bars are far off** (inferred). The channel's whole lifetime is 226,336 views across 37 listed uploads, and its 5 public long videos have 616 views. Neither the hours bar nor the Shorts-views bar is in reach in early 2027 without a run of hits. Subscribers come first because every route needs them.

## 2. Where the channel is now (public numbers)

### 2.1 Subscribers over time

| Read (ET) | Subscribers | What was happening |
|---|---:|---|
| Dec 18, 8:12 PM | 61 | 18 AI-animated Shorts and one long video |
| Dec 21, 11:58 PM | 90 | Avengers: Doomsday opening weekend; three film-clip hybrids beat the plateau |
| Dec 22, 3:14 PM | 92 | Strategy lock day |
| Dec 26, 9:23 AM | 105 | Chipmunk Short at 1,216 views (8 hours old) |
| Dec 26, 2:00 PM | 120 | Chipmunk Short 1,766 |
| Dec 26, 5:56 PM | 247 | Chipmunk Short 16,580 |
| Dec 26, 7:07 PM | 344 | Chipmunk Short 43,020 |
| Dec 26, 9:20 PM | 441 | Chipmunk Short 114,490 |
| Dec 27, 12:56 AM | 443 | Chipmunk Short 160,992; still about 2,350 views an hour |

### 2.2 The channel today

- **Uploads:** 37 listed (32 Shorts, 5 long videos). A sixth long video, the Dec 22 "Part 1", is now unlisted at 7 views.
- **Cadence:** Dec 22-26 the channel shipped 9 of 10 locked Shorts and 5 of 5 long videos. Only 1 of the 9 Shorts went out at a locked slot; the breakout went out at 1:22 AM. No data shows slot times matter.
- **Paired lane:** Comics Lane Truth Parts 1-3 are public, but their three paired What-Ifs are still `held_missing_what_if` ([`marvel_paired_pipeline.json:187, :204, :220`](marvel_paired_pipeline.json)). Of the 9 Shorts shipped Dec 22-26, 1 came from the ledger in order.
- **Pilot** ([pilot](../channels/multiverse-what-ifs/PILOT_2026-12_RANKINGS_AND_PAYOFFS.md), "Pass line"): the median of the 12 Shorts posted since Dec 19 that are at least 1.5 days old is 1,537, above the 1,500 line. Three Shorts are past 10,000 if the chipmunk Short counts as a pilot upload, two if only hybrids count. The median like rate of those same 12 Shorts is 20 per 1,000 against a line of 30. Today that reads "in between". This pull request fills the pilot log for Dec 19-26.
- **Spanish mirror:** Multiverso ¿Qué Pasaría Si? has 32 subscribers after 16 uploads. Its views never count for this channel.

## 3. What brings subscribers, by the evidence

| Period (ET) | Subscribers | New views | Per 1,000 views | Per day | Where the views came from |
|---|---:|---:|---:|---:|---|
| Launch to Dec 18 | +61 | 14,681 | 4.2 | 4.7 | AI-animated Shorts; includes a new channel's first followers |
| Dec 19 to Dec 21 | +26 | 32,709 | 0.8 | 11.8 | 93% film-clip hybrids in the opening weekend |
| Dec 22 to Dec 26, 9:23 AM | +15 | 15,403 | 1.0 | 3.4 | hybrids, AI, comic panels, long-form |
| Dec 26, 9:23 AM to 9:20 PM | +336 | 115,030 | 2.9 | 675 | 98.5% the chipmunk Short |
| Dec 26, 9:20 PM to Dec 27, 12:56 AM | +2 | 46,931 | 0.04 | 13 | 99% the chipmunk Short |

What this says (details and video-level numbers in [`WHAT_WORKS.md`](../channels/multiverse-what-ifs/WHAT_WORKS.md)):

1. **One breakout outweighed everything else.** The chipmunk window brought 338 subscribers; the 4.4 days before it brought 15.
2. **The window to win subscribers from a breakout is hours.** Conversion fell as the Short spread, likely to colder viewers (inferred). So follow-ups must be ready within a day, and the breakout's viewers need a next video to land on.
3. **Hybrids are good for views next to a film moment, weak for subscribers.** All 3 posted in the opening weekend beat the plateau; none of the 6 since passed 2,100. They converted 0.8 to 1.0 per 1,000.
4. **Narrated AI sitcoms sit near 1,000 views** (median 1,039, best 1,535, n = 20). The chipmunk loop is a different format: 18 s, no narration, a song, famous faces (inferred).
5. **Long-form reaches almost no one yet** (616 views across 5 public videos).
6. **Median-based lane rules can't see breakouts** (inferred). The pilot's "in between" rule moves slots to the format with the best median; a single hit barely moves a median. The goal depends on the tail, so the plan's lines count hits as well as medians.
7. **Public data can't show subscribers per video.** Every rate above is a period read of channel totals. A weekly private Studio export would settle it (step 5).

## 4. The plan, within the current locks

| # | Date | Step | Who | Pass line |
|---|---|---|---|---|
| 1 | From Dec 27 | **Breakout watch.** Any Short with 10,000 views in its first 24 hours or 5,000 at 48 hours is a breakout. Tell Gabriel the same day. ([Runbook step 9](../channels/multiverse-what-ifs/RUNBOOK.md); `breakout_watch` in [`channel.json`](../channels/multiverse-what-ifs/channel.json)) | Lead and channel bot; Claude can read the public counts | Every breakout reported to Gabriel within 2 hours of crossing the line (inferred target) |
| 2 | By Dec 28 | **Follow-up packet for the chipmunk Short:** 2 scripts in two versions: a funny Doom What-If inside the standing rules (Gabriel's Dec 25 lock; for example the 25-30 s deadpan loop recorded in PRs #35 and #37), and one that keeps the chipmunk's own frame (needs P1). Both carry the hits' shared traits. | Claude writes it; Gabriel picks | Packet with Gabriel by Dec 28; first follow-up public by Dec 29 (3 days after the chipmunk Short crossed the line, as Runbook step 9 and pilot rule 5 say), as soon as Gabriel approves |
| 3 | From the first follow-up | **Give a breakout's viewers a next video:** a pinned comment under the winner naming the follow-up (without the word "subscribe"), its related-video link, one Shorts series. Channel-page layout needs Gabriel's OK. | Channel bot, with Gabriel's approval as today | The next breakout keeps 2.1 or more subscribers per 1,000 views over its first 24 hours (period read) |
| 4 | By Dec 29 | **Clear the three held paired What-Ifs** (Secret Wars Parts 1-3), in the locked lane. | Claude can write the scripts from the storyline bank (PR #41) this week; Grok's line builds them | 3 scripts with Canon vs. Twist lines by Dec 29; each Short judged at 72 hours |
| 5 | From Dec 28 | **A pass line before every upload**, in the pilot log: stalled under 3,000 views at 72 hours, pass at 10,000 (the Multiverse What Ifs lines proposed in PR #41) until Gabriel sets others. | Channel bot; Claude fills reads | Every upload from Dec 28 has its line before it goes Public |
| 6 | Jan 3 | **First private Studio export:** subscribers gained per video, for every upload. It stays out of this public repo. | Gabriel (about 5 minutes a week) | A private table covering all uploads |
| 7 | From Dec 27 | **Hybrids on dated moments:** keep the pilot's dated list, and post a hybrid within 72 hours of each trailer, home release or casting moment ([Runbook step 10](../channels/multiverse-what-ifs/RUNBOOK.md); PR #43's release calendar once merged). | Lead | By Jan 31, one dated-moment hybrid at 10,000 at 72 hours |
| 8 | From Dec 27 | **Titles readable at a glance:** lead with a famous name or a premise, 40 characters or fewer, and run preflight on every upload ([Style Guide](../channels/multiverse-what-ifs/STYLE_GUIDE.md), Do's). Dropping "Part N" from stand-alone Shorts is Proposal P6; open PR #35 requires PART N on multi-part series. | Channel bot | Read inside each lane's numbers at the Jan 31 checkpoint |
| 9 | Jan 2 (guess) | **Pilot day-14 read** in `handoffs/to-arbiter/`, as the pilot asks. Day 0 isn't recorded; this guesses Dec 19. | Lead, or Claude | The read is filed |
| 10 | Jan 18 (guess) | **Pilot day-30 verdict** on its own lines. | Lead, Gabriel decides | Pass, in between or stop, with the numbers |
| 11 | Jan 31 | **Checkpoint.** | Claude reads, Gabriel decides | 650 or more subscribers: on pace for Mar 31. Under 560 means the plan added nothing over the base pace; revisit the mix with Gabriel (both lines inferred, from the Mar 31 target and the 3.4-a-day base pace) |
| 12 | Mar 31 (inferred) | **Goal.** | | 1,000 subscribers |

How the gap closes (inferred; the rates come from one hit each):
- Mar 31 needs about 236 subscribers on top of the base pace: about 113,000 breakout views at the chipmunk window's 2.1 per 1,000, or about 278,000 hybrid views at 0.85.
- Jan 31 needs about 438: about 210,000 breakout views, or about 515,000 hybrid views.
- Since Dec 5, 3 of the channel's 32 Shorts passed 10,000 and one passed 100,000. More tickets, fast follow-ups and a next video for each breakout's viewers are what raise the odds.

## 5. What stays the same

These locks hold, and the steps above work inside them:

- Gabriel's explicit OK in chat before anything goes Public; never auto-publish ([Runbook step 6](../channels/multiverse-what-ifs/RUNBOOK.md); `approval` in `channel.json`).
- 2 Shorts a day at 7:00 AM and 5:00 PM ET, 8 hours apart; at least 1 long-form a day ([`STUDIO_STRATEGY.md:20-21`](STUDIO_STRATEGY.md)).
- What-Ifs only, with a Canon vs. Twist line; paired What-Ifs never publish before their Comics Lane Truth source ([`STUDIO_STRATEGY.md:89-96, :115`](STUDIO_STRATEGY.md)). Funny Doom What-Ifs are allowed (Gabriel's Dec 25 lock: [README](../channels/multiverse-what-ifs/README.md) content mix, [Runbook step 1](../channels/multiverse-what-ifs/RUNBOOK.md), [Style Guide](../channels/multiverse-what-ifs/STYLE_GUIDE.md) line 7); the older Dec 22 pilot line against comedy slots is question 1.
- Doom central, with the win or the last cold word; zero Subscribe CTA; titles of 40 characters or fewer; 3 to 5 description hashtags; a household MCU name in the first 2 seconds.
- Doom's mask stays still; YouTube Audio Library music only; full-bleed 9:16 Shorts; the beat-sync gates and audible-audio QA.
- Multiverso mirrors the finished English video.
- Paid generation only per job Gabriel approves.

## 6. Proposals that change a lock

Each needs Gabriel's yes. Ranked by expected subscribers for the effort (inferred).

### P1. Follow-ups that keep a breakout's own frame

**Proposal: needs Gabriel's yes** for the parts listed under "What needs Gabriel's yes".

- **Already allowed, no new yes needed (inferred):** funny Doom What-Ifs, by Gabriel's Dec 25 lock ([README](../channels/multiverse-what-ifs/README.md) content mix; [Runbook step 1](../channels/multiverse-what-ifs/RUNBOOK.md): "...or a funny Doom What-If"; [Style Guide](../channels/multiverse-what-ifs/STYLE_GUIDE.md) line 7). Open PRs #35 (`RULES.md:127`) and #37 (`docs/STUDIO_LEARNINGS.md:62-75`) also record an approved 25-30 s deadpan MCU absurdity + rewatch-loop format for this channel: 0.0 s hook, about 75-80 words, one clean narrator, rule-of-three escalation, a seamless loop, zero CTA. So a two-week test of short absurd loops can start inside that format, with Gabriel's usual OK per video: for two weeks (Dec 27 to Jan 10), up to 1 a day, 3 by Dec 29 and 2 more by Jan 3, as one Shorts series that follows the chipmunk Short. Keep what every hit shared: famous MCU faces in the first second, a premise readable in one frame, an ending that lands on Doom. Vary one thing per episode.
- **What needs Gabriel's yes:** the parts of the chipmunk Short's frame that neither the Dec 25 lock nor the deadpan-loop format covers:
  - 18 s with no narrator, a song carrying it (the recorded format is 25-30 s with one narrator);
  - an unmasked, Downey-faced Doom ([Style Guide](../channels/multiverse-what-ifs/STYLE_GUIDE.md) line 18: "metal mask and green hood, mask never cracked");
  - letterbox bars ([`personas/multiverse-what-ifs.md:33`](../personas/multiverse-what-ifs.md); pilot, "What-If vs Doctor Doom": full-bleed 9:16);
  - a song from outside the YouTube Audio Library ([Style Guide](../channels/multiverse-what-ifs/STYLE_GUIDE.md) line 29; pilot rule 6). Whether to use a song again is the first variable.
- **Evidence:** the chipmunk Short made about 338 subscribers (2.1 per 1,000 views), against 0.8 to 1.0 for hybrids. 34 recent Doom comedy Shorts elsewhere have a median of 201,756 views at a median length of 11.5 s, 11 of them from channels under 5,000 subscribers; search favours winners, so that is a hit's level, not an expectation ([`references/comedy/README.md:9`](../references/comedy/README.md)). The pilot's own rule asks to follow a winner within 3 days (pilot, "The mix" rule 5). One hit is not a pattern; it is a reason to test now, while viewers remember it.
- **Locks it changes:** Doom's still mask, full-bleed 9:16 with no letterbox, and Audio Library music only, for these follow-ups. Not the comedy or pairing rules: Gabriel's newer Dec 25 lock already allows funny Doom What-Ifs, and the older Dec 22 pilot line against comedy slots is question 1 (section 9).
- **Test and pass line, judged Jan 6** (72 hours after the fifth): pass if at least 2 of the 5 reach 10,000 views at 72 hours and the channel has 600 or more subscribers. Stop if all 5 are under 3,000 at 72 hours.
- **Cost:** AI video per Short. The tool and cost behind the chipmunk Short aren't recorded in this repo (guess: an AI music-video generator). Paid generation needs Gabriel's yes per job.

### P2. Pairing becomes optional for flagship Shorts

**Proposal: needs Gabriel's yes.**

- **What:** Multiverse What Ifs ideas ship when they're ready. A paired What-If still never publishes before its source; an unpaired What-If no longer waits for one. Funny Doom What-Ifs already need no pair under the Dec 25 Runbook's "or" (inferred; the channel persona's "every video spins ... off Comics Lane Truth canon" reads the other way, which is part of question 1). P2 extends that to every flagship What-If.
- **Evidence:** 3 of the 9 ledger pairs are held. 1 of the 9 Shorts shipped Dec 22-26 came from the ledger. Comics Lane Truth has 15 subscribers. The biggest subscriber event came from outside the ledger. Tying the one channel near 1,000 to the pace of a channel at 15 slows it (inferred).
- **Lock it changes:** [`STUDIO_STRATEGY.md:41, :115`](STUDIO_STRATEGY.md); the channel persona's spin-off rule.
- **Pass line, weekly:** 14 flagship Shorts a week, none held for pairing.

### P3. Less long-form on this channel until 1,000 subscribers

**Proposal: needs Gabriel's yes.**

- **What, option A (recommended, inferred):** at most one long video a week on Multiverse What Ifs until 1,000 subscribers, titled as a claim with two famous names, first answer by 2:30. The freed time goes to Shorts and follow-ups.
- **Option B (smaller):** keep 1 a day here, and pause long-form on Comics Lane Truth and Multiverso for two weeks.
- **Evidence:** 616 views across the 5 public long videos. The only Multiverse What Ifs long video past 7 days had 93 views; the four younger ones have 15 to 276 so far (inferred: on track to stall under PR #41's 300-views-at-7-days line). Long videos on the other channels weren't checked. Each costs about nine Shorts of script work (inferred from Claude's Dec 22 views strategy). Watch hours are Studio-only, so Gabriel's Studio numbers would settle how much the long videos move the hours bar.
- **Lock it changes:** [`STUDIO_STRATEGY.md:20, :23`](STUDIO_STRATEGY.md); `cadence` and `approval` in `channel.json`. `tests/test_studio_strategy.py` asserts 1 long-form a day for every active channel, so a yes also needs that test changed. Open PR #35 also locks a long-form series roadmap for this channel (`RULES.md:128-129`: a 3-part Doctor Doom Origin series and mega-cut first); option A would slow it.
- **Pass line:** each long video at 7 days: 1,000 views. Jan 31: one has passed, or long-form pauses here until 1,000 subscribers.

### P4. Point the Spanish work at the flagship

**Proposal: needs Gabriel's yes.**

- **What:** mirror only the Shorts that beat the flagship's 72-hour median, as the pilot said before the Dec 22 lock. And check whether this channel can carry Spanish audio tracks on its own videos, so Spanish views count here (guess: whether that is offered depends on the channel).
- **Evidence:** Multiverso has 32 subscribers after 16 uploads, and its views never count for this channel. Mirrors of ordinary Shorts match the English views (0.7 to 1.2 times); mirrors of hits draw 10 to 41%.
- **Lock it changes:** Multiverso's strict mirror and its own daily cadence ([`STUDIO_STRATEGY.md:13, :20-21, :42`](STUDIO_STRATEGY.md)).
- **Pass line:** Jan 31: Multiverso at 100 or more subscribers, or it pauses.

### P5. Drop the likes line from the pilot's pass line

**Proposal: needs Gabriel's yes.**

- **What:** pass = median of 1,500 or more and at least three Shorts at 10,000 or more. Likes become a side note.
- **Evidence:** the three hits ran 12.6 to 16.5 likes per 1,000 views; the AI sitcoms about 42. The likes line rewards the formats that reach the fewest people. PR #41 also says never to grade on like rate.
- **Lock it changes:** the pilot's pass line, set before upload 1; the call is Gabriel's (pilot, "Pass line").

### P6. No "Part N" in stand-alone Short titles

**Proposal: needs Gabriel's yes.**

- **What:** Shorts on this channel lead with a famous name or a premise readable at a glance, not "(Part 1)" or "(Part 2)". Long-form series keep their part numbers.
- **Evidence (thin, n = 2 own Shorts):** The Maker "(Part 1)" (2,012 views) and Thanos "(Part 2)" (1,283) sat at the plateau. Outside, 26 issue-numbered uploads have a median of 240 views ([`references/comics/README.md:192`](../references/comics/README.md)). Two Shorts make this a test, not a rule (inferred).
- **Conflict with an open PR:** PR #35 says "Multi-part series show PART N on thumbnails and titles" (`RULES.md:100`) and enforces it in `check_multipart` (`scripts/pre_publish_check.py:585-609`). It also locks a 3-part Doctor Doom Origin long-form series (`RULES.md:128-129`). P6 keeps PART N for long-form series. If both are accepted, a numbered Short series without PART N in its titles fails #35's gate, so either #35 gets a Shorts exception or Shorts stop being made as numbered parts.
- **Pass line:** read at the Jan 31 checkpoint, inside each lane's numbers.

## 7. What Claude can do at each step, and what moving it takes

| Step | What Claude can do now | What moving it to Claude takes |
|---|---|---|
| Breakout watch | Read `docs/data.json` and public pages, and flag a breakout. Reads from one machine get throttled (HTTP 429). | The refresh alarm as a scripts PR for Grok's review ($0, no yes). |
| Follow-up packets and the held paired What-Ifs | Write `script.md`, `beats.json`, titles, description and thumbnail concept in this repo's formats. On Dec 26 Claude built a 100-second What-If that passed every gate here except the music-source rule. | Nothing to write. Gabriel's yes for each paid generation job and each video, as today. |
| Pinned comments, related-video links, channel page | Draft them. | They need a Studio sign-in. The channel bot does them with Gabriel's approval. |
| Pass lines and the pilot log | Fill reads from public data (this PR did Dec 19-26). | A script that writes the 72-hour verdicts (scripts PR, no yes). |
| Studio export | Nothing; Studio-only. | Gabriel's weekly export, or a YouTube Analytics sign-in by Gabriel (new access to private data, so Gabriel's yes). |
| Checkpoint reads (Jan 6, Jan 31, Mar 31) | Yes, from public counts. | Nothing. |
| Publishing | No. | Gabriel's sign-in and going-live yes; for Marketiz, the green-light gate first. |

The safe way to move more content work to Claude is a two-week shadow lane on this channel: Claude writes picks and scripts beside the Writers' Room, Grok's bots keep building and publishing, and the two are compared against the pass lines. Grok's bots keep running throughout.

## 8. Recommended next changes (not in this pull request)

Scripts and data, as PRs for Grok's review:
1. **Breakout alarm in the refresh job.** Compare each upload under 72 hours old with the channel's median at the same age; write a `breakouts` block to `docs/data.json` and an alert field to the console feed. Read the thresholds from `breakout_watch` in `channel.json`. Run the refresh at an odd minute so a spike shows within about an hour.
2. **Keep an append-only view history** with fixed-age reads (2 h, 24 h, 72 h, 7 d), as PR #41's measures describe, so the pilot log fills itself.
3. **Mark stale numbers.** The Dec 27, 2:20 AM UTC refresh failed 39 of 107 page reads with HTTP 429 and kept the old numbers unmarked. Store a read time per video, read new uploads from the channel feed first, and back off on 429. Fix the like-count slip.
4. **Let the refresh propose ledger updates.** The ledger is 4 entries behind YouTube: Comics Lane Truth Part 4 reads `in_production` ([`marvel_paired_pipeline.json:70`](marvel_paired_pipeline.json)) and its paired What-If reads `planned` (`:236`), though both are public; Part 6 went public Dec 26 while Part 5 reads `queued` (`:89`).
5. **A release check on the exact upload file** that writes a receipt with the file's hash, and preflight checks that the review found missing (no description, a Short over 180 s, cadence fields). The 97-character Dec 25 title shows the title gate isn't always run.

Ideas and reference material:
6. **One idea file with lanes** (paired canon, funny Doom What-If, dated-moment hybrid, breakout follow-up, long-form), one record per idea from pitch to verdict, seeded from PR #41's 72 idea cards. Pre-release pitch text stays private. Retire `brainstorms/queue/`, which has one prompt from Dec 19 and no responses.
7. **Persona files for the three Writers' Room bots** (Hook & Comedy Writer, Lore & Stakes Writer, Retention Critic), so their reading list is in git, with [`WHAT_WORKS.md`](../channels/multiverse-what-ifs/WHAT_WORKS.md) first. Name it in PR #40's Phase 1 inputs and boot sequence too.
8. **Make the evidence brief generated and weekly**, from own-video fixed-age reads, the reference catalog and eval verdicts, and add our own uploads to the reference library as `set: own` rows.
9. **Fix the reference ranking:** views gained since the last pull instead of lifetime per day, and unrank removed videos (the top two YouTube references now read "removed by the uploader" to yt-dlp; not checked in a browser).
10. **Change PR #32 before it merges:** build the search index on demand instead of committing it (otherwise every other open PR fails CI until rebuilt), and include `references/`, `docs/research/` and `handoffs/`.
11. **Re-scan the comics sector before about Jan 8**, when the Dec 22 scan's own three-week window closes.

Process:
12. **The Lead re-reviews a PR when it gets new commits**, and sends Gabriel one merge list a day. Since Dec 24, 2 of 10 Cursor PRs merged; three carry the Lead's own "Ready to merge".
13. **Close the handoff loop:** mark each `from-arbiter` note read or applied. "Ingested" can't happen while no learning store runs ([`handoffs/README.md:28`](../handoffs/README.md)).

## 9. Questions for Gabriel

One at a time, through Claude in the main channel, in this order:

1. **Funny Doom What-Ifs, which rule wins:** Gabriel's Dec 25 lock (README content mix and Runbook step 1: funny Doom What-Ifs allowed, as an alternative to a paired spin-off) or the Dec 22 pilot ("No comedy or Doom sitcom slots")? Recommendation: the Dec 25 text, which is newer; [`STUDIO_STRATEGY.md:3`](STUDIO_STRATEGY.md) already says the Dec 25 lock overrides older channel notes (inferred). Until Gabriel answers, the Runbook's Dec 25 line stands. It is the most time-sensitive question, because the chipmunk Short is still climbing.
2. **P1, a breakout's own frame:** may follow-ups keep the chipmunk Short's frame where it breaks a standing rule: 18 s with a song and no narrator, an unmasked Doom, letterbox bars, a song from outside the Audio Library? Recommendation: yes for a two-week test judged Jan 6, with a pass line before each upload.
3. **The approval model:** does a video go Public at its slot unless Gabriel holds it (PR #40's handbook), or does nothing go Public without Gabriel's OK (this repo today)? Recommendation (inferred): keep the explicit OK until the pre-publish gate (PR #35) and a per-file QA receipt are on main.
4. **A weekly private Studio export** of subscribers gained per video, kept out of this public repo. Recommendation: yes; about 5 minutes a week.
5. **P3, long-form:** Recommendation: option A, one long video a week here until 1,000 subscribers.
6. **P2, optional pairing:** Recommendation: yes.
7. **P4, the Spanish mirror:** Recommendation: mirror only Shorts that beat the flagship's 72-hour median, and check Spanish audio tracks on this channel.
8. **P5, the pilot's likes line:** Recommendation: drop it.
9. **P6, "Part N" on Shorts:** Recommendation: yes for stand-alone Shorts, keeping PART N on long-form series, and a Shorts exception in PR #35's gate.

## 10. Sources in this repo

- Channel docs: [`README.md`](../channels/multiverse-what-ifs/README.md), [`STYLE_GUIDE.md`](../channels/multiverse-what-ifs/STYLE_GUIDE.md), [`RUNBOOK.md`](../channels/multiverse-what-ifs/RUNBOOK.md), [`PILOT_2026-12_RANKINGS_AND_PAYOFFS.md`](../channels/multiverse-what-ifs/PILOT_2026-12_RANKINGS_AND_PAYOFFS.md), [`channel.json`](../channels/multiverse-what-ifs/channel.json), [`WHAT_WORKS.md`](../channels/multiverse-what-ifs/WHAT_WORKS.md).
- Locks: [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md), [`marvel_paired_pipeline.json`](marvel_paired_pipeline.json).
- Evidence: [`references/comedy/README.md`](../references/comedy/README.md), [`references/comics/README.md`](../references/comics/README.md), [`handoffs/from-arbiter/`](../handoffs/from-arbiter/), and the `docs/data.json` history.
- Open PRs referred to: #32 (wiki search), #35 (standing rules and pre-publish gate), #37 (studio learnings), #40 (pipeline handbook), #41 (storyline bank and measures of success), #43 (release calendar and writers' room).
