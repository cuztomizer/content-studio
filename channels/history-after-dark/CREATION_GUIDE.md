# History After Dark with Scarlett — Creation Guide

Follow these steps in order. This guide uses only the History After Dark with Scarlett pipeline. Rules: [RULES.md](RULES.md).

> **History After Dark is paused.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py history-after-dark` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Pick the topic: viewer requests and Gabriel's picks first, then the ranked backlog. Write a fact sheet with each claim, 2 independent sources (URL and date opened), exact wording and uncertainty. **Writers' Room, Gate 1 (concept):** Hook & Comedy Writer, Lore & Stakes Writer and Retention Critic challenge the concepts and drop weak ones before drafting; use the 7-Point Scorecard (8+/10, at most 2 debate rounds). **Gate 2 (script):** debate again to sharpen the opening hook, pacing and twist, and lock the script before any voice, visual or render work. Process: [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Use [studio-shorts-script-brief](../../skills/script-and-story/studio-shorts-script-brief/SKILL.md). Output `script.md` and `beats.json`. Keep facts and hedges intact during any punch-up. Re-check every number, date and name before visuals.

## 3. Sourcing

Start host clips from the master host references using image-to-video. Scenic shots: place footage, 6–8 s, no people or text unless needed. Reference material: `/workspace/clipper/history_host/final_scarlett/host_bible.md`. Make up to 3 takes per host shot and keep the best.

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Scarlett says her exact line natively in each generated speaking shot. Match her voice timbre afterwards as an audio-only step (`/workspace/clipper/history_host/final_scarlett/voice_vc.py`); regenerate the shot if her mouth doesn't match.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

Use `/workspace/clipper/history_host/final_scarlett/make_short.py` and `/workspace/clipper/history_host/final_scarlett/make_upload.py`; see `/workspace/clipper/history_host/final_scarlett/DAILY_RUNBOOK.md`.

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

Publish only to History After Dark with Scarlett, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
