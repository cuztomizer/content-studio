# Comics Lane Truth Style Guide (draft)

Draft Style Guide for **Comics Lane Truth** (`@comicslanetruth`), the real-comic-panel Shorts channel. Rules come from handoff `bench-2026-12-19-infinite-versus` and its answer `ans-2026-12-19-infinite-versus-study`. Numbers marked A or B were measured on the two benchmark Shorts (A: Invisible Woman Outsmarts Kang, 125 s; B: Reed Richards Becomes Four-Dimensional, 102 s).

**This is a format, not a hit formula.** On the benchmark channel a Short with the same look, voice and pace got 41K views. The look gets a Short into the game; the story decides the rest.

Canonical standing rules: [`RULES.md`](../../RULES.md). Pre-ship gate: `python3 scripts/pre_publish_check.py --manifest <release_manifest.json>`.

## Feel and identity
One complete comic-book story per Short, told fast by one narrator over the comic's own panels. No host, no recurring character of ours, no closer line. The story is the star. Narrator: Brian (`en-US-BrianMultilingualNeural`).

## Ending (Gabriel, Dec 22, 2026)
- Every Short ends with a tight, **story-specific closer** that explains the stakes and either lands the final story beat or pumps the exact next part.
- **No Subscribe CTA and no Doom closer.**
- Never use `"Subscribe... or face my displeasure."` or `"Suscríbete... o enfrenta mi ira."`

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
- Third-person narration only. No "you", no questions to the viewer, no quoted dialogue. (A summary Short opens with its title question; see "Summary variant" below.)

## Visual standards
- Shorts: **1080x1920, 30 fps**, vertical. Full-bleed: **0 bars, 0 blurred borders**.
- Vertical 9:16 framing fits the full comic page width to **1080px**, centers the active panel vertically, and lets surrounding panels fill top and bottom with **no black bars**.
- Long-form: **1920×1080, 30 fps**, clean 16:9, **NO burned-in captions**, matching `.srt` closed-caption track.
- Capture untouched real comic panels from `https://www.marvelcomicsapp.com`. Never AI-generated comic art. Never legacy `read.marvel.com`.
- Face-safe framing: never over-zoom so heads or faces are cropped. Zoom out so faces stay clearly visible. Tight zoom-ins stay selective for key dramatic beats.
- Keep the active panel readable. The comic's own lettering stays: balloons, caption boxes, sound effects. Nothing is drawn onto the art. No watermark or logo. Surrounding panels may fill the top and bottom of the 9:16 frame when the full page width is fitted to 1080px.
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
- FULL STORY dramatic reading + mega-cut format for full arcs: cold open straight into page 1, theatrical panel-by-panel narration plus brief transformative commentary, dedicated post-reading closer.
- Fast-cut eval formats keep narration and cuts at a watchable pace. No +45% speedup.
- Check every proper name by ear before the render. The benchmark's mispronounced villain name drew dozens of mocking comments.
- Final mix at **-14 LUFS**, true peak <= -1 dBTP. The benchmarks sit near -25 LUFS; do not copy that.
- Mandatory audible-audio QA pass.
- **No post-hoc lip sync** (studio rule; nothing here has a mouth to sync).
- Stop within **0.5 s** of the last story word. No Subscribe CTA, outro, end card, or Doom closer. The Short ends on the story-specific closer.

## Title and description
- Title: one named character, present-tense verb, the event. **<= 40 characters**, short and punchy, fully readable without truncating. Same rule for long-form. No hashtag or emoji. State the event, not how it happens.
- Shorts thumbnails keep every title word, badge, and key face inside the desktop-safe center vertical zone, at least **18%** from the top and bottom of the 9:16 frame.
- If a Short promotes a paired long-form episode, the closer pumps that same full episode, not a future Part 2 that is not live yet.
- Description ends with **3 to 5 targeted, niche-relevant hashtags**. Never fewer than 3, never spammy. Never put hashtags in the title. If the film name does not fit the title, a film hashtag such as #AvengersDoomsday may sit in that bottom hashtag line.

## Summary variant: "What is X?" (pilot)
From handoff `bench-2026-12-19-iora-lab-battleworld-summary` and its answer [`ans-2026-12-20-iora-lab-battleworld-study`](../../handoffs/from-arbiter/2026-12-20-iora-lab-battleworld-study.md). The model is Iora Lab's "What is Battleworld?" (66 s; 5.3M views on Instagram and 616K on YouTube at 2 days old). It stays a pilot until the summary pass line in the [Runbook](RUNBOOK.md) (step 0) says go. For summary Shorts, the lines below replace the matching rules above; every other rule stands.

