# Multiverso ¿Qué Pasaría Si? Runbook

## 1. Source & script (Station 1: Script & Story)
- Pick a Multiverse What Ifs Short that Gabriel approved/published.
- Translate and adapt the dialogue into natural Spanish; adapt title, description and comment into Spanish.
- End with **Doctor Doom himself** saying `"Suscríbete... o enfrenta mi ira."` Never assign that line to a narrator or another character. Never copy Doom's closer onto another channel.

## 2. Optional punch-up
- Check the Spanish jokes still land; adjust wording rather than translating literally.

## 3. Visuals (Station 2)
- Reuse source visuals only for shots without unmasked speaking. **Regenerate every shot where an unmasked character speaks, animating the mouth natively to the Spanish line at video-generation time.** **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
- Replace any on-screen English text with Spanish.
- Make the custom thumbnail.

## 4. Audio & lip-sync (Station 3)
- Generate Spanish voices per character (see vendored `elevenlabs/dubbing` or TTS skills).
- Time Doom's voice-driven eye glow to the Spanish lines (mask stays still).
- Check that unmasked mouths from Station 2 match the Spanish lines at phone size. **No post-hoc lip sync**; if a mouth doesn't match, send the shot back to Station 2 to regenerate.
- Mix to about -14 LUFS; run audible-audio QA. Must PASS.

## 5. Assembly & QA (Station 4)
- Final 1080x1920 30 fps export; check Spanish audio, captions and on-screen text; Doom's Spanish closer last, spoken by Doctor Doom; re-run audio QA.
- Pin the original published English source footage path and run `python3 scripts/preflight_check.py --channel multiverso-que-pasaria-si --manifest <episode_manifest.json>`.

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: video, thumbnail, Spanish title, description, comment draft, QA results. Wait for his OK.

## 7. Publish & spacing
- Post only after approval; keep at least **8 hours** between any two Shorts on this channel.

## 8. After publishing
- Post the Spanish comment unpinned.
- Never delete a live video or comment unless Gabriel clearly says to.
