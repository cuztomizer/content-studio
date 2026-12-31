# Nuvo Cuts — Study of @MationMan082

Studied December 31, 2026 (snapshot around 1:35 AM ET). This file is for Nuvo Cuts only. It records reusable patterns in original wording; do not copy this creator's scripts, dialogue, character designs or artwork. The changes below are **proposed tests**. Existing Nuvo rules, including Gabriel's later instructions, remain in force.

## Sources and method

- **[S1]** Public YouTube channel and [About page](https://www.youtube.com/@MationMan082/about), read directly and through web fetch: subscribers, public video count, channel views and join date.
- **[S2]** `yt-dlp --flat-playlist --dump-single-json` on the channel's [Videos](https://www.youtube.com/@MationMan082/videos) and [Shorts](https://www.youtube.com/@MationMan082/shorts) tabs. The channel has no Streams tab. These tabs determine which uploads are Shorts and which are long-form.
- **[S3]** `yt-dlp --skip-download --dump-single-json` for each of the 14 public videos: title, duration, views, likes, comments, upload timestamp, description and available audio-language tracks.
- **[S4]** English auto-captions for all 14 videos. YouTube initially rate-limited three caption requests; all three succeeded on retry.
- **[S5]** Visual inspection of the 14 thumbnails shown on the channel tabs, plus public YouTube storyboard preview images for the top five, the long-form and three additional Shorts (#8, #11 and #14). Storyboards are low-resolution samples, roughly one frame per 1–2 seconds for Shorts and every 5 seconds for the long-form.

No video or audio files were downloaded and no paid credits were used. Narration findings come from captions, not from listening; the narrator's voice identity, timbre and production tool are unknown. Individual viewer comments could not be retrieved. Web searches did not provide additional reliable statistics for this exact channel.

**Comparison baseline:** Nuvo Cuts `START_HERE.md`, `channels/nuvo-cuts/RULES.md`, `VIDEO_STRUCTURE.md`, `CREATION_GUIDE.md`, `DO_AND_DONTS.md`, `LANE.md` and `REFERENCE/REFERENCE.md` on the `lane-isolation` branch ([d9cf4b7](https://github.com/cuztomizer/content-studio/tree/d9cf4b78ec2a02ab20a0db210564b0dcd0458dc0/channels/nuvo-cuts)), plus Gabriel's later instructions from December 29–30, 2026. On `main`, the Nuvo folder still contains the older channel documentation.

## Channel numbers

| Metric | Result | Source |
|---|---|---|
| Subscribers | 2.31K on the About page; 2,310 in video metadata | S1, S3 |
| Public videos | 14: 13 Shorts (92.9%) and 1 long-form (7.1%) | S1, S2 |
| Views across listed videos | 4,957,800: Shorts 4,956,240 (99.97%), long-form 1,560 (0.03%) | Sum of S3 |
| Channel-level views | 4,830,444; differs from the sum of individual videos. The cause of this discrepancy is unknown | S1 |
| Channel created | June 3, 2025 | S1 |
| Active upload period | All 14 public uploads are from December 22–30, 2026 | S3 |
| Cadence | At least one upload on each of 9 consecutive days; 14 uploads = 1.56 per day. Three days had 2 uploads, one had 3 (Dec 23), and five had 1. December 27–30 had one per day | S3 |
| Typical Short length | Median 75 seconds; range 57–128 seconds | S3 |
| Long-form length | 9:59, in six chapters | S3 |
| Short views | Median 48,931 | S3 |
| Concentration | Top 3 videos have 4,447,477 views, 89.7% of all listed views. #1 alone has 3,210,719 | S3 |
| Languages | 13 videos list audio tracks in 21 languages; the earliest Short lists 17 | S3 |

The channel is very new as a Marvel creator, and almost everything it published is tied to Doctor Doom and Avengers: Doomsday. This is a small sample; the patterns below are correlations, not proof of what caused the views. The channel bio describes generic superhero stories and does not reflect the actual Doctor Doom focus.

**Views per day** = views ÷ elapsed time since the exact upload timestamp, in fractional days. The newest upload was only about 10.6 hours old, so its daily rate is an extrapolation. Times are US Eastern.

### All 14 videos by views

The requested top 15 cannot be filled because only 14 public videos exist.

| Rank | Title | Type | Length | Views | Uploaded | Views/day |
|---:|---|---|---:|---:|---|---:|
| 1 | [(Doomsday Spoilers) Why Did Thor Have to Die in Doomsday !?](https://www.youtube.com/watch?v=U-VzYdDpxJ8) | Short | 0:57 | 3,210,719 | 2026-12-25 14:29 ET | 587,781 |
| 2 | [Why Loki Let Doom Win (Doomsday Spoilers ?!)](https://www.youtube.com/watch?v=paNiuPKvqhg) | Short | 1:01 | 989,117 | 2026-12-28 16:00 ET | 412,287 |
| 3 | [(Doomsday Spoilers) Why is Spider-Man the only one hero Doom could not erase ?!](https://www.youtube.com/watch?v=neysWGoYs-4) | Short | 1:18 | 247,641 | 2026-12-29 14:35 ET | 169,835 |
| 4 | [What if Loki never lost to Dr Doom it was his plan ?! (Doomsday Spoilers !!)](https://www.youtube.com/watch?v=ykbxYg6afp8) | Short | 1:35 | 211,205 | 2026-12-24 12:47 ET | 32,330 |
| 5 | [What if Thanos uses Time stone to kill Doom](https://www.youtube.com/watch?v=LGKAnBbh_5U) | Short | 2:08 | 58,613 | 2026-12-23 01:19 ET | 7,317 |
| 6 | [What if Thor didn't hesitate while killing Dr Doom ?!](https://www.youtube.com/watch?v=Ql2Pz3-JVf4) | Short | 1:25 | 49,466 | 2026-12-24 03:34 ET | 7,151 |
| 7 | [Why did Loki lose to Dr Doom and Died](https://www.youtube.com/watch?v=LBP3UVrvThM) | Short | 1:01 | 48,931 | 2026-12-23 16:30 ET | 6,632 |
| 8 | [(Doomsday Spoilers) What If Everything in Doom's Battleworld Was Fake?](https://www.youtube.com/watch?v=pC0azBXaiGM) | Short | 0:59 | 46,827 | 2026-12-26 15:56 ET | 10,638 |
| 9 | [What if only Tony Stark can Stop Dr Doom](https://www.youtube.com/watch?v=pWgZYROHlEo) | Short | 1:43 | 34,443 | 2026-12-23 07:09 ET | 4,434 |
| 10 | [Why did Dr Doom bury Tony Stark Variants ?! ( Doomsday Spoilers! )](https://www.youtube.com/watch?v=j3dtlrlb1OY) | Short | 1:23 | 31,103 | 2026-12-25 02:26 ET | 5,215 |
| 11 | [Will you become this Villain? (Tragic Origin)](https://www.youtube.com/watch?v=baTEqCJK1jI) | Short | 1:00 | 23,819 | 2026-12-27 14:34 ET | 6,887 |
| 12 | [What if only Tobey's Spider-Man Survived the Incursion](https://www.youtube.com/watch?v=Ro3K1cYcJM8) | Short | 1:15 | 2,842 | 2026-12-22 15:16 ET | 337 |
| 13 | [What If You Were Born As Doctor Doom?!](https://www.youtube.com/watch?v=AhVYMRouSJ0) | Long-form | 9:59 | 1,560 | 2026-12-26 06:14 ET | 325 |
| 14 | [(Doomsday Spoilers) Why Everyone Blames Captain America.… Until They Remember This](https://www.youtube.com/watch?v=AFdgN6j_KcY) | Short | 1:12 | 1,514 | 2026-12-30 14:55 ET | 3,408 |

### 10 most recent uploads

Engagement below is likes / comments [S3]. `—` means the metadata did not return a value.

| Title | Length | Views | Uploaded | Views/day | Likes / comments |
|---|---:|---:|---|---:|---:|
| [(Doomsday Spoilers) Why Everyone Blames Captain America.… Until They Remember This](https://www.youtube.com/watch?v=AFdgN6j_KcY) | 1:12 | 1,514 | 2026-12-30 14:55 ET | 3,408 (under 1 day old) | 53 / 6 |
| [(Doomsday Spoilers) Why is Spider-Man the only one hero Doom could not erase ?!](https://www.youtube.com/watch?v=neysWGoYs-4) | 1:18 | 247,641 | 2026-12-29 14:35 ET | 169,835 | 6,125 / 56 |
| [Why Loki Let Doom Win (Doomsday Spoilers ?!)](https://www.youtube.com/watch?v=paNiuPKvqhg) | 1:01 | 989,117 | 2026-12-28 16:00 ET | 412,287 | — / — |
| [Will you become this Villain? (Tragic Origin)](https://www.youtube.com/watch?v=baTEqCJK1jI) | 1:00 | 23,819 | 2026-12-27 14:34 ET | 6,887 | 788 / 10 |
| [(Doomsday Spoilers) What If Everything in Doom's Battleworld Was Fake?](https://www.youtube.com/watch?v=pC0azBXaiGM) | 0:59 | 46,827 | 2026-12-26 15:56 ET | 10,638 | 1,185 / 21 |
| [What If You Were Born As Doctor Doom?!](https://www.youtube.com/watch?v=AhVYMRouSJ0) | 9:59 | 1,560 | 2026-12-26 06:14 ET | 325 | 5 / 1 |
| [(Doomsday Spoilers) Why Did Thor Have to Die in Doomsday !?](https://www.youtube.com/watch?v=U-VzYdDpxJ8) | 0:57 | 3,210,719 | 2026-12-25 14:29 ET | 587,781 | 76,764 / 648 |
| [Why did Dr Doom bury Tony Stark Variants ?! ( Doomsday Spoilers! )](https://www.youtube.com/watch?v=j3dtlrlb1OY) | 1:23 | 31,103 | 2026-12-25 02:26 ET | 5,215 | 1,024 / 7 |
| [What if Loki never lost to Dr Doom it was his plan ?! (Doomsday Spoilers !!)](https://www.youtube.com/watch?v=ykbxYg6afp8) | 1:35 | 211,205 | 2026-12-24 12:47 ET | 32,330 | 5,603 / 101 |
| [What if Thor didn't hesitate while killing Dr Doom ?!](https://www.youtube.com/watch?v=Ql2Pz3-JVf4) | 1:25 | 49,466 | 2026-12-24 03:34 ET | 7,151 | 1,318 / 20 |

## Format and title performance

All figures in this section are derived from S3. Groups overlap.

| Group | Videos | Median views | Total views |
|---|---:|---:|---:|
| Why question in title | 6 | 148,286 | 4,529,025 |
| What if in title | 7 | 46,827 | 404,956 |
| Doomsday named in title | 7 | 211,205 | 4,738,126 |
| Shorts, 62 seconds or less | 5 | 48,931 | 4,319,413 |
| Shorts, more than 62 seconds | 8 | 41,954 | 636,827 |
| Long-form | 1 | 1,560 | 1,560 |

- The three biggest videos all ask **why** something happened. Short question titles that name a familiar mystery did better here than generic hypothetical battles.
- 12 of the 14 titles name Doom or Doomsday. The remaining two are a second-person villain-origin Short and the newest Captain America debate, both tied to the same story world.
- Two early Shorts explain Loki's loss in similar ways (#4 and #7); #2 later revisits that mystery with a shorter title. Nuvo must still stop and ask Gabriel if a topic is already live.

## Content analysis

### Hooks in the first 3 seconds

In all 14 captioned videos, speech starts between 0.08 and 0.22 seconds. There is no greeting or intro. [S4]

#### #1 — Thor's death and the ritual (57 s, 3,210,719 views)

- **Hook:** By 3 seconds the narrator has asked why killing Thor was Doom's gravest error. On screen, Doom blasts Thor and Thor collapses under a two-line headline, while the corner counter reads 00/04.
- **Structure:** The narrator previews the outcome, introduces a comic precedent, then walks through four numbered steps across earlier films. The ending reveals that Doom's apparent victory completed the transformation, and asks whether Doom is in trouble.
- **Action and comedy:** Each step is shown: a dark figure stands beside the injured Thor, power passes to him, he reaches the world tree, and lightning surrounds his transformed body. Humor is limited to dramatic irony.

#### #2 — Loki letting Doom win (61 s, 989,117 views)

- **Hook:** Opens on a hypothetical in which Loki allowed the disaster, while the camera moves toward Loki on his throne. By about 3 seconds Doom appears in the foreground.
- **Structure:** States Loki's power, repeats the apparent defeat, reveals a larger threat, shows repeated failed attempts with a large failure stamp, then explains Loki's plan and closes on a chess metaphor.
- **Action and comedy:** Cosmic threats glow over the multiverse, timelines crack, and characters become pieces on a board. No clear verbal joke; the pleasure is the hidden-plan reveal.

#### #3 — Spider-Man surviving the memory wipe (78 s, 247,641 views)

- **Hook:** The first line names a mistake Doom made. The first frame already shows white-armored Doom casting green magic on Spider-Man, with red warning marks.
- **Structure:** Establishes the controlled world, explains a power through a familiar earlier scene, shows the hero slowly recovering, and escalates to a rescue. The final sampled frame returns to the opening image.
- **Action and comedy:** Memory and instinct are shown as panels, and Spider-Man physically dodges and wakes. Mostly tense, with no notable jokes.

#### #4 — Loki's alternate loss (95 s, 211,205 views)

- **Hook:** Two successive hypothetical questions. An opening headline stays visible while the shots alternate between Loki and Doom in the first three seconds.
- **Structure:** Recalls earlier behavior as evidence, compresses many attempts into rising counters, follows the resulting chain of events, and repeats the thesis at the end.
- **Action and comedy:** Loki fights through glowing timelines and meets other characters directly. Tone is dramatic.

#### #5 — Thanos uses the Time Stone (128 s, 58,613 views)

- **Hook:** States the changed premise immediately. Strange and Thanos stand together with the stone visible, and Doom flashes into view around 4 seconds.
- **Structure:** A time loop with labeled attempts that jump by large amounts. Each attempt appears to succeed and then backfires. It ends with a two-line exchange that explains the opening scene.
- **Action and comedy:** Every attempt has its own attack, counterattack and reset. This is the most comedic of the top five because Thanos keeps losing for absurd new reasons. At over two minutes it is also the longest Short, and it performed far below the top three.

#### Additional Shorts

- **#8, fake Battleworld (59 s, 46,827 views):** Opens by asking whether the whole world is fake, over a crowd and a looming ruler. Around 13 seconds a character interrupts, and the rest is mostly a dialogue confrontation. It ends by asking which side would win.
- **#11, becoming the villain (60 s, 23,819 views):** Starts with the first instruction of a second-person checklist and a child in the snow. It is the fastest narration in the set (212 words per minute), acts out successive life stages, and ends on an ironic congratulation. Its description sends viewers to the long-form.
- **#14, Captain America (72 s, 1,514 views when collected):** Opens with the crowd's accusation, with tomatoes and protest signs on screen. After about 25 seconds it reverses into a sequence of heroic actions and ends by challenging the viewer's judgment. Too new to judge fairly.
- **#12, the earliest and funniest survival Short (75 s, 2,842 views):** Advances by day markers and uses several comic gags. It shows that this channel's early comedy did not perform as well as its later mystery explainers; timing and topic also differed.
- **Long-form (9:59, 1,560 views):** Opens on a child holding a hot mask and puts the viewer in the scene with an imagined experience. It flashes forward to the ruler's downfall before returning to childhood. See the chapter breakdown above.

### Title formulas

- **Why + popular character + surprising event:** the three highest-viewed videos. A known character, an outcome that seems impossible, and an implied explanation.
- **What if + character + changed event:** an alternate timeline, usually escalating into a bigger fight.
- **Everyone judges + character… until a reversal:** invites viewers to take sides.
- **Will you / What if you + become a character:** puts the viewer inside an origin story.

Titles are 37–82 characters, median 53.5; 11 of 14 exceed Nuvo's 40-character limit. Half (7/14) attach a Doomsday spoiler label, which makes them longer and rougher. Keep Nuvo's cleaner limit of 40 characters and no title hashtags.

Descriptions usually open with a question or a one- or two-sentence setup, followed by 7–13 hashtags. Some descriptions give away the answer. Nuvo should keep its fan-fiction disclaimer and 3–5 niche hashtags, and avoid spoiling the payoff.

### Thumbnail style

Observed across all 14 channel thumbnails [S5]:

- The designed thumbnails (#1, #2, #3, #8, #11, #14) show one large chibi character or a pair facing each other, with an exaggerated emotion and a strong colored glow.
- Their headlines are **2–5 words**, usually two lines, in heavy uppercase letters with a thick black outline. The first line is white and the second is yellow. Most headlines add curiosity instead of repeating the whole title.
- A visual metaphor often carries the idea: chess pieces for a secret plan, puppet strings for a fake world, or a crowd holding accusation signs.
- Several other thumbnails (#4, #5, #6, #7, #9, #10, #12) look like frames taken from the video and still contain small caption fragments.
- The only long-form thumbnail is a horizontal split screen: the character as a child on one side and as a ruler on the other.

The top three videos all use this designed style, although the newest upload uses it too and has not had time to perform. Nuvo already requires a custom thumbnail on every upload; keep that mandatory.

### Narration voice and pace

- English narration is continuous, mostly a single storyteller, with short lines of character dialogue in the alternate-timeline skits. Captions also mark background music. [S4]
- Pace is **145–212 words per minute** across the full runtime, including pauses. The long-form is 174; the top video is 173. The comedy-heavy and dialogue-heavy Battleworld Short #8 is the slowest. Calculated with music and speaker markers removed.
- Sentences are short and plain. The narrator repeatedly asks a second question, names a consequence, or promises to return to an earlier detail.
- Captain America Short #14 shows a different delivery: the narrator opens by voicing the crowd's accusations, then reverses them.
- Nothing in the captions identifies the voice model. Keep Nuvo's existing voice settings.

### Joke density and acting things out

The biggest videos are **less joke-heavy than Nuvo's preferred format**. This is a qualitative reading of the captions:

- #1 is a serious four-step explanation; its only light beat is the ironic reversal and closing jab.
- #2, #3 and #4 rely on dramatic irony. There are few or no distinct jokes.
- #5 has dark comic escalation: each victory creates a worse problem, roughly three or four ironic reversals over 128 seconds.
- #8 uses short dialogue exchanges and a couple of absurd reversals.
- #11 and the long-form use occasional dry irony. #12 is the jokey outlier, with several comic bits, and has only 2,842 views.

Nuvo should therefore keep comedy as its differentiator. Adding more of their dramatic tone would move Nuvo away from what Gabriel chose.

What they do very well is **act out the explanation**. Every step in #1 shows the action itself, and a corner counter advances from 00/04 to 04/04. Other examples:

- Abstract ideas become physical objects: memories appear as waves hitting a head, a secret plan becomes a chessboard, control becomes puppet strings, and a growing villain fills the frame while a tiny hero stands below.
- Counter badges mark attempts, locations or days, so viewers can follow a sequence with the sound off.
- Shots change often between wide scenes, medium shots and close-ups. Some close-ups deliberately crop the characters; do not copy that, because Nuvo's rules prohibit clipped limbs and broken anatomy.
- Captions are short phrases of about one to three bold, outlined words in the lower-middle of the frame.

### Episode structure and length

**Shorts:** question in the first line → quick setup and a familiar piece of evidence → three or four escalating steps → reversal → stop immediately. The top video runs 57 seconds. Several videos return in the final shot to the image from the opening (#1, #3, #5), which makes the ending connect back to the start.

**Long-form (the only example):**

1. 0:00–0:46: cold open with an extreme image, then the ending state, then the central question.
2. 0:46–2:17: childhood and loss; a small object is introduced and flagged as important later.
3. 2:17–4:15: transformation and the rival.
4. 4:15–6:27: ruling, conflict and a personal cost.
5. 6:27–8:20: gaining supreme power.
6. 8:20–9:59: sacrifice, return to the opening question, payoff of the earlier object, and a brief final stinger.

The long-form mixes biographical events with invented storytelling. Nuvo's explainers must verify comic facts and label theories or alternate timelines as such.

This long-form underperformed the Shorts by a wide margin, but one upload is not enough to conclude that long-form cannot work. The creator posted a 60-second companion Short the next day whose description directs viewers to the full story.

### Endings and calls to action

- None of the 14 caption sets contains a spoken request to like, subscribe or comment. The channel About page asks viewers to subscribe and suggest the next hero.
- #1 and #8 end with a question for the viewer. #1, the biggest video, closes on a three-word question and has 648 comments.
- Most others end on the reveal itself, within a second or two of the last frame. #3 loops visually to its opening image.
- They also prompt discussion indirectly: debatable theories, a controversial judgment of a popular hero, and questions in the description.
- The top video's like rate is 2.39% and its comment rate is about 0.20 comments per 1,000 views.

Nuvo's current rule is already stronger and more consistent: every Short ends with a short, direct question tied to the payoff, spoken and on screen. Keep it.

## Comparison with Nuvo Cuts

### What MationMan does that Nuvo's documented rules do not

- Runs a concentrated series around one current movie mystery, publishing every day about connected events.
- Puts a large opening headline on the first 2–3 seconds of several Shorts (#1, #4).
- Uses corner counters as a visible progress system that changes as each step completes.
- States a surprising result immediately, then follows the explanation with a reversal that reframes it.
- Has a defined long-form structure with chapters and a companion Short that points to the long video.
- Returns to the opening image at the end for a natural visual loop.
- Offers audio tracks in many languages.

### What Nuvo already matches

- Flat 2D chibi characters, Marvel lore, a single central question, and an immediate hook.
- Changing poses, props, diagrams and counters as facts land; acting out each explained item.
- Corner counters, text pills and tags, which only Nuvo uses; large outlined captions of up to three words.
- Mostly separate narrator and character dialogue. Nuvo is stricter: its narrator never reads character dialogue.
- Custom thumbnails with large white and yellow outlined text, and closing questions that invite comments.

### What not to adopt

- Their longer or error-prone titles, heavy spoiler framing, large hashtag lists, and unexplained mixture of canon and speculation.
- Irregular bursts of three uploads in a day or uploads only 5.8 hours apart. Keep Nuvo's existing posting limits and spacing of at least 8 hours.
- Replacing Nuvo's comedy with mostly serious drama.
- Close-ups that cut through characters in ways Nuvo's visual QA rejects.
- Paid dubbing or generation without Gabriel's explicit approval and a price quote.

## Proposed changes, ranked by likely impact

1. **Plan connected three-Short mini-series around a current Marvel mystery.** Choose a moment viewers are already discussing and explain a different comic-lore mechanism in each episode, using a different subject question every time. Make at least one of every three new concepts a "Why + character + contradiction?" title. Dedicate each episode to a distinct question and run the duplicate check first.
2. **Show the contradiction in the first second and add an opening headline.** Start narration within about 0.2 seconds. Put the main character and the strange action on screen at frame one, with an original 3–6 word headline during the first 2–3 seconds for viewers watching without sound. Keep the headline clear of faces and captions, and auto-size it.
3. **Require an action-and-result entry for every script beat.** In `beats.json`, record the explanation, the physical action that demonstrates it, and the visible result. Turn abstract powers or motives into physical metaphors. For a stepped explanation, use one accurate progress counter and update it only when the matching action finishes.
4. **Build toward one reversal before the final question.** Structure: hook → first explanation → complication → reversal that changes how the opening looks → comedic reaction → closing question. Keep Nuvo's comedy beats throughout.
5. **Test 45–60 second Shorts for three- or four-step explainers.** Nuvo's documented references are about 35–38 seconds. Use the extra time only for another acted-out step or complication, not filler. Compare retention with 35–40 second Shorts at the same elapsed time after publishing. Draft at roughly 160–180 words per minute without changing locked voice settings.
6. **Standardize a thumbnail template.** Use one or two large original Nuvo characters, a clear conflict or emotion, a contrasting glow or simple background, and two lines totaling 2–5 words (white line plus yellow line). Do not use a raw video frame with leftover captions. Preserve the existing 18% top and bottom margins and attach the custom thumbnail to every upload.
7. **End the visual on a callback to the opening.** Where it fits, return to the first setting or prop after the reversal, then hold the spoken and on-screen question long enough to read. No outro is needed.
8. **Give Nuvo long-form a repeatable outline.** Test one 8–10 minute explainer: cold open and central question in the first 30–45 seconds, four to five chapters, an early object or clue that pays off at the end, and a final answer that returns to the opening question. Keep comedy and act out every step.
9. **Connect each long-form to a standalone companion Short.** Make the Short understandable on its own, answer its own question, and add the long-form as its related video and in its description. Plan both before building so they do not duplicate each other.

Evaluate these changes in small batches at the same 1 h, 6 h and 24 h checkpoints already described in Nuvo's creation guide. Every finished cut still needs independent Video QA review and Gabriel's approval of the exact final cut before publishing.

## Five original topic ideas for Nuvo

These are starting concepts. Verify the comic details and run the duplicate check before scripting.

| Proposed title | Format and acted-out explanation | Ending question |
|---|---|---|
| **Why Wolverine Can't Beat Magneto** (32) | Why mystery, 3 steps. Wolverine charges three times; Magneto uses the metal in his claws to stop, lift and redirect each attack. Base it on Magneto confronting Wolverine in *X-Men* (1991) #25. Comic turn: Wolverine tries putting on a plastic outfit. | Would you still fight Magneto up close? |
| **How Doctor Strange Uses Time Loops** (34) | Numbered mechanism. Strange tries to rescue a falling teacup and changes one action per loop, showing what the Eye of Agamotto lets him predict and what each rewind changes. Distinguish the comic version of the Eye from the film version before scripting. | Would you use a time loop for one day? |
| **What If Ant-Man Robbed Doctor Doom?** (35) | Escalating what-if with attempt counters. Ant-Man shrinks to steal Doom's mask; each smaller attempt meets a new defense, from a sealed helmet to a Doombot. Introduce Hank Pym's shrinking formula from *Tales to Astonish* #27 (1962). | Could Ant-Man beat Doom from the inside? |
| **Why Bruce Banner Can't Control Hulk** (35) | Reversal explainer. Banner sets up a calm routine with tea, a timer and yoga; three heroes make things worse, and each interruption transforms him. Start with Hulk's first appearance in *The Incredible Hulk* #1 (1962) and explain how the transformation trigger changed to anger, noting that Hulk's rules differ across eras. Use the regular green Hulk. | Could you survive a day as Bruce Banner? |
| **What If You Were Black Panther?** (31) | Nuvo long-form, about 8–10 minutes, plus a companion Short. A second-person biography from T'Challa growing up in Wakanda to protecting the kingdom, starting from *Fantastic Four* #52 (1966). Plant a family keepsake early and pay it off at the end. | Would you share Wakanda's secrets? |
