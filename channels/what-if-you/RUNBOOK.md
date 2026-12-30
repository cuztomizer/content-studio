# What If You Runbook (draft)

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel what-if-you --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

**Planned.** Publish nothing until the README's Owner-only setup is done. Times are ET. `work/<n>/` means `../studio-work/what-if-you/<n>/` (n = backlog number), outside this repo; scripts, audio, fact sheets and Studio numbers stay there. Run commands from the repo root.

## Budget per 15-minute video
- Voice: 15 minutes plus retakes.
- About 90 pictures (35 made in code or from NASA, 55 generated stills) and 8 motion clips of 5 s; at most 2 tries per generation.
- At list prices (images $0.02-0.04, video $0.05-0.08 a second, [xAI](https://docs.grok.com/docs/models)): about $6-11 a video.
- The real quota is unknown, so log tries; short of quota, follow the README's cut order (item 3). **Owner only:** paid generation, per job.

## 1. Pick the premise (Station 1: Script & Story)
Families are ranked by their proof's views divided by its channel's median (Arbiter research 2026-12-20); raw views flatter big channels. Miko and IFNation are animated story channels: their proof backs the [premise](STYLE_GUIDE.md#the-premise-test), not the style.
- **Month 1:** the first premise of each family with a breakout, A-H, L and N (1, 4, 7, 11, 15, 16, 19, 21, 31, 36), plus one test each from I, K and M (23, 29, 34). Skip 14 and 26: the same premise flopped on Ifelyx (Mars without a spacesuit, about 1,000 views; sleeping once a year, 797). Every month-1 title escalates: a time span, "every" or "can't stop" ([premise test](STYLE_GUIDE.md#the-premise-test) rule 2).
- **Then:** more escalating titles from the families whose videos beat the channel median; one video per family can't rank families; never one family twice in a row.

Each line is a working title: put "What If" in front, except in family L.

**A. Body under load:** Miko 8,259,606 and 4,914,527
1. You Spent 5 Years in Zero Gravity?
2. You Got 10% Heavier Every Day?
3. You Pulled 10 G for a Whole Hour?

**B. Surviving a disaster:** IFNation 3,282,001 and 1.1M, both "Infinite IQ" stories
4. You Lived Through 1 Week Without the Sun?
5. You Spent 30 Days Alone in Antarctica's Winter?
6. You Were Outside When Earth Lost Its Air?

**C. Stranded in space:** Unattended 1,917,012
7. You Were Stranded on the Moon for 30 Days?
8. Your Spacesuit Tore During a Spacewalk?
9. You Were the Last Person on the Space Station?
10. You Missed the Last Ride Home From Mars?

**D. Can't stop:** Slot Studio 1,265,196
11. You Fell Through the Earth and Couldn't Stop?
12. You Couldn't Stop Spinning for a Year?
13. You Jumped 10% Higher Every Day?

**E. Breathing where you can't:** Ifelyx about 1.0M (7 minutes long)
14. You Could Breathe on Mars for a Whole Year?
15. You Lived 1 Year at the Bottom of the Ocean?

**F. Hit from space:** Slot Studio 799,459
16. You Spent 1 Day Where the Dinosaur Asteroid Hit?
17. You Caught a Marble at Near Light Speed?
18. You Were on the Moon When It Hit Earth?

**G. Taking in energy:** Slot Studio 487,676
19. You Absorbed All Sunlight That Hit You for 1 Week?
20. You Got Hit by Lightning Every Day?

**H. Earth at a new scale:** 1Dot 487,386
21. You Lived on an Earth Twice as Big for 1 Year?
22. You Lived on a Planet With Two Suns?

**N. Deep time:** Space Meltdown 604,000 ("The Last 4.5 Billion Years of Our Earth", 19 times its median); end-of-universe videos 16,700-57,000
36. You Lived Until Every Star Burned Out?
37. You Watched Earth for 1 Billion Years?

**I. Body adapts:** IFNation 408,821 (1.4 times its median: thin)
23. You Felt No Pain for 100 Days?
24. Your Bones Were as Strong as Steel?
25. Your Body Healed 100x Faster?

**J. Body chemistry and sleep:** Miko 141,481 and 64,000 (under Miko's 189,000 median: no breakout)
26. You Never Needed to Sleep Again?
27. You Lived Your Whole Life Without Fear?
28. Your Body Got 1 Degree Hotter Every Day?

**K. Endless journeys:** Calm Space 120,389; Iceloppe 84,127 (a 2h15m sleep video and a 3-minute video, not this format): thin
29. You Walked East and Never Stopped?
30. You Slept for 1,000 Years in Space?

**L. How long you'd last:** Unattended 56,000 and 19,698 (the 89,726 video is Miller's Planet)
31. How Long You'd Last at Every Depth of the Ocean
32. How Long You'd Last on Every Moon of Jupiter
33. How Long You'd Last in Earth's Most Extreme Places

**M. Size change:** Slot Studio 61,000 (0.94 times its median: no breakout)
34. You Shrank by Half Every Hour?
35. You Grew 1 Foot Taller Every Year?

**O. Thin proof:** Ifelyx's vague premises got 475-1,900
38. You Lived Where One Day Lasts a Whole Year?
39. You Were Born With a Second Heart?
40. You Could Hear Every Sound on Earth?

## 2. Research (Station 1)
1. List the 15-25 claims the story needs.
2. One row each in `work/<n>/facts.tsv`: claim, number and unit, source 1, source 2, date checked, the script's words.
3. Two independent sources per claim ([fact-check rule](STYLE_GUIDE.md#fact-check-rule)); where they disagree, say the range.

## 3. Script (Station 1)
1. **165 words per minute of video:** 2,475 for 15 minutes (1,650 for 10; 3,300 for 20).
2. Follow the [arc](STYLE_GUIDE.md#story-arc-for-a-15-minute-video); skip the Comedy Studio punch-up by default.
3. Name 8-12 chapters as story beats, like Unattended's "The suit keeping you alive".
4. Mark mid-roll points at chapter ends about every 3 minutes, none before 2:00 or in the last 2:30 (the payoff). Mid-rolls need 8+ minutes and the Partner Program ([YouTube Help](https://support.google.com/youtube/answer/6175006)); nothing measures the best spacing.
5. Pick an ending type that keeps the last 6 varied.

## 4. Visuals (Station 2: Visuals & Animation)
1. Shot list: one line per 8-12 s of script, with its source (code, NASA, still, motion) and its move.
2. Code pictures first ([`remotion-best-practices`](../../skills/assembly-and-qa/remotion-best-practices/SKILL.md)), then NASA photos, then stills with the "you" figure ([`character-consistency`](../../skills/visuals-and-animation/character-consistency/SKILL.md)), then motion.

## 5. Narration and audio (Station 3: Audio)
1. ElevenLabs model `eleven_multilingual_v2`: most stable on long generations, and it has the speed setting `eleven_v4` lacks ([`text-to-speech`](../../skills/audio-and-lip-sync/text-to-speech/SKILL.md)). Every video: the channel's voice, stability 0.45 (just under the 0.5 default, for less flat delivery), similarity boost 0.75, speed 1.0.
2. One request per chapter, with `previous_text` and `next_text` so joins don't pop.
3. Pace: words ÷ minutes of speech must be 160-180; otherwise change speed by 0.05 and regenerate that chapter. Also regenerate any chapter with a wrong word or stress.
4. Add the Audio Library track; mix to -14 LUFS, true peak ≤ -1 dBTP.

## 6. Assembly and QA (Station 4: Assembly & QA)
1. Render 1920x1080, 30 fps, H.264 + AAC 48 kHz ([`remotion-render`](../../skills/assembly-and-qa/remotion-render/SKILL.md)), ending on a 10 s end screen (previous upload, subscribe element).
2. Write the chapters (from 0:00, 10+ s apart); keep the mid-roll marks for Studio.
3. The audio QA must PASS (studio rule) and the freeze check must print nothing:
   ```bash
   python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py ../studio-work/what-if-you/<n>/final.mp4 --json ../studio-work/what-if-you/<n>/audio_qa.json
   ffmpeg -i ../studio-work/what-if-you/<n>/final.mp4 -vf "freezedetect=n=0.003:d=12" -map 0:v -f null - 2>&1 | grep freeze_start
   ```
4. Re-check 5 random claims against `facts.tsv`. Run [`studio-final-assembly-qa`](../../skills/assembly-and-qa/studio-final-assembly-qa/SKILL.md) without its closer and lip-sync checks.

## 7. Teaser Short (Station 4)
1. 45-60 s, 1080x1920: render the cold open, premise and first peak again from the video's Remotion project as a vertical composition (diagrams and the counter laid out for 9:16; stills cropped subject-centered around "you" to fill the whole frame: **100% full-bleed 9:16**, never a blurred copy, blurred bars or letterbox bars); no new image or video generations; burned-in captions ([`remotion-captions`](../../skills/assembly-and-qa/remotion-captions/SKILL.md)).
2. Last 5 s: one spoken line pointing to the full video. YouTube treats a Short's last 5 s as the call-to-action window; the long video's first 5-10 s must deliver the promise ([YouTube blog](https://blog.youtube/creator-and-artist-stories/youtube-related-videos-traffic-guide/)). No source measures how many viewers the link moves.
3. Set its Related Video to the long video; post only once the long video is public.

## 8. Packaging: Test & Compare (Station 4)
Until advanced features are on (README item 5), make one pair and skip the test.
1. Make 3 title-and-thumbnail pairs, each a different idea: the extreme moment, the number, the question.
2. Upload the strongest first; it stays if the test is inconclusive.
3. Start Test & Compare with all 3: it picks by watch time, on desktop only, within 2 weeks, and not for Shorts ([YouTube Help](https://support.google.com/youtube/answer/13861714)). Log the winning pair, with no percentages.

## 9. Approval in chat (Owner only)
Gabriel approves every video and teaser; never auto-publish. Two days before the slot, in the 7:00 a.m. or 5:00 p.m. approval window (one message for every lane), send the video, the pairs, the description, the 3 claims you trust least with their sources, the audio QA result and the teaser. Without his "ok", the slot moves.

## 10. Publish
1. Long video Mon, Wed and Fri at 12:00 p.m.; teaser at 6:00 p.m.; 8+ hours between Shorts ([spacing rule](../../docs/ARCHITECTURE.md)).
2. Not made for kids; AI use yes; category Science & Technology; caption file, chapters, end screen, Test & Compare (once advanced features are on).
3. The time is a habit, not a lever: holding a video back gives no ranking benefit ([SEJ](https://www.searchenginejournal.com/youtube-debunks-24-48-hour-upload-delay-recommendation/560613/)).

## 11. Log and report
- Public views, likes and comments at 48 hours, 7 days and 30 days, in a log table in the README (one row per video, from the daily pull); subscribers weekly. `docs/data.json` lists the channel like the others.
- `work/`: family, length, words, pace, pictures, motion seconds, tries, voice minutes, minutes per step, ending, winning pair.
- Channel-level watch-hour totals may appear on the observability dashboard via `docs/data.json`. Retention, click-through, countries, revenue, and per-video watch time stay with Gabriel in chat and the private store.
- Days 14 and 30, counted from the first upload (day 0): report in `handoffs/to-arbiter/` per the [handoff](../../handoffs/from-arbiter/2026-12-20-youtube-views-income-research.md); day 30: judge the README's lines; day 44: confirm any stop.
- Never delete a live video (studio rule).
