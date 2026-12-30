# Flipped Classics Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel flipped-classics --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

The channel is currently terminated on YouTube, so nothing is produced or published for it unless Gabriel decides how to proceed.

1. Idea & script (Station 1): pick the classic song and target genre; draft title and thumbnail concept; check rights.
2. Optional punch-up (Comedy Studio), if a spoken hook is used.
3. Visuals (Station 2): vertical visuals and custom thumbnail. If any character sings on screen, mouth movement is animated natively at video-generation time. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
4. Audio (Station 3): the flipped track, mix around -14 LUFS, audible-audio QA (`scripts/audio_qa.py`) must PASS.
5. Assembly & QA (Station 4): final export, captions if used, full QA.
6. Pre-publish approval: send video, thumbnail and title to Gabriel in chat; wait for his OK.
7. Publish only after approval; log results.
