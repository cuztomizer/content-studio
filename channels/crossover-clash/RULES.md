# Crossover Clash — Rules of Operation

@CrossoverClashes · UCp8SHsP4AfOUDWulrz1nRyQ · **Halted** since Dec 23, 2026, format overhaul pending

> **Crossover Clash is halted pending a format overhaul.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

Mandatory reading before every Crossover Clash build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/crossover-clash/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py crossover-clash` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Marvel vs DC "Who wins?" battles, separate from Multiverse What Ifs. Dramatic, fun, easy to follow, one clear winner.
- Self-contained: the Crossover Clash channel bot owns the full production path.
- Thanos with the Infinity Stones always wins. Lock the plot and outcome before production.
- On-model characters; fighters share the frame during the fight. 1080x1920 Shorts, 1920×1080 long-form, 30 fps.
- Older docs describe generated shots; the replacement production format after the overhaul, without generated still images, is unresolved: **TODO: confirm with Gabriel**.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Narrator: `en-US-BrianMultilingualNeural`, default rate `+0%` (allowed `-3%` to `+5%`), **no pitch change**, tight pauses (<= 0.12 s between lines; longer only on deliberate beats). Upbeat explainer delivery. Locked by [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md); print voice, rate and pitch before rendering and stop on any drift.
- Character voices from [channel.json](channel.json): Doctor Doom `en-US-ChristopherNeural`, Superman `en-US-AndrewNeural`, Thanos `en-US-DavisNeural`, Darkseid `en-US-RogerNeural`, Magneto `en-GB-RyanNeural`, Hulk `en-US-GuyNeural`.
- Distinct character voices; narrator never reads character dialogue. Voices match the visible performance.
- Music, voices and battle SFX must be audible. Use YouTube Audio Library music. Native lip sync only.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- Calm, readable motion and bridged cuts. No channel-specific numeric cut rate is documented.

Full anatomy: [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md).

## Style files to load

- [RULES.md](RULES.md) — this channel's rules of operation
- [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) — hook, beats, pacing, runtime, ending
- [CREATION_GUIDE.md](CREATION_GUIDE.md) — step-by-step build
- [DO_AND_DONTS.md](DO_AND_DONTS.md) — style rules
- [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) — approved examples and voice scripts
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

- Check lip sync at phone size; regenerate bad shots.
- Declare the winner in the episode manifest before running the episode check.
- Before rendering, print the voice, rate and pitch actually used and compare them with the voice settings in this file. Stop and flag any drift to the Content Creation Lead.
- After render, if Brian is more than 10% slower in words per minute than the reference clips, the cut fails QA.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/preflight_check.py --channel crossover-clash --manifest <episode_manifest.json>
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
- CTA: Zero Subscribe CTA. Never use Doctor Doom's Multiverse closer.
- Post comments unpinned. Don't retry pins or pursue phone verification.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## Open items

- Crossover Clash replacement visual format after the overhaul (generated still images are retired): **TODO: confirm with Gabriel**
