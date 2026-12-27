# Nuvo Cuts Runbook

Status: **active**, the 2D lane of the fan-animation Shorts format (Gabriel, Dec 27, 2026). The playbook behind this runbook is proposed and waits on Gabriel's approval.

**The pipeline:** code-drawn vector puppets from the studio's $0 2D engine, AI-painted background plates, and the camera, effects and captions all in code. AI image-to-video is optional and waits on a style test.

**Inputs:**
- Format rules: [docs/FAN_ANIMATION_SHORTS.md](../../docs/FAN_ANIMATION_SHORTS.md)
- House style: [STYLE_GUIDE.md](STYLE_GUIDE.md)
- Locked config: [channel.json](channel.json)

Each step is recorded in the build folder, outside git: `~/Movies/content-studio/nuvo-cuts/<short_id>/`.

**Gates and targets.** Only the studio locks are gates: `validate_beats.py`, the sync QA sheet, audible-audio QA, preflight, `shippable_gate.py`, and Gabriel's OK. A failed gate stops the line and names the station that fixes it. The playbook's craft numbers (pace, camera, close-ups, captions, colour) come from one reference Short, so they are **targets**: a miss is logged and explained, and it does not stop the line.

## 0. Before the first playbook Short (in this order)

Today no bot can run this lane end to end. Each blocker has an owner and an "until fixed" path.

| # | Blocker | Owner | Until it is fixed |
|---|---|---|---|
| 1 | **The 2D engine is not in this repo or on the studio Mac.** PR #40's handbook only names its modules. Bring it in under `tools/nuvo2d/` (or similar) with a README and a smoke test. | The Content Creation Lead, who made the Dec 26 Short (guess: Grok) | The engine's owner makes the next 1 or 2 Shorts with the interim rules in playbook section 5.1. If the engine is not in the repo within 3 days of Gabriel approving the playbook, build the R2 Remotion fallback (needs Gabriel's yes on the install and the spend). |
| 2 | **Who runs the lane.** There is no `personas/nuvo-cuts.md`; `load_persona.py --slug nuvo-cuts` fails, and the station personas serve only the three flywheel channels. | Gabriel decides (playbook section 9, item 2); then whoever writes the persona | The engine's owner runs the steps below by hand, using the station checklists. |
| 3 | **Account isolation.** Nuvo Cuts shares Studio Account A with the flagship, against the rule in `docs/ACCOUNT_GROUPINGS.md`. | Gabriel (an exception or a move) | Nothing posts until Gabriel grants the exception or the channel moves. |
| 4 | **Phone verification.** Custom covers and pinned comments need it; `wiki/channel-phone-map.md` lists Nuvo Cuts as "Verification phone unconfirmed". | Gabriel | Post without a custom cover or pinned comment only if Gabriel says so. |
| 5 | **The QA sheet can't render on the studio Mac,** so `shippable_gate.py` can't pass there (see "Known blockers"). | Whoever fixes `sync_qa_sheet.py` (a tooling PR) | Run `sync_qa_sheet.py` and `shippable_gate.py` on a Linux runner with the build folder, and attach the sheet to the approval package. |
| 6 | **Engine layers:** a camera layer (push, pull, pan, roll, shake), a parallax plate layer with haze and blur, the effects kit (impact frame and bursts in the signal colour, hit-stop, debris, glow, particles, speed lines), and a caption layer that draws text. | The engine's owner | Push-ins added after render with ffmpeg's `zoompan` or `scale` and `crop` filters. |
| 7 | **Character registry:** 6 to 8 heroes and villains in our own chibi designs. For each: an engine id and version; 2 to 3 costume signs; front, 3/4 and side views; the 8-face sheet plus a blink; 2 to 3 states; hand poses. Sheet PNGs stay outside git (`~/Movies/content-studio/nuvo-cuts/kit/`); the registry text lives in the repo. | The engine's owner | Use the characters the engine already has for the interim Shorts. |
| 8 | **Plate library:** 10 to 15 reusable locations with foreground layers. About $1.50 to $2.50 one-time; each paid job needs Gabriel's yes. | The engine's owner, after Gabriel's yes | The engine's existing backgrounds. |
| 9 | **Music and effects cache:** 15 to 20 YouTube Audio Library tracks and about 30 sound effects, each with its title, artist, licence type and any attribution line. Files go to `~/Movies/content-studio/audio-library/`. | One YouTube Studio sitting: Gabriel signs in, and Claude drives Chrome | Pick each track by hand from the Audio Library for that Short and record its licence line. |
| 10 | **The channel page.** The description says "unofficial fan-made". The avatar, banner, palette and title style copy neither Book Reader nor MationMan. | The lane's runner; Gabriel signs in for channel edits | Check it before the first playbook Short posts. |

