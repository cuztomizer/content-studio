# StillWaterAfterDark — LANE (ambience)

Channel: [@StillWaterAfterDark](https://www.youtube.com/@StillWaterAfterDark), ID `UCfhaFhBVjcTti-7Pk5tx9VQ`. Isolated Studio Account B. This file is specific to StillWaterAfterDark. Whether other ambience channels should get their own separate lane files: **TODO: confirm with Gabriel**.

Start every StillWaterAfterDark build with [START_HERE.md](../../START_HERE.md) and [RULES.md](RULES.md). This file holds the detailed lane notes. A build uses only this channel's files, pipeline and assets; if this file differs from [RULES.md](RULES.md), **RULES.md wins**. A build reads this file only and uses only the pipeline and assets listed here. It overrides older notes in this folder where they differ. Stop and ask Gabriel if a needed item is missing or marked **TODO: confirm with Gabriel**.

Run repo commands from `/workspace/content-studio`. The build scripts below are episode-specific: copy them into a new episode folder and change their paths. Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`.

## Format

- Tranquil music, deep sleep, and luxury ambient scenery. One living scene that evolves across the runtime.
- Long-form and 24/7 Live: 16:9, 1920×1080 minimum, 3840×2160 preferred, 30 fps, dark-screen grade. Long-form runs 3–8 hours. Live only after 24-hour Live activation.
- Shorts: 15 seconds, 1080x1920, 30 fps, full-bleed 9:16 crop of the same scene, pointing to the matching full ambience or Live.
- 100% original or royalty-free visuals and soundscapes. Approved, original scene artwork that is then animated is part of this lane.
- Plan scene phases and subtle cross-fades every 20–30 minutes. Animate fire, embers, snow, rain, water, lantern glow, and tree lights realistically.
- Scenery rotation: Luxury Alpine Christmas Chalet, Midnight Rainy Ocean Villa, Misty Lantern Forest Waterfall, Rainy Kyoto Night Penthouse, Stormy Cliffside Library. Vary the setting and composition from the previous episode.
- Calm, sleep-safe, advertiser-friendly. No talking host, comedy punch-ups, jump scares, or hard smash cuts. No spoken closer.

## Pipeline and assets

1. Design the hero scene and write its phases, motion layers, and audio layers.
2. **Send Gabriel the hero scene picture and wait for his approval before rendering the full long video.**
3. Render a short animation preview showing all animations.
4. Reference scripts:
   - `/workspace/ambience/stillwater-nye-2027/work/build_loop.py` — masked animation of a scene.
   - `/workspace/ambience/stillwater-nye-2027/audio/compose_nye.py` — original music for that episode.
   - `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/make_loop.py` — cross-faded loop, arguments `start L X`.
   - `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/master_audio.py` — audio mastering.
   - `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/seamcheck.py` — seam check.
   - `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/thumb2.py` — thumbnail.
   - `/workspace/clipper/stillwater_after_dark/launch_kit/reencode_4mbps/loop_encode.sh` and `/workspace/clipper/stillwater_after_dark/launch_kit/reencode_4mbps/build.sh` — encode and assemble a long-form master.
5. Build an evolving scene with several phases; don't use one flat 8-second loop as the whole video.

The canonical reusable ambience pipeline: **TODO: confirm with Gabriel**.

## Voices and audio

- No host voice or narration. Ambient soundscapes only.
- Layered spatial mix: close crackling hearth, warm low-end embers, muffled weather outside, optional smooth piano, jazz, or ambient pads.
- Original or royalty-free audio, or YouTube Audio Library. No copyrighted commercial tracks.
- Seamless joins, no volume spikes.
- Final mix -14 LUFS, true peak <= -1 dBTP.
- If a speaking figure is ever added, its mouth movement is animated natively; no post-hoc lip sync.

## Captions

- Long-form and Live: no burned-in captions.
- Shorts: captions are optional in the channel config. No Shorts caption style is documented. **TODO: confirm with Gabriel**.

## Thumbnails

- Clean, dark, cozy thumbnails of the approved scene, readable on TVs.
- Shorts thumbnails: keep every title word, badge, and key visual at least 18% from the top and bottom of the 9:16 frame.

## Metadata

- Titles: concise and punchy, <= 40 characters, no hashtags. Never put "No Ads" or "No Mid-Roll Ads" in a title.
- End the description with 3 to 5 targeted hashtags. Include music credits or public-domain notes where the audio requires them.
- Zero Subscribe CTA on titles, thumbnails, descriptions, Shorts, long-form, and Live.
- Publish only from StillWaterAfterDark on Studio Account B. Post comments from this channel.
- Log scenery, runtime, format, and public stats the next day.

## QA and approval

- Check scene evolution, realistic animation, dark-screen grade, TV readability, loop seams, bright flashes, loudness, and title length.
- Run `python3 scripts/preflight_check.py --channel stillwater-after-dark --manifest <episode_manifest.json>`.
- Run `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json`; it must PASS.
- Before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, stop until Gabriel chooses whether to keep it or delete/replace it.
- Before publishing, Gabriel approves a preview showing all the animations (fire, snow, character motions, etc.), together with the thumbnail and title. Never auto-publish.
- Keep Shorts spaced apart. Never interrupt a running live stream unless Gabriel asks. Never delete a live video or comment unless Gabriel clearly says to.

## NEVER USE IN THIS LANE

- Copyrighted movie clips, trailer cuts, TV, game footage, comic panels, or commercial music.
- Real-person likenesses or stolen trademarked logos.
- Chibi characters, corner counters, text pills, tags, and Nuvo Cuts fonts or layouts.
- Narrated story edits, fast cuts, hard smash cuts, talking hosts, or comedy punch-ups.
- Burned-in captions on long-form or Live.
- A flat 8-second loop as the entire video; abrupt loop seams, volume spikes, or bright flashes.
- "No Ads" or "No Mid-Roll Ads" in titles.
- Subscribe CTAs or another channel's closer.
- Paused ambience channels (Synapse, Timeless Nocturne, Mystic Retreat), or shortened workaround videos, unless Gabriel explicitly resumes them.