- **Subject: one comics thing (a place, a being, an event) that Avengers: Doomsday has just shown or named,** such as Battleworld or God Emperor Doom. Before scripting, confirm from a published plot summary or review that the film shows or names X, and log the link (Runbook, step 1); the study did not check the film. Skip a subject whose recent search results already flop (Runbook, step 1). Why: viewers arrive from the film with a question. Evidence: Iora Lab's 7 explainers, all posted December 10-20 around the opening, have a median of 1.1M Instagram views, against 12.0K for its 19 matchups and physics what-ifs, 10 of which also name Avengers: Doomsday in their YouTube titles (on YouTube: 33.2K against 2.0K; its 5 "What is"/"Who is"/"How does X end" explainers alone, 13.6K, three under a day old); 11 of the 14 top comments on the target talk about the film. In YouTube search in December, small channels' Battleworld Shorts had a median of 3.6K views (6 of 16 passed 10K); their incursion Shorts, 750 (0 of 10).
- **Only while a film, trailer or show raises the question.** No evergreen "What is X?" Shorts. Why: explainers were Super Geek Verso's weakest format, and on the comic benchmark they sat among the titles that never reached 500K; neither study checked whether they were tied to an event. Every Iora explainer went up around the film's opening (INFERENCE: the event is what makes the question worth asking). Evidence: Super Geek Verso's explainers had 0.67x their month's median (28 Shorts); the comic benchmark's 19 titles not about one named character, explainers among them, never reached 500K.
- **The script still tells one story: one named character's peak event inside X.** Score the story checklist on the story, not the title, before scripting, and check point 1 again on the script; point 1 is met when that character is named by the end of the sentence after line 1 (the target names Doom in its third sentence, at 9 s). Why: the target is the story of Doom becoming a god, told through a question. Evidence: it names Doom at 9 s and holds its turn ("But Doom missed someone") until 76% of the speech; in the comic study, titles centred on one named character's peak event had a median of 429K views against 79K for the rest. That test scored titles: "What is Battleworld?" scores 0 on point 1 there, and scoring the script instead is untested (the pilot tests it).
- **Title: "What is X?"** ("Who is X?" or "How does X end?" for a person or an event). <= 40 characters, no hashtag or emoji. Add the film's name if it still fits; otherwise put #AvengersDoomsday in the description. Why: the title is the viewer's own question. Evidence: Iora's best YouTube Short is titled "What is Battleworld in Avengers Doomsday?"; 5 of its 7 explainers are titled with a "What is", "Who is" or "How does X end" question. (Its "Who would win?" matchups are questions too and stayed near its median, so the question shape alone is not the lever; 10 of Iora's weak Shorts also named the film, so the name alone is not the lever either.)
- **Line 1, from 0.0 s: the title question, then a one-line answer that starts "In the comics," and gives the strangest fact** ("What is Battleworld? In the comics, it's what's left after every universe dies."). This is the only question allowed. For "How does X end?", the answer line gives the strangest fact about the ending, not who wins or how (not "Doom loses everything to Reed Richards"); the outcome stays after 70% of the runtime (Runbook, step 2). Why: the viewer gets the answer at once and knows it comes from the comics. Evidence: the target opens this way, and the caption of Iora's second-best reel has the same shape ("How does Secret Wars end? In the comics, Doom loses everything to Reed Richards."); Super Geek Verso's best same-day Short opened on its title question.
- **Frame 1: the comic's clearest panel of X, cropped to 9:16. The last line plays over the same panel.** The 0.5 s stop still holds: no tail. Why: the Short ends where it began, so the automatic replay starts on the hook. Evidence (weak): the target ends on its opening picture and caption; the best of Super Geek Verso's four same-day Shorts was the only one to return to its opening image.
- **Last line: one sentence that says what X really was** ("...so Battleworld was a whole planet, built on one man's grudge."). Then stop: it is the story's final beat, with no call to action. Why: it closes the title's question. Evidence: the target ends this way; Super Geek Verso's target ends on its verdict.
- **60-80 s: about 200-270 words** at the channel's 190-230 words per minute; if the two disagree, the time wins. Why: the model's length; no benchmark shows that length itself matters. Evidence: Iora's 7 explainers run 57-76 s; the target is 66 s and 215 words at 202 words per minute.
- **Present tense is allowed for what X is; the story stays in past tense.** Evidence: the target uses present tense for what Battleworld is and for most of its story ("Doom steals their power"); this channel keeps past tense for the story, as A and B do.
- **Unchanged:** real comic panels only, never generated pictures; the ALL-CAPS captions with the yellow word; 3.5-4.5 panel changes per 10 s; sweeping orchestral music from the YouTube Audio Library with zero SFX; -14 LUFS; nothing drawn onto the art, so no "In the comics" tag (say it in line 1). Why: the look did not make the hit. Evidence: on Iora's own account the same AI-labelled art drew 1.4K to 5.3M views per reel; the comic study ruled out caption style; the target is already close to this channel's pace (22 shots in 66 s, 3.3 per 10 s; 202 words per minute).

## Do's
- Score and log the story before scripting.
- Record the narration before timing the panels: a panel lasts as long as its words.
- Keep one licensed caption font for every Short.
- Log every Short before and after upload (Runbook step 8).
- Judge the format on 14-20 Shorts.

## Don'ts
- Don't add bars, blur fills, full pages, title cards, logos or watermarks.
- Don't add sound effects, and don't use music from outside the YouTube Audio Library.
- Don't add a Subscribe CTA, outro, or Doctor Doom closer.
- Don't over-zoom comic panels so heads or faces are cropped.
- Don't use AI-generated comic art or legacy `read.marvel.com`.
- Don't put page images in this repo.
- Don't judge the format, or any rule here, on one Short.
- Don't add or fix lip sync in post-processing on already-generated video (studio rule).
