# Crossover Clash Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel crossover-clash --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

Crossover Clash stays **self-contained**. The Crossover Clash channel bot owns script, visuals, audio, assembly, QC, metadata, and publishing. It is not on the shared 4-station production line used by Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, and Comics Lane Truth. The quality gates below still apply.

## 1. Idea & script (channel bot)
- Pick the Marvel vs DC matchup and decide the winner using the Thanos rule (with Stones = Thanos wins; without Stones = closer fight or opponent can win).
- Script the battle beats, the turning point, the winner, and end with a story-specific closer that names the winner and explains the stakes. Zero Subscribe CTA. Never use Doctor Doom's Multiverse line.
- Draft short titles (<= 40 characters, no hashtags), thumbnail concept, description ending with 3 to 5 targeted niche hashtags, comment.
- Hook and verdict (Style Guide): the first line starts by 0.3 s and asks the matchup, naming both fighters; cut to each fighter alone as it is named, by about 4 s. The last spoken line before the closer names the one winner in plain words.
- List every power or feat the script states, with its source (film, comic or series), and check each one. On the benchmark, a disputed point or fact drew the top comment on its two best Shorts of the day. The Thanos rule and the locked outcome are not facts to check.

## 2. Optional punch-up (Comedy Studio)
- Only for funny matchups; keep battle videos dramatic.

## 3. Visuals & animation (channel bot)
- Lock character designs; check signature details and any movie look Gabriel named.
- Generate vertical shots with both fighters in frame; calm motion, bridged cuts.
- Animate speaking unmasked characters' mouth movement **natively while generating each shot**. **No post-hoc lip sync — mouth movement is animated natively at video-generation time, never retrofitted in post-processing.**
- Make the custom thumbnail.
- Runway or other paid generation only if Gabriel explicitly approves it for this video.

## 4. Audio & lip-sync (channel bot)
- Voices, battle SFX, music, -14 LUFS mix.
- Check that every speaking unmasked character has native mouth movement from the visuals step; masked characters follow the still-mask rule with voice-driven eye glow timed during audio. **No post-hoc lip sync**; bad shots go back to visuals to regenerate.
- Run audible-audio QA. Must PASS.

## 5. Assembly & QA (channel bot)
- Shorts: final 1080x1920 30 fps export. Long-form: 1920×1080 30 fps, no burned-in captions, matching `.srt`. ffprobe check; contact sheet for on-model characters; lip-sync check; re-run audio QA.
- Declare the winner in the episode manifest and run `python3 scripts/preflight_check.py --channel crossover-clash --manifest <episode_manifest.json>`.

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: video, thumbnail, title, description, comment draft, QA results. Wait for his OK.

## 7. Publish & spacing
- Post only after approval. Shorts slots: **7:00 AM ET** and **5:00 PM ET**, at least **8 hours** apart. Long-form: at least **1 per day**, ramping to **1–2/day**.

## 8. After publishing
- Post the comment unpinned. Don't retry pins or pursue phone verification.
- Never delete a live video or comment unless Gabriel clearly says to.
