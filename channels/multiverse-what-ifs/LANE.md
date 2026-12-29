# Multiverse What Ifs — LANE

Channel: [@MultiverseWhatIfs](https://www.youtube.com/channel/UCRbYHjbJT5u35Bpfda4BSUA), ID `UCRbYHjbJT5u35Bpfda4BSUA`. Language: English.

Start every Multiverse What Ifs build with [START_HERE.md](../../START_HERE.md) and [RULES.md](RULES.md). This file holds the detailed lane notes. A build uses only this channel's files, pipeline and assets; if this file differs from [RULES.md](RULES.md), **RULES.md wins**. A build reads this file only and uses only the pipeline and assets listed here. It overrides older notes in this folder where they differ. Stop and ask Gabriel if a needed item is missing or marked **TODO: confirm with Gabriel**.

Run repo commands from `/workspace/content-studio`. The build scripts below are episode-specific: copy them into a new episode folder and change their paths. Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`.

## Format

- Real movie/trailer clips mixed with real comic panels, at **7–11 cuts per 10 seconds**. Voice lines start a few frames before the picture cut. Bridge scene changes so the video never looks like a slideshow.
- Genuine alternate-timeline What-If stories and funny Doom What-If stories. Each Short has **one clear premise, one clean build, and one punchy payoff**, with natural transitions. Start the pitch with a one-line **Canon vs. Twist** check after verifying canon and the current market. Name an MCU household name in the first 2 seconds.
- No fixed 45-second cap; a Short runs as long as the story needs or as Gabriel approves. Match the approved runtime.
- Family-friendly: no swearing, no blood, no boot jets.
- Doom is central: stern, deadpan, oblivious. His metal mask and green hood stay intact; the mask is completely still and his eyes glow on spoken words. Thor is the original lean Thor. Magneto levitates. Characters sharing a scene appear together.
- Older docs also allow classic Marvel cartoon/animated clips and "custom visuals". Whether classic cartoon clips remain allowed alongside movie/trailer clips and comic panels: **TODO: confirm with Gabriel**. Generated still images and generated still-image slideshows are retired.
- Shorts: 1080x1920, 30 fps, H.264 + AAC, full-bleed 9:16 and subject-centered. Long-form: 1920×1080, 30 fps; each chapter lands its beat, explains why it matters, and leads into the next chapter.
- Every Short ends with a story-specific closer that explains the stakes, spoken by Doctor Doom, who gets the win or the final cold word. Zero Subscribe CTA.

## Pipeline and assets

1. Voice: `/workspace/clipper/whatif/maestro_vs_doom/vo.py`.
2. Movie/trailer clips: `/workspace/clipper/mcu_clip_vault/` (index: `/workspace/clipper/mcu_clip_vault/manifest.json`) and `/workspace/clipper/broll_library/`. Find and fetch clips with `python3 /workspace/clipper/tools/movie_clip_fetcher.py search "Avengers Endgame Iron Man" --channels marvel,movieclips --limit 8` and its `fetch` and `list` commands (see `--help`). Use only short excerpts from official or licensed sources, strip the original audio, and keep official copyrighted assets in OneDrive, never in this repo. Upload as Unlisted first and confirm YouTube Studio's copyright check shows "No issues found" before requesting public approval.
3. Comic panels: real panels from `https://www.marvelcomicsapp.com`. Clean source panels already captured for this purpose are stored under `/workspace/clipper/comicslanetruth/series/secret-wars/part*/panels/src/` and `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue*/`. Only the raw comic panels may be reused, not finished videos, captions, or branding. Never crop heads or faces.
4. Edit, captions, mix, and thumbnail: `/workspace/clipper/whatif/maestro_vs_doom/build.py` is a reference hybrid edit. Check its pacing against 7–11 cuts per 10 seconds; some of its segments are longer.
5. Music: `/workspace/clipper/whatif/music_ytal_library/`.
6. Paired videos: record the source Comics Lane Truth episode, premise, and divergence in `/workspace/content-studio/docs/marvel_paired_pipeline.json`, and publish only after that source Short is live.

No single reusable script exists for this lane; the scripts above are from past episodes. The canonical reusable pipeline: **TODO: confirm with Gabriel**.

## Voices and audio

| Role | Voice |
|---|---|
| Narrator | `en-US-BrianMultilingualNeural` |
| Doctor Doom, Doombots | `en-US-ChristopherNeural`, deep, with a metallic mask filter |
| Thor | `en-US-GuyNeural` |
| Magneto | `en-GB-RyanNeural` |
| Apocalypse | `en-US-DavisNeural` |
| Hulk | `en-US-RogerNeural` |
| Thanos | `en-US-AndrewNeural` |

> Narrator settings are locked in `docs/NARRATOR_VOICE_LOCK.md`: rate `+0%`, no pitch change, tight pauses. Any drift is a hard stop before render.

- The channel config requires distinct character voices, and the narrator never reads character dialogue. On Dec 24, 2026, Gabriel objected to Doom speaking in clip-and-comic Shorts and asked for a single clean narrator voice. When to use a single narrator and when to use character voices: **TODO: confirm with Gabriel**. Any replacement voice must match the visible performance, including a character who is shouting.
- Music only from the YouTube Audio Library. Final mix -14 LUFS, true peak <= -1 dBTP.
- No post-hoc lip sync. If a generated moving shot has wrong mouth movement, regenerate it.

## Captions

- Shorts captions are plain word-synced text, clear of faces, Doom's mask, and the Shorts UI, with at least 90 px left and right margins.
- Recent builds use white uppercase chunks of about 1–3 words with a black outline and highlighted spoken words or keywords (yellow; green for Doom). Fonts and positions differ between builds: the Maestro vs Doom build uses Montserrat ExtraBold 74 near the bottom; the Phoenix Cyclops v2 build (`/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/scripts/render.py`) uses `/workspace/clipper/fonts/Poppins-Black.ttf` at up to 88 px in the lower-middle of the frame. The locked caption font, size, and position: **TODO: confirm with Gabriel**.
- Long-form: no burned-in captions; upload a matching `.srt`.

## Thumbnails

- Custom vertical thumbnail for every Short: 1–2 on-model characters with clear faces or masks, high contrast, at most 2–4 words, no spoiler of the twist. Use real footage frames or real comic art; the Maestro vs Doom build shows a split layout made from these.
- Keep every title word, badge, and key face at least 18% from the top and bottom of the 9:16 frame. Check at phone size.
- Doomsday-spoiler Shorts use the two-line `DOOMSDAY / SPOILER ALERT` badge, inside the same safe zone.

## Metadata

- Draft 3 titles. Titles: short, punchy, spoiler-free, <= 40 characters, no hashtags (Shorts and long-form).
- Description and comment tease the story and never reveal the twist. End the description with 3 to 5 targeted hashtags.
- If a Short promotes a paired long-form episode, point to that same full episode. Link related Shorts through YouTube's Related Video field to the matching long-form or Full Story compilation.
- Post comments from Multiverse What Ifs only.

## QA and approval

- Map every spoken beat to its own visual in `beats.json`. Comic beats record `page` and `panel`/`region`; clip beats record `clip_path`, `start_sec`/`end_sec`, `visual_subject`, and `frames_verified: true` only after inspecting the frames. No paragraph-weight splitting, no unnarrated blank or text-only comic pages, and no freeze-holding the last frame through a new closer.
- Run:
  - `python3 scripts/validate_beats.py --build-dir <build>`
  - `python3 scripts/sync_qa_sheet.py --build-dir <build>`
  - `python3 scripts/shippable_gate.py --build-dir <build>` (needs an up-to-date sheet and `sync_qa_verified: true`)
  - `python3 scripts/preflight_check.py --channel multiverse-what-ifs --manifest <episode_manifest.json>`
  - `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json` (must PASS on the final file)
- Check the final file with `ffprobe` and review the finished video.
- Before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, stop until Gabriel chooses whether to keep it or delete/replace it.
- Gabriel must watch the full exact final cut and explicitly approve that cut, together with the thumbnail, title, description, and QA results. Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## NEVER USE IN THIS LANE

- Chibi corner counters, text pills, and tags.
- Nuvo Cuts fonts, character rigs, and layouts.
- Generated still images, including slideshows or still images with zooms or pans.
- AI-generated comic art, or comic panels from `read.marvel.com`.
- The rejected build `/workspace/clipper/multiverse/short_doom_blamed_wrong_person/`.
- Straight canon comic recaps or fights that already happened in Marvel comics.
- Moving, cracked, or post-processed lip-synced Doom masks; post-hoc lip sync.
- Pixabay or code-generated music.
- Subscribe CTAs, including `"Subscribe... or face my displeasure."`
- Burned-in captions on long-form.
