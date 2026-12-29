# Comics Lane Truth — Creation Guide

Follow these steps in order. This guide uses only the Comics Lane Truth pipeline. Rules: [RULES.md](RULES.md).

## 1. Startup gate

1. In the repo, run `git pull --ff-only`.
2. Read [START_HERE.md](../../START_HERE.md) and this channel's files in the order it gives, including [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md).
3. Run `python3 tools/preflight.py comic-panel-recaps` and print the confirmation (channel, voice settings, style files loaded). Do not write a script, generate anything or render before this.
4. Create a persistent episode folder outside this repo. Episode scripts below are from past builds: copy them into the new folder and change their paths.

## 2. Script and Writers' Room debate

Take the next issue in order and score the story per [LANE.md](LANE.md#format). **Writers' Room:** Comics Lane Truth skips the concept round because it always takes the next issue. For the script, Hook & Comedy Writer, Lore & Stakes Writer and Retention Critic review the opening, canon and pacing; Lore & Stakes checks canon, the channel bot reviews, and Retention Critic locks the script. Never drop an issue; give it a new angle instead. See [docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md](../../docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md#2-writers-room). Write one line per panel with its page and panel in `script.md` / `beats.json`. Log series, issue, subject, checklist score, opening type, test arm and film tie before upload.

## 3. Sourcing

Capture untouched real panels from `https://www.marvelcomicsapp.com` and store them outside this repo under `/workspace/clipper/comicslanetruth/`.

Keep copyrighted footage, trailer stills and comic pages in OneDrive (`Content Studio/`) or on the box. Never commit them to this public repo.

## 4. Voice and audio

Record narration **before** timing the panels and save word timings. Shorts: copy `/workspace/clipper/comicslanetruth/series/secret-wars/part02/audio/gen_vo.py` only after changing its old +6% rate to the locked rate, or copy the long-form script `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue06/scripts/tts.py` (Brian +5%, within the lock). Use `/workspace/clipper/comicslanetruth/series/secret-wars/part02/audio/tighten.py` to tighten pauses. Orchestral music: `/workspace/clipper/whatif/music_ytal_library/`.

Before rendering, print the actual voice, rate and pitch and compare with [RULES.md](RULES.md#voice-settings). Stop and flag any drift.

## 5. Edit

- Shorts, from `/workspace/clipper/comicslanetruth/series/secret-wars/part02/`: `build_shotlist.py` (panel shot list), `audio/make_captions.py` (captions), `audio/mix.py`, `renders/render.py`, `renders/make_thumb.py`.
- Long-form, from `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue06/scripts/`: `framing.py`, `make_beats.py`, `render.py`, `mix.py`, `thumbnail.py`, `qa.py`, `metadata.py`.

Follow [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and [DO_AND_DONTS.md](DO_AND_DONTS.md). Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Make the thumbnail.

## 6. QA

Run every gate in [RULES.md](RULES.md#qa-gates):

```
python3 scripts/validate_beats.py --build-dir <build>
python3 scripts/sync_qa_sheet.py --build-dir <build>
python3 scripts/shippable_gate.py --build-dir <build>
python3 scripts/preflight_check.py --channel comic-panel-recaps --manifest <episode_manifest.json>
ffprobe <final.mp4>
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json
```

Fix failures and repeat QA on the new final file.

## 7. Review

- **Approval:** Gabriel must watch the **full exact final cut** and explicitly approve that cut, together with the thumbnail, title, description and QA results. Any re-render or edit needs a new approval. An earlier 'post it when done' is not approval.

Send Gabriel the full final cut, thumbnail, title, description and QA results in chat.

## 8. Publish

- **Duplicate check:** before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, **hard stop** until Gabriel chooses whether to keep it or delete/replace it.

Publish only to Comics Lane Truth, following [RULES.md](RULES.md#publishing) and [youtube-publishing-and-metadata](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md). After publishing, log the URL and compare performance at the same elapsed time since publish (for example views per hour and 1 h / 6 h / 24 h checkpoints). Add an example to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) only after Gabriel approves it.
