# Fan-animation Shorts playbook: Nuvo Cuts (2D) and the 3D channel

Proposed **December 27, 2026**. Nothing here is live until Gabriel approves this pull request.

**In short:**
- **What to make:** narrated Shorts of 55 to 60 s that answer a question fans already ask about a household hero, with our own invented rule, our own characters and our own images.
- **2D on Nuvo Cuts:** code-drawn puppets plus AI-painted backgrounds, about $2 to $7 a Short (estimate). It needs the studio's 2D engine in this repo first; today no bot on the studio Mac can run it (section 5.1).
- **3D on a channel not yet picked:** vinyl-toy figures made with AI video from locked keyframes, about $19 to $51 a Short, $27 in the middle case (estimate). It needs the genvideo tool, API keys and prepaid balances first (section 6).
- **How each lane is judged:** on its first five Shorts. "Go" is 3 of 5 passing 10,000 public views at 72 h (section 8).
- **What blocks the first Short:** the 2D engine handover, who runs the lane, an account-isolation exception, phone verification, and two rule changes. Section 9 lists every decision with a recommendation.

**What Gabriel asked (Dec 27, 2026):** "Study this Short closely ... I want to create videos like this, but not identical." "Put what you learn into the content creation strategy: what makes this Short work, and how we make our own videos in that style in 2D and in 3D."

**The lanes:**
- **2D:** [Nuvo Cuts](../channels/nuvo-cuts/README.md) (`@Nuvocuts`). Gabriel made it the official 2D channel on Dec 27, 2026.
- **3D:** a second channel, **not picked yet** (section 9).

**The reference:** Book Reader's "Why Loki Never Fought Back" (`@TheLastBookReader`, video `B_y6NJYZidw`). It runs 60 s in a toy-3D look and had 1,782,844 public views at 00:39 ET on Dec 27.
- The study measured every shot, word, pause, colour and caption.
- It used public numbers only. Narration is paraphrased here; frames and transcripts stay out of this repo.
- A summary of the study is in the handoff [`handoffs/from-arbiter/2026-12-27-book-reader-loki-close-study.md`](../handoffs/from-arbiter/2026-12-27-book-reader-loki-close-study.md).

**How to read this file:**
- "(inferred)" marks a judgment and "(guess)" a guess. Numbers about the reference were measured on it. Numbers about YouTube and other channels were read from public pages.
- **The targets in sections 2 and 3 come from one Short (n=1).** Nothing shows they drive reach. They are starting defaults, not gates. Only the studio locks stop the line.
- Where this playbook and a studio lock touch, the lock wins unless Gabriel approves one of the rule changes listed in the last section.

---

## 1. What makes the reference work

Ranked by the strength of the public evidence. Nobody can prove why a Short spreads: no replay heatmap is published for it.

1. **A question viewers already had, asked while the film was fresh.** It asks "why did a famous hero die?" five days after the film opened.
   - Both million-view Shorts in the comparison set ask that kind of question (moderate: two examples).
   - The same topic posted 21 hours later by another channel got 40 times fewer views. Being first and doing it well may matter as much as the topic (inferred).
2. **A hook that starts mid-action.** On frame 1 the villain is already reaching into the hero's chest. Both household names are on screen by 0.8 s, and the paradox lands by 2 s.
3. **One invented rule that answers the question.** It is shown as one image, read slowest, and paid off in the last shot.
4. **Two twists and a loss you can count.** The hero's trick fails, then he makes a chosen sacrifice. The loss escalates as a count.
5. **A rhythm of fast talk and long stops.** The voice runs about 207 words a minute inside sentences, with stops of about 0.57 s after nearly every sentence. Most hard cuts (26 of 41) land in a stop, about 0.2 s before the voice. A full silence of 0.62 s sits before the villain's line.
6. **A picture that never sits still.**
   - 47 shots in 60 s: 6.8 hard cuts per 10 s, or 7.7 counting the 5 soft joins.
   - The camera moves or creeps in nearly every shot. The shot list calls 13 of 47 shots static by eye, but optical flow finds a slow push in most of them. Push-ins cover 46% of the runtime by the shot list's labels and 65% by optical flow.
   - Each location has its own palette, and brightness follows the feeling.
   - One signal colour carries the motif to the end. The last image mirrors the first.
7. **Symbols instead of gore:** a cartoon heart icon, a hero turned to stone, lights going out.
8. **Errors kept out of sight.** Every shot passed through an AI video model (about 90% sure). The frames can't show whether each shot started as a still (image-to-video) or as a coded 3D draft that AI restyled; the creator's "Astra 6.3" matches a Dec 21 draft-then-restyle tutorial (guess). Designs drift between scenes. Every error sits in a shot of about 2 s or less, or under motion or glow. No public comment points at one.

**The base rate:** the same two creators (Book Reader and MationMan) passed 1 million views on 2 of 14 Shorts and 25,000 on 12 of 14. Outside them, the median story Short in this format has about 100 views, and 18 of 24 stayed under 1,000. Judge our lanes by hit rate (section 8), never by one video.

---

## 2. The story engine and the script template

**Measured on one Short (n=1).** Nothing shows these numbers drive reach. Use them as starting defaults. Only the studio locks are gates.

### 2.1 The story engine

1. **Pick a question viewers already ask** about a household hero: a death, a skipped moment, or an odd choice.
   - Look for evidence it is asked: comments, press "plot hole" and "unanswered questions" lists.
   - Check that no popular Short has answered it yet.
   - Pair it with a storyline-bank entry or a cited comic issue. Label any theory as a theory.
2. **Invent one physical rule** that makes the paradox make sense, and one image that shows it. The rule is ours, new for each story.
3. **Escalate:** the villain uses the rule, the hero counters, and the counter fails or costs something.
4. **Turn late, at 70 to 85% of the runtime.** A sacrifice, a consequence, or the villain's mistake recasts the title.
5. **Answer the title on screen,** then end on a 3 to 5 word line that turns the title around.
6. **Close the obvious hole.** On the reference, the most repeated comment pokes a hole in the premise. Name the objection a viewer will raise on the first watch, and answer it inside the Short.
7. **Fill in the difference card** (section 4, item 8) before writing the script.

