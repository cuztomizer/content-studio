# Multiverse What Ifs — Creation Guide

Follow these steps in order. This guide uses only the Multiverse What Ifs pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py multiverse-what-ifs` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Pick a genuine What-If spun off a published Comics Lane Truth canon Short, or a funny Doom What-If. Verify exact comic canon at `https://www.marvelcomicsapp.com` and record origins, first appearances and issue citations in the script. Write the **Canon vs. Twist** line. **Writers' Room, Gate 1 (concept):** Hook & Comedy Writer, Lore & Stakes Writer and Retention Critic challenge the concepts and drop weak ones before drafting; use the 7-Point Scorecard (8+/10, at most 2 debate rounds). **Gate 2 (script):** debate again to sharpen the opening hook, pacing and twist, and lock the script before any voice, visual or render work. Process: [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Use [studio-shorts-script-brief](../../skills/script-and-story/studio-shorts-script-brief/SKILL.md). Output `script.md` and `beats.json`. Optional punch-up by Comedy Studio; keep Doom deadpan. For paired videos, record the source episode, premise and divergence in [docs/marvel_paired_pipeline.json](../../docs/marvel_paired_pipeline.json). Draft 3 titles.

## 3. Sourcing

- Movie/trailer clips: `/workspace/clipper/mcu_clip_vault/` (index `/workspace/clipper/mcu_clip_vault/manifest.json`), `/workspace/clipper/broll_library/`, and OneDrive `Content Studio/MCU Clip Vault/` and `Content Studio/B-Roll/`. Search and fetch with `python3 /workspace/clipper/tools/movie_clip_fetcher.py search "Avengers Endgame Iron Man" --channels marvel,movieclips --limit 8` and its `fetch` and `list` commands. Use short excerpts from official or licensed sources and strip original audio.
- Comic panels: real panels from `https://www.marvelcomicsapp.com`. Reuse only raw panels from `/workspace/clipper/comicslanetruth/series/secret-wars/part*/panels/src/` or `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue*/`, never finished videos, captions or branding. Never crop heads or faces.
- Older docs allow classic Marvel cartoon/animated clips and "custom visuals"; that remains unresolved. See Open items in [RULES.md](RULES.md).

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Copy `/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/scripts/tts.py` (Brian `+0%`, no pitch change) into the new episode folder and save word timings. Music: `/workspace/clipper/whatif/music_ytal_library/`. If Doom speaks, keep his mask completely still and glow his eyes on spoken words.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

Use the Phoenix Cyclops v2 scripts in `/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/scripts/`: `render.py`, `audio.py`, `check_clips.py`, `finish.py`, `thumbnail.py`, `metadata.py`. `/workspace/clipper/whatif/maestro_vs_doom/build.py` is an older hybrid-edit reference; some of its segments are longer than the current pacing.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel multiverse-what-ifs --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.

Send Gabriel the full final cut, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to Multiverse What Ifs, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
