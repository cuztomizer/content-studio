# Nuvo Cuts — LANE

Channel: [@Nuvocuts](https://www.youtube.com/channel/UCftHhEWVfIMmV73M3w5LLbQ), ID `UCftHhEWVfIMmV73M3w5LLbQ`. Language: English. Status: active since the Dec 26, 2026 rebrand. Older files in this folder still describe the previous, on-hold format; do not build from them.

Start every Nuvo Cuts build with [START_HERE.md](../../START_HERE.md) and [RULES.md](RULES.md). This file holds the detailed lane notes. A build uses only this channel's files, pipeline and assets; if this file differs from [RULES.md](RULES.md), **RULES.md wins**. A build reads this file only and uses only the pipeline and assets listed here. It overrides older notes in this folder where they differ. Stop and ask Gabriel if a needed item is missing or marked **TODO: confirm with Gabriel**.

Run repo commands from `/workspace/content-studio`. The build scripts below are episode-specific: copy them into a new episode folder and change their paths. Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`.

## Format

- Flat 2D vector **chibi superhero Shorts**: MationMan-style educational explainers with comedy. Explain how or why something works in comic lore or superhero behavior.
- Preferred reference: `/workspace/clipper/nuvocuts/short_how_hulk_pants_never_rip/final.mp4`. Educational explainers are preferred over pure story skits.
- Original, consistent vector characters on flat backgrounds, with animated props and diagrams. Corner counters, text pills, and tags are allowed in this lane.
- 1080x1920, 30 fps, H.264 + AAC.
- Channel bio: "Tiny heroes. Massive chaos. Animated comic stories."
- Ending/closer for the chibi format: the current config has no fixed closer. **TODO: confirm with Gabriel**.

## Pipeline and assets

1. Write an explainer script around one question and get the plot approved before building.
2. Reference build for the preferred Short: `/tmp/nuvo_hulk_pants_chibi/`. This is a temporary folder and may be deleted.
   - `voice.py` — edge-tts voices and word timings.
   - `timeline.py` — timing.
   - `vector.py`, `chars.py` — 2D vector drawing and characters.
   - `pills.py` — auto-sizing pills and badges with overflow assertions.
   - `render.py` — scenes, captions, counters, and final picture.
   - `mix.py` — audio mix.
   - `thumb.py` — thumbnail.
3. Persistent earlier prototype: `/workspace/clipper/prototypes/chibi_mationman_test/`. Rebuild with `python3 timeline.py`, `python3 mix_audio.py`, `python3 build_video.py`, and `python3 make_contact.py`. Its `ui.py`, `characters.py`, `vector.py`, and `backgrounds.py` are for this lane.
4. Approved outputs: `/workspace/clipper/nuvocuts/`. Brand logo and banner: `/workspace/brand/nuvocuts/`.
5. Music: `/workspace/clipper/whatif/music_ytal_library/` (local YouTube Audio Library tracks).

The persistent, canonical reusable chibi pipeline: **TODO: confirm with Gabriel**. Save new chibi builds in a persistent folder for this lane.

## Voices and audio

- The two Dec 27, 2026 chibi Shorts used:
  - Narrator: `en-US-AndrewMultilingualNeural`, rate +10%.
  - Hulk and Doctor Doom: `en-US-ChristopherNeural`, lowered (Hulk: rate -10%, pitch -30Hz).
  - Tony Stark: Guy voice, raised.
- `channel.json` still lists older voices: narrator `en-US-BrianMultilingualNeural`, Kael `en-US-AndrewNeural`, Night Shift Lead `en-US-GuyNeural`. Locking the chibi voice map: **TODO: confirm with Gabriel**.
- Keep distinct character voices; the narrator never reads character dialogue. Voices must match the visible performance.
- Music only from the YouTube Audio Library. Final mix -14 LUFS, true peak <= -1 dBTP.
- Animate mouth movement natively in the animation. No post-hoc lip sync.

## Captions

- Observed in the preferred Short: uppercase Archivo Black captions, up to 3 words, starting at 108 px and shrinking to fit 900 px, with a thick dark outline and drop shadow. Text is white with colored keyword highlights and a small pop-in, centered at y=1470.
- Font file: `/usr/share/fonts/truetype/sand-box/google/Archivo Black/ArchivoBlack-Regular.ttf`.
- Configured caption margins: at least 90 px left and right. Keep captions clear of faces and the Shorts UI.
- The locked caption specification: **TODO: confirm with Gabriel**.
- Size every pill, counter, and tag from the measured text bounds: at least 24 px horizontal and 12 px vertical padding per side, maximum pill width 980 px on a 1080 px frame. Never hardcode widths.

## Thumbnails

- Custom vertical 1080x1920 thumbnail using this lane's flat 2D chibi characters. The preferred Short's thumbnail shows Bruce and Hulk with large, slightly tilted white, purple, and yellow text with a dark outline.
- Keep every title word, badge, and key face at least 18% from the top and bottom. Make text readable at phone size and don't reveal the payoff.
- The locked thumbnail specification beyond that example: **TODO: confirm with Gabriel**.

## Metadata

- Titles: short, punchy, <= 40 characters, no hashtags.
- Every video description, and the channel About section, must include the unofficial fan-fiction disclaimer. Both chibi Shorts used: `Unofficial fan-made animated comedy Short. Not affiliated with or endorsed by Marvel or Disney.`
- End the description with 3 to 5 targeted hashtags.
- Past uploads: not made for kids; altered or synthetic content: yes.
- Post comments and upload only as Nuvo Cuts.

## QA and approval

- Hard visual QA gate before sending to Gabriel:
  - Assert that no text overflows its pill or box and that no text boxes overlap.
  - Verify full-resolution character poses for clean, connected anatomy and zero edge clipping.
  - Check that labels, numbers, and diagrams are correct and complete.
  - Run a full visual review of the finished MP4, not only a contact sheet.
- Run `python3 scripts/preflight_check.py --channel nuvo-cuts --manifest <episode_manifest.json>`. Note that this still reads the older channel config.
- Run `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json` on the final file; it must PASS. Check resolution, frame rate, and audio with `ffprobe`.
- Before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, stop until Gabriel chooses whether to keep it or delete/replace it.
- Gabriel must watch the full exact final cut and explicitly approve that cut. Send the thumbnail, title, description, and QA results with it. Never auto-publish.
- Configured spacing: at most 2 posts per day, at least 8 hours apart.

## NEVER USE IN THIS LANE

- Real-footage trailer cuts, live-action movie clips, or edits built from movie/trailer footage.
- Multiverse What Ifs movie-clip-and-comic-panel edits or its caption layouts.
- Comics Lane Truth's real-comic-panel recap format and single-narrator canon style.
- Ambience scenes.
- Retired generated still-image slideshows.
- The previous Nuvo Cuts clipping and original AI story format, unless Gabriel asks to restore it.
- Hardcoded pill or label widths.
- Post-hoc lip sync.
- Pixabay or code-generated music.
- Doctor Doom's Multiverse closer or any Subscribe line carried over from another channel.
