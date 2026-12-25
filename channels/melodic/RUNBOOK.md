# Melodic Runbook

**Status: Active (Launching)** at [@melodic950](https://www.youtube.com/@melodic950) (`UC33k1iLxb9SgtxaCc4vufpg`). Self-contained instrumental music path. Not on the Marvel 4-station line. Keep this channel isolated from flagship Marvel Studio Account A. Profile refresh follows the [Channel & Profile Setup Pipeline](../../pipelines/channel-setup-pipeline.md).

## 0. Before the first upload
- Confirm Channel ID `UC33k1iLxb9SgtxaCc4vufpg` before any YouTube Studio edit.
- Banner, avatar, bio, and display name go through the Channel & Profile Setup bot: owner review in chat, then YouTube Studio, then a live check of `youtube.com/@melodic950`.
- Lock the visual identity: minimalist warm study, grand piano keys, brass lamp. Do not reuse StillWaterAfterDark fireplace plates.
- Keep every recording 100% public-domain or CC0.

## 1. Playlist brief
- Pick one lane: Classical Piano & Deep Focus, Late-Night Jazz / Café Lounge, or Seasonal Classics.
- Build a chapter list with work, performer, source, and license for every recording.
- Draft a punchy title <= 40 characters with no hashtags, a warm-study thumbnail, a description ending with 3 to 5 targeted niche hashtags, and tags. Zero Subscribe CTA.

## 2. Optional punch-up
- Skip comedy punch-up. Tighten the title, chapter list, and thumbnail only.

## 3. Rights check (mandatory)
- Open each candidate file on Wikimedia Commons and confirm **public domain or CC0**.
- Reject anything that is not clearly PD/CC0, including "free to listen" uploads with no license.
- Flag classical false-match risk. Kimiko Ishizaka *Open Goldberg Variations* is CC0 and can still collide with other Goldberg recordings such as Stadtfeld. Prefer a verified claim-free take, or plan a Studio trim/swap.
- If a brief asks for a copyrighted modern song flip, stop. That work belongs on a completely separate account off studio and personal Google accounts. It never ships on Melodic.

## 4. Visuals
- Generate or assemble the warm study picture: grand piano keys, brass lamp, quiet room.
- Keep living motion. Do not freeze a still for the full runtime.
- Long-form master: 1920×1080, 30 fps, 16:9, 4–5 Mbps, no burned-in captions.
- No rain overlay. No fireplace overlay.

## 5. Audio
- Assemble the verified PD/CC0 recordings only.
- Mix to **-14.0 LUFS**, true peak at or under **-1.0 dBTP**.
- Encode **256k AAC**.
- Run audible-audio QA. Must PASS.
- No spoken Subscribe CTA.

## 6. Assembly and QA
- Export the long-form playlist at 1080p 30 fps, 4–5 Mbps video, 256k AAC.
- Check title length, hashtag count, license credits, loudness, and that the picture is the Melodic study, not a StillWater fireplace.
- Re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel melodic --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 7. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, thumbnail, title, description with license credits, and QA results including audio QA.
- Wait for his explicit OK. Never auto-publish.

## 8. Publish and spacing
- Publish Public only after approval, from the Melodic channel.
- Long-form instrumental playlists are the core format.
- After publish, watch YouTube Studio for Content ID. If a false classical match lands, use Studio trim/swap rather than leaving a claimed 24/7 loop running.

## 9. After publishing
- Log lane, runtime, licenses, and public stats the next day.
- Never delete a live video or comment unless Gabriel clearly says to.
- Record any Content ID false match in [`docs/STUDIO_LEARNINGS.md`](../../docs/STUDIO_LEARNINGS.md) so the next mix avoids the same recording.
