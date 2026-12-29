# Multiverso ¿Qué Pasaría Si? — Creation Guide

Follow these steps in order. This guide uses only the Multiverso ¿Qué Pasaría Si? pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py multiverso-que-pasaria-si` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Pin the exact approved English source path and use its clean, caption-free picture. Multiverso does not run a separate Writers' Room round: adapt the script that the English master locked in its [Writers' Room](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Check that the Spanish hook, jokes and twist still land, and record the pinned source path in the episode manifest.

## 3. Sourcing

- Only the pinned approved English master: clean caption-free picture, its beats and its thumbnail art. This is the allowed exception to cross-channel asset isolation.
- Do not search for new footage or regenerate the picture.

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Resolve the Spanish voice conflict with Gabriel if it affects the build. Reference dub: `/workspace/clipper/spanish/superior_iron_man_es/`; `vo/gen.py` reads `vo/lines.json` and saves word timings. Check its rates against the current voice map before copying.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

From `/workspace/clipper/spanish/superior_iron_man_es/`: `captions.py` writes `captions_es.ass` from `work/timeline.json`; `mix.py` mixes audio; `render.py` normalizes loudness and burns captions over the pinned clean picture; `make_thumb.py` is the thumbnail reference (use the current master's real art). Time Doom's emerald eye glow to the Spanish audio; his mask stays still.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel multiverso-que-pasaria-si --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.

Send Gabriel the full final cut, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to Multiverso ¿Qué Pasaría Si?, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
