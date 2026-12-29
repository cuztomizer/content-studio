# What If You (planned)

> **Before any video build:** follow [START_HERE.md](../../START_HERE.md) and this channel's [RULES.md](RULES.md).

| Field | Value |
|---|---|
| Handle | TBD |
| Channel ID | TBD |
| Platform(s) | YouTube long-form, plus one teaser Short per video |
| Status | Planned: draft Style Guide and Runbook only |
| Owner / studio | Content Creation Lead, through the 4-station line |
| Schedule | 3 long videos a week (about 13 in 30 days), Mon, Wed and Fri at 12:00 p.m. ET; each gets a teaser Short at 6:00 p.m. ET, linked with Related Video |
| Length | 10-20 minutes; default 15 (the 15 most-viewed measured ran 10.1-19.3 min) |
| Income | Ads after the Partner Program (from 2027-02-01: 1,000 subscribers plus 8,000 watch hours in 365 days, [YouTube Help](https://support.google.com/youtube/answer/72851)). Education & Science long-form: median $10.22 per 1,000 views, lower quartile $2.31; no source measures "what if" channels ([AIR Media-Tech](https://air.io/en/air-data-findings/how-much-does-youtube-really-pay-in-2026-real-rpm-data-from-300-channels)) |
| Closer | None; the story's last line ends the video |
| Comments | None by default |

- Style Guide: [STYLE_GUIDE.md](STYLE_GUIDE.md)
- Runbook: [RUNBOOK.md](RUNBOOK.md)
- Source: Bet 2 of Arbiter research 2026-12-20, handoff [`find-2026-12-20-youtube-views-income`](../../handoffs/from-arbiter/2026-12-20-youtube-views-income-research.md)
- Account placement: [Channel & Account Groupings](../../docs/ACCOUNT_GROUPINGS.md). Rename this folder when the handle is set.

## Pass line, set before upload 1

| Day 30 | Line |
|---|---|
| **Pass** (all must hold) | Median ≥ 1,000 views; at least one video ≥ 10,000; ≥ 400 watch hours in the 30 days |
| **Stop** | Median < 300 and no video ≥ 3,000 |

- Day 0 is the day of the first upload. On day 30, judge long videos at least 14 days old on public views; confirm any stop on day 44, when the first two weeks' uploads are 30 days old, the age vidIQ's 180-272 benchmark uses. Log watch hours here only as "met" or "not met". Between the lines: 30 more days with one change.
- Why: a new channel's first ten long videos get a median of 180-272 views, only 10% of new long uploads reach 10,000, and 400 hours is about 60% of the 667-hours-a-month pace that 8,000 hours a year needs ([vidIQ](https://vidiq.com/research/youtube-first-10-videos-study/)).
- **Owner only:** "If a video passes 100,000 views or the channel hits the 667-hour pace, go to five a week and add Spanish audio tracks to the best videos." Default: yes.

## Owner only: setup, with defaults

1. **A new Google account and YouTube channel**, used for nothing else. Default: a plain science name, handle to match.
2. **A licensed voice plan.** Default: ElevenLabs Creator, $22 a month for about 121 minutes, commercial use allowed ([ElevenLabs](https://elevenlabs.io/pricing)); 13 videos need about 130-260 minutes, so add extra minutes at about $0.17-0.20 (about $2-28 a month) or take Pro ($99, about 600). Not the free Edge voices: commercial use "could be a violation" ([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use)).
3. **Any paid generation**, per job. Default: none. Stay inside the current quota ([budget](RUNBOOK.md#budget-per-15-minute-video)). Short of quota, cut the flagship's evening slot, then this channel's motion clips, then its third weekly video; the flagship's daily Doomsday Short goes last while the window lasts.
4. **Publishing slots.** Default: the Schedule row.
5. **Verify the channel and give Grok access to its Studio, before upload 1.** Default: yes. Videos over 15 minutes and custom thumbnails need verification ([YouTube Help](https://support.google.com/youtube/answer/71673)); Test & Compare needs advanced features ([YouTube Help](https://support.google.com/youtube/answer/13861714)). Unlike the Shorts channels, this one can't skip it. Until advanced features are on, Runbook step 8 makes one pair.
6. **YouTube auto-dubbing** from upload 1. Default: on. It's free; one narrator needs no lip sync, and no dub channel competes. Spot-check dubbed numbers against `facts.tsv`.
