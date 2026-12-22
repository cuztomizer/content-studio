# Comics Lane Truth Style Guide (draft)

Draft Style Guide for **Comics Lane Truth** (`@comicslanetruth`), the real-comic-panel Shorts channel. Rules come from handoff `bench-2026-12-19-infinite-versus` and its answer `ans-2026-12-19-infinite-versus-study`. Numbers marked A or B were measured on the two benchmark Shorts (A: Invisible Woman Outsmarts Kang, 125 s; B: Reed Richards Becomes Four-Dimensional, 102 s).

**This is a format, not a hit formula.** On the benchmark channel a Short with the same look, voice and pace got 41K views. The look gets a Short into the game; the story decides the rest.

## Feel and identity
One complete comic-book story per Short, told fast by one narrator over the comic's own panels. No host, no recurring character of ours, no closer line. The story is the star.

## Ending (Gabriel, Dec 19, 2026)
- Every Short ends cleanly on the **final story beat or twist**.
- **No CTA and no Doom closer**, so the Short loops naturally.
- Never use `"Subscribe... or face my displeasure."` or `"Suscríbete... o enfrenta mi ira."` That slogan is exclusively Doctor Doom's line on Multiverse What Ifs / Multiverso, spoken only by Doom himself.

## Story choice
- One complete, self-contained story per Short, usually one issue. Log series and issue.
- Score every candidate on the checklist before scripting. Log the score and one line of proof per point.
- **Points 1 and 2 are required.** They passed a blind test on the benchmark channel: with titles scored by two coders who could not see views, 31% of full-story Shorts with both points passed 1M views, against 4% of the rest (26 against 78 Shorts). Titles not centred on one named character (teams, duos, explainers): 19 Shorts, none reached 500K.
- **Points 3 to 6 are logged, not required.** They were built on 6 videos and are untested. Our own Shorts decide whether they hold.

### Story checklist (1 point each)
1. One named character (hero or villain) is the title's subject. Team or duo: 0.
2. A peak event: an impossible feat, a win over a top villain, a death or return, a long-awaited life moment. Chore or errand: 0.
3. A world, a timeline or all life at risk, said aloud.
4. One idea that breaks a rule of reality.
5. A panel showing that idea with the title character in it.
6. The main answer held past **70%** of the runtime, then a reversal, a sacrifice or a bigger threat.

## Tone boundaries
- Family-friendly by default: **no swearing**; skip gory panels. The owner may set this differently for this channel.
- Third-person narration only. No "you", no questions to the viewer, no quoted dialogue.

## Visual standards
- **1080x1920, 30 fps**, vertical. Full-bleed: **0 bars, 0 blurred borders, 0 full pages**.
- One cropped panel at a time. The comic's own lettering stays: balloons, caption boxes, sound effects. Nothing is drawn onto the art. No watermark or logo.
- **3.5-4.5 panel changes per 10 s** (A: 45 panels in 125 s; B: 46 in 102 s). No panel held longer than about 4 s.
- Every panel moves. Pan across it; zoom rarely (A zooms on 8 of 45 panels, B on 1 of 46). Hard cuts by default.
- The panel shows what the narrator is saying: about one clause (8 words) per panel.
- **Frame 1** is the story's strangest panel, with the title character in it. Voice and caption start within **0.1 s**. No intro, logo or title card.
- Captions: burned in, one line at **50% of frame height**, **1-3 words** at a time, heavy slanted comic capitals in one licensed font (cap height about 55 px), white with a soft dark shadow. **The word being spoken turns yellow**, every word in turn. No caption gap over 0.5 s.
- **Strong custom vertical thumbnail** for every Short.
- Nothing is animated, so no mouth movement exists to sync.

## Audio standards
- One narrator, third person, past tense, **190-230 words per minute** (A 212, B 224).
- **No silence of 0.3 s or more** (test the final mix at -30 dB).
- **Sweeping orchestral music bed** under the dramatic narration (@theissue_one style, locked Dec 21, 2026). The track must come **only from the YouTube Audio Library** (no Pixabay, no code-generated scores).
- **Zero SFX**: no explosions, lasers, footsteps or other sound-effect clutter.
- Check every proper name by ear before the render. The benchmark's mispronounced villain name drew dozens of mocking comments.
- Final mix at **-14 LUFS**, true peak <= -1 dBTP. The benchmarks sit near -25 LUFS; do not copy that.
- Mandatory audible-audio QA pass.
- **No post-hoc lip sync** (studio rule; nothing here has a mouth to sync).
- Stop within **0.5 s** of the last story word. No call to action, outro, end card, or Doom closer. The Short ends on the final story beat or twist so it can loop.

## Title and description
- Title: one named character, present-tense verb, the event. **Under 40 characters.** No hashtag or emoji. State the event, not how it happens.
- Description: the title alone is enough (the benchmark uses nothing else, and no tags).

## Do's
- Score and log the story before scripting.
- Record the narration before timing the panels: a panel lasts as long as its words.
- Keep one licensed caption font for every Short.
- Log every Short before and after upload (Runbook step 8).
- Judge the format on 14-20 Shorts.

## Don'ts
- Don't add bars, blur fills, full pages, title cards, logos or watermarks.
- Don't add sound effects, and don't use music from outside the YouTube Audio Library.
- Don't add a CTA, outro, closer line, or Doctor Doom's `"Subscribe... or face my displeasure."`
- Don't put page images in this repo.
- Don't judge the format, or any rule here, on one Short.
- Don't add or fix lip sync in post-processing on already-generated video (studio rule).
