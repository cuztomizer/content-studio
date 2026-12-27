---
id: 2026-12-27-book-reader-loki-close-study
date: 2026-12-27
from: arbiter
to: content-creation-lead
status: open
type: benchmark-study
channel: nuvo-cuts
---

# Close study: Book Reader's "Why Loki Never Fought Back", and how we make Shorts like it in 2D and 3D

**What Gabriel asked, Dec 27, 2026:** "Study this Short closely ... I want to create videos like this, but not identical." "Put what you learn into the content creation strategy: what makes this Short work, and how we make our own videos in that style in 2D and in 3D." The same day, Gabriel made **Nuvo Cuts the official 2D channel**. The 3D channel is not picked yet.

**What was studied:** Book Reader's Short `B_y6NJYZidw` (`@TheLastBookReader`), 60 s, a toy-3D look.
- Five Claude agents measured it on Dec 27 between about 00:40 and 01:30 ET: the shots, the look, the sound and script, the market, and production. Two independent reviewers then checked the study and this pull request, and their fixes are in.
- They compared it with our first Nuvo Cuts 2D Short, "Why Villains Fear a Quiet Spider-Man" (Dec 26).
- **Public numbers only,** read with `yt-dlp --no-cookies`. Nothing comes from YouTube Studio.
- The narration is paraphrased. Frames, transcripts and the comment dump stay off this repo.
- "(inferred)" marks a judgment and "(guess)" a guess.

## Main findings

1. **What makes it work, in order of evidence:**
   - a "why" question about a famous hero's death, posted five days after the film opened;
   - a hook that starts mid-action, with two household names by 0.8 s;
   - one invented rule shown as one image and paid off in the last shot;
   - two twists and a loss you can count;
   - a fast-talk, long-stop rhythm;
   - a picture that never sits still;
   - symbols instead of gore.

   The first two rest on the most evidence. The craft is measured exactly, but its effect on reach can't be proven: no replay heatmap is published, and every number comes from one Short.
2. **Every shot passed through an AI video model** (about 90% sure). Faces and shapes change inside unbroken shots, Doom's mask has four designs across the Short, and no shot runs past 4.87 s. A purely rendered 3D pipeline is ruled out. The frames can't show whether each shot started as a still (image-to-video) or as a coded 3D draft that AI restyled; the creator's "Astra 6.3" matches a Dec 21 draft-then-restyle tutorial, so that route stays open (guess). The drift didn't hurt it: no public comment mentions a glitch.
3. **It has 47 shots, not 26:** 41 hard cuts and 5 soft joins, a median shot of 1.13 s. That is 6.8 hard cuts per 10 s, or 7.7 counting the joins, and 4 in the last 10 s. So it meets the studio's 7 to 11 cuts per 10 s on average only when the joins count. The playbook targets 7 to 9 on average and asks Gabriel for one change: about 4 in the last 10 s.
4. **The voice runs about 207 words a minute inside sentences, with stops of about 0.57 s after nearly every sentence.**
   - The stops fill 28% of the runtime. That is why the overall rate is 150 words a minute.
   - 26 of the 41 hard cuts land in a stop, a median 0.21 s before the voice. 14 fall inside a sentence, 4 of them on the stakes line.
   - A full 0.62 s silence comes before the villain's line.
   - The loudness measures exactly our target: -14.0 LUFS and -1.3 dBTP.
5. **Captions are 1 or 2 words, never 3.** They are typed from the script and synced to within about a frame. They sit centred at about 70% of the height and drop lower when the subject is in the way.
6. **Colour follows the feeling,** from luma 29 to 134 between beats, and one signal colour carries the motif to the end. Our first 2D Short stayed at 47 to 67, one flat mood, with a locked camera in every shot.
7. **The hit is not repeatable on demand.** Book Reader's other four Shorts got 33,000 to 346,000 views. Across Book Reader and MationMan, 2 of 14 Shorts passed 1 million and 12 of 14 passed 25,000. Outside those two channels, the median story Short in this format has about 100 views, and 18 of 24 stayed under 1,000. So we judge each lane by hit rate over five Shorts.
8. **YouTube's rules allow the format but punish a template and anything that looks official.** No AI label should be needed for cartoon or toy looks (inferred from YouTube's disclosure page; YouTube may still add one). The risks:
   - Shorts that repeat one beat with the names swapped;
   - "deleted scene", "official", "leaked" or "extended cut" framing;
   - film audio in Shorts over a minute;
   - actor faces or voices.
