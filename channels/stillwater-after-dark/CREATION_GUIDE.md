# StillWaterAfterDark — Creation Guide

Follow these steps in order. This guide uses only the StillWaterAfterDark pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py stillwater-after-dark` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Ambience is **scene-first** and has no spoken script or comedy punch-up. The Writing step is a scene brief: pick the scenery and list phases, motion layers and audio layers. If the Writers' Room reviews the concept, it only challenges the scene idea (is it distinct from the previous episode, calm and sleep-safe?) and the title; it does not write narration. See [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room).

## 3. Sourcing

Create or select original or royalty-free scenery. **Send Gabriel the hero scene picture and wait for his approval before rendering the full long video.**

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

No voice. Build layered sound and music, then master it. Example music script: `/workspace/ambience/stillwater-nye-2027/audio/compose_nye.py`. Mastering: `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/master_audio.py`.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

- Masked animation: `/workspace/ambience/stillwater-nye-2027/work/build_loop.py`.
- Cross-faded loop: `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/make_loop.py` (arguments `start L X`); seam check: `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/seamcheck.py`.
- Thumbnail: `/workspace/clipper/stillwater_after_dark/ep02_christmas_eve_snowfall/work/thumb2.py`; keep the result photoreal and free of text.
- Render a short preview showing **all** animations. After approval of the hero scene, assemble the long master with `/workspace/clipper/stillwater_after_dark/launch_kit/reencode_4mbps/loop_encode.sh` and `/workspace/clipper/stillwater_after_dark/launch_kit/reencode_4mbps/build.sh`.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
python3 scripts/preflight_check.py --channel stillwater-after-dark --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Ambience approval:** Gabriel must approve a preview showing **all** the animations (fire, snow, fireworks, character motions, etc.), together with the thumbnail and title. Approve the hero scene itself before the long render.

Send Gabriel the animation preview, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to StillWaterAfterDark, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
