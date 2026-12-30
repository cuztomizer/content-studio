# StillWaterAfterDark Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel stillwater-after-dark --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

**Status: Active (Launching)** at [@StillWaterAfterDark](https://www.youtube.com/@StillWaterAfterDark) (`UCfhaFhBVjcTti-7Pk5tx9VQ`). Isolated on **Studio Account B (Isolated — History & Experimental)**, completely separate from flagship Marvel Studio Account A. Self-contained ambient production path. Not on the Marvel 4-station line. Profile refresh follows the [Channel & Profile Setup Pipeline](../../pipelines/channel-setup-pipeline.md).

## 0. Before the first upload
- Confirm Channel ID `UCfhaFhBVjcTti-7Pk5tx9VQ` before any YouTube Studio edit.
- Banner, avatar, bio, and display name go through the Channel & Profile Setup bot: owner review in chat, then YouTube Studio, then a live check of `youtube.com/@StillWaterAfterDark`.
- Lock launch scenery #1: Luxury Alpine Christmas Chalet (fireplace + tree + falling snow), using [Lost in the Moment](https://www.youtube.com/watch?v=h98k0LxKeX4) as the primary visual target.
- Keep every visual and every audio layer 100% original or royalty-free.

## 1. Scene brief
- Pick the scenery from the evergreen rotation: Alpine Christmas Chalet, Midnight Rainy Ocean Villa, Misty Lantern Forest Waterfall, Rainy Kyoto Night Penthouse, Stormy Cliffside Library.
- Write the living-scene phases (example: Golden Dusk → Deep Midnight Snowfall → Soft Moonlit Glow) and the 20–30 minute cross-fade plan.
- List the motion layers: flickering flames, rising embers, twinkling tree lights, drifting snow / rain / water.
- Draft a punchy title <= 40 characters with no hashtags, a dark-screen TV thumbnail, a description ending with 3 to 5 targeted niche hashtags, and tags. Zero Subscribe CTA.

## 2. Optional punch-up
- Skip comedy punch-up. Tighten the title and thumbnail only.

## 3. Visuals
- Generate original / royalty-free scenery. No copyrighted film, TV, or stock that carries Content ID risk.
- Build the evolving living scene. Do not loop a single 8-second plate for the full runtime.
- Long-form / Live master: 1920×1080 minimum, 3840×2160 preferred, 30 fps, 16:9, dark-screen grade, no burned-in captions.
- Shorts master: 1080×1920, 30 fps, 15 seconds, full-bleed 9:16 cozy crop of the same scene.
- Thumbnail: clean, dark, cozy, readable on a TV. Shorts thumbnails keep title words and key visuals inside the desktop-safe center zone with at least 18% margin from top and bottom.

## 4. Audio
- Spatial multi-layer mix: close-mic crackling hearth, warm low-end wood embers, muffled weather outside the glass, optional smooth ambient piano / jazz / frequency pads.
- Seamless joins only. No abrupt loop seams. No volume spikes.
- Original / royalty-free / YouTube Audio Library only.
- Mix to -14 LUFS, true peak at or under -1.0 dBTP.
- Run audible-audio QA. Must PASS.
- No spoken Subscribe CTA.

## 5. Assembly and QA
- Export the 3–8 hour long-form, the 15-second Short, or the Live program file.
- Check living-scene evolution, dark-screen grade, TV readability, loop seams, loudness, and title length.
- Re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel stillwater-after-dark --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, thumbnail, title, description, and QA results including audio QA.
- Wait for his explicit OK. Never auto-publish.

## 7. Publish and spacing
- Publish Public only after approval, from the StillWaterAfterDark channel on Studio Account B (Isolated — History & Experimental).
- Long-form: 3–8 hour dark-screen uploads.
- Shorts: 15-second cozy verticals that funnel to the matching full 3-hour upload or Live. Keep Shorts spaced; never dump a burst.
- 24/7 Live starts only after 24-hour Live activation completes.

## 8. After publishing
- Log scenery, runtime, format (long-form / Short / Live), and public stats the next day.
- Never delete a live video or comment unless Gabriel clearly says to.
- Rotate to the next evergreen scenery after the launch chalet is live.
