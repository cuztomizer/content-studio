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

One 18-second Short, "What If Chipmunks Entered Battleworld?!", brought about three quarters of the channel's 443 subscribers in one evening, and nothing in the studio saw it coming or followed it up. This pull request adds a breakout watch, pass lines and an evidence brief inside the current locks, and lists five changes to locks as proposals for Gabriel. Public numbers only (yt-dlp metadata reads on Dec 27, 12:54-1:04 AM ET, and the `docs/data.json` history). Nothing here comes from YouTube Studio.

## What we found

1. **The breakout.** The channel had 105 subscribers at 9:23 AM ET on Dec 26 and 443 at 12:56 AM on Dec 27. In that window the chipmunk Short went from 1,216 to 160,992 views, about 99% of the channel's new views. The 4.4 days before it brought 15 subscribers.
2. **The burst lasted hours.** Subscribers per 1,000 new views fell from 8.3 to 3.7 to 1.4 to 0.04 across consecutive refreshes. No follow-up shipped while it lasted.
3. **Without another hit, 1,000 arrives about Jun 8, 2027** (3.4 a day). Mar 31 needs 5.9 a day; Jan 31 needs 15.9.
4. **The locked hybrid format stalled after the opening weekend.** All 3 posted Dec 19-20 beat the plateau; none of the 6 posted Dec 22-26 passed 2,100.
5. **Rules didn't cover the winner.** The pilot's "follow a winner" rule covers hybrids only. The Runbook still allowed "a funny Doom What-If" after the Dec 22 pilot lock retired comedy and sitcom slots, so the two disagreed.
6. **Long-form reaches almost no one yet** (616 views across 5 public long videos), and the Spanish mirror's views never count for this channel (32 subscribers after 16 uploads).

## What changed in this pull request

| File | Change |
|---|---|
| [`docs/MWI_1000_SUBSCRIBERS_PLAN.md`](../../docs/MWI_1000_SUBSCRIBERS_PLAN.md) (new) | The plan: goal, numbers, twelve dated steps with pass lines, what stays the same, five proposals for Gabriel, what Claude can do at each step, recommended next changes, questions. |
| [`channels/multiverse-what-ifs/WHAT_WORKS.md`](../../channels/multiverse-what-ifs/WHAT_WORKS.md) (new) | Evidence brief for anyone who pitches or scripts for this channel. Read it first. Valid until Jan 3; refresh weekly. |
| [`RUNBOOK.md`](../../channels/multiverse-what-ifs/RUNBOOK.md) | Step 1: read the brief first; the gag-Short conflict stated, with an interim reading (a one-off pitch to Gabriel, never a standing slot); a pass line before upload. Step 6: preflight output and pass line go to Gabriel. Step 8: fill the pilot log. New step 9: breakout watch and follow-up. New step 10: hybrids within 72 hours of dated film moments. |
| [`STYLE_GUIDE.md`](../../channels/multiverse-what-ifs/STYLE_GUIDE.md) | No "Part N" titles; run preflight on every upload; an Evidence section. |
| [`README.md`](../../channels/multiverse-what-ifs/README.md) | Content-mix line matches the Dec 22 lock; goal row; links. |
| [`PILOT_2026-12_RANKINGS_AND_PAYOFFS.md`](../../channels/multiverse-what-ifs/PILOT_2026-12_RANKINGS_AND_PAYOFFS.md) | Pilot log filled for Dec 19-26; "follow a winner" covers any format; the Multiverso dub filter marked superseded by the Dec 22 lock. |
| [`channel.json`](../../channels/multiverse-what-ifs/channel.json) | New `breakout_watch` block (thresholds and timings). Preflight doesn't read it; a refresh alarm can. |

Not changed: `docs/STUDIO_STRATEGY.md`, the channel persona, the paired ledger, any script or workflow.

## What we ask of the Lead

- Review this pull request. Rule changes go through your review, as the handoff rules say.
- Run step 9 by hand until the refresh job raises an alarm: check every Short under 72 hours old at least every 2 hours while the studio works.
- Send Gabriel the chipmunk follow-up packet by Dec 28. Claude can write it, both versions, on request.
- Bring the paired ledger up to date: it is 4 entries behind YouTube (section 8, item 4 of the plan).
- Mark this note `applied` when the pull request merges, or say what you changed.

## Questions for Gabriel

Asked one at a time through Claude in the main channel, in this order. Each lock holds until Gabriel answers.

1. **P1, a gag-loop lane:** may Multiverse What Ifs post up to 1 gag or absurd-loop Short a day outside the paired ledger for two weeks, plus same-frame follow-ups within 24 hours of any breakout? Recommendation: yes, with a pass line before each upload, judged Jan 6.
2. **The approval model:** does a video go Public at its slot unless Gabriel holds it, or does nothing go Public without Gabriel's OK? Recommendation (inferred): keep the explicit OK until the pre-publish gate and a per-file QA receipt are on main.
3. **A weekly private Studio export** of subscribers gained per video, kept out of this repo. Recommendation: yes.
4. **P3, long-form on this channel:** at most one a week until 1,000 subscribers? Recommendation: yes.
5. **P2, optional pairing** for flagship Shorts? Recommendation: yes; a paired What-If still never publishes before its source.
6. **P4, the Spanish mirror:** mirror only Shorts that beat the flagship's 72-hour median? Recommendation: yes, and check Spanish audio tracks on this channel.
7. **P5, the pilot's likes line:** drop it? Recommendation: yes.
