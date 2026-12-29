# Streamer Clips — Rules of Operation

Planned · no handle yet · YouTube Shorts, mirrored to TikTok and Instagram

> **Streamer Clips is planned; finish the owner-only setup in its README first.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

Mandatory reading before every Streamer Clips build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/streamer-clips/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py streamer-clips` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- One strongest moment from one stream or new video of a streamer with an open paid campaign: setup, peak, reaction, cut.
- Add only the pick, speed, a hook, captions and a one-line take. Cut from the original source; nothing is generated.
- The campaign brief wins over [STYLE_GUIDE.md](STYLE_GUIDE.md), never over studio rules.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Stream audio only. **No music. No added voice by default.**
- An owner-only test may use one stock voice from a paid ElevenLabs plan on the take line only. Never clone or imitate a real person.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- One continuous moment, 15–45 seconds, under 30 seconds when possible, never over 60 seconds.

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

- Hook is readable on frame one; face stays in frame; captions are accurate and clear of the face.
- Listen to the start, middle and end.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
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
- Title: streamer's name, then what happens; sentence case, at most one emoji at the end.
- Description starts with "From <Streamer>'s <platform> stream, <Mon D, YYYY>.", then the brief's link or handle.
- CTA: No subscribe ask.
- Two clips a day, within about 6 hours of the moment, at least 8 hours apart.
- Post to YouTube, then TikTok and Instagram within 15 minutes; send Gabriel the links right away so he can submit them within 1 hour.
- Turn on paid-promotion labels.
- Send Gabriel each batch as described in [RUNBOOK.md](RUNBOOK.md) step 7. Keep pay figures out of this repo.

## Open items

- None recorded.
