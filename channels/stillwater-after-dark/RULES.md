# StillWaterAfterDark — Rules of Operation

@StillWaterAfterDark · UCfhaFhBVjcTti-7Pk5tx9VQ · Ambience · Active (Launching) · Studio Account B

Mandatory reading before every StillWaterAfterDark build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/stillwater-after-dark/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py stillwater-after-dark` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Tranquil music, deep sleep and luxury ambient scenery. One living scene that evolves across the runtime.
- 100% original or royalty-free visuals and soundscapes. Approved original scene artwork that is then **animated** is part of this lane; static generated stills and still-image slideshows are retired as video content.
- Rotate scenery and vary the setting from the previous episode: Luxury Alpine Christmas Chalet, Midnight Rainy Ocean Villa, Misty Lantern Forest Waterfall, Rainy Kyoto Night Penthouse, Stormy Cliffside Library.
- Calm, sleep-safe, advertiser-friendly.
- Long-form and 24/7 Live: 16:9, 1920×1080 minimum, 3840×2160 preferred, 30 fps, dark-screen grade.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills. This channel's hero artwork must be animated into a living scene.

## Voice settings

- No narrator, host or character voices. Ambient soundscapes and optional music only.
- [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md) is read at startup for completeness; it does not add narration to this channel.
- Layered spatial mix: close crackling hearth, warm low-end embers, muffled weather outside, optional smooth piano, jazz or ambient pads.
- Original or royalty-free audio, or YouTube Audio Library. Seamless joins, no volume spikes.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- No fast cuts. Subtle cross-fades between scene phases every 20–30 minutes. Build several phases; one flat 8-second loop is not a whole video.

Full anatomy: [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md).

## Style files to load

- [RULES.md](RULES.md) — this channel's rules of operation
- [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) — hook, beats, pacing, runtime, ending
- [CREATION_GUIDE.md](CREATION_GUIDE.md) — step-by-step build
- [DO_AND_DONTS.md](DO_AND_DONTS.md) — style rules
- [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) — approved examples and voice scripts
- [LANE.md](LANE.md) — detailed lane notes and assets
- [STYLE_GUIDE.md](STYLE_GUIDE.md) — detailed visual and audio style
- [RUNBOOK.md](RUNBOOK.md) — detailed runbook
- [README.md](README.md) — channel metadata
- [channel.json](channel.json) — machine-readable channel config
- [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md) — shared English narrator lock

## Pipeline

1. Startup gate (above).
2. Script and Writers' Room debate.
3. Sourcing.
4. Voice and audio.
5. Edit and render.
6. QA.
7. Review by Gabriel.
8. Publish and log.

Exact steps, scripts and tools: [CREATION_GUIDE.md](CREATION_GUIDE.md). Captions, clip treatment, CTAs, thumbnails and titles: [DO_AND_DONTS.md](DO_AND_DONTS.md).

## QA gates

- Hero scene was approved before the long render.
- Check scene evolution, realistic animation (fire, embers, snow, rain, water, lantern glow, tree lights, character motion), dark-screen grade, TV readability, loop seams, bright flashes, loudness and title length.
- Thumbnail is photoreal with zero text.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/preflight_check.py --channel stillwater-after-dark --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Audio QA must PASS on the final file.

## Publishing

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.
- **Ambience approval:** Gabriel must approve a preview showing **all** the animations (fire, snow, fireworks, character motions, etc.), together with the thumbnail and title. Approve the hero scene itself before the long render.
- Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Paid generation only when Gabriel explicitly approves it for that job.
- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.
- Never put "No Ads" or "No Mid-Roll Ads" in a title.
- CTA: Zero Subscribe CTA on titles, thumbnails, descriptions, Shorts, long-form and Live.
- Publish only from StillWaterAfterDark on Studio Account B; post comments from this channel.
- Include music credits or public-domain notes where required.
- Keep Shorts at least 8 hours apart. Never interrupt a running live stream unless Gabriel asks.
- Log scenery, runtime, format and public stats the next day.

## Open items

- Channel: [@StillWaterAfterDark](https://www.youtube.com/@StillWaterAfterDark), ID `UCfhaFhBVjcTti-7Pk5tx9VQ`. Isolated Studio Account B. This file is specific to StillWaterAfterDark. Whether other ambience channels should get their own separate lane files: **TODO: confirm with Gabriel**.
- The canonical reusable ambience pipeline: **TODO: confirm with Gabriel**.
- Shorts: captions are optional in the channel config. No Shorts caption style is documented. **TODO: confirm with Gabriel**.
