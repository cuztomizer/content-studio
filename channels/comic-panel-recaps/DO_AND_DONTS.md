# Comics Lane Truth — Do's and Don'ts

Part of the [Comics Lane Truth rules](RULES.md).

## Always do

- Use only real comic panels and follow issue order.
- Keep the comic's own lettering and preserve full faces.
- Use one narrator over sweeping orchestral YouTube Audio Library music.
- Use only this channel's pipeline, style files and references.
- Match any character or replacement voice to the visible performance.

## Never do

- Don't use MCU movie clips, trailers, cartoons or animated clips.
- Don't use AI-generated comic art, panels from `read.marvel.com`, or anything drawn onto the comic art.
- Don't add bars, blurred borders, full pages, title cards, logos or watermarks.
- Don't add sound effects, character voices, Doom's closer, outros or end cards.
- Don't tell What-If alternate timelines or skip ahead in issue order.
- Don't borrow another channel's style elements.
- Don't use corner counters, text pills or tags; they belong only to Nuvo Cuts.
- Don't use generated still images, including slideshows or zooms and pans over generated stills.
- Don't add or fix lip sync in post-processing; regenerate a bad shot.
- Don't commit copyrighted media to this public repo.
- Don't use Pixabay or code-generated music.
- Don't slow Brian down or change his pitch.

## Voice behavior

- Narrator: `en-US-BrianMultilingualNeural`, default rate `+0%` (allowed `-3%` to `+5%`), **no pitch change**, tight pauses (<= 0.12 s between lines; longer only on deliberate beats). Upbeat explainer delivery. Locked by [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md); print voice, rate and pitch before rendering and stop on any drift.
- One third-person narrator. [LANE.md](LANE.md) records a dramatic delivery at 190–230 words per minute; the Dec 29 voice lock governs if the two conflict. Never slow or deepen Brian to add drama. Check every proper name by ear.
- No host and no character voices. Doctor Doom never speaks here.
- Sweeping orchestral music from the **YouTube Audio Library only**. **Zero sound effects.**
- No silence of 0.3 seconds or more in the final mix (test at -30 dB).

## Captions

- Shorts: one line at 50% of frame height, 1–3 words, heavy slanted comic capitals in one licensed font (cap height about 55 px), white with a soft dark shadow; the spoken word turns yellow. At least 90 px left and right margins; clear of faces and the Shorts UI.
- Later Shorts used a different style; see Open items in [RULES.md](RULES.md).
- Long-form: no burned-in captions; upload a matching `.srt`.

## Clip and visual treatment

- **3.5–4.5 panel changes per 10 seconds**; no panel held longer than about 4 seconds.
- Every panel moves: mostly pans, rarely zooms. Hard cuts by default. About 8 words per panel.

See [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and the sourcing and edit steps in [CREATION_GUIDE.md](CREATION_GUIDE.md).

## Calls to action

Zero Subscribe CTA and no Doctor Doom closer. The one-time exception for the Dec 29, 2026 Multiverse What Ifs "Doom Blamed the Wrong Person" Short does not apply here.

## Thumbnails

- Custom vertical thumbnail from real comic art: 1–2 on-model characters, clear faces or masks, high contrast, at most 2–4 words, no spoiler.
- Keep every title word, badge and key face at least 18% from the top and bottom. Check at phone size.

## Titles and descriptions

- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.
- Draft 3 titles: one named character, present-tense verb, the event. Summary titles: "What is X?", "Who is X?", or "How does X end?". No emoji; don't spoil how the event happens.
