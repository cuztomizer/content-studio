# Comics Lane Truth — Rules of Operation

@comicslanetruth · UC0sx8Nhw-RDfvFj2TK7yDmg · English · Live · repo slug `comic-panel-recaps`

Mandatory reading before every Comics Lane Truth build, starting from [START_HERE.md](../../START_HERE.md). Run repo commands from the root of this repo. If an older file differs, **this file wins**. If a needed item is missing or marked **TODO: confirm with Gabriel**, stop and ask Gabriel.

## Before you start

- [ ] Pulled the latest repo with `git pull --ff-only` and confirmed the build brief points only to `channels/comic-panel-recaps/`.
- [ ] Read [START_HERE.md](../../START_HERE.md), then this file, [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md), [CREATION_GUIDE.md](CREATION_GUIDE.md), [DO_AND_DONTS.md](DO_AND_DONTS.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
- [ ] Loaded this channel's style files listed below and reviewed its reference examples.
- [ ] Ran `python3 tools/preflight.py comic-panel-recaps` and printed the confirmation: channel, voice settings, style files loaded.
- [ ] Resolved any open item below that affects this build.
- [ ] Checked that this topic or title is not already live on this channel.

## What is expected

- **100% real Marvel Comics / WEBTOON panels.** One complete canon comic story per Short, told fast by one narrator.
- Strictly issue-by-issue: *Secret Wars (2015)* #1, #2, #3 onward, then Battleworld domains, then 1990s *Age of Apocalypse* starting with *Legion Quest* and Professor X. Never skip ahead before earlier parts are live.
- Score the story before scripting using [LANE.md](LANE.md#format). The optional "What is X?" summary pilot must pass the demand and film-tie checks there.
- Family-friendly: no swearing; skip gory panels.
- Shorts: 1080x1920, 30 fps, H.264 + AAC, full-bleed, one cropped panel at a time. Keep the comic's own balloons, caption boxes and sound effects. Draw nothing onto the art.
- **No corner counters, text pills or tags**: these belong only to Nuvo Cuts. Don't use Nuvo Cuts fonts, character rigs or layouts.
- **Generated still images are retired**, including slideshows and zooms or pans over generated stills.

## Voice settings

- Narrator: `en-US-BrianMultilingualNeural`, default rate `+0%` (allowed `-3%` to `+5%`), **no pitch change**, tight pauses (<= 0.12 s between lines; longer only on deliberate beats). Upbeat explainer delivery. Locked by [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md); print voice, rate and pitch before rendering and stop on any drift.
- One third-person narrator. [LANE.md](LANE.md) records a dramatic delivery at 190–230 words per minute; the Dec 29 voice lock governs if the two conflict. Never slow or deepen Brian to add drama. Check every proper name by ear.
- No host and no character voices. Doctor Doom never speaks here.
- Sweeping orchestral music from the **YouTube Audio Library only**. **Zero sound effects.**
- No silence of 0.3 seconds or more in the final mix (test at -30 dB).
- Final mix: -14 LUFS, true peak <= -1 dBTP.

## Pacing reference

- **3.5–4.5 panel changes per 10 seconds**; no panel held longer than about 4 seconds.
- Every panel moves: mostly pans, rarely zooms. Hard cuts by default. About 8 words per panel.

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
- 0 non-comic pictures, 0 bars, 0 blurred borders, 0 full pages, 0 static panels, face-safe crops.
- 0 sound effects; first word within 0.1 s; no caption gap over 0.5 s.
- Test the final mix for silence of 0.3 s or more at -30 dB; the audio QA script only fails gaps over 2.5 s.
- Nothing is animated; skip lip-sync checks.
- Before rendering, print the voice, rate and pitch actually used and compare them with the voice settings in this file. Stop and flag any drift to the Content Creation Lead.
- After render, if Brian is more than 10% slower in words per minute than the reference clips, the cut fails QA.
- Final mix: -14 LUFS, true peak <= -1 dBTP. Watch the finished video and check it for another channel's styling.

Run from the repo root:

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel comic-panel-recaps --manifest <episode_manifest.json>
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
- Draft 3 titles: one named character, present-tense verb, the event. Summary titles: "What is X?", "Who is X?", or "How does X end?". No emoji; don't spoil how the event happens.
- CTA: Zero Subscribe CTA and no Doctor Doom closer. The one-time exception for the Dec 29, 2026 Multiverse What Ifs "Doom Blamed the Wrong Person" Short does not apply here.
- Cite the issue and creators in the description before the hashtags.
- Link related Shorts through YouTube's Related Video field to the matching long-form or Full Story compilation.
- On any copyright strike, stop and tell Gabriel. On a blocked upload, log it and do not re-upload.
- Log views at day 1, 7 and 28, plus claims or strikes. Keep private analytics out of this repo.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## Open items

- The canonical reusable pipeline: **TODO: confirm with Gabriel**.
- Earlier Shorts used Poppins Black Italic. The later part 8 Short used single-word pop captions in Anton, in white, yellow, and cyan, lower in the frame. Which caption style is current: **TODO: confirm with Gabriel**.
