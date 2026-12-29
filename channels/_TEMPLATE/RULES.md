# <Channel Name> — Rules of Operation

<Handle> · <Channel ID> · <Language> · <Status> · <Studio Account label>

Mandatory reading before every build for this channel. Start from [START_HERE.md](../../START_HERE.md). If a needed item is unresolved, write **TODO: confirm with Gabriel** and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo and confirmed the brief points only to `channels/<channel-slug>/`.
- [ ] Read START_HERE.md, this file, VIDEO_STRUCTURE.md, CREATION_GUIDE.md, DO_AND_DONTS.md, REFERENCE/REFERENCE.md and docs/NARRATOR_VOICE_LOCK.md.
- [ ] Loaded the style files and reviewed the references.
- [ ] Ran `python3 tools/preflight.py <channel-slug>` and printed the startup confirmation.
- [ ] Resolved open items and checked for duplicate topics or titles.

## What is expected

- <Format, audience, tone, resolution.>
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Narrator: <voice, rate, pitch, pauses; or "none">.
- If the narrator is Brian (`en-US-BrianMultilingualNeural`), follow [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- Character voices: <voice per character, or "none">. Voices match the visible performance.
- Music and sound: <sources>. Final mix -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- <Cut rate and reference clip.> See [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md).

## Style files to load

- [RULES.md](RULES.md)
- [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md)
- [CREATION_GUIDE.md](CREATION_GUIDE.md)
- [DO_AND_DONTS.md](DO_AND_DONTS.md)
- [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md)
- <This channel's own STYLE_GUIDE.md, RUNBOOK.md, channel.json.>

## Pipeline

1. Startup gate.
2. Script and Writers' Room debate.
3. Sourcing.
4. Voice and audio.
5. Edit and render.
6. QA.
7. Review by Gabriel.
8. Publish and log.

Details: [CREATION_GUIDE.md](CREATION_GUIDE.md).

## QA gates

- <Channel-specific checks.>
- Run `ffprobe` and `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json`; audio QA must PASS.

## Publishing

- Check for a live duplicate topic or title before every upload; hard stop if one exists.
- Non-ambience: Gabriel watches and explicitly approves the full exact final cut. Ambience: Gabriel approves the hero scene before the long render and a preview showing all animations before publishing.
- Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Titles: <= 40 characters, no hashtags. 3 to 5 niche hashtags at the bottom of the description. Never "No Ads" or "No Mid-Roll Ads" in ambience or music titles.
- <Schedule and destination account label.>

## Open items

- <Item>: **TODO: confirm with Gabriel**
