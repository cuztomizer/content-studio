# What If You (planned)

| Field | Value |
|---|---|
| Handle | TBD |
| Channel ID | TBD |
| Platform(s) | YouTube long-form, plus one teaser Short per video |
| Status | Planned: draft Style Guide and Runbook only |
| Owner / studio | Content Creation Lead, through the 4-station line |
| Schedule | 3 long videos a week (about 13 in 30 days), Mon, Wed and Fri at 12:00 p.m. ET; each gets a teaser Short at 6:00 p.m. ET, linked with Related Video |
| Length | 12-20 minutes; default 15 |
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

- Judge long videos at least 7 days old on public views; record watch hours here only as "met" or "not met". Between the lines: 30 more days with one change.
- Why: a new channel's first ten long videos get a median of 180-272 views, only 10% of new long uploads reach 10,000, and 400 hours is about 60% of the 667-hours-a-month pace that 8,000 hours a year needs ([vidIQ](https://vidiq.com/research/youtube-first-10-videos-study/)).
- **Owner only:** "If a video passes 100,000 views or the channel hits the 667-hour pace, go to five a week and add Spanish audio tracks to the best videos." Default: yes.

## Owner only: setup, with defaults

1. **Learn why the 2026-12-09 account was terminated** and whether an appeal is open: YouTube terminates channels "linked to another terminated channel" ([YouTube Help](https://support.google.com/youtube/answer/2802168)). Default: open nothing until answered.
2. **A new Google account and YouTube channel**, used for nothing else. Default: a plain science name, handle to match.
3. **A licensed voice plan.** Default: ElevenLabs Creator, $22 a month for about 121 minutes, commercial use allowed ([ElevenLabs](https://elevenlabs.io/pricing)); 13 videos need about 156-260 minutes, so add extra minutes at about $0.17-0.20 (about $6-28 a month) or take Pro ($99, about 600). The free Edge voices aren't cleared: commercial use without an Azure subscription "could be a violation" ([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use)).
4. **Any paid generation**, per job. Default: none. Stay inside the current quota ([budget](RUNBOOK.md#budget-per-15-minute-video)); if it runs short, drop motion first.
5. **Publishing slots.** Default: the Schedule row.
