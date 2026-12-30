# Untold Files Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel untold-files --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

1. Idea & script (Station 1): pick a sourced Hollywood money or behind-the-scenes story; open on a number or myth-bust, famous name first in the title, hard payoff, closing question.
2. Optional punch-up (Comedy Studio).
3. Fact check: confirm every figure against its sources.
4. Visuals (Station 2): flat vector poster stills, 1080x1920, custom thumbnail. If any character speaks on screen, mouth movement is animated natively at video-generation time. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
5. Audio (Station 3): AI narration, mix around -14 LUFS, audible-audio QA (`scripts/audio_qa.py`) must PASS.
6. Assembly & QA (Station 4): final export, captions, full QA; per-platform captions with AI disclosure.
7. Pre-publish approval: send video, thumbnail and title to Gabriel in chat; wait for his OK.
8. Post to Instagram and X only after approval; log results.
