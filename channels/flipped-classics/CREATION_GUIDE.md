# Flipped Classics — Creation Guide

Follow these steps in order. This guide uses only the Flipped Classics pipeline. Rules: [RULES.md](RULES.md).

> **Flipped Classics is terminated on YouTube.** Do not start a build unless Gabriel explicitly resumes or launches this channel.

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py flipped-classics` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Pick the classic song and target genre and **check rights** before planning any release. Draft the title and thumbnail concept. If a spoken hook is used, have the Writers' Room review the concept first and the hook second; otherwise review only the concept before production.

## 3. Sourcing

Prepare vertical moving visuals appropriate to the new genre. If any character sings on screen, animate the mouth natively while generating the shot.

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Produce the flipped track and mix it.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

Export the final video and custom thumbnail; add captions if used. Use [studio-final-assembly-qa](../../skills/assembly-and-qa/studio-final-assembly-qa/SKILL.md).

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

Publish only to Flipped Classics, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
