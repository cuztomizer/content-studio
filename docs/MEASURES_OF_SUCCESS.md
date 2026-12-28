# Measures of success

How the studio decides whether a video did well, using **public numbers only**: public views, and public likes and comments as side notes. Written 2026-12-26 (US Eastern) from the studio's own public history and Claude's reference study of the same day.

- This file is the one place for per-video pass lines. Storyline idea cards copy their lane's line into `success` (see [`STORYLINE_BANK.md`](STORYLINE_BANK.md)) instead of inventing one.
- Format experiments stay in [`evals.json`](evals.json) (workflow: [`tests-and-evals.md`](tests-and-evals.md)). A lane's go/stop line after 14 or more uploads stays in that channel's Runbook.
- These are default lines. Gabriel sets the final numbers. Record any change here with its date and his words.
- Re-derive the baselines every two weeks (next: 2027-01-09). Baselines move as film windows open and close.

## The short version

1. Judge a video on its public views **at a fixed age**: 2 hours, 24 hours, 72 hours and 7 days after it goes Public. Never compare lifetime totals of videos of different ages.
2. **The 72-hour read decides a Short.** The 24-hour read is an early signal, never a trigger. The 7-day read decides a long-form.
3. Each lane has three lines: **stalled** (it did what the lane's ordinary uploads do), **pass** (clearly off the plateau) and **strong** (an outside channel's typical level). The table is in [section 3](#3-lines-per-lane).
4. Before publishing, an animated Short must clear the **craft gates** in [section 4](#4-pre-publish-craft-gates). They are a quality floor; they do not predict reach.
5. Never grade on like rate, growth between 48 and 72 hours, comments or subscribers ([section 5](#5-what-not-to-use-as-a-pass-mark)).
6. YouTube Studio numbers stay with Gabriel, never in this repo ([section 6](#6-studio-only-numbers-stay-private)).

## 1. Reading a video at a fixed age

### Where the numbers come from

- **Our videos:** the public view counts in [`docs/data.json`](data.json). The refresh workflow commits a new snapshot to `main` many times a day. Each commit is one reading (`refreshed_iso`, then `videos[].views` per video `id`). The publish time is `published` plus `published_time` (US Eastern).
- **A video too new for `data.json`, and outside channels:** `yt-dlp --no-cookies` reads of the public watch page (`view_count`, `like_count`, `timestamp`). Log the read time with each value.
- **For an eval Short:** log public views every hour for the first 72 hours. The refresh history alone has gaps of 1 to 8 hours (and gaps of 20 and 53 hours on Dec 18 to 21), which is too coarse for a 2-hour read.

### How to get the views at an age

1. Collect every reading of the video: `git log --format=%H -- docs/data.json`, then `git show <sha>:docs/data.json` for each commit, plus any saved `yt-dlp` reads.
2. Age of each reading = read time minus publish time, in hours.
3. Views at age A = straight-line interpolation between the two readings on either side of A.
4. If no reading falls after A, the value is empty. **Never extrapolate**, and never assume 0 views at publish.
5. If the two readings are more than 12 hours apart, mark the value with `*` and leave it out of baselines.
6. Ignore drops of a few views (YouTube count corrections) and repeated identical values after a failed fetch (the refresh carries the last number forward).

### The four reads

| Read | What it tells you | Use |
|---|---|---|
| **2 h** | How big YouTube's first test was. Studio Shorts read about 700 to 900 at 2 hours (Superior Iron Man vs Doom 900, The Maker vs Doctor Doom 826, the Spanish Rune King Thor 783, What If Thanos Killed Doom? (Part 2) 720, both Red Hulk Absorbs uploads about 710). | Denominator for the ratio below. Counters update in batches, so reads under 2 hours are noisy. |
| **24 h** | Early signal. | Never a trigger for anything. |
| **72 h** | The decision read for Shorts. Ordinary studio Shorts gain only 2 to 5% between 48 and 72 hours, so by 72 hours a Short has shown what it is. | Pass, strong or stalled. |
| **7 d** | The tail. Superior Iron Man vs Doom went from 9,428 at 72 hours to 10,851 at 164 hours (+15%). | The decision read for long-form, which grows through search. |

**The ratio read (72 h views divided by the 2 h read).** Stalled studio Shorts reach 1.6 to 2.1 times their 2-hour read by 24 hours and about 2.3 times by 72 hours (The Maker vs Doctor Doom: about 826 at 2 hours, 1,894 at 72 hours). The one studio breakout with an early read, Superior Iron Man vs Doom, reached 4.6 times by 24 hours and 10.5 times by 72 hours. A ratio under 2.5 at 72 hours means the curve flattened like a stall, whatever the absolute number. The ratio is a supporting read for every Short lane and part of the pass line in [EVAL-003](evals.json).

## 2. Baselines: the studio's public history

Median public views at a fixed age, from 28 distinct `data.json` refreshes between Dec 18 20:12 and Dec 26 09:23 ET (n = videos with a usable value at that age).

| Lane (posted) | 24 h | 72 h | Best so far | Notes |
|---|---|---|---|---|
| Comics Lane Truth Shorts (Dec 22-26) | 1,579 (n=4) | 2,242 (n=1) | 2,268 (Part 1, lifetime) | Parts 1-4 read 1,757, 1,487, 1,431 and 1,444 at 16 hours: steady, neither building nor falling. "Did Sinister Really Win?" is the outlier at 66 at 24 hours. |
| Multiverse What Ifs Shorts (Dec 22-26) | 1,198 (n=7) | 1,608 (n=2) | Red Hulk vs Doom on Battleworld 19,512 at 72 h (Dec 20) | The Dec 19-21 jump had a 72-hour median of 4,102 (n=5: 446; 2,184; 4,102; 9,428; 19,512). It did not last. |
| Multiverso Shorts (Dec 22-26) | 1,459 (n=6) | 2,290 (n=2) | ¡Superior Iron Man vs Doom?! 2,808 (at 96 h) | Spanish mirrors drew 11 to 44% of the English original at 72 hours: 2,774 against 9,428; 1,806 against 4,102; 2,243 against 19,512. |
| Crossover Clash Shorts (Dec 5-21) | none usable | 108 (n=1) | 180 (lifetime) | Every Short so far has 19 to 180 views. Deadpool vs Deathstroke (Dec 22) read 21 at 24 hours and 36 at 72 hours. The channel has never had the roughly 1,000-view first test the flagship's Shorts get. |
| Nuvo Cuts 2D Shorts (Dec 26) | pending | pending | Why Villains Fear a Quiet Spider-Man: 2,309 at 1.95 h | The fastest start of any studio Short (the 14:00 ET refresh read 2,357 at 2.04 h). The 11 older Nuvo Cuts Shorts drew 591 views in total over 3 to 5 weeks (median 45, best 180). |
| Long-form, all channels (Dec 22-26) | 52 (Multiverse What Ifs, n=3), 16 (Comics Lane Truth, n=3), 54 (Multiverso, n=1), 3 (Crossover Clash, n=1) | 130 (n=2), 168 (n=1), 70 (n=1), 3 (n=1) | Secret Wars Prologue: Battleworld 260 (lifetime) | 11 long videos had 945 public views in total. Even if every view were a full watch, that is at most about 236 watch hours (153 without the 3-hour ambient video), against the 4,000 needed. |

Of the 22 Shorts posted Dec 22-26 across the five channels, none has passed 10,000: the best has 2,808, and most stalled between 1,000 and 2,300. Of 66 tracked studio Shorts, 2 are past 10,000; within 72 hours, 1 of our 50 got there (Red Hulk vs Doom).

**Outside references** (public reads on Dec 26, about 13:23 ET):
- MationMan (2D cut-out animation, first upload Dec 22): 8 Shorts, median 43,118 at a median age of 63 hours; 7 of 8 at 26,037 or more. Its "(Doomsday Spoilers) Why Did Thor Have to Die in Doomsday !?" had 586,045 at 22.9 hours.
- Book Reader (3D look, first upload Dec 22): 4 Shorts, median 178,190; lowest 30,985 at 44 hours; "Why Loki Never Fought Back" 1,721,802 at 90 hours.
- At least 8 of the 9 outside Shorts whose status is known passed 10,000 within 72 hours.
- ComicsThe1ne (comic-panel Shorts, the EVAL-001 reference): channel median about 13,000 across 898 Shorts (EVAL-001 snapshot, Dec 23).
- Super Geek Verso (versus and ranking Shorts, June to November 2026): matchups median 44.7K over 66 Shorts ([study](../handoffs/from-arbiter/2026-12-19-super-geek-verso-study.md)).
- Fresh AI-animated fight uploads: median 1,060; game "who would win" Shorts without animation: median 91 over 40 fresh rows ([gaming references](../references/gaming/README.md)).
- Small-channel comic long-forms: median 1.1K for channels under 1,000 subscribers (9 videos); comic-origin videos of 8 minutes or more from channels under 10K: median 1.5K, 3 of 10 under 1K ([comics references](../references/comics/README.md)).

## 3. Lines per lane

Public views at each age. A Short between its stalled and pass lines "beat the plateau but did not pass": an idea card records it as a miss.

| Lane | Stalled at 72 h | Pass: 24 h / **72 h** / 7 d | Strong: 24 h / 72 h / 7 d |
|---|---|---|---|
| Comics Lane Truth Shorts | under 2,500 | 3,000 / **5,000** / 7,000 | 6,000 / 10,000 / 13,000 |
| Multiverse What Ifs Shorts | under 3,000 | 5,000 / **10,000** / 15,000 | 25,000 / 30,000 / 50,000 |
| Multiverso ¿Qué Pasaría Si? Shorts | under 2,500 | 3,000 / **5,000** / 7,000 | 6,000 / 10,000 / 13,000 |
| Crossover Clash Shorts | under 500 | 1,000 / **2,000** / 3,000 | 5,000 / 10,000 / 15,000 |
| Nuvo Cuts 2D Shorts | under 3,000, or under 2.5 times its 2 h read | 7,000 / **10,000 and at least 4 times its 2 h read** / 15,000 | 25,000 / 30,000 / 50,000 |
| Long-form, any channel (**7 d decides**) | under 300 at 7 d | 200 / 500 / **1,000** | 1,000 / 2,500 / 5,000 |

### Why these numbers

**Comics Lane Truth Shorts.**
- Stalled: Parts 1-3 sit at 1,517 to 1,948 at 24 hours, and Part 1 reached 2,242 at 72 hours. Under 2,500 at 72 hours is that plateau.
- Pass at 5,000 by 72 hours: more than twice every Comics Lane Truth Short so far, and above the best of the 22 studio Shorts from Dec 22-26 (2,808). It also lines up with the channel's Runbook line (median day-7 views at 3 times the flagship's): no 7-day median exists yet, but 3 times the flagship's latest 72-hour median (1,608) is about 4,800.
- Strong at 10,000 by 72 hours is the studio-wide breakout line (passed once), and the same 10,000 the [Runbook](../channels/comic-panel-recaps/RUNBOOK.md)'s summary pilot asks for by day 7. 13,000 at 7 days is about ComicsThe1ne's channel median.
- The serial's job is also to feed the paired What-Ifs, so a Part on the plateau is normal, not a failure. The channel's own go/stop line still reads 14 Shorts together.

**Multiverse What Ifs Shorts.**
- Stalled: every Short posted Dec 22-26 is under 2,000 (the two with a 72-hour read had 1,323 and 1,894). Under 3,000 sits just above that plateau.
- Pass at 10,000 by 72 hours: beaten by only one studio Short (Red Hulk vs Doom, 19,512), with Superior Iron Man vs Doom just under it (9,428). The outside What-If channels pass it routinely. 5,000 at 24 hours is where Superior Iron Man was heading (about 4,178 at 24 hours, a wide-bracket value).
- Strong at 30,000 by 72 hours: the low end of the outside channels (MationMan's lower Shorts 26,037 to 49,551; Book Reader's lowest 30,985). 7 days allows a tail.

**Multiverso.**
- Stalled: every Multiverso Short posted Dec 17 to 25 sits between 1,034 and 2,808. Under 2,500 at 72 hours is that plateau.
- Pass at 5,000 by 72 hours: twice the lane's 72-hour median (2,290) and about 1.8 times its best ever. Strong at 10,000 is the studio breakout line.
- There is no Spanish outside reference in our data, so these lines rest on our own history only.
- Record, but don't grade, each mirror's views as a share of its English original (11 to 44% so far).

**Crossover Clash.**
- Stalled: under 500 at 72 hours means the channel still isn't getting YouTube's first test (its Shorts have 19 to 180 views).
- Pass at 2,000 by 72 hours: the studio's ordinary 72-hour level (medians 1,608 to 2,290). That is the channel's first job today, about 18 times its current 72-hour median of 108.
- Strong at 10,000 by 72 hours: the studio breakout line. Fresh AI-animated fight uploads have a median of 1,060, and a mature versus channel (Super Geek Verso) has matchups at a 44.7K median.

**Nuvo Cuts 2D.** These are the reference study's final lines, set against the first 2D Short's 2-hour read and the studio's stall pattern.
- Stalled: a stalled studio curve would put the first 2D Short at about 5,300 at 72 hours. For later Shorts: under 3,000, or under 2.5 times the 2-hour read.
- Pass at 10,000 and at least 4 times the 2-hour read by 72 hours: for the first 2D Short that is about 4.3 times its 2-hour read, while stalled Shorts reach 1.6 to 2.3 times.
- Strong at 30,000: the outside channels' low end.
- For the first 2D Short, read at 24 hours on Sun Dec 27, 72 hours on Tue Dec 29 and 7 days on Sat Jan 2, each at 11:57 ET. Its own stalled lines are 5,000, 6,000 and 7,000 at those reads.
- The lane's go/no-go across six more Shorts is **EVAL-003** in [`evals.json`](evals.json).
- Asking Gabriel about unlisting the old Shorts waits for the first pass at 72 hours. Asking about a rename waits for EVAL-003's go. Each is his call.

**Long-form.**
- The 7-day read decides, because long-form grows through search over weeks.
- Stalled under 300 at 7 days: the comics research's stop-line median ([references](../references/comics/README.md)). Every studio long-form so far sits under it (best 260).
- Pass at 1,000 by 7 days: about the 1.1K median of small comic channels' long-forms, and about 4 times our best.
- Strong at 5,000 by 7 days: inside the 2.2K to 6.3K medians of the weakest established comic long-form channels surveyed.
- Daily long-form is Gabriel's lock. Public results so far don't support it. Suggested read for Gabriel: if the median 7-day views of the next 14 days of long-forms stay under 300, move to 2 or 3 long-forms a week per channel and put the effort into Shorts.

### Three levels, three vocabularies

| Level | Where it lives | Outcome words |
|---|---|---|
| One video against its lane's line | This file; copied into each idea card's `success` | `pass`, `miss`, `too_early` |
| A format experiment | [`evals.json`](evals.json) | `adopt`, `iterate`, `drop` |
| A lane after many uploads (for example 14 Shorts) | The channel's Runbook | go, stop, or keep going; numbers set by Gabriel |

Per-video reads use 2 h, 24 h, 72 h and 7 d everywhere. The Comics Lane Truth Runbook's step 8 log (day 1, 7 and 28) should move to these windows; a day-28 read is still worth logging for long-form.

## 4. Pre-publish craft gates

These make a Short look as punchy as the 2D hits. They are set at the level of MationMan's "Why Did Thor Have to Die in Doomsday !?" (586,045 views), so they never reject a proven 2D Short. They are a quality floor, **not** a reach predictor: our own hits and stalls are not separated by pace or motion (the hits Red Hulk vs Doom and Superior Iron Man vs Doom change picture 8.4 and 3.3 times per 10 s; the stalls The Maker vs Doctor Doom and Will Iron Man Meet Thanos's Fate? 6.1 and 2.3).

| Gate | Line | The 2D hit (Thor) | Our first 2D Short (Spider-Man) | How to check |
|---|---|---|---|---|
| Camera move on every shot | A push-in or move on every shot; no static framing over 4 s | Push-in on almost every shot | Camera locked in all 16 shots | Scrub each shot; a slow push-in counts |
| Close-ups | Close-ups or inserts in at least 25% of one-per-second frames | 32% (about 18 of 57) | 0 of 49 | Count by eye on a one-frame-per-second contact sheet |
| Picture changes | At least 4.5 per 10 s, median shot 2.4 s or less; near-still frames 15% or fewer | 4.8 per 10 s; 10.3% near-still | 3.3 per 10 s; 26.9% near-still | ffmpeg commands below |
| Impact frames | At least 3 per Short, and one on every hit | 5 two-frame flashes | 0 | Frame-step every hit |
| Hook line | 10 words or fewer, one sentence, parses on one hearing, finished by 3 s; first action by 0.5 s; two household names spoken and on screen by 2 s | A plain question | Muddled: even speech-to-text misheard a word | Play it once to someone who hasn't read the script, or run speech-to-text: the hook must come back word for word |
| Headline gone by 4 s | On-screen headline for the first 4 s only, then a small section label such as "02/04" | Gone after about 4 s | A two-line title bar for all 48.5 s | Check the frame at 4.5 s |

Also required: -14 LUFS (plus or minus 1) with true peak at -1 dBTP or lower; the last frame matches the first; every fact cited from the storyline bank, with theories labelled as theories.

**Where they apply.**
- **Nuvo Cuts 2D, and any animated lane:** hard gates. EVAL-003 holds them constant.
- **Comic-panel and hybrid lanes** (Comics Lane Truth, Multiverse What Ifs, Multiverso): a checklist, not a block. Our own hit Superior Iron Man vs Doom ran 3.3 picture changes per 10 s.
- The hook and headline gates fit every lane. Where a gate clashes with a locked channel rule, the channel rule wins until Gabriel decides (for example the Comics Lane Truth page-framing rule, which open PRs 32 and 35 set differently).

**Measuring motion and picture changes** (one method for every video, run on the downloaded file):

```bash
# grey 72x128 frames at 10 fps: motion = mean absolute difference between consecutive frames (0-255);
# near-still = a difference under 1.0
ffmpeg -i video.mp4 -vf "fps=10,scale=72:128,format=gray" -f rawvideo video.gray
# picture changes = scene scores of 0.15 or more, merged within 0.15 s
ffmpeg -i video.mp4 -vf "select='gt(scene,0)',metadata=print:file=video.scene.txt" -an -f null -
```

For flat, dark 2D art under a fixed title bar, whole-frame scene scores miss real cuts. Count hard cuts as single-frame jumps inside the picture area (between the top bar and the captions) instead.

## 5. What not to use as a pass mark

Record these where useful. Never grade on them.

| Number | Why it fails as a pass mark |
|---|---|
| **Like rate** (likes per 1,000 views) | Our two hits had the lowest like rates: Red Hulk vs Doom 16.5 and Superior Iron Man vs Doom 15.8 per 1,000, against 17.9 to 51.7 for stalled Shorts. Book Reader's 1.72M-view Short has 11.5. Our Spider-Man Short fell from 22.7 to 20.4 in half an hour. A Short that travels reaches casual viewers who like less, so a like-rate floor punishes reach. |
| **Growth between 48 and 72 hours** | A hit gets most of its views early: Red Hulk vs Doom grew only 3.2% between 48 and 72 hours (18,898 to 19,512), about what stalled Shorts grow (2 to 5%). A growth floor would have failed the studio's best Short. |
| **Comments per 1,000 views** | On Super Geek Verso the comment rate falls as views rise (rank correlation -0.51 over 786 Shorts). Log comments for disputed-feat versus ideas, where the argument is the point; don't grade them. |
| **Subscribers** | Channel counts in `data.json` lag the public page (on Dec 26 the 14:00 ET refresh showed 7 for Nuvo Cuts; a public-page read at 13:37 ET had already shown 8), the channels are too small for a per-Short signal, and subscribers gained per video are Studio-only. |
| **The 24-hour read alone** | An early signal; a Short that is still being tested can change a lot by 72 hours. |
| **One Short** | Single Shorts are noisy: with fixed art, MationMan's Shorts vary 22-fold. Judge a style on several Shorts (EVAL-003 uses six). |
| **Lifetime views, or views per day at mixed ages** | They favour younger uploads. Always compare at the same age. Since 2025, public Shorts views count every replay, so short looping Shorts inflate against longer ones. |
| **Watch hours worked out from public numbers** | Views times length is an upper limit only; real watch time is Studio-only. |

**Existing line to revisit:** the Multiverse What Ifs pilot pass line ([PILOT_2026-12_RANKINGS_AND_PAYOFFS.md](../channels/multiverse-what-ifs/PILOT_2026-12_RANKINGS_AND_PAYOFFS.md)) requires a median of at least 30 likes per 1,000 views across the pilot's Shorts. That condition favours Shorts that stay small: our two hits ran 15.8 and 16.5 per 1,000, so the more pilot Shorts break out, the harder it is to meet. Suggest dropping it and keeping the views conditions; it is Gabriel's call.

## 6. Studio-only numbers stay private

**Studio-only:** watch time, average view duration, average percentage viewed, stayed-to-watch and swipe-away, retention curves, impressions and click-through rate, traffic sources, countries and audience, subscribers gained per video, and any revenue, RPM or CPM.

- Gabriel reads them in YouTube Studio. They stay in chat or the private store, filed under the same public video ID. They never go in this repo, its Pages site, PR descriptions, review comments, handoffs or commit messages.
- In public, write the conclusion without the number: "the hook held better than the old Shorts", not the percentage.
- **Guardrails already in the repo:**
  - `scripts/validate_evals.py` fails when a Studio field in `evals.json` has a value.
  - `scripts/check_privacy.py` blocks per-video Studio keys in `data.json`, plus revenue and earnings. Channel-level watch-hour totals are the one allowed exception.
  - Storyline cards carry public views only: `scripts/storylines.py validate` rejects Studio-only keys, and Studio numbers written into text.
- **When Studio is the only way to know:** EVAL-003's no-go branch (did the hook fail, or did reach?), whether old clip uploads ever cost Nuvo Cuts reach, and why the Comics Lane Truth long parts fell from 87 to 16 to 1 views at 24 hours. Gabriel checks these privately.
- **Cleanup:** three files on `main` still quote Studio stayed-to-watch percentages: `docs/STUDIO_STRATEGY.md` (line 75), `personas/multiverse-what-ifs.md` (line 45) and `channels/multiverse-what-ifs/STYLE_GUIDE.md` (line 36). Keep the household-name hook rule, remove the percentages, and keep the evidence privately with its sample size and dates.

## Sources

- **Our public views:** every committed `docs/data.json` refresh between Dec 18 20:12 and Dec 26 09:23 ET (28 distinct refreshes), read with the method in section 1. The Spider-Man Short's early reads come from `yt-dlp --no-cookies` on Dec 26 (13:23 to 14:15 ET) and the 14:00 ET refresh.
- **Outside channels:** `yt-dlp --no-cookies` reads on Dec 26, about 13:23 ET. MationMan: https://www.youtube.com/shorts/U-VzYdDpxJ8 (Thor). Book Reader: https://www.youtube.com/shorts/B_y6NJYZidw (Loki). ComicsThe1ne: the EVAL-001 snapshot in [`evals.json`](evals.json).
- **Craft measurements** (motion, cuts, close-ups, impact frames, hook) and the Nuvo Cuts lines: Claude's reference study of five Shorts against ours, Dec 26, 2026, using the commands in section 4. Summary for Grok: [handoff, Dec 26](../handoffs/from-arbiter/2026-12-26-claude-storyline-bank-and-honest-read.md).
- **Studio references in this repo:** [Super Geek Verso study](../handoffs/from-arbiter/2026-12-19-super-geek-verso-study.md), [gaming](../references/gaming/README.md) and [comics](../references/comics/README.md) sector references, the [Comics Lane Truth Runbook](../channels/comic-panel-recaps/RUNBOOK.md), and [Tests & Evals](tests-and-evals.md).
