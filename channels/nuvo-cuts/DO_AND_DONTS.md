# Nuvo Cuts — Do's and Don'ts

Part of the [Nuvo Cuts rules](RULES.md).

## Always do

- Make comedic educational explainers about comic lore.
- Draw Hulk as the regular green Hulk.
- Size every text box from its measured text and fail the render on overflow or overlap.
- Include the fan-fiction / not-affiliated disclaimer in every description.
- Use only this channel's pipeline, style files and references.
- Match any character or replacement voice to the visible performance.

## Never do

- Don't use movie clips, trailer cuts, real comic-panel recaps or ambience scenes as this channel's visuals.
- Don't hardcode pill or label widths.
- Don't let limbs, props or characters clip at the frame edge.
- Don't return to the previous clipping or AI story format unless Gabriel asks.
- Don't borrow another channel's style elements.
- Don't use generated still images, including slideshows or zooms and pans over generated stills.
- Don't add or fix lip sync in post-processing; regenerate a bad shot.
- Don't commit copyrighted media to this public repo.
- Don't use Pixabay or code-generated music.

## Voice behavior

- Chibi voices used by the Dec 27, 2026 Shorts: narrator `en-US-AndrewMultilingualNeural`, rate +10%; Hulk and Doctor Doom `en-US-ChristopherNeural`, lowered (Hulk: rate -10%, pitch -30Hz); Tony Stark: Guy voice, raised.
- Locking this voice map remains unresolved; see Open items. `channel.json` still lists older voices.
- If Brian (`en-US-BrianMultilingualNeural`) narrates, apply [docs/NARRATOR_VOICE_LOCK.md](../../docs/NARRATOR_VOICE_LOCK.md): rate `+0%` (allowed `-3%` to `+5%`), no pitch change, tight pauses.
- Distinct character voices; the narrator never reads character dialogue. Every voice must match the visible performance and emotion.
- YouTube Audio Library music only. Animate mouths natively; no post-hoc lip sync.

## Captions

- Preferred Short: uppercase Archivo Black captions, up to 3 words, starting at 108 px and shrinking to fit 900 px; thick dark outline and drop shadow; white with colored keywords; small pop-in; centered at y=1470.
- At least 90 px left and right margins; clear of faces and the Shorts UI.
- Size every pill, counter and tag from measured text bounds: at least 24 px horizontal and 12 px vertical padding per side, maximum pill width 980 px on a 1080 px frame.

## Clip and visual treatment

- No numeric cut rate is locked for this channel. Match the lively pacing of the preferred reference, [How Hulk's Pants Never Rip!](https://youtube.com/shorts/KVH8RH8PPH8): change poses, props, diagrams or counters as each joke or fact lands.
- Locked numeric pacing and runtime targets: **TODO: confirm with Gabriel**.

See [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md) and the sourcing and edit steps in [CREATION_GUIDE.md](CREATION_GUIDE.md).

## Calls to action

No fixed CTA is documented for this channel. Do not carry over Doctor Doom's Multiverse closer or any Subscribe line from another channel.

## Thumbnails

- Custom vertical 1080x1920 thumbnail using this channel's flat 2D chibi characters.
- Keep every title word, badge and key face at least 18% from the top and bottom. Make text readable at phone size and don't reveal the payoff.

## Titles and descriptions

- Titles: <= 40 characters, no hashtags, for Shorts and long-form. Put 3 to 5 niche-relevant hashtags at the bottom of the description.

## Mandatory disclaimer

Every description and the channel About section: `Unofficial fan-made animated comedy Short. Not affiliated with or endorsed by Marvel or Disney.`
