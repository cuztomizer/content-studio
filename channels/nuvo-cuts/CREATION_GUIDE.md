# Nuvo Cuts — Creation Guide

Follow these steps in order. This guide uses only the Nuvo Cuts pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py nuvo-cuts` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Write one explainer around one question and verify the comic facts. **Writers' Room, Gate 1 (concept):** Hook & Comedy Writer, Lore & Stakes Writer and Retention Critic challenge the concepts and drop weak ones before drafting; use the 7-Point Scorecard (8+/10, at most 2 debate rounds). **Gate 2 (script):** debate again to sharpen the opening hook, pacing and twist, and lock the script before any voice, visual or render work. Process: [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Use [studio-shorts-script-brief](../../skills/script-and-story/studio-shorts-script-brief/SKILL.md). Output `script.md` and `beats.json`. Get the plot approved before building.

## 3. Sourcing

Draw and animate original vector characters, props and diagrams with this channel's own rigs. Persistent prototype: `/workspace/clipper/prototypes/chibi_mationman_test/` (`ui.py`, `characters.py`, `vector.py`, `backgrounds.py`). Preferred Short's build: `/tmp/nuvo_hulk_pants_chibi/` (temporary). Save new builds in a persistent folder for this channel; approved outputs are in `/workspace/clipper/nuvocuts/`.

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Copy `voice.py` from the preferred build and save word timings. Music: `/workspace/clipper/whatif/music_ytal_library/`.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

From `/tmp/nuvo_hulk_pants_chibi/`: `timeline.py` (timing), `vector.py` and `chars.py` (drawing and characters), `pills.py` (auto-sizing pills), `render.py` (scenes, captions, counters), `mix.py`, `thumb.py`. Persistent alternative: in `/workspace/clipper/prototypes/chibi_mationman_test/` run `python3 timeline.py`, `python3 mix_audio.py`, `python3 build_video.py`, `python3 make_contact.py`.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
python3 scripts/preflight_check.py --channel nuvo-cuts --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.

Send Gabriel the full final cut, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to Nuvo Cuts, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
