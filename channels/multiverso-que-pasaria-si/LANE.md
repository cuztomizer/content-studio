# Multiverso ¿Qué Pasaría Si? — LANE

Channel: [@MultiversoQuePasariaSi](https://www.youtube.com/channel/UCXJit2g4C45BTTIlIadGiVQ), ID `UCXJit2g4C45BTTIlIadGiVQ`. Language: Spanish.

Start every Multiverso ¿Qué Pasaría Si? build with [START_HERE.md](../../START_HERE.md) and [RULES.md](RULES.md). This file holds the detailed lane notes. A build uses only this channel's files, pipeline and assets; if this file differs from [RULES.md](RULES.md), **RULES.md wins**. A build reads this file only and uses only the pipeline and assets listed here. It overrides older notes in this folder where they differ. Stop and ask Gabriel if a needed item is missing or marked **TODO: confirm with Gabriel**.

Run repo commands from `/workspace/content-studio`. The build scripts below are episode-specific: copy them into a new episode folder and change their paths. Run heavy FFmpeg jobs as `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`.

## Format

- Strict Spanish mirror of a finished, approved Multiverse What Ifs English video. Swap only Spanish voice, captions, and thumbnail. **Zero duplicate video generation.**
- The English master mixes real movie/trailer clips with real comic panels at 7–11 cuts per 10 seconds. Keep its picture, cut order, What-If divergence, and face-safe comic framing.
- Natural, neutral Spanish that sounds spoken, not translated word for word. One clear premise, one clean build, one punchy payoff. Family-friendly.
- Shorts: 1080x1920, 30 fps. Long-form: 1920×1080, 30 fps. Mirror every English long-form in the same chronological order.
- End every Short with Doom's Spanish story-specific closer explaining the stakes. Doom gets the win or the final cold word. Zero Subscribe CTA.

## Pipeline and assets

1. Pin the exact original approved English source path. Use its clean, caption-free picture.
2. Reference dub: `/workspace/clipper/spanish/superior_iron_man_es/`.
   - `vo/gen.py` — Spanish edge-tts voices and word timings (reads `vo/lines.json`).
   - `captions.py` — Spanish `captions_es.ass` from `work/timeline.json`.
   - `mix.py` — audio mix.
   - `render.py` — loudness normalization and burn-in over the pinned clean English picture.
   - `make_thumb.py` — Spanish thumbnail reference; its source image is an older asset, so use the current master's real art.
3. Time Doom's emerald eye glow to the Spanish audio; his mask stays completely still.
4. Keep the same music bed as the source unless it causes a claim.
5. Record the pinned source path in the episode manifest before preflight.

The canonical reusable Spanish pipeline: **TODO: confirm with Gabriel**.

## Voices and audio

Channel config (`/workspace/content-studio/channels/multiverso-que-pasaria-si/channel.json`):

| Role | Voice |
|---|---|
| Narrator | `es-DO-EmilioNeural` |
| Doctor Doom, Doombots | `es-MX-JorgeNeural` |
| Thor | `es-ES-DarioNeural` |
| Magneto | `es-ES-AlvaroNeural` |
| Apocalypse | `es-US-AlonsoNeural` |
| Hulk | `es-MX-LibertoNeural` |
| Thanos | `es-ES-ArnauNeural` |

- Recent dubs differ: the Dec 29, 2026 Maestro vs Doom dub used `es-US-AlonsoNeural` for the narrator and `es-CO-GonzaloNeural` for Doctor Doom, following `/workspace/clipper/spanish_channel.md`. The locked Spanish voice map: **TODO: confirm with Gabriel**.
- Characters have distinct voices; the narrator never reads character dialogue. If the English master is narrated by one voice, mirror that structure.
- Music only from the YouTube Audio Library. Final mix -14 LUFS, true peak <= -1 dBTP.
- No post-hoc lip sync.

## Captions

- Spanish only, including all accents and marks: Á, É, Í, Ó, Ú, Ñ, Ü, ¿, ¡. Replace any on-screen English text added by the original edit.
- Before the first render with a new caption style, render `¿QUÉ PASARÍA SI? ÁÉÍÓÚÑÜ ¡SÍ!` and check it at phone size for correct case and missing boxes.
- Plain word-synced captions, clear of faces and the Shorts UI, at least 90 px from the left and right.
- The reference dub uses uppercase white Poppins Black 92 with yellow keywords and a black outline. A later Spanish long-form used other fonts. The locked caption font, size, and position: **TODO: confirm with Gabriel**.
- Long-form: no burned-in captions; upload a matching Spanish `.srt`.

## Thumbnails

- Custom thumbnail mirroring the English one, with Spanish text if it has text.
- 1–2 on-model characters, clear faces or masks, high contrast, at most 2–4 words, no spoiler. Use real footage frames or real comic art.
- Keep every title word, badge, and key face at least 18% from the top and bottom of the 9:16 frame.
- Doomsday-spoiler Shorts use a Spanish spoiler badge; past dubs used `DOOMSDAY / ALERTA DE SPOILER`.

## Metadata

- Titles, descriptions, and comments in Spanish. Titles: short, punchy, spoiler-free, <= 40 characters, no hashtags.
- Description and comment never reveal the twist. End the description with 3 to 5 targeted Spanish hashtags.
- Past dubs include `Fan fiction no oficial. Sin afiliación con Marvel.` Whether this disclaimer is required on every video: **TODO: confirm with Gabriel**.
- Link related Shorts through YouTube's Related Video field to the matching Spanish long-form or Full Story compilation.
- Verify the channel ID before uploading. Post comments unpinned; don't chase phone verification or retry pins.

## QA and approval

- Map every spoken beat to its own visual in `beats.json`. Comic beats record `page` and `panel`/`region`; clip beats record `clip_path`, `start_sec`/`end_sec`, `visual_subject`, and `frames_verified: true` only after inspecting the frames. No paragraph-weight splitting, no unnarrated blank or text-only comic pages, and no freeze-holding the last frame through a new closer.
- Run:
  - `python3 scripts/validate_beats.py --build-dir <build>`
  - `python3 scripts/sync_qa_sheet.py --build-dir <build>`
  - `python3 scripts/shippable_gate.py --build-dir <build>` (needs an up-to-date sheet and `sync_qa_verified: true`)
  - `python3 scripts/preflight_check.py --channel multiverso-que-pasaria-si --manifest <episode_manifest.json>`
  - `python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py <final.mp4> --json audio_qa.json` (must PASS on the final file)
- Check the final file with `ffprobe` and review the finished video.
- Before uploading any video or rebuild, check whether this channel already has a live video on the same topic or title. If it does, stop until Gabriel chooses whether to keep it or delete/replace it.
- Gabriel must watch the full exact final cut and explicitly approve that cut, together with the thumbnail, title, description, and QA results. Never auto-publish. Never delete a live video or comment unless Gabriel clearly says to.
- Shorts: at most 2 per day, at 7:00 AM ET and 5:00 PM ET, at least 8 hours apart. Long-form: at least 1 per day, ramping to 1–2 per day.

## NEVER USE IN THIS LANE

- Chibi corner counters, text pills, and tags.
- Nuvo Cuts fonts, character rigs, and layouts.
- Generated still images, including slideshows or still images with zooms or pans.
- AI-generated comic art, or comic panels from `read.marvel.com`.
- New or regenerated picture tracks, or a separate picture search for the Spanish mirror.
- Leftover English audio or English captions.
- Straight canon comic recaps or fights that already happened in Marvel comics.
- Post-hoc lip sync or a moving Doom mask.
- Pixabay or code-generated music.
- Subscribe CTAs, including `"Suscríbete... o enfrenta mi ira."`
- Burned-in captions on long-form.