## 1. Idea & script (Station 1: Script & Story)

- [ ] **The question.**
  - It is one fans already ask, with the evidence noted (comments, press plot-hole lists).
  - It is about a household hero.
  - No popular Short has answered it yet, and it is not a premise Book Reader or MationMan used.
  - It is paired with a storyline-bank entry or a cited comic issue. Theories are labelled.
- [ ] **The difference card** (playbook section 4, item 8): the question, the invented rule, the rule image, the hero set, the ending image and the signal colour. Each is checked as different from the reference, from MationMan's 2D Shorts, and from our last five Shorts on both lanes. Any match goes back to the start of this step.
- [ ] **Our invented rule,** and the one image that shows it.
- [ ] **The script** follows the timing spine in the playbook (section 2):
  - 140 to 155 words in 30 to 32 sentences of 2 to 8 words (targets);
  - two household names in the first sentence, and the question finished by 3 s;
  - the turn at 70 to 85%;
  - the title question asked and answered on screen;
  - a 3 to 5 word story-specific closer that turns the title around. Count its words by hand; preflight checks only that it is present and last.
- [ ] **Option beats:** say which ones this Short uses. They differ from the last Short's.
- [ ] **The obvious objection** a viewer will raise is answered inside the Short.
- [ ] **Quoted lines** are assigned to a character voice (Doctor Doom keeps his locked voice; others come from the pool), or rewritten as reported speech. The narrator reads no character dialogue.
- [ ] **`beats.json`:** one sentence per beat (1 to 3 allowed), `tts_audio` per beat, a closer beat with its own visual, and `schema_version` 1.0.0.
- [ ] `python3 scripts/validate_beats.py --build-dir <build>` passes. Rerun it after Station 2 fills in the visuals.

## 2. Optional punch-up (Comedy Studio)

- Only if a beat needs a lighter line. The lane's tone stays earnest.

## 3. Visuals & animation (Station 2)

- [ ] **Shot plan** (`shotplan.json` in the build folder). For every shot, record its beat, the shot size, camera move, characters, pose and face, plate, effects and caption keyword. **Targets, not gates:**
  - 7 to 9 picture changes per 10 s on average, with a median shot of 1.1 to 1.4 s. The last 10 s may slow to about 4 only if Gabriel approved rule change (b); otherwise keep 7 or more there too;
  - a move on every shot;
  - 20% or more close-ups or inserts;
  - an impact frame in our own style on every hit;
  - one hero set reused in changing states;
  - a palette per location and one signal colour;
  - frame 0 mid-action;
  - an ending image from the playbook's options, never a drained, greyed or stone hero whose motif object still glows.
- [ ] **Characters** come from the registry at a recorded version. Their costume signs are checked on every shot.
- [ ] **Plates** come from the library, or are made new within the cap Gabriel approved, with the location's palette block.
- [ ] **Render.** The engine renders each beat to one beat clip, `beats/bNN.mp4`, with parallax, the camera moves, pose and face swaps, and effects. A beat clip may hold several shots: the shot list stays in the shot plan. Mouth swaps drawn at render time count as native animation (confirm with Claude in the main channel before the first use).
- [ ] **Record each beat's visual** as `kind: clip` with `clip_path` (the beat clip), `start_sec`, `end_sec`, `visual_subject` and `frames_verified: true`, after looking at the frames. Record one visual per beat, not one per shot. This is needed until `beats.json` gets a `generated` kind.
- [ ] **Optional AI action clips,** only after the $1.29 style test passes and with Gabriel's yes on the spend:
  - at most 4 per Short;
  - each one starts from an engine frame;
  - each is trimmed to real frames, with its cost recorded.
- [ ] **Cover:** a hero close-up picked on purpose (STYLE_GUIDE), inside the 18% desktop-safe zone. On a Doomsday spoiler Short, add the studio's `DOOMSDAY / SPOILER ALERT` badge if Gabriel applies that rule to this lane (playbook section 9, item 10). Setting a custom cover needs phone verification (step 0, item 4).

## 4. Audio & lip-sync + audible-audio QA (Station 3)

