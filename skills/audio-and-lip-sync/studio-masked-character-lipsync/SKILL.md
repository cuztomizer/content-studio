---
name: studio-masked-character-lipsync
description: Station 3 rules for lip-sync on masked characters (Doctor Doom, Doombots: completely still mask with eye glow on the spoken words) and unmasked characters (clearly visible mouth/chin movement at phone size). Includes a review checklist. Use whenever a character speaks on screen.
---

# Masked-Character & Lip-Sync Rules (Station 3: Audio & Lip-Sync)

## Permanent rule: no post-hoc lip sync
- **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
- **Banned:** post-hoc / post-processing lip-sync retrofits on already-generated video (lip-sync APIs, mouth warping, face re-animation, jaw plates). Gabriel rejected this after the Sinister video's mouth looked funky.
- **Native mouth movement belongs to Station 2**, animated during visuals/video generation. If an unmasked character's mouth movement is missing or bad, send the shot **back to Station 2 to regenerate**. Do not fix it in post.
- **Station 3 owns:** voiceover/TTS, YouTube Audio Library music, SFX, mixing to -14 LUFS, **voice-driven eye-glow timing cues** for masked characters, and the mandatory `audio_qa.py` verification. Station 3 never warps mouths.

Custom studio skill. Gabriel rejected Shorts for "no lip sync", "lots of issues with moving mouth", and mouths that moved "a lot weirdly" or too subtly. Vendored lip-sync skills (e.g. `lipsync`) only describe calling third-party lip-sync APIs; they do not encode these character rules.

## Masked characters (Doctor Doom, Doombots)
- The mask stays **completely still**. No moving jaw, no jaw plate, no mouth shapes, no cracks.
- Show speech with an **eye glow that pulses on the spoken words** (on while the line plays, off in pauses). Station 3 sets the eye-glow timing cues from the voice track; the mask itself stays still.
- Do not add a moving jaw to "fix" lip-sync on a mask. Gabriel called a metal jaw plate "worse".

## Unmasked characters
- Mouth or chin movement must be **clearly visible at phone size** and match the words.
- Not too subtle (Gabriel: "You don't see that chin moving") and not exaggerated or jittery ("moved a lot weirdly").
- Silent characters (e.g. a physical-comedy Thor) keep their mouths closed while others talk.

## Sync checks
1. Line up each spoken line with the speaker on screen; the voice starts a few frames before the picture cut (Smooth Shorts pacing).
2. Watch the shot at phone size (scale to ~360x640) and confirm the mouth/eye glow reads.
3. Scrub frame by frame around the start and end of each line: movement starts with the first syllable and stops at the end.
4. Confirm no other character's mouth moves during someone else's line.

## Review
Extract a contact sheet of frames during each spoken line and check them. Any missing or bad lip-sync sends the shot **back to Station 2 for regeneration** (never a post-hoc lip-sync retrofit) before Station 4. Run `studio-audible-audio-qa` (`scripts/audio_qa.py`) on the mix; it must PASS.
