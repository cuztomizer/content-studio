# Serene Serenity Sounds Runbook

**Status: Active (Launching)** at [@serene-serenity-sounds](https://www.youtube.com/@serene-serenity-sounds) (`UCTpvhG_0KG55cy7-erDbXxA`). Isolated nature-soundscape channel. Self-contained ambient production path. Not on the Marvel 4-station line. Shared launch rules: [`docs/CHANNEL_LAUNCH_AND_SURFACES_BLUEPRINT.md`](../../docs/CHANNEL_LAUNCH_AND_SURFACES_BLUEPRINT.md). Profile refresh follows the [Channel & Profile Setup Pipeline](../../pipelines/channel-setup-pipeline.md).

## 0. Before the first upload
- Confirm Channel ID `UCTpvhG_0KG55cy7-erDbXxA` before any YouTube Studio edit.
- Banner, avatar, bio, and display name go through the Channel & Profile Setup bot: owner review in chat, then YouTube Studio, then a live check of `youtube.com/@serene-serenity-sounds`.
- If this Channel ID ever carries unrelated older videos, set those videos to Private before the first nature upload.
- Lock launch scenery #1: forest waterfall after rain.
- Keep every visual and every audio layer original, public domain, or CC0.
- Read the 5-surface blueprint and plan the Podcast playlist, Course playlist, mood playlists, and welcome Post.

## 1. Scene brief
- Pick the scenery from the evergreen rotation: forest waterfall, misty evergreen forest, mountain lake, night ocean waves, alpine stream.
- Write the living-scene phases (example: Dawn Mist → Midday Clear Water → Blue-Hour Lake) and the motion layers: falling water, drifting mist, ripples, leaves, surf.
- Choose runtime: **1:00:00** or **3:20:00**.
- Draft a punchy title <= 40 characters with no hashtags, a zero-text photoreal thumbnail, a description ending with 3 to 5 targeted niche hashtags, and tags. Zero Subscribe CTA.

## 2. Optional punch-up
- Skip comedy punch-up. Tighten the title and thumbnail only.

## 3. Visuals
- Generate original / royalty-free scenery. No copyrighted film, TV, or stock that carries Content ID risk.
- Locked camera. 2-second fade-in from black. Animated natural elements. Distinct scene from every prior public upload.
- Long-form master: 1920×1080, 30 fps, 4–5 Mbps, 16:9, no burned-in captions.
- Thumbnail: zero-text photoreal, warm-vs-cool contrast, unique scene.

## 4. Audio
- Spatial multi-layer nature mix. Seamless joins only. No abrupt loop seams. No volume spikes.
- Original / public-domain / CC0 only. No commercial recordings. No copyrighted modern covers.
- Mix to -14.0 LUFS, true peak at or under -1.0 dBTP.
- Encode 256k AAC.
- Run audible-audio QA. Must PASS.
- No spoken Subscribe CTA.

## 5. Assembly and QA
- Export the 1-hour or 3:20:00 long-form master.
- Check living-scene motion, locked camera, fade-in, distinct scenery, loudness, title length, zero-text thumbnail, and description hashtags.
- Re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel serene-serenity-sounds --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, thumbnail, title, description, and QA results including audio QA.
- Wait for his explicit OK. Never auto-publish.

## 7. Publish, surfaces, and spacing
- Publish Public only after approval, from the Serene Serenity Sounds channel.
- Add the upload to the main Podcast playlist, the matching mood playlist, and the Course playlist when it belongs.
- After the main series playlist exists, flag it as a YouTube Podcast and upload a 1:1 square cover.
- After at least 3 Course videos are public, flag *Scenic Nature Soundscape Sessions* as a YouTube Course.
- Publish the welcome Post when Posts is available. Use landscape polls for the next scene.
- Keep long-form spaced; never dump a burst of near-identical landscapes.

## 8. After publishing
- Log scenery, runtime, format, and public stats the next day.
- Never delete a live video or comment unless Gabriel clearly says to.
- Rotate to the next evergreen scenery after the launch waterfall is live.
- Before YPP at 1,000 subscribers, publish the behind-the-scenes originality video and the 1,000-subscriber milestone Post.
- Confirm the public channel shows Videos, Podcasts, Courses, Playlists, and Posts.
