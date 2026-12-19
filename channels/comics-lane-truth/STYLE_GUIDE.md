# Comics Lane Truth Style Guide

## Feel and identity
One complete comic-book story per Short, told fast by one narrator over the comic's own panels. No host, no recurring character of ours, no closer line. The story is the star.

## Ending
- Every Short ends cleanly on the **final story beat or twist**.
- **No CTA and no Doom closer**, so the Short loops naturally.
- Forbidden phrases include `face my displeasure`, `Subscribe... or face my displeasure`, and `enfrenta mi ira`.

## Tone boundaries
- Family-friendly by default: **no swearing**; skip gory panels.
- Third-person narration only. No quoted character dialogue.

## Visual standards
- **1080x1920, 30 fps**, vertical.
- Caption margins: **left 90 / right 90**.
- Widescreen source clips use **full-width blurred background** framing, never an over-zoomed 16:9 crop.
- Comic-panel crops stay sharp and readable at phone size.
- **Strong custom vertical thumbnail** for every Short.

## Audio standards
- One narrator: `en-US-BrianMultilingualNeural`.
- Music, when used, comes **only from the YouTube Audio Library**.
- Final mix at **-14 LUFS**, true peak <= -1 dBTP.
- Mandatory audible-audio QA pass.
- Stop on the last story word. No call to action, outro, end card, or Doom closer.

## Do's
- Keep the locked rules in [channel.json](channel.json).
- Run `scripts/preflight_check.py` before sending a Short for approval.

## Don'ts
- Don't add a CTA, outro, closer line, or Doctor Doom's Multiverse slogan.
- Don't let a character share the narrator voice if a second speaker is ever used.
- Don't publish without Gabriel's approval.
