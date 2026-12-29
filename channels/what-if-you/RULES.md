# What If You — Rules of Operation

Planned · no handle yet · YouTube long-form plus one teaser Short per video

> **What If You is planned; finish the owner-only setup in its README first.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

Mandatory reading before every What If You build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/what-if-you/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py what-if-you` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- Drops "you" into one extreme premise and shows, step by step, what would really happen. One premise, one "you", one rule.
- Calm, curious, exact. Describes, never dares. Present tense, short sentences.
- The premise must pass all six tests in [STYLE_GUIDE.md](STYLE_GUIDE.md#the-premise-test).
- Current visuals: coded diagrams and maps, credited real NASA footage and photos, and motion clips. The older draft's generated photoreal stills are retired. Its top-right corner counter and corner tag conflict with the rule that corner counters and tags belong only to Nuvo Cuts.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- One premade ElevenLabs voice on every video, never a clone of a real person. Use `eleven_multilingual_v2`, stability 0.45, similarity boost 0.75. The specific voice is not named in the existing docs: **TODO: confirm with Gabriel**.
- 165 words per minute of video; 160–180 words per minute of speech. Natural pauses, none over 2 s except at chapter breaks.
- No on-screen host or character voices.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- YouTube Audio Library music only, a new track each video. No AI-made music.
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- Long-form: a new picture every 8–12 seconds; 3–6 cuts of 1–2 seconds at each stage's peak.
- Teaser Shorts: change picture every 2–3 seconds, none over 4 seconds.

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

- Freeze check: `ffmpeg -i <final.mp4> -vf freezedetect=n=0.003:d=12 -map 0:v -f null -` must show no freezes.
- Re-check 5 random claims against `facts.tsv`.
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
- Title in Title Case, starting "What If You", "What Actually Happens" or "How Long You'd Last".
- Description: premise, chapters from 0:00, sources and credits, AI disclosure, then hashtags.
- CTA: No spoken subscribe ask. The runbook's long-form end screen includes a YouTube subscribe element.
- Long video Monday, Wednesday and Friday at 12:00 PM ET; teaser at 6:00 PM ET, linked by Related Video, only after the long video is public.
- Send for approval two days before the slot.
- Not made for kids; AI use yes; Science & Technology.

## Open items

- What If You: which premade ElevenLabs voice: **TODO: confirm with Gabriel**
- What If You replacement visuals, and how to show simulation disclosure and the premise's number without corner counters or tags: **TODO: confirm with Gabriel**