- [ ] **Voices.** Per-sentence TTS on the locked voices: Brian narrates, Doctor Doom uses `en-US-ChristopherNeural`, and each other character gets its own pool voice.
- [ ] **Word check.** Run speech-to-text on each sentence clip. Regenerate any wrong words, and save the word timestamps.
- [ ] **Stops:** 0.45 to 0.75 s after each sentence, 0.2 to 0.4 s inside a count, and two 0.4 to 0.6 s suspense pauses.
- [ ] **The villain's key line:** the 0.6 s full mute before it, with the cut 0.25 s before the line.
- [ ] **Music** from the local YouTube Audio Library cache (`music_source: youtube_audio_library`), with the licence line recorded. The bed sits about 7 dB under the voice. Colour changes at the turns, and a sting after the last word.
- [ ] **Effects:** a hit, whoosh or bell near about half the cuts, and a boom on every impact frame.
- [ ] **No post-hoc lip sync.** Bad mouth shots go back to Station 2.

## 5. Assembly & QA (Station 4)

- [ ] **Captions** drawn into the picture by the engine: 1 to 2 words, word-synced, centre at 64 to 68%, inside the 90 px margins.
- [ ] **Export:** 1080x1920, 30 fps, H.264 yuv420p plus AAC. Two-pass loudnorm to -14 LUFS and -1 dBTP.
- [ ] `python3 scripts/validate_beats.py --build-dir <build>` passes. **(Gate)**
- [ ] `python3 scripts/sync_qa_sheet.py --build-dir <build>` has run, and someone has looked at the sheet. Set `sync_qa_verified: true`. On the studio Mac this needs a Linux runner today (step 0, item 5). **(Gate)**
- [ ] The audible-audio QA report says PASS (`skills/audio-and-lip-sync/studio-audible-audio-qa`). **(Gate)**
- [ ] `python3 scripts/preflight_check.py --channel nuvo-cuts --manifest <manifest>` says PREFLIGHT PASS. The manifest's last spoken line is the story-specific closer. **(Gate)**
- [ ] `python3 scripts/shippable_gate.py --build-dir <build> --write-status` says PASS. **(Gate)**
- [ ] **Style targets** checked by hand and logged with any miss explained (a `style_targets.py` report is proposed).
- [ ] **Facts** are checked against their sources.
- [ ] **Duplicate check:** a read of both fan-animation channels (Nuvo Cuts and the 3D channel, once picked) finds no repeated question, rule, ending image or beat order.
- [ ] **Packaging:**
  - a title of 40 characters or fewer, a question with the household name early, no hashtags, and none of the banned words ("deleted scene", "official", "leaked", "extended cut"; checked by hand);
  - a description with a teaser, a spoiler line when relevant, "Unofficial fan-made animation." and 3 to 5 targeted hashtags at the bottom.

## 6. Pre-publish approval (mandatory)

- Send Gabriel in chat:
  - the video;
  - the cover;
  - the title and two alternates;
  - the description;
  - the pinned-comment draft;
  - the QA results, including the sync QA sheet;
  - the difference card and any style-target misses.
- Wait for Gabriel's OK. **Never auto-publish.**

## 7. Publish & spacing

- Only after Gabriel's OK.
- **Ceiling** (`channel.json`): 2 Shorts a day, 8 hours apart.
- **Recommendation for the first-five test** (rule change (a), pending Gabriel): one Short every 1 to 2 days, at most one a day, in one fixed slot (5:00 PM ET suggested), never the 3D lane's slot.
- **Cover:** set it in the upload's cover or thumbnail picker (guess: confirm the screen on the first upload). It needs a phone-verified channel.
- Audience: "Not made for kids". Category: Film & Animation.

## 8. After publishing

- Post the approved pinned comment (needs a phone-verified channel). Answer lore questions in the first 2 hours.
- **Read public numbers** at 24 h, 72 h and 7 days with `yt-dlp --no-cookies --skip-download`: views, likes, comments and subscribers. Log them with the build numbers.
- **Judge the lane by hit rate** over the first five playbook Shorts at 72 h (playbook section 8). Never judge on one video.
- **Write only public numbers in this repo.** Studio values stay out.

## Known blockers on the studio Mac (Dec 27, 2026)

- **`sync_qa_sheet.py` fails** with "No TrueType font found". Its font search covers Linux only, and Homebrew ffmpeg has no `drawtext` filter. As a result, `shippable_gate.py` can't pass on the Mac. Fix: macOS font paths plus a Pillow text fallback. Until then, run the sheet on Linux.
- **The Mac's ffmpeg can't burn captions** (no `drawtext`, `subtitles` or `ass` filter). The engine draws them instead.
- **`beats.json` has no `generated` visual kind.** Use the `kind: clip` workaround in step 3.
- **There is no `style_targets.py` yet.**
- **There is no local Audio Library cache yet** (step 0, item 9).
