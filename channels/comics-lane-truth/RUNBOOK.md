# Comics Lane Truth Runbook

## 1. Idea & script (Station 1: Script & Story)
- One complete, self-contained comic story per Short.
- Third-person narration only. No CTA and no Doom closer.
- End on the final story beat or twist.

## 2. Optional punch-up
- Keep the story clear and spoiler-free in titles. Do not add a subscribe line.

## 3. Visuals (Station 2)
- 1080x1920, 30 fps.
- Caption margins at least 90 px left and right.
- Widescreen clips: full-width picture over a blurred background. Never an over-zoomed 16:9 crop.
- Make the custom vertical thumbnail.

## 4. Audio (Station 3)
- Narrator voice from [channel.json](channel.json).
- Mix to -14 LUFS, true peak <= -1 dBTP.
- Run audible-audio QA. Must PASS.

## 5. Assembly & QA (Station 4)
- Final 1080x1920 30 fps export.
- Run `python3 scripts/preflight_check.py --channel comics-lane-truth --manifest <episode_manifest.json>`.
- Fail the episode if a forbidden Doom phrase, CTA closer, cropped widescreen zoom, tight captions, or missing/failed audio QA appears.

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, custom thumbnail, title, description, QA results.
- Wait for his explicit OK. Never auto-publish.

## 7. Publish & spacing
- At least **8 hours** since the last Short and fewer than **2** Shorts today.

## 8. After publishing
- Never delete a live video or comment unless Gabriel clearly says to.