### 2.2 Timing spine for a 55 to 60 s Short

The spine is a rhythm, not a plot. **Required** beats appear in every Short. The others are options. Use different options from Short to Short, so no two Shorts share the same beat order with the names swapped (section 4).

| # | Beat | Seconds (60 s cut) | Words (sentences) | Job | Required? |
|---|---|---|---|---|---|
| 1 | Hook | 0 to 4.5 | 12 to 15 (2) | Name the shocking act with two household names, then the paradox. Both names spoken by about 1.2 s. Question finished by 3 s. | Required |
| 2 | Gap promise | 5 to 8 | 6 to 9 (2) | Say the film or comic left this out, then promise our answer. Use it only when that is true. | Option |
| 3 | The rule | 8.5 to 15.5 | 13 to 16 (3) | Our invented rule, shown as one image, read slowest. | Required |
| 4 | Villain move | 16 to 20 | 10 to 12 (3 of 3 to 5 words) | The villain exploits the rule, told with understatement. | Option |
| 5 | Hero counter | 20 to 30 | 24 to 28 (5) | A "but" turn. The counter plays out, with one suspense pause before a one-word line or reveal. | Required |
| 6 | Twist 1 | 31 to 35 | 10 to 12 (3) | The counter fails. The silence before the villain's line goes here (section 2.4). | Option |
| 7 | Countable loss | 36 to 40.5 | 10 to 12 (4 of 2 to 4 words) | The loss as a count that escalates; the stops shrink so it speeds up. | Option |
| 8 | Twist 2, the turn | 41 to 48.5 | 18 to 20 (4) | The late turn (70 to 85%). Tie it to the viewer's world. | Required |
| 9 | Discovery | 49 to 54 | 12 to 14 (2) | A second household name arrives too late; the motif image returns. | Option |
| 10 | Title question | 54 to 58 | 10 to 11 (2) | Say the title question aloud, then point at the answer on screen. | Required |
| 11 | Closer | 58 to 59.5 | 3 to 5 (1) | The story-specific last line that turns the title around. No Subscribe ask. | Required (studio lock) |
| | **Total** | | **140 to 155 (30 to 32)** | | |

When an option is dropped, give its seconds to the beats around it. Never pad.

### 2.3 Sentences, pace and pauses

- **Length:** 140 to 155 words for 55 to 60 s, in 30 to 32 sentences of 2 to 8 words (median 4).
- **Pace:** keep the voice's natural pace inside sentences, about 190 to 215 words a minute. Reach about 150 overall through stops, never by slowing the voice.
- **One sentence per TTS clip.** Render each sentence on its own and join the clips with exact silences. This also meets the 1-to-1 `beats.json` lock: one beat is 1 to 3 sentences, with its own TTS file and its own visual (see the last section for how several shots fit in one beat).
- **Stops:**

| Where | Length |
|---|---|
| After each sentence | 0.45 to 0.75 s (default 0.55 s) |
| Inside a count or list | 0.2 to 0.4 s, then 0.6 s after its last item |
| Two suspense pauses inside sentences | 0.4 to 0.6 s: one before a one-word line or reveal, one before the "too late" clause |
| Title question to its answer | 0.3 to 0.4 s |

- **Cuts:** cut inside the stop, about 0.1 to 0.3 s before the next sentence starts. The picture moves first. The reference does this on 26 of its 41 hard cuts (median 0.21 s). Most of the others fall inside fast sentences, such as the 4 quick cuts on its stakes line.

### 2.4 The silence before the villain's key line

This is the reference's strongest sound move, measured to the frame.

1. Mute voice and music together for **0.6 s**, below -60 dBFS (true digital silence).
2. Cut to the villain about **0.4 s into the silence**, about 0.25 s before his line.
3. Start his line **the instant the sound returns**.
4. Optional: a 0.25 s mute right after the villain's act, with sound returning on the next cut.

The studio's audio QA allows silences of up to 2.5 s, so this passes.

### 2.5 Quoted lines

The reference's narrator reads two quoted character lines himself. **The studio rule stays: the narrator never reads character dialogue** (each channel's `channel.json`). Do one of two things:
- **Give the line its own character voice.** Stage it with the speaker masked, turned away, wide or off-screen, because there is no post-hoc lip sync. Put the 0.4 to 0.6 s pause before it.
- **Or turn it into reported speech:** the narrator says what the character said, without quoting it.

