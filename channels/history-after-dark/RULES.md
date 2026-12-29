# History After Dark with Scarlett — Rules of Operation

@scarlettafterdk · UCOeJJOUjCIfP3jWyQg1xHig · **Paused** · Studio Account B

> **History After Dark is paused.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

Mandatory reading before every History After Dark with Scarlett build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/history-after-dark/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py history-after-dark` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Educational history and geography myth-busting Shorts hosted by **Scarlett Vale**, an original adult AI presenter who is not based on any real person.
- Confident, playful, warm. Educational and advertiser-friendly; follow the host look in [STYLE_GUIDE.md](STYLE_GUIDE.md).
- Keep this channel exclusively on Studio Account B.
- Scarlett's host reference images may only be used as inputs to fully animated image-to-video shots; do not show generated still images as shots.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Scarlett Vale: `en-US-AvaMultilingualNeural` timbre, about **+4%** for on-camera lines and **+8%** for narration.
- No other regular character voices are documented.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- Music, if used: YouTube Audio Library only; native ambience as a ducked bed. No dead air longer than 0.5 s.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- 45–58 seconds, hard cap 59 seconds, about 120–140 spoken words. Scenic shots are 6–8 seconds.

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

- Duration under 59.5 s; lip sync at phone size; transcript matches the script; captions in sync; Scarlett on-model in every host shot.
- Re-run the fact check on final captions and description.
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
- Title: "<myth statement> <1 emoji> | History After Dark with Scarlett". Never put hashtags in the title. The studio-wide limit is 40 characters; the older branded title format can exceed it. How to reconcile the two: **TODO: confirm with Gabriel**.
- Description lists sources (at least 3) and the AI disclosure, then 3 to 5 niche hashtags at the bottom.
- CTA: Only this channel's own sign-off, "Follow me... every map has a secret.", and its end card.
- One Short per day planned; the evening ET slot is proposed, not confirmed.
- Turn AI labels on for every platform. Not made for kids; category Education.
- Cross-post caption: no YouTube plug, no links, ends "Follow @scarlettafterdk for more".
- Promote a lesson to a rule only after 3 or more agreeing videos.

## Open items

- History After Dark title format versus the 40-character studio limit: **TODO: confirm with Gabriel**
- How History After Dark shows locations without the place tags forbidden outside Nuvo Cuts: **TODO: confirm with Gabriel**
