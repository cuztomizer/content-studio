# Narrator voice lock (all English clip channels)

Added Dec 29, 2026 after Gabriel rejected the MWI "Doom Blamed the Wrong Person" v3 cut: the build slowed Brian
to `rate=-18%` and lowered his pitch `-12Hz`, which made him sound "messed up in the head" and far too slow.

## The locked narrator

| Setting | Value |
|---|---|
| Voice | `en-US-BrianMultilingualNeural` (edge-tts) |
| Rate | `+0%` (default speed). Allowed range: `-3%` to `+5%` only. |
| Pitch | none. Never pass `pitch=`, never pitch-shift in post (no rubberband/asetrate on narration). |
| Pauses | tight, <= 0.12 s between lines; longer holds only on deliberate beats (a reveal card, the closer). Never > 1.0 s of dead air under narration. |
| Energy | the upbeat explainer delivery of the last ~10 MWI / CLT clips (e.g. `whatif/short_phoenix_cyclops_killed_doom_v2/scripts/tts.py`, `comicslanetruth/longform/secret-wars-2015-issue06/scripts/tts.py`). |
| Post chain | light EQ/compression only; final mix -14 LUFS, true peak <= -1 dBTP. |

Character voices (Doom, Thor, etc.) are separate and live in each channel's `LANE.md`; this lock covers only the narrator.

## Hard pre-render gate

Before any render, the build must print the narrator `voice`, `rate` and `pitch` it will use and compare them with this file.
If the voice differs, the rate is outside `-3%..+5%`, any pitch change is present, or any narration gap exceeds 1.0 s,
**stop and flag the diff to the Content Creation Lead before rendering**. "Making it sound more dramatic" is not a reason to slow
or deepen Brian; drama comes from the music, the cut and the script.

## QA

After render, compare the narrator's words-per-minute with the reference clips. If it is more than 10% slower, the cut fails QA.
