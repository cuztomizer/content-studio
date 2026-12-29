# Untold Files — Creation Guide

Follow these steps in order. This guide uses only the Untold Files pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py untold-files` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Pick a sourced Hollywood story. **Writers' Room, Gate 1 (concept):** Hook & Comedy Writer, Lore & Stakes Writer and Retention Critic challenge the concepts and drop weak ones before drafting; use the 7-Point Scorecard (8+/10, at most 2 debate rounds). **Gate 2 (script):** debate again to sharpen the opening hook, pacing and twist, and lock the script before any voice, visual or render work. Process: [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Use [studio-shorts-script-brief](../../skills/script-and-story/studio-shorts-script-brief/SKILL.md). Output `script.md` and `beats.json`. Confirm every figure against its sources, attribute it, and say when a number hasn't been independently disclosed.

## 3. Sourcing

Create original animated visuals in the cream, crimson and teal poster style, pending the visual decision in [RULES.md](RULES.md).

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Generate the narration and mix it; save word timings for captions.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

Assemble with bold captions and the consistent "UNTOLD FILES" brand mark. Write per-platform captions with AI disclosure.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.

Send Gabriel the full final cut, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to Untold Files, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