The reasons are in the [Nuvo Cuts style guide](../channels/nuvo-cuts/STYLE_GUIDE.md#narrator-and-character-voices).

---

## 3. Shot grammar

**Measured on one Short (n=1).** Nothing shows these numbers drive reach. Use them as starting defaults. Only the studio locks are gates.

| Rule | Target | Why |
|---|---|---|
| Picture changes | **7 to 9 per 10 s on average** over the Short. Median shot about 1.1 to 1.4 s. Count hard cuts and same-set jumps to a new pose or angle; flashes and impact frames don't count. Fastest in the middle (7 to 10 per 10 s from 10 to 50 s). The last 10 s may slow to about 4, with one or two longer takes to land the ending, **only if Gabriel approves rule change (b)** in the last section. | The reference has 41 hard cuts and 5 soft joins in 60 s: 6.8 hard cuts per 10 s, 7.7 with the joins. So it meets the studio's 7 to 11 on average only when the joins count, and its last 10 s (4) is below it. "Zoom is not motion": every change lands on a new pose, angle, insert or set. |
| Picture per sentence | At least one new picture per sentence; 3 to 5 quick cuts on the sentence that states the stakes | One picture per phrase |
| Settings | 6 to 12 per Short. One **hero set** reused in changing states (for example intact, then dark, then broken) for about 30 to 40% of the runtime | The reference's main set holds 40% of the runtime in three states. It is cheap in every pipeline, and the change of state tells the story. |
| Camera always moving | A push-in, pull-out, track, pan or crane on every shot; no locked shots. Push-ins on about half the runtime or more, at 8 to 15% scale per second. Pull-outs for reveals. Roll only on chaos beats. Near-still only for effect beats, at most 5% of the runtime. | Push-ins cover 46% of the reference's runtime by the shot list's labels and 65% by optical flow. 13 shots that look static by eye creep slowly. Our first 2D Short had a locked camera in every shot. |
| Shot sizes | A mix of wide, medium and close. **20% or more of shots are close-ups or inserts,** with a close-up on each beat's key object. | By the shot list, 10 of 47 reference shots (21%) are close-ups or inserts. By eye it looks nearer a third, because medium close-ups and pushes that end on an insert read as close. |
| A palette change per beat | One palette per location, and a new palette at each beat. Brightness follows the feeling: hope or memory beats bright and warm (luma 120 to 140), threat and loss dark and cool (30 to 60), overall mean 70 to 85. 10 to 25% of each frame near-black. | The reference swings from luma 29 to 134. Our first 2D Short stayed at 47 to 67, one flat mood. |
| One signal colour | One colour per story carries the motif: in the hook, the rule and the payoff. | |
| The ending image | Pick one per Short and vary it: the opening composition in a changed state, a reversal of the opening, a pull-back that reveals the cost, or the motif object alone. **Never** a drained, greyed or stone hero whose motif object still glows. | The reference mirrors its first image in stone, and MationMan's Tony Short also loops to its first frame. One ending used every time becomes a template (section 4). |
| Frame 0 | The most striking action, mid-move. The hero at least 30% of the frame width, 1 or 2 characters, no logo, no black frame. | The Shorts feed plays from frame 0. |
| Cover | Pick it on purpose: a close-up of the hero's face (head at least 60% of the width), one strong expression, no stray caption word. The studio's `DOOMSDAY / SPOILER ALERT` badge, if Gabriel applies it to this lane, is the only text (section 9). | Both the reference's cover and ours are frames from about 21 s. Theirs reads at every size; our automatic pick shows a meaningless caption word. |
| Light and depth | Glow only on light sources (magic, lamps, eyes, the key object). Rim light in the motif colour. Haze between layers. A blurred foreground object in about 1 shot in 5. A particle layer per set. | |
| Violence | Symbols, never wounds. Our own symbols for each lane (sections 5 and 6). | It should keep the Short inside YouTube's advertiser-friendly violence rules (inferred). |

### 3.1 Captions (burned in; Shorts only)

| Spec | Target |
|---|---|
| Words | 1 to 2 per chunk, never 3. At most 13 characters. |
| Text | Typed from the script, with its punctuation and quotation marks. Never from speech-to-text. |
| Timing | Each chunk appears 0 to 1 frame before its first word. Never late, and never more than 0.1 s early. Clear the caption at the cut in each stop. |
| Timing source | The TTS engine's word timestamps, or speech-to-text run on each sentence clip separately. A whole-file pass starts 0.2 to 0.4 s early after a stop. |
| Position | Centre at 64 to 68% of the height (bottom edge at most 71%). Move up to 58 to 62% when the subject sits in the lower third. Inside each channel's 90 px side margins; right edge at most 82% of the width. |
| Size and style | Cap height 3.0 to 3.4% of the frame height. A heavy rounded sans with an open licence. White fill, a 6 to 7 px dark stroke at 1080 wide, and a soft shadow. Pops in at 110%, settling to 100% over 2 frames. |
| Colour | At most one coloured word per sentence: the household name or the signal word, in the signal colour. |
| Who draws them | The picture engine (Pillow, Cairo or Remotion). The studio Mac's ffmpeg has no text filters. |

Long-form stays as locked: 16:9, no burned-in captions, and a matching `.srt`.

### 3.2 Sound

- **Music:** the YouTube Audio Library only (each channel's `channel.json`). Keep one dark bed about 7 dB under the voice in the gaps.
  - **A lighter cue** (bells, celesta, music box) on the cut into a memory, dream or illusion.
  - **On a reveal line:** drop the bed and ring one bell or chime effect for about 0.6 s.
  - **Under a sacrifice:** take the bass out (high-pass at about 150 to 200 Hz, or a thin pad), then bring it back with a low hit when the next character arrives.
- **Final sting:** a low boom and a held chord, starting 0.05 to 0.1 s after the last word and ringing to the end. Make it the loudest gap in the Short.
- **Effects:** a hit, whoosh, click or bell within 0.17 s of about half the cuts (measured on the Dec 26 cut list), plus texture for each set (crowd, crackle, shimmer).
- **Loudness:** -14 LUFS integrated, true peak -1 dBTP or lower, loudness range about 3 to 4 LU, the hook a little louder. The audible-audio QA gate must pass.

### 3.3 When a shot is AI-generated

- Keep a shot with a face in it to 2.5 s or less, unless it is a slow push on a still.
- Keep hands in fists, holding props, or out of frame. Never hold on a hand touching something.
- Never let a model write text, captions, labels or counters. Composite exact counts (lamps, lights, objects) in post.
- Fix 2 to 3 costume signs per character in every prompt, and attach the character sheet to every keyframe.
- Check each kept clip's first and last frames against the sheet. Reject it if a costume sign is wrong; accept small drift.

---

## 4. "Like it, not identical"

1. **Our own invented rule for every story.** Never borrow another creator's rule or answer.
2. **Our own character designs.** 2D: the Nuvo Cuts chibi house style. 3D: vinyl collectible figures. Never Book Reader's ball-head figures with drawn line-art faces.
3. **For 2D, the nearest rival is MationMan, not Book Reader.** Avoid MationMan's 2D signatures (Dec 26 study, notes s1 to s3):
   - round white face discs with dot eyes;
   - thick outlines of one even weight, and flat fills with no rim light;
   - pill-shaped bodies with stick-like jointed arms and legs;
   - a white silhouette impact frame plus a plain white shockwave ring on every hit;
   - an "EARLIER." time card, and a two-line all-caps title card at the top;
   - HUD labels, scanner grids, progress counters and checklist badges.

   Our first 2D Short used the counter, checklist and title bar. This playbook drops them.
4. **Never their story beats.** For the reference these are:
   - a hero's fists bound by glowing threads to floating worlds;
   - a heart pulled from a chest and held up as an icon;
   - a dead-son illusion in a sunny garden;
   - a lamp panel and a lamp wall going dark on a countdown;
   - three saved worlds relighting, and a child under three lights;
   - a stone throne whose fists still glow.

   MationMan's beats are off limits too: the four-step ritual, the cryopod, the scanner blind spot and the dead man's switch.
5. **Never their signature images, staging or palette.**
   - **Staging:** no cold open on a heart-pull at a throne, no "the film skipped this" cinema beat, and no hands-motif callback ending.
   - **Ending:** never a drained, greyed or stone hero whose motif object still glows. A mirrored ending is one option among several (section 3).
   - **Palette:** no jade threads on a purple nebula with gold.
   - **Overlays:** no counters, checklists or title cards in either creator's styling.
6. **Never their titles,** and never a premise either creator has already used. The playbook's question pattern is generic; the wording must be ours.
7. **Copy the grammar only:** push-ins, a palette per beat, a signal colour, glow on light sources, haze and blur for depth, big-shape face swaps, symbols instead of gore, small moving captions, stops in the voice, and silence before the key line.
8. **A difference card for every Short.** Before the script, the script step lists six things: the question, the invented rule, the rule image, the hero set, the ending image and the signal colour. Each is checked against the reference, MationMan's 2D Shorts, and our own last five Shorts on both lanes. Any match goes back to the script step.
9. **Vary our own Shorts.** YouTube's inauthentic-content policy names "characters... put in the same situation over and over again with the same outcome". Each Short needs its own question, rule, sets and staging, and a different mix of option beats. Reviewers judge the channel as a whole.
10. **The two lanes don't share stories (recommendation, inferred).** During the first-five test each lane answers its own questions. The duplicate check reads both lanes' channels, and the two lanes post in different slots. If Gabriel wants the same story in both styles as a test, the two scripts stay different and the posts go out at least a day apart (section 9).
11. **No film or trailer footage or audio.** One Content ID claim blocks a Short over one minute everywhere.
12. **No actor faces or voices.** Toy and chibi faces only; never clone an actor's voice. That should keep Shorts clear of likeness claims (inferred).
13. **No "official" framing.** Never "deleted scene", "official", "leaked" or "extended cut" in a title, a thumbnail or the narration. YouTube terminated two fake-trailer channels for misleading metadata in December 2025, and viewers already mistake fan Shorts for real cut footage.
14. **The channel itself.** Each lane's channel description says "unofficial fan-made". Never copy Book Reader's or MationMan's avatar, banner, palette or title style: YouTube's impersonation page counts a copied look even when it is not "100% identical".

---

## 5. The 2D recipe (Nuvo Cuts)

Full detail: [STYLE_GUIDE](../channels/nuvo-cuts/STYLE_GUIDE.md) and [RUNBOOK](../channels/nuvo-cuts/RUNBOOK.md).

### 5.1 What exists today, and the path to the first Short

- **The 2D engine is not available to the studio's bots.** Its code is in neither this repo nor the studio Mac. PR #40's handbook names its modules and says they "may live outside this public repo".
  - **Owner:** whoever built the Dec 26 Spider-Man Short. PR #40's handbook puts Nuvo Cuts directly under the Content Creation Lead (guess: Grok runs it). Until the engine is handed over, no bot on the Mac can make a playbook Short.
- **One-time setup (estimates):** 2 to 4 days of bot work to bring the engine into the repo and add the camera, plate, effects and caption layers. On top of that comes the character registry: 6 to 8 characters, each with 3 views, an 8-face sheet, 2 to 3 states and hand poses. Its time is unknown until the engine's character code is seen (guess: about half a day per character).
- **Fallback (R2):** AI-drawn puppet parts on flat green, keyed and rigged in Remotion, about $4 to $8 a Short plus a kit (estimate). Switch to it if the engine is not in the repo within 3 days of Gabriel approving this playbook, or if its code can't take the new layers. R2 needs Gabriel's yes on the Remotion install and the spend.
- **Interim, for the next 1 or 2 Shorts:** the engine's owner can make them now, with only the rules that need no new tooling:
  - the story engine and difference card (sections 2.1 and 4);
  - the script length, sentence and closer rules (sections 2.2 and 2.3);
  - per-sentence TTS joined with timed stops, and the 0.6 s mute before the villain's line (sections 2.3 and 2.4);
  - a slow push-in on every shot, added after render with ffmpeg's `zoompan` or `scale` and `crop` filters (both are in the studio Mac's ffmpeg);
  - no counters, checklists or title bar;
  - the cover picked on purpose, and the packaging in section 7.

### 5.2 The recipe once the engine is in the repo

- **Characters:** code-drawn vector puppets from the studio's $0 2D engine.
  - They look identical in every shot and cost nothing.
  - We keep our 2.0 to 2.2-head chibi proportions. Those differ from Book Reader's 2.3 to 2.5, but the difference that matters at phone size is the face and line style, set against MationMan's in section 4.
  - Add a line-weight hierarchy, two-tone cel shading with a rim light, drawn eyes with brows and irises (never white face discs with dot eyes), an 8-face sheet per lead, 3/4 views, and 2 to 3 states (normal, damaged, powered).
- **Backgrounds:** AI-painted plates in 3 to 4 parallax layers with haze, one palette per location. About 20 stills per Short, at about $0.07 each, plus a one-time plate library of 10 to 15 locations (about $1.50 to $2.50).
- **Motion in code:** the camera moves, pose and face swaps, impact frames in our own style (a 2-frame burst in the story's signal colour, never a white silhouette), 3 to 4 frames of hit-stop, shaped bursts and debris instead of plain white rings, glow, particles and shake.
- **AI image-to-video is optional.** First run a $1.29 test (2 shots × 3 takes) to see whether flat line art survives it at phone size. It needs Gabriel's yes.
- **Violence symbols (ours):** a power object in the hero's colour that cracks or goes dark, a colour draining to grey, a sticker-style impact flash. Never a heart icon or a stone statue, and never as the ending image (section 3).
- **Voice:** edge-tts `en-US-BrianMultilingualNeural` narrates. Doctor Doom keeps the studio's locked `en-US-ChristopherNeural`. Other characters get distinct voices from the channel pool.
- **Captions:** drawn by the engine (section 3.1).
- **Cost:** about $2 to $7 per Short (estimate).
- **Time:** 2 to 3 h of bot work per Short once the engine and its layers are in the repo (guess).
- **Difficulty against the reference's 47 shots:** 26 easy, 20 medium, 1 hard. The hard one, a long crane through a dressed street, becomes a cut.

## 6. The 3D recipe (the channel to be picked)

- **Look:** collectible vinyl figures in miniature dioramas. It is ours, and far from the reference's ball heads with drawn faces.
  - **Figures:** 2.6 to 2.8 heads tall, with sculpted faces (brows, lids, cheeks, noses) and painted glossy irises.
  - **Material:** satin vinyl with peg joints at the neck, shoulders and hips. No black outline.
  - **Sets:** tabletop dioramas in card, wood and resin, lit by practical miniature lights.
- **Lens:** macro toy-photography light, a rim light in the signal colour, haze, and shallow focus even on wides. Rack focus between two figures is the lane's signature move. Same timing rules as 2D, so about 45 generated shots per Short.
- **Violence symbols (ours):** paint draining to clear vinyl, a part popping off at a peg joint, a light-up core going dark, a figure pushed back into its blister box.
- **Needs first** (none of these exist today):
  1. **genvideo merged** (open PR #42). It brings the keyframe and clip steps, price checks, spend caps and per-job approval.
  2. **A Gemini API key with a prepaid balance** for the keyframes. Image models have no free tier, and Google asks for at least about $5.
  3. **A Kling API key with a resource pack** for the clips. Pack prices were not confirmed. The other route is the Higgsfield API that the studio used for Santa Doom.
  4. Each key goes in the Mac's Keychain, and each purchase needs Gabriel's yes.
- **Pipeline, first three Shorts (option A, inferred):** AI image-to-video from locked keyframes.
  1. Character sheets once per character (Gabriel approves them once).
  2. One master still per location, with state variants made by image edit.
  3. One keyframe per shot, from the set plate plus the character sheets.
  4. 3 s clips with the sound off, keeping the best 1 to 2 s. At most 2 takes per shot.
  5. Start and end frames for any state change or exact count.
- **Cost (estimates, 45 generated shots):** about $19 to $51 per Short, $27 in the middle case, plus a one-time kit of about $8. Three Shorts with the kit come to about $89 ($65 to $159).
  - The low and middle cases price clips at Higgsfield's Kling 3.0 rate ($0.0714 a second). On genvideo's direct Kling 3.0 route ($0.084 a second) the middle case is about $31. Stills are priced from genvideo's Nano Banana catalog.
  - A lean route makes only 30 clips and gets the other picture changes from crops, punch-ins and inserts of them: about $13 to $34 ($19 middle). It must still meet the section 3 pace target.
  - Proposed caps: **$35 a Short and $100 for the first three, kit included.** Each paid job needs Gabriel's yes before it runs.
- **Time (estimates):** about 1 day of setup (kit, look block, channel config) once the needs-first list is done. Then about 4 to 7 h per Short, most of it about 81 clip jobs run 3 at a time.
- **In parallel:** the free headless Blender benchmark, once installing Blender gets Gabriel's yes.
- **Switch rules:**

| Signal on the first three Shorts | Move to |
|---|---|
| More than 1 clip in 3 rejected for drift after 2 takes | Blender keyframes, then image-to-video, for hero shots |
| Clips over $35 a Short, or takes averaging over 2.5 | The lean route, or the cheaper Kling 2.6 for simple shots; Blender if that fails |
| Fights or exact counts fail twice | Blender for those shots |
| The Blender benchmark looks as good on a phone, side by side | Blender as the default ($0 a Short) |
| The lane passes (section 8) and goes daily | Blender, because about $27 × 30 a month pays for a 1 to 2 week build |

- **Narrator:** before launch, test a Qwen3-TTS VoiceDesign narrator (described in words, never cloned from a person) against Brian on the same script. A different voice keeps the two lanes from sounding alike. Check that it stays the same from line to line.
- **Disclosure:** a toy look is non-realistic, so YouTube's rules don't require an AI label (inferred from its disclosure page). YouTube may still add a label on its own. A photoreal look or a real actor's face would need one, and is out of this lane anyway.

---

## 7. Packaging

| Item | Rule | Lock or recommendation |
|---|---|---|
| Title | **40 characters or fewer**, no hashtags | Studio lock (Dec 22) |
| Title pattern | A question with the household name early: "Why…", "How…", "What…". Our own wording. Keep the answer out of the title. | Recommendation (both million-view Shorts use a "Why" title) |
| Title words never used | "deleted scene", "official", "leaked", "extended cut" | Recommendation (spam and misleading-metadata policy). Checked by hand: preflight does not read titles. |
| Spoilers | First line of the description, for example "Avengers: Doomsday spoilers." A spoiler tag in the title costs about half of the 40 characters. The studio's `DOOMSDAY / SPOILER ALERT` cover badge is the third option. | Recommendation; Gabriel's call (section 9) |
| Description | A one-line teaser that does not give the answer; the spoiler line when relevant; the line **"Unofficial fan-made animation."**; **3 to 5 targeted hashtags at the bottom** | Hashtags: studio lock. Disclosure line: recommendation (YouTube's fan-channel guidance) |
| Closer | A tight, story-specific last line of 3 to 5 words that turns the title around and lands the stakes. It is the final spoken line; the sting plays after it. | Studio lock (story-specific closer). `preflight_check.py` checks that the closer is present and is the last spoken line; its length is a manual check. |
| Calls to action | **No Subscribe CTA,** spoken or on screen, and no end card | Studio lock |
| Thumbnail or cover | The cover is picked on purpose (section 3). Faces and any words stay inside the desktop-safe zone, 18% from top and bottom. A custom cover needs a phone-verified channel (`wiki/channel-phone-map.md`). Set it in the upload's cover or thumbnail picker (guess: confirm the screen on the first upload). | Studio lock (18%) plus recommendation |
| Pinned comment | Draft an either-or question for Gabriel's OK. Answer lore questions in the first 2 hours after posting. Pinning also needs a phone-verified channel. | Recommendation |
| Audience | "Not made for kids". The stories are about deaths and villains, for teen and adult fans (inferred). | Recommendation |
| Category | Film & Animation | Recommendation |

---

## 8. Measures, pass lines and the first-five test

Write **public numbers only** in this repo: views, likes, comments and subscribers. Studio values (retention, stayed-to-watch, watch time, click-through, revenue) may guide decisions in chat but never go into these files.

### 8.1 Pass lines for each Short (public views)

The lines come from the Dec 26 research note `CHANNEL_AND_REBRAND.md`. A second Dec 26 note, `COMPARISON.md`, set stricter lines for the Spider-Man Short alone: at 24 h a stall line of 5,000 and a pass of 7,000; at 72 h a pass of 10,000 that is also at least 4 times the 2 h read. This playbook uses the first set because it applies to every Short, not one (inferred).

| Age | Floor (YouTube's first test only) | Pass | Strong |
|---|---|---|---|
| 24 h | under 2,500 | 5,000 or more | 25,000 or more |
| **72 h (the decision read)** | under 3,000 | 10,000 or more | 30,000 or more |
| 7 days | under 3,500 | 15,000 or more | 50,000 or more |

**Side checks** (guides, not gates):
- About 11 or more likes per 1,000 views. The reference has 11.5; the Dec 26 note's guide of 12 would fail the reference itself.
- At least 10% growth between 48 and 72 h.
- Public subscribers gained per 1,000 new views, logged for comparison only. Outside channels ran at 0.5 to 0.7, and Book Reader at about 0.7 on its hit, so no line is set.

**For scale:**
- Book Reader and MationMan's floor is 25,000 to 30,000 a Short.
- Their million-view Shorts are about 1 in 7.
- The median outside story Short in this format has about 100 views.
- Our first 2D Short had 4,105 views at 13 h: past the 24 h floor above, but under `COMPARISON.md`'s 24 h stall line.

### 8.2 The first-five test, per lane

1. **Five Shorts per lane, built to this playbook.** Each has its own question, rule, sets and staging.
2. **Hold the craft constant:** the same voice, caption spec, packaging pattern and posting slot. Change one thing at a time, only between Shorts, and log it.
3. **Topic mix:** 3 questions tied to a film in cinemas and 2 evergreen ones (inferred). This gives a direction, not proof.
4. **Read each Short at 24 h, 72 h and 7 days.** Read with `yt-dlp --no-cookies --skip-download` and log the read times.
5. **Decide on the hit rate at 72 h across all five:**

| Result | What to do |
|---|---|
| 3 or more of 5 pass, and no more than 1 under the floor | **Go.** Keep the lane. Ask Gabriel about a daily cadence. For Nuvo Cuts, the rename question opens. For 3D, review the Blender switch. |
| 1 or 2 of 5 pass | **Keep the style.** Change one thing per Short (topic tie, length or hook) and run five more. |
| None of 5 pass | **Rethink before changing the style.** Gabriel or Claude compares Studio's retention for these five with the channel's older Shorts, privately. |

**Baseline for Nuvo Cuts:** "Why Villains Fear a Quiet Spider-Man" (posted Dec 26, 2026) was made before this playbook. The recommendation is to treat it as the baseline, not one of the five (inferred). The Dec 26 research counted it as Short 1 of 5 for its rename rule; Gabriel decides (section 9).

**Extra measures for the 3D lane:** cost per Short against the cap, takes per kept clip, and drift rejects, all checked against the switch rules in section 6.

**Per-Short build log** (kept with the build):
- picture changes per 10 s
- word and sentence counts
- the stops
- LUFS and true peak
- the cost and takes
- the QA results
- the difference card

### 8.3 Cadence (proposed rule change (a), pending Gabriel)

- The Dec 22 lock in [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md) applies to "every active YouTube channel": daily long-form and 2 Shorts a day. This playbook asks Gabriel to exempt the fan-animation lanes from it during the first-five test. Until Gabriel decides, nothing posts on these lanes without Gabriel's OK anyway.
- Proposed instead: **one Short every 1 to 2 days per lane, at most one a day**, in one fixed slot per lane. The two lanes use different slots, for example 2D at 5:00 PM ET and 3D at 7:00 AM ET (the studio's two slots). Four of Book Reader's five Shorts went up between 5:00 and 7:30 PM ET.
- **No long-form on these lanes for now.**
- `channel.json` keeps the studio Shorts ceiling: 2 a day, 8 hours apart.

---

## 9. Open decisions for Gabriel

One line per decision, ordered by what blocks the first Short. Every recommendation is (inferred).

**Blocks the first 2D playbook Short**

1. **Who hands over the 2D engine, and by when.** Recommendation: the Content Creation Lead (guess: Grok), who made the Dec 26 Short, puts the engine in this repo within 3 days; if not, build the R2 Remotion fallback (section 5.1). Reason: no bot on the Mac can make a playbook Short without it.
2. **Who runs the 2D lane: a self-contained Nuvo Cuts bot, or the 4-station line.** Neither is set up: there is no `personas/nuvo-cuts.md`, and the station personas serve only the three flywheel channels. Recommendation: a self-contained lane run by whoever holds the engine, with a new `personas/nuvo-cuts.md` and a catalog row, using the station checklists in the RUNBOOK. Reason: the engine and the Dec 26 Short sit with that owner, and PR #40's handbook already puts Nuvo Cuts directly under the Content Creation Lead. Revisit if the lane passes and goes daily.
3. **An exception to the account isolation rule for Nuvo Cuts.** The rule in [`ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md) reads: "Experimental, new or higher-risk channels must never share a Google account with flagship active channels." Nuvo Cuts is on Studio Account A with Multiverse What Ifs, its Spanish mirror and Comics Lane Truth. If that account is terminated, all of them go down together, and YouTube says channels linked to one with 3 active strikes are also "subject to termination". Only Gabriel can grant an exception. Options:
   - **Move Nuvo Cuts to its own Google account** before the first playbook Short. This follows the rule. It needs Gabriel's sign-in and phone verification (guess: a Brand Account channel can change its owner without losing the channel).
   - **Keep it on Account A as a time-limited exception.** Decide on the move before the fifth playbook Short posts, and pause posting at the first copyright strike or claim on Nuvo Cuts until Gabriel decides.

   Recommendation: the time-limited exception, as an exception request. Reason: the channel is already there with its first Short, the lane uses original animation with no film footage, and the trigger comes before any harm. If Gabriel declines, move it first.
4. **Phone verification for Nuvo Cuts.** Custom covers and pinned comments need it, and `wiki/channel-phone-map.md` lists Nuvo Cuts as "Verification phone unconfirmed". Recommendation: Gabriel confirms or verifies before the first playbook Short. Reason: the cover rule and the pinned comment depend on it.
5. **Rule change (a), cadence:** exempt the fan-animation lanes from the Dec 22 daily cadence during the first-five test (section 8.3). Recommendation: yes. Reason: no fan-animation engine can make daily long-form yet, and five Shorts per lane are enough to judge.
6. **Rule change (b), pace in the last 10 s:** allow about 4 picture changes there, below Station 2's 7 to 11, while the Short averages 7 to 9. Recommendation: yes. Reason: the reference lands its ending this way. It is one data point, so review it after the first five.
7. **One YouTube Studio sitting** to fill a local Audio Library cache with licence notes: Gabriel signs in, and Claude drives Chrome. Recommendation: before the first playbook Short. Reason: the music rule needs it.
8. **Spend for 2D:** the plate library (about $1.50 to $2.50 once, then about $2 to $7 a Short) and the optional $1.29 style test. Recommendation: approve the plate library once the engine is in the repo; hold the style test until the first five show whether action shots are missed. Reason: no spend before the engine can use it.

**Before the first five are judged**

9. **Whether the Spider-Man Short counts as Short 1 of 5.** Recommendation: count it as the baseline only. Reason: it was made before the playbook, with a counter, checklist and locked camera.
10. **Spoiler marking:** the description's first line, a title tag, or the studio's `DOOMSDAY / SPOILER ALERT` cover badge (`personas/assembly-and-qa.md`). Recommendation: the description line on every spoiler Short, plus the badge on the cover of Doomsday spoiler Shorts as the studio already does. Reason: it follows the existing studio rule and costs no title characters.
11. **Whether the two lanes may share stories.** Recommendation: no, during the first-five test (section 4, item 10). Reason: two channels telling one story the same week reads as a template.
12. **Narrator rule:** this playbook keeps "the narrator never reads character dialogue". Gabriel could allow short quoted lines in the narrator's voice, as the reference does. Recommendation: keep the rule. Reason: the effect comes from the silence and the cut, and the rule is studio-wide.
13. **The dashboard row.** `docs/data.json` still lists Nuvo Cuts as "On hold". The Console feed shows only "Active" rows, so the official 2D channel is missing from the Console. `scripts/refresh_observability.py` keeps that status by hand and maps `nuvo-cuts` to the `celebrity-clips` niche. Recommendation: once this playbook is approved, set the row to Active (schedule "Pending Gabriel", approval "Mandatory before every post") and fix the niche. Reason: it is a label, but it changes the active-channel count Gabriel sees.
14. **The 11 older Nuvo Cuts Shorts.** The Dec 26 note `CHANNEL_AND_REBRAND.md` said to unlist them as soon as one new-style Short passes. PR #40's handbook says they were set to Private on Dec 26 (not checked). Recommendation: check their state on the next public read; if any are public, unlist them after the first pass, as planned.

**The 3D lane**

15. **Which channel gets the 3D lane.**
    - **A brand-new channel on its own Google account:** follows the isolation rule. It needs Gabriel's sign-in, phone verification and the 7-stage setup pipeline.
    - **Crossover Clash, renamed:** faster. It is halted with a format overhaul pending and has 4 subscribers. But it is on Studio Account A, so it needs the same exception as item 3. It is also one of the four channels under the Dec 22 cadence lock. Using it means removing it from the Active YouTube channels table and from `ACTIVE_CHANNELS` in `tests/test_studio_strategy.py`, dropping its daily long-form cadence and its `require_explicit_winner` closer, and renaming it.
    - **Not Account B,** which would put StillWaterAfterDark at risk.

    Recommendation: the brand-new channel. Reason: it follows the rule with nothing to undo later, and the 3D lane can't start until genvideo, the keys and the balances are ready, so the slower setup costs little time.
16. **Spend for 3D,** each job approved one at a time: the Gemini prepaid balance (at least about $5), a Kling resource pack (price unknown) or Higgsfield credits, the kit (about $8), and clips capped at $35 a Short and $100 for the first three, kit included. Recommendation: approve the balances and the kit once genvideo is merged, and the clip caps once the 3D channel exists. Reason: nothing can use the money before then.
17. **Installs:** Blender 5.2 LTS for the free 3D benchmark; Remotion only if the R2 fallback or the caption renderer needs it. Recommendation: Blender when the 3D lane starts; Remotion only on fallback.
18. **Batch approval of 3D keyframes** from one contact sheet, as `genvideo` already supports (open PR #42). Recommendation: yes, one sheet per Short. Reason: about 45 keyframes one by one is slow.

**Later**

19. **Nuvo Cuts rename** (the Dec 26 research suggested "Nuvo Verse"). Recommendation: decide after the first-five read, only on a "go".

---

## Studio locks this playbook keeps, the rule changes it asks for, and tooling changes

| Studio lock | How this playbook keeps it |
|---|---|
| 1-to-1 `beats.json` sync | One beat is 1 to 3 sentences (one by default), with its own TTS file and one visual. That visual is one rendered beat clip (`beats/bNN.mp4`), which may hold several shots. Until a `generated` visual kind exists, it is recorded as `kind: clip` with `clip_path`, `start_sec`, `end_sec`, `visual_subject` and `frames_verified: true`, after a look at its frames. The shot list lives in the shot plan, not in `beats.json`. |
| `sync_qa_sheet.png` and `sync_qa_verified: true` | Required before shippable, as for every channel. |
| `shippable_gate.py` | Required before approval. |
| Audible-audio QA | -14 LUFS, -1 dBTP; must pass. |
| Titles of 40 characters or fewer, no title hashtags | Section 7 |
| 3 to 5 hashtags at the bottom of the description | Section 7 |
| No Subscribe CTA; story-specific closer | Section 7; `allow_cta: false` in `channel.json` |
| YouTube Audio Library music | Section 3.2 |
| Locked voices | Brian narrates. Doctor Doom keeps `en-US-ChristopherNeural`, and nobody else uses it. |
| Owner pre-publish approval | Every Short goes to Gabriel (video, cover, title and alternates, description, pinned-comment draft, QA results) before it is published. No auto-publish. |
| No post-hoc lip sync | Quoted lines are staged masked, turned away, wide or off-screen, or become reported speech. |
| Paid generation only with Gabriel's yes per job | Sections 5, 6 and 9 |
| 7 to 11 cuts per 10 s (Station 2) | Met on average (target 7 to 9). The last 10 s at about 4 needs rule change (b). |
| Dec 22 cadence on every active YouTube channel | **Not met** unless Gabriel approves rule change (a). |
| Account isolation (`ACCOUNT_GROUPINGS.md`) | **Not met** for Nuvo Cuts, or for Crossover Clash if it is picked for 3D, unless Gabriel grants an exception (section 9, items 3 and 15). |

**Rule changes this playbook asks Gabriel for.** None is in force until Gabriel says yes.
- **(a) Cadence:** the fan-animation lanes are exempt from the Dec 22 daily long-form and two-Shorts-a-day cadence during the first-five test. One Short every 1 to 2 days per lane instead, and no long-form.
- **(b) Pace:** in the last 10 s of a Short, picture changes may drop to about 4, below Station 2's 7 to 11, to land the ending. The Short still averages 7 to 9.
- **(c) Account isolation:** an exception for Nuvo Cuts on Studio Account A, time-limited as section 9 item 3 describes (and for Crossover Clash only if Gabriel picks it for 3D).

**Tooling changes proposed (no rule change):**
- **A `generated` visual kind in `beats.json`.** It would record the still or clip path, the model, a prompt hash, the references, the approval id and `frames_verified`. Until then the `kind: clip` workaround above applies.
- **`sync_qa_sheet.py` on macOS.** Its font search covers Linux only, and Homebrew ffmpeg has no `drawtext`, so it fails on the studio Mac (4 tests in the suite fail there for this reason). It needs macOS font paths and a Pillow text fallback, or a Linux runner.
- **A `style_targets.py` report** for picture changes per 10 s, a move on every shot, the close-up share, the ending image and the caption band. It reports against the section 3 targets and blocks nothing.
- **Preflight checks for this lane:** the closer's word count, and the banned words in titles. Today preflight checks only that the closer is present and last, and scans only spoken lines for banned phrases.
- **The household-name hook check** in `preflight_check.py` prints a Multiverse What Ifs message. Make the message channel-neutral before turning the check on for Nuvo Cuts.

## Related

- Studio lock: [`docs/STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md), section 9
- Nuvo Cuts: [README](../channels/nuvo-cuts/README.md) · [STYLE_GUIDE](../channels/nuvo-cuts/STYLE_GUIDE.md) · [RUNBOOK](../channels/nuvo-cuts/RUNBOOK.md) · [channel.json](../channels/nuvo-cuts/channel.json)
- Study handoff: [`handoffs/from-arbiter/2026-12-27-book-reader-loki-close-study.md`](../handoffs/from-arbiter/2026-12-27-book-reader-loki-close-study.md)
- Account isolation rule: [`docs/ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md)
- Phone verification map: [`wiki/channel-phone-map.md`](../wiki/channel-phone-map.md)
- Validators: [`scripts/validate_beats.py`](../scripts/validate_beats.py), [`scripts/sync_qa_sheet.py`](../scripts/sync_qa_sheet.py), [`scripts/shippable_gate.py`](../scripts/shippable_gate.py), [`scripts/preflight_check.py`](../scripts/preflight_check.py)
- YouTube policy pages read Dec 27, 2026: [channel monetization policies](https://support.google.com/youtube/answer/1311392) (inauthentic and reused content), [AI disclosure](https://support.google.com/youtube/answer/14328491), [likeness claims](https://support.google.com/youtube/answer/17133929), [Shorts and claimed content](https://support.google.com/youtube/answer/12504220), [impersonation and fan channels](https://support.google.com/youtube/answer/2801947), [spam and misleading metadata](https://support.google.com/youtube/answer/2801973), [advertiser-friendly guidelines](https://support.google.com/youtube/answer/6162278), [copyright strikes](https://support.google.com/youtube/answer/2814000)
