# Santa Doom (Christmas parody trailer)

The first video built with [genvideo](../../docs/GENVIDEO.md). Plan from Gabriel, Dec 26, 2026: three Nano Banana edits of film frames, then four Kling 3.0 clips at 1080p, single shot, each starting from its edited still.

| Shot | Still | Clip |
|---|---|---|
| a-reed | Scene 1, bars removed and extended up to show his whole head, crooked red Santa hat, light snow | 6 s, audio: "Victor... it's December 26th. Where are my presents?" |
| b-thor | New scene 2 from Grok: giant candy cane for the weapon, Santa hats on both, falling snow | 8 s, audio: "He took my axe and left me with this. Fine. I'll make it work." Then the swing. |
| c-doom | Same still as b-thor | 4 s, audio: blocks it with one hand. "Naughty." |
| d-sentinels | Scene 3: Santa hat over the hood, coloured lights on the robots, falling snow, snow on the ground | 8 s, silent. Voice-over in the edit: "You have all been naughty. Now kneel, and hail Santa Doom." |

**Estimate (list prices, Dec 26, 2026):** stills $0.21 now, clips $3.92 after Gabriel approves the stills, **$4.13 in all**, before any re-rolls.

## Before a live run

1. Gabriel says yes to the cost, and to buying the credits: a Gemini prepaid balance (about $5 at least) and a Kling resource pack.
2. The keys are stored in the Keychain ([Store the keys](../../docs/GENVIDEO.md#store-the-keys)).
3. The three frames are on the Mac, outside this repo, named `scene-1.png`, `scene-2.png`, `scene-3.png`, for example in `~/Movies/content-studio/inputs/santa-doom/`. If they arrive as `.jpg`, rename the `file` entries in `shotlist.json` to match.

Then:

```bash
F=~/Movies/content-studio/inputs/santa-doom
python3 scripts/genvideo.py estimate productions/santa-doom/shotlist.json --inputs "$F"
python3 scripts/genvideo.py run productions/santa-doom/shotlist.json --live --inputs "$F" --approve-usd 0.21
# Gabriel approves the stills, then:
python3 scripts/genvideo.py approve productions/santa-doom/shotlist.json --stills a-reed,b-thor,d-sentinels --by "Gabriel, in chat"
python3 scripts/genvideo.py run productions/santa-doom/shotlist.json --live --inputs "$F" --approve-usd 3.92
```

## Choices made here (inferred, change if wrong)

- **Channel:** Multiverse What Ifs, where Doom gets the final word.
- **Clip C starts from the b-thor still**, because the plan has no separate still for it. If the cut from B to C jumps, Grok can grab clip B's last frame as `c-doom.png` and the still becomes `{"file": "c-doom.png"}`, at no cost. Gabriel approves that frame like any other.
- **Voices** are described as invented voices (tired and dry, booming, cold and deep). Kling adds a line saying they must not imitate a real actor.
- **Prompts name no actors or characters.** They describe people by how they look, which also lowers the chance of a model refusing the frame.
