# Multiverse What Ifs — Do's and Don'ts

Part of the [Multiverse What Ifs rules](RULES.md).

## Always do

- Weave real comic book lore (origins, first appearances, issue citations, accurate connections) into every story alongside the movie footage.
- Mix real movie/trailer clips with real comic panels at 7–11 cuts per 10 seconds.
- Keep Brian at normal speed and natural pitch, with upbeat energy and some comedy.
- Keep Doom's metal mask and green hood intact; the mask stays completely still and his eyes glow on spoken words.
- Use the original lean Thor; Magneto levitates; characters sharing a scene appear together.
- Read any number or detail shown on screen from the actual footage.
- Use only this channel's pipeline, style files and references.
- Match any character or replacement voice to the visible performance.

## Never do

- Don't make a story from movie clips alone, invent issue numbers, or present fan theories as canon.
- Don't use AI-generated comic art or panels from `read.marvel.com`.
- Don't make a straight canon comic recap.
- Don't start from the rejected build `/workspace/clipper/multiverse/short_doom_blamed_wrong_person/`.
- Don't crack Doom's mask or add a moving jaw to it.
- Don't over-zoom comic panels so heads or faces are cropped.
- Don't copy another creator's narration, captions or branding.
- Don't borrow another channel's style elements.
- Don't use corner counters, text pills or tags; they belong only to Nuvo Cuts.
- Don't use generated still images, including slideshows or zooms and pans over generated stills.
- Don't add or fix lip sync in post-processing; regenerate a bad shot.
- Don't commit copyrighted media to this public repo.
- Don't use Pixabay or code-generated music.
- Don't slow Brian down or change his pitch.

## Voice behavior

- Narrator: `en-US-BrianMultilingualNeural`, default rate `+0%` (allowed `-3%` to `+5%`), **no pitch change**, tight pauses (<= 0.12 s between lines; longer only on deliberate beats). Upbeat explainer delivery. Locked by [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md); print voice, rate and pitch before rendering and stop on any drift.
- Character voices: Doctor Doom and Doombots `en-US-ChristopherNeural`, deep, with a metallic mask filter; Thor `en-US-GuyNeural`; Magneto `en-GB-RyanNeural`; Apocalypse `en-US-DavisNeural`; Hulk `en-US-RogerNeural`; Thanos `en-US-AndrewNeural`.
- Distinct character voices; the narrator never reads character dialogue. When to use a single narrator and when to use character voices: **TODO: confirm with Gabriel**.
- Any replacement voice must match the visible performance, including emotion and volume (a shouting character must sound like they are shouting).
- Music only from the YouTube Audio Library. Strip original audio from source clips. No post-hoc lip sync.

## Captions

- Shorts: plain word-synced text, clear of faces, Doom's mask and the Shorts UI; at least 90 px left and right margins.
- Recent builds: white uppercase chunks of 1–3 words with a black outline and highlighted keywords (yellow; green for Doom). Fonts and positions differ between builds; details in [LANE.md](LANE.md#captions).
- Long-form: no burned-in captions; upload a matching `.srt`.

## Clip and visual treatment

- **7–11 cuts per 10 seconds.** Voice starts a few frames before the picture cut. Bridge scene changes so the video never looks like a slideshow.
- Structure reference for explainers: [Cosmic Fusion, "How a TINY Math Error DESTROYS Doctor Doom"](https://youtube.com/shorts/XykoRZXvSE4).

See [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and the sourcing and edit steps in [CREATION_GUIDE.md](CREATION_GUIDE.md).

## Calls to action

Zero Subscribe CTA, spoken or written, including `"Subscribe... or face my displeasure."` One-time exception only for the Dec 29, 2026 English "Doom Blamed the Wrong Person" Short.

## Thumbnails

- Custom vertical thumbnail from real footage frames or real comic art: 1–2 on-model characters, clear faces or masks, high contrast, at most 2–4 words, no spoiler.
- Keep every title word, badge and key face at least 18% from the top and bottom. Check at phone size.
- Doomsday-spoiler Shorts use the two-line `DOOMSDAY / SPOILER ALERT` badge inside the same safe zone.

## Titles and descriptions

- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.
- Titles are punchy and spoiler-free. Description and comment tease the story without revealing the twist.