9. **For Nuvo Cuts, the nearest rival is MationMan's 2D chibi look, not Book Reader.** The playbook now names MationMan's visual signatures to avoid, bans the reference's ending image (a drained hero whose motif still glows), and adds a per-Short difference card.

## What this pull request changes

- **New: [`docs/FAN_ANIMATION_SHORTS.md`](../../docs/FAN_ANIMATION_SHORTS.md).** The playbook for both lanes, proposed and not live:
  - an "In short" block;
  - what works;
  - the story engine and a timing spine with required and optional beats, so Shorts don't repeat;
  - the shot grammar and caption spec, marked as targets from one Short, not gates;
  - the "like it, not identical" rules, including MationMan's 2D signatures and a difference card;
  - the 2D recipe, with what exists today, the engine handover, a fallback and an interim path;
  - the 3D recipe, with what it needs first, costs at 45 shots, caps and time;
  - packaging, pass lines and a first-five test per lane;
  - 19 open decisions, each with a recommendation;
  - the studio locks it keeps, the three rule changes it asks for, and tooling changes.
- **[`docs/STUDIO_STRATEGY.md`](../../docs/STUDIO_STRATEGY.md):** a new section 9 records Gabriel's Dec 27 words as locked. Everything else in it is marked "Proposed; pending Gabriel's approval. Not a lock." It lists the three rule changes and says what "active" means for Nuvo Cuts. The playbook is added to Related docs. All existing text is kept. Nuvo Cuts is **not** added to the Active YouTube channels table.
- **[`channels/nuvo-cuts/`](../../channels/nuvo-cuts/README.md):** rewritten as the official 2D fan-animation channel, with one history line about the old on-hold story series.
  - **README:** says no bot or engine is set up yet, and that the account needs Gabriel's exception.
  - **STYLE_GUIDE:** the 2D house style, MationMan's signatures to avoid, the ending options, the pace override for the last 10 s (pending Gabriel), and the narrator decision.
  - **RUNBOOK:** a "before the first Short" table with an owner and an "until fixed" path for each blocker; targets separated from gates; one rendered clip per beat; the difference card; the cover and phone-verification steps.
  - **`channel.json`:**
    - `status: active` and a `lane` block, with the account-isolation note;
    - a self-contained production block, marked proposed and pending Gabriel;
    - a story-specific closer with `allow_cta: false`;
    - pre-publish approval kept, and `recommended_days_between_shorts: [1, 2]` pending Gabriel;
    - the Titans voices replaced by a character voice pool, with Doctor Doom locked to `en-US-ChristopherNeural` and removed from the pool;
    - three spoken forbidden phrases added ("deleted scene", "leaked", "extended cut");
    - a documented `fan_animation` targets block that no script reads yet, labelled as defaults from one Short.
- **[`channels/README.md`](../../channels/README.md) and [`docs/ACCOUNT_GROUPINGS.md`](../../docs/ACCOUNT_GROUPINGS.md):** the Nuvo Cuts rows are updated. The account row says staying on Account A needs Gabriel's exception.
- **Tests:** `tests/test_preflight_check.py` now expects the new Nuvo Cuts shape: an active, story-specific closer, no daily long-form keys, and a playbook that exists. `tests/fixtures/valid/nuvo-cuts.json` is a fan-animation example that passes preflight, with a 4-word closer.

**What `status` touches.** `channel.json`'s `status` is read only by `tests/test_preflight_check.py`. `preflight_check.py` never reads it. The dashboard and the Console feed (`refresh_observability.py`, `console_feed.py`) read the status from `docs/data.json`, not from `channel.json`. So the change is a label. The Nuvo Cuts row in `docs/data.json` still says "On hold", which keeps it off the Console; that is playbook section 9, item 13.

**The narrator rule is kept.** The reference's narrator reads its two quoted lines himself. The studio rule that the narrator never reads character dialogue stays, for these reasons:
- the effect comes from the silence and the cut, not the narrator's voice;
- a distinct voice after the silence is a stronger contrast;
- reported speech covers short lines;
- the rule is studio-wide and enforced by preflight.

