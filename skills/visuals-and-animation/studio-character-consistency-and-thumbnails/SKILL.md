---
name: studio-character-consistency-and-thumbnails
description: Station 2 (Visuals & Animation) checklist for keeping every character on-model across shots, keeping characters who share a scene together in one frame, calm anime-style motion, native generation-time mouth movement for speaking characters, and a strong custom vertical thumbnail. Use for every studio Short.
---

# Character Consistency & Thumbnails (Station 2: Visuals & Animation)

Custom studio skill. Pair with vendored `character-consistency`, `thumbnail-design`, `youtube-thumbnail`,
`animation-principles`, `short-drama-storyboard`, `baoyu-comic`.

## 1. Character lock
- Load the channel's approved designs (character sheets / reference stills named in `channels/<channel>/STYLE_GUIDE.md`).
- Keep a small **asset registry** per video: character -> approved reference image path -> notes (costume, colors, props, body type).
- Reuse the same reference image for every shot of that character. Never re-describe a character from memory.
- Gabriel's bar: every character must look like the real character. If a design is off, fix the still before animating.
- When Gabriel asks to see character stills first, stop after stills and wait for his OK before animating.

## 2. Shots
- Characters who share a scene must be **together in the same frame**, not pasted in as separate shots.
- Plan ~7-11 cuts per 10 s (cross-studio Smooth Shorts pacing). Budget ~30-45 distinct keyframes/clips for a 40 s Short.
- **Zoom is not motion:** every cut lands on a new keyframe or clip with real movement or a changed pose.
- Calm, smooth, anime-style movement. Avoid drastic or frantic motion, especially in fights.
- Bridge scene changes with a match cut, continuing motion, or a short connecting shot so it never feels like a slideshow.
- Shorts: vertical 1080x1920, 30 fps unless the channel says otherwise.
- Long-form: 1920×1080, 30 fps, clean 16:9 widescreen.
- Face-safe comic-panel framing: never over-zoom so heads or faces are cropped. Zoom out so faces stay clearly visible. Tight zoom-ins stay selective for key dramatic beats.
- Comic panels come from `marvelcomicsapp.com`. Never AI-generated comic art. Never legacy `read.marvel.com`.
- Capture and render real comic-panel footage **once** for the flywheel: Comics Lane Truth canon first, then reuse those face-safe panels on Multiverse What Ifs. Multiverso mirrors the finished English picture. Zero duplicate video generation.
- Comics Lane Truth picture stays 100% real Marvel Comics / WEBTOON panels. No cartoon/animated clips, no MCU clips, no AI-generated comic art.
- Multiverse What Ifs mixes short transformative Marvel movie clips and classic Marvel cartoon/animated clips (*Avengers: Earth's Mightiest Heroes*, *X-Men*, *Fantastic Four*, *Spider-Man*, and similar) with comic panels and custom visuals.
- **1-to-1 beat-to-visual sync:** build picture from `beats.json`. Every 1-3 sentence spoken beat maps to its own visual. Comic beats record `page` + `panel`/`region`. Clip beats record `clip_path` + `start_sec`/`end_sec` + `visual_subject` and set `frames_verified: true` only after inspecting the frames. Blind MCU trailer timestamp slicing is banned. Never insert unnarrated blank/text-only comic pages. Never freeze-hold the last frame through a new closer.

## 3. Generation-time mouth movement (permanent rule)
- **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.** (Gabriel, Dec 18, 2026, after the Sinister video's post-hoc lip sync made the mouth look funky.)
- Station 2 (Visuals & Animation) **owns** native mouth movement. Unmasked speaking characters get their mouth/chin movement **animated during visuals/video generation**, timed to the line they speak in the final language of the video (English, or Spanish for Multiverso dubs).
- Generate each speaking shot with the speaker's line in mind (audio-driven generation, or a prompt that has the character speaking that line). Mouth or chin movement must be **clearly visible at phone size**, match the words, and be neither too subtle nor jittery.
- Silent characters keep their mouths closed while others talk.
- Never hand a shot to a post-processing lip-sync tool (e.g. the vendored `lipsync` API) to add or fix mouth movement afterwards. If a shot's mouth movement is wrong, **regenerate the shot** in Station 2.
- **Masked characters (Doctor Doom, Doombots):** keep a **completely still metallic mask** (no moving jaw, no jaw plate, no mouth shapes, no cracks). Speech is shown with a **voice-driven eye glow** on the spoken words, timed by Station 3.
- In the handoff, note per shot: speaker, masked vs unmasked, the line, and that native mouth movement was generated (or N/A).

## 4. Custom thumbnail (required for every Short)
- Vertical custom thumbnail, readable at phone size: 1-2 characters, clear faces/masks, high contrast, 2-4 words max.
- Desktop-safe Shorts thumbnails: keep every title word, badge, and key face inside the center vertical zone, with at least **18%** margin from both the top and bottom of the 9:16 frame. Model: Red Hulk vs Doctor Doom's centered layout.
- Characters must be on-model. No spoiler of the twist.
- Export and check it at small size before handoff.
- Blend Marvel cartoon/animated clips on Multiverse What Ifs, including X-Men: The Animated Series ('92) and X-Men '97 where they fit, especially Sinister Origin Story and X-Men / Age of Apocalypse storylines. Comics Lane Truth stays 100% real comic panels.

## 5. Handoff to Station 3
Pass the shot list with clip paths, the character registry, and the thumbnail. Flag masked vs unmasked speakers per shot.
