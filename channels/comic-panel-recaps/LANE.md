# Comics Lane Truth — LANE

Channel: [@comicslanetruth](https://www.youtube.com/@comicslanetruth), ID `UC0sx8Nhw-RDfvFj2TK7yDmg`. Language: English. The repo slug remains `comic-panel-recaps`; use that slug for preflight.

Start every Comics Lane Truth build with [START_HERE.md](../../START_HERE.md) and [RULES.md](RULES.md). This file holds the detailed lane notes. A build uses only this channel's files, pipeline and assets; if this file differs from [RULES.md](RULES.md), **RULES.md wins**. A build reads this file only and uses only the pipeline and assets listed here. It overrides older notes in this folder where they differ. Stop and ask Gabriel if a needed item is missing or marked **TODO: confirm with Gabriel**.

Run repo commands from `/workspace/content-studio`. The build scripts below are episode-specific: copy them into a new episode folder and change their paths. Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`.

## Format

- **100% real Marvel Comics / WEBTOON panels.** One complete canon comic story per Short, told fast by one narrator.
- Strictly issue-by-issue: *Secret Wars (2015)* #1, #2, #3, and onward, then Battleworld domains, then 1990s *Age of Apocalypse* starting with *Legion Quest* and Professor X. Never skip ahead before earlier parts are live.
- Full story: about 375–600 words for 100–160 seconds. Third person, past tense. No "you", no questions to the viewer, no quoted dialogue. Hold the main answer past 70% of the runtime.
- Score the story before scripting and log proof: (1) one named character is the title subject, (2) a peak event, (3) world/timeline/life at risk, said aloud, (4) one rule-breaking idea, (5) a panel showing that idea with the title character, (6) main answer held past 70% and then a reversal, sacrifice, or bigger threat. Points 1 and 2 are required.
- **Summary pilot** ("What is X?"): only for a place, being, or event that a current film, trailer, or show has shown or named. First, signed out, search YouTube Shorts for "what is X" (or who/how), keep the videos among the first 20 whose titles ask about X, and check those uploaded in the last 7 days by channels under 10K subscribers; if there are at least 4 such Shorts and half or more have under 1,000 views, pick another subject. Confirm the film tie from a published plot summary or review and log the link. 60–80 seconds, about 200–270 words. Open at 0.0 s with the title question and a one-line answer starting "In the comics,". Frame 1 and the last line use the same panel. End on one sentence saying what X really was, with no CTA. Before scripting a summary Short, open YouTube's Shorts search for "what is X?" (or who/how) signed out and review the first 20 results; if at least 4 are from channels under 10K subscribers and half of those have under 1,000 views, pick another subject.
- Family-friendly: no swearing; skip gory panels.
- Shorts: 1080x1920, 30 fps, H.264 + AAC, full-bleed, with 0 bars, 0 blurred borders, and 0 full pages. One cropped panel at a time. Keep the comic's own balloons, caption boxes, and sound effects. Draw nothing onto the art. No watermark or logo.
- **3.5–4.5 panel changes per 10 seconds**; no panel held longer than about 4 seconds. Every panel moves: pan, zoom rarely. Hard cuts by default. Never crop heads or faces.
- Frame 1 is the story's strangest panel with the title character. Voice and caption start within 0.1 seconds. No intro, logo, or title card.
- End with a story-specific closer explaining the stakes or pumping the exact next part, within 0.5 seconds of the last story word.
- Long-form: 1920×1080, 30 fps. Each chapter lands the canon beat, explains why it matters, and leads into the next chapter.

## Pipeline and assets

1. Capture untouched real panels from `https://www.marvelcomicsapp.com`. Store them outside this repo under `/workspace/clipper/comicslanetruth/`.
2. Record narration first and save word timings; then time the panels to the words. Write about 8 words per panel.
3. Reference Short: `/workspace/clipper/comicslanetruth/series/secret-wars/part02/`.
   - `audio/gen_vo.py`, `audio/tighten.py` — narration.
   - `build_shotlist.py` — panel shot list.
   - `audio/make_captions.py` — captions from word timings.
   - `audio/mix.py` — audio mix.
   - `renders/render.py` — video render.
   - `renders/make_thumb.py` — thumbnail.
4. Reference long-form: `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue06/scripts/` contains `tts.py`, `framing.py`, `make_beats.py`, `render.py`, `mix.py`, `thumbnail.py`, `qa.py`, and `metadata.py`.
5. Music: `/workspace/clipper/whatif/music_ytal_library/` is a local YouTube Audio Library folder; use only sweeping orchestral tracks from it or another YouTube Audio Library source.

The canonical reusable pipeline: **TODO: confirm with Gabriel**.

## Voices and audio

- One third-person narrator: `en-US-BrianMultilingualNeural`, at 190–230 words per minute. Dramatic delivery. Check every proper name by ear.
- No host, no character dialogue. Doctor Doom never speaks here.
- Sweeping orchestral music from the YouTube Audio Library only. **Zero sound effects.**
- No silence of 0.3 seconds or more; test the final mix at -30 dB (the audio QA script only fails gaps over 2.5 seconds).
- Final mix -14 LUFS, true peak <= -1 dBTP.
- Nothing is animated; skip lip-sync checks.

## Captions

- Documented Shorts style: burned-in captions, one line at 50% of frame height, **1–3 words** at a time, heavy slanted comic capitals in one licensed font (cap height about 55 px), white with a soft dark shadow. **The word being spoken turns yellow**, every word in turn. No caption gap over 0.5 seconds. Left and right margins at least 90 px; keep captions clear of faces and the Shorts UI.
- Earlier Shorts used Poppins Black Italic. The later part 8 Short used single-word pop captions in Anton, in white, yellow, and cyan, lower in the frame. Which caption style is current: **TODO: confirm with Gabriel**.
- Long-form: no burned-in captions; upload a matching `.srt`.

## Thumbnails

- Custom vertical thumbnail made from real comic art: 1–2 on-model characters, clear faces or masks, high contrast, at most 2–4 words, no spoiler of the twist.
- Keep every title word, badge, and key face at least 18% from the top and bottom of the 9:16 frame. Some older reference thumbnails place text too close to the top; follow this safe zone instead.
- Check at phone size before handoff.

## Metadata

- Draft 3 titles. Title format: one named character, present-tense verb, the event. Summary titles: "What is X?", "Who is X?", or "How does X end?".
- Titles: <= 40 characters, no hashtags or emoji, spoiler-free about how the event happens.
- End the description with 3 to 5 targeted hashtags. Past uploads cite the issue and creators before the hashtags.
- Paired Shorts promote their own full long-form episode. Link related Shorts through YouTube's Related Video field to the matching long-form or Full Story compilation.
- On any copyright strike, stop and tell Gabriel. On a blocked upload, log it and do not re-upload.
- Log before upload: series, issue, subject, checklist score, opening type, test arm, and film tie. Log views at day 1, 7, and 28, plus claims or strikes. Private analytics stay out of this repo.

## QA and approval

- Map every spoken beat to its own visual in `beats.json`. Comic beats record `page` and `panel`/`region`; clip beats record `clip_path`, `start_sec`/`end_sec`, `visual_subject`, and `frames_verified: true` only after inspecting the frames. No paragraph-weight splitting, no unnarrated blank or text-only comic pages, and no freeze-holding the last frame through a new closer.
- Run:
  - `python3 scripts/validate_beats.py --build-dir <build>`
  - `python3 scripts/sync_qa_sheet.py --build-dir <build>`
  - `python3 scripts/shippable_gate.py --build-dir <build>` (needs an up-to-date sheet and `sync_qa_verified: true`)
  - `python3 scripts/preflight_check.py --channel comic-panel-recaps --manifest <episode_manifest.json>`
  - `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json` (must PASS on the final file)
- Check the final file with `ffprobe` and review the finished video.
- Before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, stop until Gabriel chooses whether to keep it or delete/replace it.
- Gabriel must watch the full exact final cut and explicitly approve that cut, together with the thumbnail, title, description, and QA results. Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## NEVER USE IN THIS LANE

- MCU movie clips, trailer cuts, cartoon clips, or animated clips.
- AI-generated comic art, generated still images, or any non-comic picture.
- Comic panels from `read.marvel.com`.
- Chibi characters, corner counters, text pills, tags, Nuvo Cuts fonts, and Nuvo Cuts layouts.
- Bars, blurred borders, full pages, title cards, logos, watermarks, or anything drawn onto the comic art.
- Sound effects, Pixabay music, or code-generated music.
- Character voices, Doctor Doom's closer, Subscribe CTAs, outros, or end cards.
- What-If alternate timelines or skipping ahead in issue order.
- Post-hoc lip sync and burned-in captions on long-form.
- Comic page images committed to this repo.


> Narrator settings are locked in `docs/NARRATOR_VOICE_LOCK.md`: Brian at rate `+0%`, no pitch change, tight pauses. Any drift is a hard stop before render.
