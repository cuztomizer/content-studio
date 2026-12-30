# Nuvo Cuts Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel nuvo-cuts --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

Status: **on hold**. Use this when Gabriel restarts the channel.

## 1. Idea & script (Station 1)
- Clips: pick the strongest moments from the source. Original series: write the episode script and get the plot approved first.

## 2. Optional punch-up (Comedy Studio)
- For comedic clips or beats.

## 3. Visuals & animation (Station 2)
- Original characters, consistent designs, smooth pacing.
- Animate speaking characters' mouth movement **natively while generating each shot**. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**

## 4. Audio & lip-sync (Station 3)
- Voices, music, mix. Check the native mouth movement from Station 2; **no post-hoc lip sync** (bad shots go back to Station 2 to regenerate). Run audible-audio QA. Must PASS.

## 5. Assembly & QA (Station 4)
- Final export, captions, QA checklist.
- Run `python3 scripts/preflight_check.py --channel nuvo-cuts --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: video, thumbnail, title. Wait for his OK.

## 7. Publish & spacing
- Only when the channel is active again and Gabriel approves.

## 8. After publishing
- Track performance with the post-measure-learn loop in cuztomizer/nuvo-cuts.
