# Multiverse What Ifs pilot: rankings and full payoffs

**Goal:** more views and likes on the flagship. **Start:** day 0 is the day of the first pilot upload. **Length:** 30 days. **Source:** Bet 3 of Arbiter research 2026-12-20 ([handoff](../../handoffs/from-arbiter/2026-12-20-youtube-views-income-research.md)); unlinked figures come from it.

For pilot Shorts this overrides the [Style Guide](STYLE_GUIDE.md) and [Runbook](RUNBOOK.md) where they differ. The [studio rules](../README.md) all hold: Gabriel's approval in chat, no auto-publishing, no deleting live videos, paid generation only per approved job, and audible-audio QA.

**Day 0:** make the next slot's Doomsday Short without waiting for the merge (60 s or less at today's pace until you merge, which accepts the [pacing exception](#pilot-exception-to-the-station-2-pacing-rule)); send the owner the **Owner only** items with their defaults, the [Doom question](#doom-and-the-last-word-owner-decision) first; link this from the [README](README.md); test the narrator voice (the flagship's current narrator, `en-US-BrianMultilingualNeural` in PR #5's channel.json) at 185-220 words a minute; character voices stay as they are.

## Pass line, set before upload 1

On day 30, judge every upload since day 0 that is at least 7 days old, on that day's public counts. **Owner only:** the call; default: the lines decide, and you propose the one change.

- **Pass** (all must hold): Median ≥ 1,500 views; at least three Shorts ≥ 10,000; ≥ 30 likes per 1,000 views.
- **Stop:** Median ≤ 917 and no Short ≥ 5,000: return to the old mix.
- **In between:** 30 more days with one change: once each format has 8 or more uploads, give the slots of the format with the lowest median views at 48 hours to the format with the highest.

Likes per 1,000 = the median, across judged Shorts, of each Short's likes ÷ views × 1,000, so one big low-like Short can't fail a pilot that passes on views. On December 19: median 917, best 1,528, 44 likes per 1,000 by this rule (43 weighted by views). **Owner only:** if an event ranking passes 10,000 views, ask about one lore ranking of 30 minutes or more, narrated over stills or panels. Default: make one and judge it at 30 days old. Why: Parker's Pages (2,120 subscribers) had a 33,000 median on 15 long videos, mostly rankings, of 37-117 minutes; shorter rankings weren't measured.

## The mix

**Days 0-6:** both slots are Doomsday Shorts, explainers first (premises 1, 2 and 7, where the [Doom rule](#doom-and-the-last-word-owner-decision) allows); one of the first five is a Doomsday what-if. Why: the premises' evidence is first-days views.

| From day 7, each 4-day cycle | About 8 AM ET | About 5 PM ET |
|---|---|---|
| Days 1 and 3 | Event ranking | Full-payoff what-if |
| Days 2 and 4 | Event explainer | Doom sitcom |

1. **2 Shorts a day,** at least 8 hours apart, approved in the 7:30 AM and 4:30 PM ET windows shared by all lanes ([handoff](../../handoffs/from-arbiter/2026-12-20-youtube-views-income-research.md)); before Dec 24 and Dec 31, offer two days in one batch. Why: the pilot needs the slots. The flagship already posts about 45 a month, far above vidIQ's top band of 12 or more (channels with 1,000+ subscribers; a correlation), so no study sets the exact number ([vidIQ](https://vidiq.com/research/youtube-upload-frequency-study/)).
2. **At least 1 a day ranks or explains Avengers: Doomsday** (out 2026-12-18). Why: a record $180 million opening day ([The Numbers](https://www.the-numbers.com/news/261970830-Saturday-update-Avengers-Doomsday-sets-an-opening-day-record-on-its-way-to-380-million-plus)); 26 recent Doomsday Shorts had a 132,000 median, mostly on bigger channels.
3. **At most 1 in 4 is a Doom sitcom,** made under today's rules; the sitcom slots are the comparison. Why: 13 of 21 uploads are sitcoms, and YouTube won't monetize characters "in the same situation over and over again with the same outcome" ([YouTube Help](https://support.google.com/youtube/answer/1311392)).
4. **Next tentpole:** after 3 event Shorts in a row under 917 views at 48 hours, switch to the highest-ranked Marvel or superhero film on YouTube's [trailer chart](https://charts.youtube.com/charts/TrendingTrailers/us), or a game release Gabriel names (Owner only). Keep a dated list of the film's next moments (box-office milestones, home release, the next trailer). Why: Doomsday's window length is unknown, and release calendars are the research's trend radar.
5. **Follow a winner:** when a pilot Short passes 5,000 views at 48 hours, follow it up within 3 days in that format's next slot: same frame and length, new subject and outcome (after "Every Doctor Doom, Ranked", "Every Thor, Ranked"), grouped with the winner in one Shorts series. Why: remakes of the comic channel's hits passed 1M views 2 times in 5, against 9 in 708 ([comic answer](../../handoffs/from-arbiter/2026-12-19-infinite-versus-study.md)); Super Geek Verso reuses its best opener on 10 of its 25 top Shorts (PR #6).

## Rules for rankings, explainers and what-ifs

1. **Hook by 2 s, first word by 0.3 s:** rankings and explainers open on the title, word for word; what-ifs on the strangest moment, naming the character.
2. **Name the film within 5 s.** Titles under 40 characters, never giving away No. 1, the answer or the ending; if "Doomsday" won't fit, put #AvengersDoomsday in the description.
3. **Named verdict last,** then Doom's closer, said by Doom, never the narrator; stop within 1 s.

Why 1-3: Super Geek Verso's 150,406-view Short said its first word at 0.28 s, tied it to "the new Avengers film" at 4.2 s without naming it (a same-day sibling named it at 3.6 s), and named its winner at 60% and last ([PR #6](https://github.com/cuztomizer/content-studio/pull/6)); a comic hit opened on its result ([comic answer](../../handoffs/from-arbiter/2026-12-19-infinite-versus-study.md)).

4. **Fact list** with sources before Station 2; names checked by ear. Why: that Short's top comments disputed one beat (PR #6).
5. **Narration:** one off-screen narrator (what-if characters may also speak), 185-220 words per minute, no silence of 0.3 s or more, recorded first. Check the narration track before the music goes in: `ffmpeg -i narration.wav -af silencedetect=noise=-30dB:d=0.3 -f null - 2>&1 | grep silence_start` must print nothing except at the very start or end; `audio_qa.py` only fails gaps over 2.5 s. Why: the benchmarks ran at 185 and 212-224, and narration needs no lip sync (PR #6; comic answer).
6. **1080x1920, 30 fps, royalty-free YouTube Audio Library music only** (not songs from the Shorts song library), rotated, with fresh imagery. Why: those tracks get no Content ID claim ([YouTube Help](https://support.google.com/youtube/answer/15424877)); the spam policy names "the exact same background music and repetitive AI generated imagery" ([YouTube Help](https://support.google.com/youtube/answer/2801973)).

## Event ranking

- **Length** 60-150 s, as a test: alternate rankings of 120-150 s (5 places, 400-450 words, leaving room for Doom's closer under 150 s) with rankings under 90 s, and compare them on day 30. Why: Super Geek Verso's rankings of 120 s or more drew 2.86 times their month's median and shorter ones 0.96. But that split was found after the fact, on one channel that uses film footage, and the flagship's one 96 s Short got 573 views in 7 days (PR #6: "For you, length is a test, not a rule").
- **Titles:** "Every [Group] in Doomsday, Ranked"; "Ranking Doomsday's 5 Strongest [Group]". Why: "Rank dos/das..." ("Ranking the...") opens 10 of that channel's 25 most-viewed Shorts (PR #6).

**Worked example:** "Every Doctor Doom, Ranked" (25 characters), 126 s. Doom stays first, so it can run before the Doom decision.

| Time | Beat | Example line |
|---|---|---|
| 0-2 s | Hook; all five in frame 1 | "Every Doctor Doom, ranked." |
| 2-6 s | Film tie, the rule | "Avengers: Doomsday just added one. Feats only." |
| 6-26 s | No. 5, rank and name on screen | "Number five: the 1962 original. Armor, science, a time machine." |
| 26-86 s | No. 4 to No. 2, 20 s each | The film's Doom, Sorcerer Supreme Doom and Beyonder-powered Doom (1984), by checked feats |
| 86-115 s | No. 1, two proofs | "He took the Beyonders' power and built Battleworld from a dead multiverse." |
| 115-122 s | Named verdict | "Number one: God Emperor Doom. He replaced the gods." |
| 122-126 s | Doom's closer | |

## Event explainer

- **Length** 60-150 s; aim for 70-100 s. Evidence is thin: a 57 s post-credits explainer drew 77,126 views in a day on a channel of about 160 subscribers, but explainers were Super Geek Verso's weakest format (0.67 times its month's median; PR #6).
- **Titles:** "Doomsday's [Thing], Explained"; "What Doomsday's [Thing] Means".

**Worked example:** "Doomsday's Post-Credits Scene Explained" (39 characters), 89 s. Fill [ ] from the film.

| Time | Beat | Example line |
|---|---|---|
| 0-2 s | Hook; the scene's key image | "Doomsday's post-credits scene, explained." |
| 2-25 s | Film tie; what the scene shows | "Left before the credits? You missed [who]." Then [3 facts] |
| 25-80 s | Comics source, the answer, one more proof | [series, issue]; "It sets up [name] for Avengers: Secret Wars." |
| 80-85 s | Named verdict | "So the scene is about one person: [name]." |
| 85-89 s | Doom's closer | |

## Full-payoff what-if

- **Length** 45-90 s, enough to finish the story. Why: a full ending is untested for what-ifs; the comic channel's 2.9-times rise came from complete retellings of published stories (cause not isolated). Of the flagship's Shorts at least 48 hours old, the 11 under 40 s had a median of 1,153 views against 439 for the 5 longer ones, confounded by date: all 5 longer ones are from Dec 10-16, and the 70 s matchup had the fastest start of all.
- **Premise:** one named character's peak event (beating a top villain, an impossible feat, a death or return), named in the title. Why: on the comic channel, 31% of full retellings built this way passed 1 million views, against 4% of the rest (comic answer, blind test); invented what-ifs weren't tested.
- **Story:** stakes aloud; two failed tries; the turn (reversal, sacrifice or bigger threat) in the last quarter; the named outcome. Never the same ending type twice running. Why: the comic hits turned 16-21 s before the end (comic answer).
- **Titles:** "What If [Character] [Peak Event]?"

**Worked example:** "What If Thor Beat Doctor Doom?" (30 characters), 76 s. Doom loses, so it waits for the Doom decision; until then, the Doomsday what-if uses a premise Doom wins.

| Time | Beat | Example line |
|---|---|---|
| 0-2 s | Hook; Thor in frame 1 | "Thor beat Doom. Asgard paid." |
| 2-22 s | Film tie, stakes | "After Avengers: Doomsday, Doom came back for Thor's Odinforce, to rewrite all nine realms." |
| 22-58 s | Two tries that fail | "Thor's lightning hits the armor. It holds." |
| 58-70 s | The turn: a sacrifice | "So Thor gives the Odinforce to Asgard. Doom finds nothing to take. Asgard fades." |
| 70-73 s | Named outcome | "Thor won. Doom lost. Asgard paid." |
| 73-76 s | Doom's closer | |

## Ten Doomsday premises

Doomsday views go mostly to big channels' explainers, reviews and film clips (the 26 recent Doomsday Shorts had a 132,000 median). Small channels' Doomsday what-ifs drew 16,600 and 8,500 in a day (one channel had 199 subscribers), 9-18 times the flagship's median, so make one of the first five uploads a Doomsday what-if and compare it with the explainers and rankings on day 7. The order below is a guess from public views, December 19-20: only rows 2, 9 and 10 are small-channel Shorts in the premise's own format.

| # | Title | Evidence |
|---|---|---|
| 1 | Doomsday's Ending, Explained | A 29-minute video, 4.5M-subscriber channel: 6.1M in 3 days ([YouTube](https://www.youtube.com/watch?v=mfgLIVLP3Mg)) |
| 2 | Doomsday's Post-Credits Scene Explained | A 57 s Short, about 160 subscribers: 77,126 in a day ([YouTube](https://www.youtube.com/shorts/tsHIHDF5qH4)) |
| 3 | Magneto vs Doom: Who Really Won? | Film-clip re-uploads, not analysis: ONE Media (5.18M subscribers) 1.50M; a Spanish re-post 455,178 from 11,200 subscribers ([YouTube](https://www.youtube.com/shorts/V-1-E2KIhxE)) |
| 4 | Every Avenger in Doomsday, Ranked | A 17-minute pre-release video, 105K subscribers: 614,000 ([YouTube](https://www.youtube.com/watch?v=wA8hnOaypWA)) |
| 5 | Doomsday's 5 Best Moments, Ranked | A 158 s review Short ("'Avengers: Doomsday' is not good", 143K subscribers): 577,751 in a day ([YouTube](https://www.youtube.com/shorts/yIWdPsY50rs)) |
| 6 | Every Doctor Doom, Ranked | An MCU-wide ranking from October: 1.63M from 8,490 subscribers ([YouTube](https://www.youtube.com/shorts/TqPuyCvqaWg)) |
| 7 | Is [Hero] Dead After Doomsday? | A Spanish pre-release speculation Short: 639,449 in 3 days ([YouTube](https://www.youtube.com/shorts/mLod7i7u1NI)) |
| 8 | Doomsday: What to Know, No Spoilers | Long videos (one 83 minutes, one Spanish): 5.79M and 4.02M, before release |
| 9 | How Strong Is Doom? Doomsday Explained | Doom-power Shorts: 165,000-172,000 on a 27,000-subscriber channel |
| 10 | Who Gave Doom the Most Trouble? | A who-wins Short: 150,406 at 51 hours (PR #6) |

## Visuals and quota

1. **Over 60 s: generated visuals or comic panels, never trailer or film footage.** Why: one active Content ID claim blocks a Short over a minute worldwide ([YouTube Help](https://support.google.com/youtube/answer/15424877)).
2. **Owner only:** a comic-page source. Default: generated stills.
3. **Owner only:** paid generation, per job. Default: none. Short of quota, cut in the handoff's order (this pilot's evening slot first, its daily Doomsday Short last) and say so.

### Pilot exception to the Station 2 pacing rule

**Needs Grok's agreement;** merging unchanged counts. Today's 7-11 cuts per 10 s ([skill](../../skills/visuals-and-animation/studio-character-consistency-and-thumbnails/SKILL.md)) mean 84-132 keyframes or clips for a 2-minute ranking, about 3 times a 40-second Short. For pilot Shorts:

1. A new picture every 2-3 s (about 8 narrated words); none over 4 s.
2. Stills or comic panels may carry every narrated line, each new and panning or pushing in steadily ("zoom is not motion" is suspended).
3. Generated motion shots: 1 per 10 s, rounded up, at most 15, 2-3 s each; first on the hook, each reveal, the verdict and Doom's closer, then the biggest feats.
4. On-screen speech is always a motion shot (native mouth movement, or Doom's still mask with eye glow).
5. Doom sitcoms keep today's rule. Every other pilot Short, at any length, uses this exception. Log each Short's picture rate so day 30 can read the effect.

Why: the comic hits changed panel every 2.1-2.8 s, always moving, and pace and polish didn't separate hits (comic answer); stills plus about 15 s of motion cost $1.80-8.50 a finished minute, full AI video $10-31. Thin spot: Super Geek Verso's one slow-panned stills Short had its day's fewest views (PR #6). If you reject this, rankings and explainers run 60-75 s at today's pace.

## Doom and the last word (Owner decision)

**Ask today:** it decides which Doomsday premises run this week. The Style Guide says "Doctor Doom is the central character" and that he "comes out on top or gets the last word".

**Default:** Doom's closer ends every Short, said by Doom. Doom sitcoms keep today's rule. In rankings, explainers and what-ifs the verdict follows the film and the comics, even when Doom loses, and event Shorts need not centre on Doom. Why: the "same outcome" risk (see the mix), and a verdict that contradicts the film reads as a wrong fact (PR #6, an inference).

**Until Gabriel answers, today's Style Guide holds:** Doom stays central and is never beaten or ranked below first. Pick Doom-centred event premises first (Nos. 6, 9 and 10).

**[PR #4](https://github.com/cuztomizer/content-studio/pull/4)** (open) makes the closer Doom's alone, on this channel alone, and leaves the last-word rule; the closer follows the verdict, so the two fit. Both edit the Runbook's script line and the Style Guide's Do's, so merge PR #4 first, then the owner's answer on top.

## Multiverso dubs

Dub only flagship Shorts whose 48-hour views beat the latest flagship median (917 on December 19). Why: Multiverso's dubs beat their originals in both pairs (1,262 against 1,020; 185 against 37), but two pairs prove little. Narrator-only shots dub without regenerating. Regenerate every shot where an unmasked character speaks, time Doom's eye glow to his Spanish closer, and replace on-screen English text ([Multiverso Runbook](../multiverso-que-pasaria-si/RUNBOOK.md)).

## TikTok

Cross-post every approved flagship original once a TikTok account exists. Why: Creator Rewards pays only for originals of at least 1 minute, from accounts with 10,000 followers and 100,000 views in 30 days ([TikTok](https://www.tiktok.com/legal/page/global/creator-rewards-program-us/en)), so length pays only after 10,000 followers, and followers come from every post. **Owner only:** no flagship TikTok account is on record ([account map](../../docs/ACCOUNT_GROUPINGS.md)). Default: post nothing until he creates one.

## Pilot log

One row per upload: public views, likes and comments at 48 hours, 7 days and 30 days, from the daily pull nearest each age.

| Date (ET) | Format | Title, linked | Length (s) | Verdict | 48 h: views, likes, comments | 7 d | 30 d | Pictures per 10 s, motion shots, generations | Minutes | Dub, TikTok |
|---|---|---|---|---|---|---|---|---|---|---|
| Dec 19 | Baseline | 21 uploads: median 917 views, 44 likes per 1,000, 64 subscribers | | | | | | | | |

## Day-14 and day-30 notes

Write each in [handoffs/to-arbiter/](../../handoffs/to-arbiter/) with the [usual frontmatter](../../handoffs/README.md) plus `type: finding`, `channel: multiverse-what-ifs` and `in_reply_to: find-2026-12-20-youtube-views-income`. Public numbers only. Report the pass-line numbers overall and by format, against the Doom sitcoms, with event Shorts made after the Doomsday window apart from those made during it.

- **Day 14 (a read; change nothing):** the pass-line numbers so far; the Doomsday what-if against the explainers and rankings; minutes and generations per Short; the owner's answers, dubs, TikTok, claims; the next tentpole; questions.
- **Day 30:** each line marked pass, not yet or stop, with its number; the likes figure weighted by views, for comparison; long against short rankings; results, cost and picture rate by format; whether the exception held; subscribers on day 0 and 30; then the next step, the one change, or the old mix.
