# Multiverse What Ifs — Reference Manifest

Examples that define this channel's sound and structure. Review them before every build. Rules: [../RULES.md](../RULES.md).

**Text only:** this is a public repo. Store video, images, trailer stills and comic pages in OneDrive or on the box, and record only links and paths here. Current rules override anything outdated in an older example.

| Reference | Published | Box source build | What it defines |
|---|---|---|---|
| [What If Phoenix Cyclops Killed Doom?!](https://youtube.com/shorts/EgzfUnHHRzQ) | Dec 26, 2026 | `/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/final.mp4` | Brian's approved sound; one simple premise and one story thread |
| [Cosmic Fusion: How a TINY Math Error DESTROYS Doctor Doom](https://youtube.com/shorts/XykoRZXvSE4) | External Short | `/workspace/clipper/doomsday_src/XykoRZXvSE4.mp4` | **Explainer structure only**, from another creator: hook on the key visual, quick explainer beats, comparison card at the reveal, character closer, loop back to the hook. Not a voice reference |
| [First Thor roommate Short](https://youtube.com/shorts/nLPOYHD0g78) | Channel style history | — | Original lean Thor design only |

Do not use `/workspace/clipper/multiverse/short_doom_blamed_wrong_person/`; Gabriel rejected that build.

## Voice scripts

| Script | Settings |
|---|---|
| `/workspace/clipper/whatif/short_phoenix_cyclops_killed_doom_v2/scripts/tts.py` | **Use this one.** Brian `en-US-BrianMultilingualNeural`, default `+0%`, no pitch argument. Doom (character only) `en-US-ChristopherNeural`, `-6%`, `-4Hz`, plus Doom's metallic filter |
| `/workspace/clipper/whatif/maestro_vs_doom/vo.py` | Older script: Brian at `+10%`, outside the current lock. Do not copy its narrator settings |

## OneDrive

- Movie and trailer clips: `Content Studio/MCU Clip Vault/` (with `manifest.json`) and `Content Studio/B-Roll/`.
- Channel folder: `Content Studio/Channels/Multiverse What Ifs/` (empty as of Dec 29, 2026). Store finished reference copies here.
- Doomsday parody stills: `doomsday-parody-stills/`. Parody assets only; not the default for story Shorts.

## Maintaining this manifest

Add a new example only after Gabriel approves it. Record the published URL, the box and OneDrive locations, and the exact voice script and settings. Don't record private analytics.
