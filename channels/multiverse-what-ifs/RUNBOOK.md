# Multiverse What Ifs Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel multiverse-what-ifs --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

Orchestrated by Multiverse Studio through the 4-station line. No History Studio check is needed.

## 1. Idea & script (Station 1: Script & Story)
- Choose a genuine What-If: an alternate-timeline twist off a Comics Lane Truth canon Short that is already published, or a funny Doom What-If. Never pick a straight Marvel comics recap or a fight that already happened in the comics. Do not publish a paired What-If Short before its source Comics Lane Truth Short.
- Use `skills/script-and-story/studio-shorts-script-brief` plus the vendored scripting/hook skills.
- Every What-If pitch: verify exact comic canon and the current market (MCU movies, trailers, news). Put a one-line **Canon vs. Twist** check at the top. Build a genuine, unmistakable divergence point, never a thin canon retelling with MCU characters swapped in.
- Script: first-2-second MCU household-name hook, beat table, Doom central with the last word, mark masked vs unmasked speakers, end with a story-specific closer. Doctor Doom gets the win or the final cold word. Zero Subscribe CTA. Never copy a dropped Subscribe line onto another channel.
- Long-form scripts map every chapter: land the beat, explain why it matters, pump curiosity into the next chapter.
- Draft 3 titles (short, thrilling, <= 40 characters, spoiler-free, no hashtags), thumbnail concept, description ending with 3 to 5 targeted niche hashtags, comment draft.

## 2. Optional punch-up (Comedy Studio)
- Send the script for punchier lines and hooks; keep Doom deadpan and oblivious.

## 3. Visuals & animation (Station 2)
- Lock approved character designs (Doom, lean Thor, Apocalypse sheet, Magneto...).
- Mix short, transformative Marvel movie clips and classic Marvel cartoon/animated clips (*Avengers: Earth's Mightiest Heroes*, *X-Men*, *Fantastic Four*, *Spider-Man*, and similar) with reused Comics Lane Truth panels and custom visuals.
- If Gabriel asked to review stills, stop and show them before animating.
- Generate 1080x1920 shots: calm anime motion, 7-11 cuts/10 s, new keyframe per cut, bridged scene changes, characters together in shared scenes.
- Check character rules: still uncracked Doom mask, Apocalypse one portal and never runs, Magneto levitates, no boot jets or blood.
- Animate unmasked speakers' mouth/chin movement **natively while generating each shot**, timed to their line. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
- Make the custom vertical thumbnail.

## 4. Audio & lip-sync (Station 3)
- Generate voices; mix YouTube Audio Library music to -14 LUFS.
- Doom/Doombots: still mask + voice-driven eye glow on words (Station 3 sets the eye-glow timing).
- Unmasked: confirm the native mouth/chin sync from Station 2 is visible at phone size. **No post-hoc lip sync**; if it's bad, send the shot back to Station 2 to regenerate.
- Run `studio-audible-audio-qa` (`scripts/audio_qa.py`). Must PASS.

## 5. Assembly & QA (Station 4)
- Shorts: final 1080x1920 30 fps export, captions if used, story-specific closer last, spoken by Doctor Doom.
- Long-form: final 1920×1080 30 fps clean widescreen, **NO burned-in captions**, matching `.srt` upload.
- `studio-final-assembly-qa`: ffprobe checks, contact sheet, lip-sync check at phone size, re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel multiverse-what-ifs --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, custom thumbnail, title (+ alternates), description, comment draft, QA results incl. audio QA.
- Wait for his explicit OK. Never auto-publish.

## 7. Publish & spacing
- Shorts slots: **7:00 AM ET** and **5:00 PM ET**. Before publishing a Short, check at least **8 hours** since the last Short and fewer than 2 Shorts today.
- Long-form: at least **1 per day**, ramping to **1–2/day**.
- Publish Public only after approval.

## 8. After publishing
- Post the spoiler-free comment from the Multiverse What Ifs channel.
- Log the result and performance learnings for the next Short.
- Never delete a live video or comment unless Gabriel clearly says to.
