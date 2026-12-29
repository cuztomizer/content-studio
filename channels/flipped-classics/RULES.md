# Flipped Classics — Rules of Operation

@FlippedClassics · UCFwT76Tt8cUklmo49_TJo8Q · **Terminated** on YouTube

> **Flipped Classics is terminated on YouTube.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

Mandatory reading before every Flipped Classics build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/flipped-classics/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py flipped-classics` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Music Shorts that flip a well-known classic song into another genre or style, framed as an original AI performance that respects the original.
- Fun, nostalgic, respectful. 1080x1920 vertical Shorts.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Original AI musical performance. No narrator is documented.
- No celebrity voice clones or real-person likenesses presented as the original artist.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- Any background music outside the performance itself: YouTube Audio Library only.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- No numeric cut rate is documented; cut to the musical phrases.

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

- Rights checked; AI labels applied; music is clean and audible.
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
- Make the genre flip clear in the title.
- CTA: No CTA is documented.
- Label AI-generated music and visuals with the platform's AI-content labels. Nothing is produced or published unless Gabriel decides how to proceed.

## Open items

- None recorded.
