# Comics Lane Truth — Reference Manifest

Examples that define this channel's sound and structure. Review them before every build. Rules: [../RULES.md](../RULES.md).

**Text only:** this is a public repo. Store video, images, trailer stills and comic pages in OneDrive or on the box, and record only links and paths here. Current rules override anything outdated in an older example.

| Reference | Published | Box source build | What it defines |
|---|---|---|---|
| [SECRET WARS PART 6: The Shield Shatters](https://youtube.com/shorts/MtcTB7ElRPE) | Dec 26, 2026 | Short: `/workspace/clipper/comicslanetruth/series/secret-wars/part06/`. Long-form of the same issue: `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue06/final.mp4` | The linked Short is the published cut of issue #6; the long-form build is the approved Brian voice reference |
| [Welcome to Battleworld (Part 2)](https://youtube.com/shorts/pTj6FBYPHDQ) | Dec 23, 2026 | `/workspace/clipper/comicslanetruth/series/secret-wars/part02/` | Reference Short pipeline and structure |
| [SECRET WARS PART 5: Doom's Secret](https://www.youtube.com/watch?v=s4CuCYlfwNo) | Dec 27, 2026 | `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue05/` | Published long-form issue walkthrough |
| [SECRET WARS PART 7: Battle of Doomstadt](https://youtube.com/shorts/7wt2N_38_JQ) | Dec 27, 2026 | `/workspace/clipper/comicslanetruth/series/secret-wars/part07/` | Recent published Short |

## Voice scripts

| Script | Settings |
|---|---|
| `/workspace/clipper/comicslanetruth/longform/secret-wars-2015-issue06/scripts/tts.py` | **Use this one.** Brian `en-US-BrianMultilingualNeural`, `+5%` (top of the allowed range; default for new builds is `+0%`), no pitch argument, tight pauses |
| `/workspace/clipper/comicslanetruth/series/secret-wars/part02/audio/gen_vo.py` | Older Short script: Brian at `+6%`, outside the current lock. Correct it before reuse |

## OneDrive

- `Content Studio/Comics/`: comic channel storage.
- `comics-lane-truth-review/`: `secret_wars_part08_final.mp4`, its metadata and thumbnail (review copy).

## Maintaining this manifest

Add a new example only after Gabriel approves it. Record the published URL, the box and OneDrive locations, and the exact voice script and settings. Don't record private analytics.
