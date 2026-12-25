# Multiverso ¿Qué Pasaría Si? Runbook

## 1. Source & script (Station 1: Script & Story)
- Pick a Multiverse What Ifs Short or daily long-form video that Gabriel approved/published.
- Translate and adapt the dialogue into natural Spanish; adapt title, description and comment into Spanish. Keep the title hashtag-free and end the Spanish description with 3 to 5 targeted niche hashtags.
- Mirror the English story-specific closer in Spanish. Doctor Doom gets the win or the final cold word. Zero Subscribe CTA. Never copy a dropped Subscribe line onto another channel.

## 2. Optional punch-up
- Check the Spanish jokes still land; adjust wording rather than translating literally.

## 3. Visuals (Station 2)
- Strictly mirror the finished Multiverse What Ifs English video. Swap only Spanish VO, captions, and thumbnail. **Zero duplicate video generation.**
- Replace any on-screen English text with Spanish captions. Do not rebuild the picture.
- Make the custom Spanish thumbnail.

## 4. Audio & lip-sync (Station 3)
- Generate Spanish voices per character (see vendored `elevenlabs/dubbing` or TTS skills).
- Time Doom's voice-driven eye glow to the Spanish lines (mask stays still).
- Keep the English picture. Do not regenerate shots for the Spanish mirror.
- Strip the English source picture audio with `-an` before muxing the Spanish mix. Never splice a patched intro on top of muxed audio; rebuild clean stems.
- Mix to about -14 LUFS; run audible-audio QA on the exact final upload MP4 with `--expected-lang es`. Must PASS.

## 5. Assembly & QA (Station 4)
- Shorts: final 1080x1920 30 fps export. Long-form: 1920×1080 30 fps, no burned-in captions, matching Spanish `.srt`. Check Spanish audio and captions; Doom's Spanish story-specific closer last; re-run audio QA on the exact final upload MP4. Long-form review handoffs include a `0:00–0:20` cold-open clip.
- Pin the original published English source footage path and run `python3 scripts/preflight_check.py --channel multiverso-que-pasaria-si --manifest <episode_manifest.json>`.

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: video, thumbnail, Spanish title, description, comment draft, QA results. Wait for his OK.

## 7. Publish & spacing
- Post only after approval. Shorts slots: **7:00 AM ET** and **5:00 PM ET**, at least **8 hours** apart. Long-form: at least **1 per day**, ramping to **1–2/day**.

## 8. After publishing
- Post the Spanish comment unpinned.
- Never delete a live video or comment unless Gabriel clearly says to.
