# Multiverse What Ifs — Rules of Operation

@MultiverseWhatIfs · UCRbYHjbJT5u35Bpfda4BSUA · English · Active

Mandatory reading before every Multiverse What Ifs build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/multiverse-what-ifs/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py multiverse-what-ifs` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Genuine alternate-timeline What-If stories and funny Doom What-If stories, built from **real movie/trailer clips mixed with real comic panels**.
- One clear premise, one clean build, one punchy payoff. Verify canon and the current market, then start the pitch with a one-line **Canon vs. Twist** check.
- Every story must weave in real comic book lore alongside the movie footage: character origins, first appearances, verified issue citations (series and issue number) and accurate connections between characters and events. Movie clips alone are not enough. Label fan theories as theories and keep them separate from canon.
- Keep the humor: punchy, upbeat narration with dry jokes. Doom is central: stern, deadpan, oblivious.
- Family-friendly: no swearing, no blood, no boot jets. Never a straight canon comic recap or a fight that already happened in Marvel comics.
- Shorts: 1080x1920, 30 fps, H.264 + AAC, full-bleed 9:16, subject-centered. Long-form: 1920×1080, 30 fps.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Narrator: `en-US-BrianMultilingualNeural`, default rate `+0%` (allowed `-3%` to `+5%`), **no pitch change**, tight pauses (<= 0.12 s between lines; longer only on deliberate beats). Upbeat explainer delivery. Locked by [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md); print voice, rate and pitch before rendering and stop on any drift.
- Character voices: Doctor Doom and Doombots `en-US-ChristopherNeural`, deep, with a metallic mask filter; Thor `en-US-GuyNeural`; Magneto `en-GB-RyanNeural`; Apocalypse `en-US-DavisNeural`; Hulk `en-US-RogerNeural`; Thanos `en-US-AndrewNeural`.
- Distinct character voices; the narrator never reads character dialogue. When to use a single narrator and when to use character voices: **TODO: confirm with Gabriel**.
- Any replacement voice must match the visible performance, including emotion and volume (a shouting character must sound like they are shouting).
- Music only from the YouTube Audio Library. Strip original audio from source clips. No post-hoc lip sync.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- **7–11 cuts per 10 seconds.** Voice starts a few frames before the picture cut. Bridge scene changes so the video never looks like a slideshow.
- Structure reference for explainers: [Cosmic Fusion, "How a TINY Math Error DESTROYS Doctor Doom"](https://youtube.com/shorts/XykoRZXvSE4).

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

- Map every spoken beat to its own visual in `beats.json`. Comic beats record `page` and `panel`/`region`; clip beats record `clip_path`, `start_sec`/`end_sec`, `visual_subject`, and `frames_verified: true` only after inspecting the frames. No paragraph-weight splitting, no unnarrated blank or text-only comic pages, and no freeze-holding the last frame through a new closer.
- Verify 7–11 cuts per 10 seconds, a real mix of movie/trailer clips and comic panels, and verified comic lore.
- Check for any corner counters, text pills, tags or generated still images; any one fails the build.
- Before rendering, print the voice, rate and pitch actually used and compare them with the voice settings in this file. Stop and flag any drift to the Content Creation Lead.
- After render, if Brian is more than 10% slower in words per minute than the reference clips, the cut fails QA.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel multiverse-what-ifs --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

`shippable_gate.py` needs an up-to-date sync sheet and `sync_qa_verified: true`. Audio QA must PASS on the final file.

## Publishing

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.
- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.
- Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Paid generation only when Gabriel explicitly approves it for that job.
- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.
- Titles are punchy and spoiler-free. Description and comment tease the story without revealing the twist.
- CTA: Zero Subscribe CTA, spoken or written, including `"Subscribe... or face my displeasure."` One-time exception only for the Dec 29, 2026 English "Doom Blamed the Wrong Person" Short.
- Publish a paired What-If only after its source Comics Lane Truth Short is live. Link each Short through YouTube's Related Video field to the matching long-form or Full Story compilation.
- Upload as Unlisted first and confirm YouTube Studio's copyright check shows "No issues found" before requesting public approval.
- Post comments only from Multiverse What Ifs.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## Open items

- Older docs also allow classic Marvel cartoon/animated clips and "custom visuals". Whether classic cartoon clips remain allowed alongside movie/trailer clips and comic panels: **TODO: confirm with Gabriel**. Generated still images and generated still-image slideshows are retired.
- No single reusable script exists for this lane; the scripts above are from past episodes. The canonical reusable pipeline: **TODO: confirm with Gabriel**.
- The channel config requires distinct character voices, and the narrator never reads character dialogue. On Dec 24, 2026, Gabriel objected to Doom speaking in clip-and-comic Shorts and asked for a single clean narrator voice. When to use a single narrator and when to use character voices: **TODO: confirm with Gabriel**. Any replacement voice must match the visible performance, including a character who is shouting.
- Recent builds use white uppercase chunks of about 1–3 words with a black outline and highlighted spoken words or keywords (yellow; green for Doom). Fonts and positions differ between builds: the Maestro vs Doom build uses Montserrat ExtraBold 74 near the bottom; the Phoenix Cyclops v2 build (`/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/scripts/render.py`) uses `/workspace/clipper/fonts/Poppins-Black.ttf` at up to 88 px in the lower-middle of the frame. The locked caption font, size, and position: **TODO: confirm with Gabriel**.
