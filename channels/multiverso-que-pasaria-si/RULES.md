# Multiverso ¿Qué Pasaría Si? — Rules of Operation

@MultiversoQuePasariaSi · UCXJit2g4C45BTTIlIadGiVQ · Spanish · Active

Mandatory reading before every Multiverso ¿Qué Pasaría Si? build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/multiverso-que-pasaria-si/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py multiverso-que-pasaria-si` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Strict **Spanish mirror** of a finished, approved Multiverse What Ifs English video. Swap only Spanish voice, captions and thumbnail. **Zero duplicate video generation.**
- Natural, neutral Spanish that sounds spoken, not translated word for word. Preserve the What-If divergence and the comic lore, including origins, first appearances and issue citations.
- One clear premise, one clean build, one punchy payoff. Family-friendly.
- Shorts: 1080x1920, 30 fps. Long-form: 1920×1080, 30 fps.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Configured narrator: `es-DO-EmilioNeural`.
- Configured characters: Doctor Doom and Doombots `es-MX-JorgeNeural`; Thor `es-ES-DarioNeural`; Magneto `es-ES-AlvaroNeural`; Apocalypse `es-US-AlonsoNeural`; Hulk `es-MX-LibertoNeural`; Thanos `es-ES-ArnauNeural`.
- Recent dubs used different voices (narrator `es-US-AlonsoNeural`, Doom `es-CO-GonzaloNeural`, following `/workspace/clipper/spanish_channel.md`). The locked Spanish voice map remains unresolved; see Open items.
- [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md) locks the **English** narrator Brian. Do not use Brian for Spanish narration; read the lock at startup to confirm it does not replace this channel's Spanish voices.
- Characters have distinct voices; the narrator never reads character dialogue. If the English master uses one narrator, mirror that. Any voice must match the visible performance.
- Keep the source music bed unless it causes a claim; YouTube Audio Library only. No post-hoc lip sync.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- Keep the English master's picture and cut order: **7–11 cuts per 10 seconds**, real movie/trailer clips mixed with real comic panels.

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
- Listen for leftover English audio and check for leftover English captions or overlay text.
- Check Spanish accents, marks and pronunciation at phone size.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel multiverso-que-pasaria-si --manifest <episode_manifest.json>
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
- Titles, descriptions and comments in Spanish. Titles are spoiler-free.
- CTA: Zero Subscribe CTA, including `"Suscríbete... o enfrenta mi ira."` No exception has been granted on this channel.
- Link related Shorts to the matching Spanish long-form or Full Story compilation through YouTube's Related Video field.
- Verify the channel ID `UCXJit2g4C45BTTIlIadGiVQ` before uploading. Post comments unpinned; don't chase phone verification or retry pins.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## Open items

- The canonical reusable Spanish pipeline: **TODO: confirm with Gabriel**.
- Recent dubs differ: the Dec 29, 2026 Maestro vs Doom dub used `es-US-AlonsoNeural` for the narrator and `es-CO-GonzaloNeural` for Doctor Doom, following `/workspace/clipper/spanish_channel.md`. The locked Spanish voice map: **TODO: confirm with Gabriel**.
- The reference dub uses uppercase white Poppins Black 92 with yellow keywords and a black outline. A later Spanish long-form used other fonts. The locked caption font, size, and position: **TODO: confirm with Gabriel**.
- Past dubs include `Fan fiction no oficial. Sin afiliación con Marvel.` Whether this disclaimer is required on every video: **TODO: confirm with Gabriel**.
