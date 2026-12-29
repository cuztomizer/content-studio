# Nuvo Cuts — Reference Manifest

Examples that define this channel's sound and structure. Review them before every build. Rules: [../RULES.md](../RULES.md).

**Text only:** this is a public repo. Store video, images, trailer stills and comic pages in OneDrive or on the box, and record only links and paths here. Current rules override anything outdated in an older example.

| Reference | Published | Box source build | What it defines |
|---|---|---|---|
| [How Hulk's Pants Never Rip!](https://youtube.com/shorts/KVH8RH8PPH8) | Dec 27, 2026 | `/workspace/clipper/nuvocuts/short_how_hulk_pants_never_rip/final.mp4`; build `/tmp/nuvo_hulk_pants_chibi/` (temporary) | **Preferred** comedic explainer format, voices and layout. An early review cut had label and diagram errors; don't copy those |
| [Why Nobody Remembers Peter Parker](https://youtube.com/shorts/Jd4ZsY0pmxM) | Dec 29, 2026 | OneDrive copy below | Another published chibi explainer |
| [Why Villains Fear a Quiet Spider-Man](https://youtube.com/shorts/LDEqDmSlBOw) | Dec 26, 2026 | Prototype: `/workspace/clipper/prototypes/chibi_mationman_test/` | Earlier Spider-Man explainer; the prototype is the persistent rig reference |
| [Why Doom Missed One Iron Man!](https://youtube.com/shorts/7q9qWmarHBY) | Dec 27, 2026 | `/workspace/clipper/nuvocuts/short_why_doom_missed_iron_man/final.mp4` | Secondary: pure story skit, less preferred than explainers |

## Voice scripts

| Script | Settings |
|---|---|
| `/tmp/nuvo_hulk_pants_chibi/voice.py` | Narrator `en-US-AndrewMultilingualNeural` +10%, +0Hz; Hulk `en-US-ChristopherNeural` -10%, -30Hz. Temporary folder; preserve a copy before it is deleted |
| `/workspace/clipper/prototypes/chibi_mationman_test/make_voice.py` | Earlier prototype: Andrew +10%, +2Hz |

## OneDrive

- `nuvo-cuts-review/nuvo_peter_memory_final.mp4` and `nuvo-cuts-review/nuvo_peter_memory_metadata.txt`.
- `nuvo-cuts-review/nuvo_doom_mask_chibi_final.mp4` (earlier review copy).

## Maintaining this manifest

Add a new example only after Gabriel approves it. Record the published URL, the box and OneDrive locations, and the exact voice script and settings. Don't record private analytics.
