---
title: marvelxdc01 Mysterium Reel
tags: [comics-lane-truth, eval-002, mysterium, framing, captions, ken-burns, op-upgrade]
---

# @marvelxdc01 Mysterium Reel

Reference breakdown for Comics Lane Truth format work and [`EVAL-002`](../../docs/evals.json). Public source only. No page images live in this repo.

Wiki home: [`wiki/index.md`](../index.md).

## Source snapshot

| Field | Public value |
|---|---|
| Channel | `@marvelxdc01` (Marvel X Dc) |
| Title / caption | Iron man made his greatest suit ever |
| URL | https://www.instagram.com/reel/DeSDMQRPRkC/ |
| Platform | Instagram Reel |
| Duration | 94.2 s |
| Frame | 1080×1920, 60 fps |
| Posted | 2026-10-09 |
| Snapshot date | 2026-12-24 |
| Views | Instagram did not expose a public view count on the signed-out pull |
| Comments | 55 public comments on the snapshot pull |

Canon subject on the reference: Tony Stark / Iron Man, Emma Frost, Mysterium metal, Mark 72 armor, with power-test beats against Spider-Man, Captain Marvel, and Doctor Strange. Comics Lane Truth keeps the **OP Upgrade** shape and uses its own straight-canon issue, not a shot-for-shot remake.

## Shot pacing

Measured on the public file with a 0.25 scene-cut threshold:

- About **55 hard cuts** across 94.2 s.
- Median hold **1.75 s**. Mean hold **1.68 s**.
- Most holds sit between **1.3 s and 2.5 s**. A few story beats hold to about **3.0–3.8 s**.
- Cuts are hard. No crossfades.

Studio adaptation for `EVAL-002`: lock **strict 1-to-1 beat-to-panel cuts every 1.5–2.5 s**. One spoken beat maps to one panel. No panel is reused to cover a second spoken beat.

## Framing

What the reference actually does:

- Full-bleed 9:16. **0 black bars. 0 blur fills.**
- Most shots are a **tight crop of one panel**, often cutting the left and right edges of a wide panel so the face or action fills the vertical frame.
- Some shots stack **two panels** from the same page so the 9:16 frame stays full.
- Captions and the comic's own balloons share the frame. Nothing is drawn onto the art except the burned-in word captions.

Studio standard, Gabriel's **Dec 23, 2026** vertical 9:16 framing directive:

- Scale the source page so the **full page width** fits the 1080 px Shorts width. **No horizontal cropping.**
- Center the active moment-in-time panel vertically in the middle of the frame.
- Surrounding panels from the same page fill the top and bottom naturally.
- Do not fill leftover space with blur, black bars, or a stretched crop.
- Keep faces intact. Do not over-zoom a head out of frame.
- Ban raw un-centered or un-synced full-page dumps.

This is the approved studio standard for 9:16 comic Shorts. It replaces the legacy horizontal-crop rule. `EVAL-002` holds this framing constant and tests pacing, motion, captions, and the OP Upgrade story arc.

## Motion

The reference keeps the frame alive with panel-to-panel cuts. Studio `EVAL-002` adds:

- Continuous **Ken Burns** pan/zoom on every panel. No static hold.
- **Impact camera shakes** on heavy hits only. Light dialogue beats stay on the Ken Burns move.

## Caption style

Observed on the reference:

- Usually **one word**, sometimes two.
- White, heavy, with a dark outline.
- Horizontally centered.
- Sitting in the **center third** of the 9:16 frame, often near the vertical midline.
- Mix of ALL CAPS (`MYSTERIUM`, `CLAWS`) and title case (`Impossible`, `POWERFUL`).
- Captions pop in with the cut. They track the spoken or story word, not a full sentence.

Studio adaptation for `EVAL-002`:

- **1–2 word ALL-CAPS pop-in captions**.
- Center third only.
- One caption group per beat, synced to the 1-to-1 panel cut.

Locked channel captions (1–3 words, yellow karaoke highlight, 50% height) stay in the Style Guide until an eval verdict says adopt.

## Audio and SFX cues

Public mix on the snapshot pull:

- Instagram label: **Original audio**.
- Integrated loudness about **-14.3 LUFS**, true peak about **-0.6 dBTP**.
- Loudness range about **1.2 LU**: a continuous, compressed bed with no silent gaps.
- Stereo AAC. The bed runs under the whole 94 s.

The compressed mix does not isolate every hit. Treat impact SFX as a **controlled variable**, not as a copied reference fact.

`EVAL-002` audio lock:

- **Driving orchestral bed** from the YouTube Audio Library, matching Comics Lane Truth's current Style Guide.
- **Impact SFX stay off** on this pilot. The dry orchestral baseline is music with zero SFX.
- A later isolated test can add impact SFX against that same orchestral bed.
- `EVAL-001` used dry narration with zero music and zero SFX. `EVAL-002` does not copy that dry audio.

## Story-arc blueprint

Reference shape, compressed:

1. **0.0 s high-curiosity premise.** Opens on a personal beat (Tony and Emma), then names the MacGuffin: Mysterium.
2. **Armor / metal setup.** The suit is unfinished, expensive, and dangerous.
3. **Rapid power-test montage.** Other heroes hit the problem: Spider-Man, Captain Marvel, Doctor Strange, plus a heavy attacker.
4. **Twist / threat.** The old answers fail. Tony is exposed.
5. **Payoff reveal.** Mark 72 / Mysterium armor lands as the last picture, with the word `MYSTERIUM` on screen.

`EVAL-002` blueprint for Comics Lane Truth:

1. Weird / high-curiosity **0.0 s premise**.
2. Rapid **3-hero power test montage**.
3. **Twist / threat**.
4. **Payoff armor / power reveal**.

Rules that stay locked:

- Straight Marvel comic canon.
- Real panels from `marvelcomicsapp.com`.
- **$0 AI video cost**.
- Story-specific closer. No Subscribe CTA.
- 60–90 s. The 94 s reference is the pacing model, not the target runtime.

## How studio bots should use this page

1. Read this page before scripting or framing an `EVAL-002` Short.
2. Keep `EVAL-002` variables isolated. Do not also change SFX, narrator, or channel on the same Short.
3. Retrieve related chunks with:

```bash
python3 scripts/wiki_rag.py query "mysterium framing eval" --top-k 5 --json
```

4. Locked docs win if they disagree with this reference: [`channels/comic-panel-recaps/STYLE_GUIDE.md`](../../channels/comic-panel-recaps/STYLE_GUIDE.md), [`docs/tests-and-evals.md`](../../docs/tests-and-evals.md).
