# Nuvo Cuts — Rules of Operation

@Nuvocuts · UCftHhEWVfIMmV73M3w5LLbQ · English · Active since the Dec 26, 2026 rebrand

Mandatory reading before every Nuvo Cuts build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/nuvo-cuts/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py nuvo-cuts` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- **Flat 2D vector chibi superhero Shorts**: MationMan-style educational explainers with comedy. Explain how or why something works in comic lore or superhero behavior.
- Original, consistent vector characters on flat backgrounds, with animated props and diagrams. Use the **regular green Hulk**.
- This is the **only** channel allowed to use corner counters, text pills and tags.
- 1080x1920, 30 fps, H.264 + AAC. Bio: "Tiny heroes. Massive chaos. Animated comic stories."
- The older `README.md`, `STYLE_GUIDE.md`, `RUNBOOK.md` and `channel.json` in this folder describe the previous clipping format. Do not build from them; use this file and [LANE.md](LANE.md).
- Corner counters, text pills and tags are allowed **only on this channel**. Don't export this channel's fonts, rigs or layouts to other channels.
- Generated still images and generated still-image slideshows are retired.

## Voice settings

- Chibi voices used by the Dec 27, 2026 Shorts: narrator `en-US-AndrewMultilingualNeural`, rate +10%; Hulk and Doctor Doom `en-US-ChristopherNeural`, lowered (Hulk: rate -10%, pitch -30Hz); Tony Stark: Guy voice, raised.
- Locking this voice map remains unresolved; see Open items. `channel.json` still lists older voices.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- Distinct character voices; the narrator never reads character dialogue. Every voice must match the visible performance and emotion.
- YouTube Audio Library music only. Animate mouths natively; no post-hoc lip sync.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- No numeric cut rate is locked for this channel. Match the lively pacing of the preferred reference, [How Hulk's Pants Never Rip!](https://youtube.com/shorts/KVH8RH8PPH8): change poses, props, diagrams or counters as each joke or fact lands.
- Locked numeric pacing and runtime targets: **TODO: confirm with Gabriel**.

Full anatomy: [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md).

## Style files to load

- [RULES.md](RULES.md) — this channel's rules of operation
- [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) — hook, beats, pacing, runtime, ending
- [CREATION_GUIDE.md](CREATION_GUIDE.md) — step-by-step build
- [DO_AND_DONTS.md](DO_AND_DONTS.md) — style rules
- [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) — approved examples and voice scripts
- [LANE.md](LANE.md) — current chibi lane details (older STYLE_GUIDE.md and RUNBOOK.md are legacy)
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

- Hard visual QA gate before sending to Gabriel:
  - Auto-size every pill, counter, tag and text box from measured text bounds. Assert that no text overflows and no text boxes overlap.
  - Verify full-resolution character poses for clean, connected anatomy and zero edge clipping.
  - Check that labels, numbers and diagrams are correct and complete.
  - Watch the full finished MP4; a contact sheet alone is not enough.
- `scripts/preflight_check.py` still reads the older channel config; check results against [LANE.md](LANE.md).
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/preflight_check.py --channel nuvo-cuts --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Audio QA must PASS on the final file.

## Publishing

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.
- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.
- Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Paid generation only when Gabriel explicitly approves it for that job.
- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.
- CTA: No fixed CTA is documented for this channel. Do not carry over Doctor Doom's Multiverse closer or any Subscribe line from another channel.
- Every video description **and** the channel About section must include: `Unofficial fan-made animated comedy Short. Not affiliated with or endorsed by Marvel or Disney.`
- Past uploads: not made for kids; altered or synthetic content: yes.
- Post comments and upload only as Nuvo Cuts.
- At most 2 posts per day, at least 8 hours apart.

## Open items

- Ending/closer for the chibi format: the current config has no fixed closer. **TODO: confirm with Gabriel**.
- The persistent, canonical reusable chibi pipeline: **TODO: confirm with Gabriel**. Save new chibi builds in a persistent folder for this lane.
- `channel.json` still lists older voices: narrator `en-US-BrianMultilingualNeural`, Kael `en-US-AndrewNeural`, Night Shift Lead `en-US-GuyNeural`. Locking the chibi voice map: **TODO: confirm with Gabriel**.
- The locked caption specification: **TODO: confirm with Gabriel**.
- The locked thumbnail specification beyond that example: **TODO: confirm with Gabriel**.
- Locked numeric pacing and runtime targets for the chibi format: **TODO: confirm with Gabriel**
