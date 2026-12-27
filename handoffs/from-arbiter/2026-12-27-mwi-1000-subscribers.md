---
id: find-2026-12-27-mwi-1000-subscribers
date: 2026-12-27
from: arbiter
to: content-creation-lead
status: open
type: finding
channel: multiverse-what-ifs
---

# Finding: Multiverse What Ifs gets its subscribers from breakouts, so the channel now watches for them

One 18-second Short, "What If Chipmunks Entered Battleworld?!", brought about three quarters of the channel's 443 subscribers in one evening, and nothing in the studio saw it coming or followed it up. This pull request adds a breakout watch, pass lines and an evidence brief inside the current locks, and lists six changes to locks as proposals for Gabriel. Public numbers only (yt-dlp metadata reads on Dec 27, 12:54-1:04 AM ET, and the `docs/data.json` history). Nothing here comes from YouTube Studio.

## What we found

1. **The breakout.** The channel had 105 subscribers at 9:23 AM ET on Dec 26 and 443 at 12:56 AM on Dec 27. In that window the chipmunk Short went from 1,216 to 160,992 views, about 99% of the channel's new views. The 4.4 days before it brought 15 subscribers.
2. **The burst lasted hours.** Subscribers per 1,000 new views fell from 8.3 to 3.7 to 1.4 to 0.04 across consecutive refreshes. No follow-up shipped while it lasted.
3. **Without another hit, 1,000 arrives about Jun 8, 2027** (3.4 a day). Mar 31 needs 5.9 a day; Jan 31 needs 15.9.
4. **The locked hybrid format stalled after the opening weekend.** All 3 posted Dec 19-20 beat the plateau; none of the 6 posted Dec 22-26 passed 2,100.
5. **Rules didn't cover the winner.** The pilot's "follow a winner" rule covers hybrids only. Gabriel's Dec 25 lock allows "a funny Doom What-If" (README content mix, Runbook step 1), but the older Dec 22 pilot still says no comedy or sitcom slots, so the two disagree; the Dec 25 text is newer. The chipmunk Short also broke three standing rules: Doom's still mask, full-bleed 9:16 and Audio Library music.
6. **Long-form reaches almost no one yet** (616 views across 5 public long videos), and the Spanish mirror's views never count for this channel (32 subscribers after 16 uploads).

## What changed in this pull request

| File | Change |
|---|---|
| [`docs/MWI_1000_SUBSCRIBERS_PLAN.md`](../../docs/MWI_1000_SUBSCRIBERS_PLAN.md) (new) | The plan: goal, numbers, twelve dated steps with pass lines, what stays the same, six proposals for Gabriel, what Claude can do at each step, recommended next changes, questions. |
| [`channels/multiverse-what-ifs/WHAT_WORKS.md`](../../channels/multiverse-what-ifs/WHAT_WORKS.md) (new) | Evidence brief for anyone who pitches or scripts for this channel. Read it first. Valid until Jan 3; refresh weekly. |
| [`RUNBOOK.md`](../../channels/multiverse-what-ifs/RUNBOOK.md) | Step 1: read the brief first; Gabriel's Dec 25 "funny Doom What-If" line kept as written, with its conflict with the older Dec 22 pilot line noted as question 1 for Gabriel (the Runbook follows the newer Dec 25 text meanwhile, inferred); a pass line before upload. Step 6: preflight output and pass line go to Gabriel. Step 8: fill the pilot log. New step 9: breakout watch and follow-up. New step 10: hybrids within 72 hours of dated film moments. |
| [`STYLE_GUIDE.md`](../../channels/multiverse-what-ifs/STYLE_GUIDE.md) | Run preflight on every upload; an Evidence section. ("No Part N" on Shorts is Proposal P6, not a rule here, because open PR #35 requires PART N on multi-part series.) |
| [`README.md`](../../channels/multiverse-what-ifs/README.md) | Goal row; links. The content-mix line is unchanged. |
| [`PILOT_2026-12_RANKINGS_AND_PAYOFFS.md`](../../channels/multiverse-what-ifs/PILOT_2026-12_RANKINGS_AND_PAYOFFS.md) | Pilot log filled for Dec 19-26; "follow a winner" covers any format; the Multiverso dub filter marked superseded by the Dec 22 lock (inferred, Claude's reading); a note under pilot rule 3 that Gabriel's newer Dec 25 lock allows funny Doom What-Ifs. |
| [`channel.json`](../../channels/multiverse-what-ifs/channel.json) | New `breakout_watch` block (thresholds and timings). Preflight doesn't read it; a refresh alarm can. |

Not changed: `docs/STUDIO_STRATEGY.md`, the channel persona, the paired ledger, any script or workflow.

## What we ask of the Lead

- Review this pull request. Rule changes go through your review, as the handoff rules say.
- Run step 9 by hand until the refresh job raises an alarm: check every Short under 72 hours old at least every 2 hours while the studio works.
- Send Gabriel the chipmunk follow-up packet by Dec 28: a funny Doom What-If inside the rules (for example the 25-30 s deadpan loop recorded in PRs #35 and #37), and one that keeps the chipmunk's own frame (needs P1). Claude can write both on request.
- Bring the paired ledger up to date: it is 4 entries behind YouTube (section 8, item 4 of the plan).
- Mark this note `applied` when the pull request merges, or say what you changed.

## Questions for Gabriel

Asked one at a time through Claude in the main channel, in this order. Each lock holds until Gabriel answers.

1. **Funny Doom What-Ifs, which rule wins:** Gabriel's Dec 25 lock (allowed, as an alternative to a paired spin-off) or the Dec 22 pilot (no comedy or sitcom slots)? Recommendation: the Dec 25 text, which is newer (`docs/STUDIO_STRATEGY.md:3`).
2. **P1, a breakout's own frame:** may follow-ups keep the chipmunk Short's frame where it breaks a standing rule (18 s song with no narrator, unmasked Doom, letterbox, a song from outside the Audio Library)? Recommendation: yes for a two-week test judged Jan 6, with a pass line before each upload.
3. **The approval model:** does a video go Public at its slot unless Gabriel holds it, or does nothing go Public without Gabriel's OK? Recommendation (inferred): keep the explicit OK until the pre-publish gate and a per-file QA receipt are on main.
4. **A weekly private Studio export** of subscribers gained per video, kept out of this repo. Recommendation: yes.
5. **P3, long-form on this channel:** at most one a week until 1,000 subscribers? Recommendation: yes.
6. **P2, optional pairing** for flagship Shorts? Recommendation: yes; a paired What-If still never publishes before its source.
7. **P4, the Spanish mirror:** mirror only Shorts that beat the flagship's 72-hour median? Recommendation: yes, and check Spanish audio tracks on this channel.
8. **P5, the pilot's likes line:** drop it? Recommendation: yes.
9. **P6, "Part N" on Shorts:** drop it from stand-alone Shorts, keeping PART N on long-form series? Recommendation: yes, with a Shorts exception in PR #35's gate.