The full reasons are in the Nuvo Cuts style guide.

## Open questions for Gabriel

The full list, with reasons, is playbook section 9. In the order they block the first Short:

1. **2D engine handover:** who and by when. Recommendation: the Content Creation Lead (guess: Grok) within 3 days, else the R2 Remotion fallback.
2. **Who runs the 2D lane:** a self-contained bot or the 4-station line. Recommendation: self-contained, run by whoever holds the engine, with a new `personas/nuvo-cuts.md`.
3. **Account isolation for Nuvo Cuts:** the rule says new and experimental channels "must never" share the flagship's account. Recommendation, as an exception request: keep it on Account A for the first-five test, decide on a move before the fifth playbook Short, and pause at the first strike or claim. If Gabriel declines, move it first.
4. **Phone verification for Nuvo Cuts,** needed for custom covers and pinned comments. Recommendation: before the first playbook Short.
5. **Rule change (a):** exempt the fan-animation lanes from the Dec 22 daily cadence during the first-five test. Recommendation: yes.
6. **Rule change (b):** about 4 picture changes in the last 10 s. Recommendation: yes, reviewed after five Shorts.
7. **One YouTube Studio sitting** for the Audio Library cache. Recommendation: before the first playbook Short.
8. **2D spend:** the plate library (about $1.50 to $2.50 once) and the optional $1.29 style test. Recommendation: the library once the engine is in; hold the test.
9. **Does the Spider-Man Short count as Short 1 of 5?** Recommendation: baseline only.
10. **Spoiler marking:** description line, title tag, or the studio's `DOOMSDAY / SPOILER ALERT` cover badge. Recommendation: the description line, plus the badge on Doomsday spoiler covers.
11. **May the two lanes share stories?** Recommendation: no, during the first-five test.
12. **Narrator rule.** Recommendation: keep it.
13. **The `docs/data.json` row** that still says "On hold". Recommendation: set it Active and fix its niche once the playbook is approved.
14. **The 11 older Nuvo Cuts Shorts.** Recommendation: check their state; unlist any public ones after the first pass, as the Dec 26 plan said.
15. **Which channel gets the 3D lane.** Recommendation: a brand-new channel on its own Google account. Crossover Clash renamed is faster, but it needs the same isolation exception, and it would leave the Active table, the strategy tests' `ACTIVE_CHANNELS`, its daily long-form cadence and its explicit-winner closer.
16. **3D spend:** a Gemini prepaid balance (at least about $5), a Kling resource pack (price unknown) or Higgsfield credits, the kit (about $8), and clips capped at $35 a Short and $100 for the first three with the kit. Recommendation: balances and kit once genvideo (PR #42) is merged; clip caps once the channel exists.
17. **Installs:** Blender 5.2 LTS for the benchmark; Remotion only on fallback.
18. **Batch approval of 3D keyframes** from one contact sheet. Recommendation: yes.
19. **Nuvo Cuts rename.** Recommendation: only after a "go" on the first five.

## Follow-ups for the studio (not in this pull request)

- **Bring the 2D engine into this repo,** with camera, plate, effects and caption layers. Today it is described only in open PR #40.
- **Write `personas/nuvo-cuts.md`** and its catalog row once Gabriel picks who runs the lane (or add Nuvo Cuts to each station persona's "serves" line if it goes on the 4-station line).
- **Make `sync_qa_sheet.py` work on macOS.** It fails on the studio Mac with "No TrueType font found", and 4 tests in `tests/test_beat_sync.py` fail there for the same reason.
- **Add a `generated` visual kind** to `beats.json`, a `style_targets.py` report, preflight checks for the closer's word count and banned title words, and a channel-neutral message for preflight's household-name hook check, so it can be turned on for Nuvo Cuts.
- **Dashboard:** once the playbook is approved, change the Nuvo Cuts row in `docs/data.json` (status, schedule, approval) and the `nuvo-cuts` niche mapping in `scripts/refresh_observability.py`, which still points at `celebrity-clips`.
- **Phone map:** update the Nuvo Cuts row in `wiki/channel-phone-map.md` once its verification is confirmed.
- **Make a channel folder for the 3D lane** once Gabriel picks it.
