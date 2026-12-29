# Multiverso ¿Qué Pasaría Si? — Reference Manifest

Examples that define this channel's sound and structure. Review them before every build. Rules: [../RULES.md](../RULES.md).

**Text only:** this is a public repo. Store video, images, trailer stills and comic pages in OneDrive or on the box, and record only links and paths here. Current rules override anything outdated in an older example.

| Reference | Published | Box source build | What it defines |
|---|---|---|---|
| [Doom Ve Avengers: Doomsday 🍿](https://youtube.com/shorts/0ORXEo84NmE) | Dec 17, 2026 | `/workspace/es_dub_doomsday/doom_watches_doomsday_es_final.mp4` | Published Spanish mirror |
| [Doom vs el Elfo en el Estante 🎄](https://youtube.com/shorts/LxgsTWnu-uk) | Dec 16, 2026 | `/workspace/es_dub_elf/` | Published Spanish dub; voice settings recorded in `/workspace/clipper/spanish_channel.md` |
| [¿Iron Man Sufrirá Como Thanos?](https://youtube.com/shorts/doG1ZSyC_dU) | Dec 26, 2026 | — | Recent published Spanish Short |
| Superior Iron Man vs Doom (local reference) | Not recorded as published | `/workspace/clipper/spanish/superior_iron_man_es/final.mp4` | Reference dubbing pipeline named by [LANE.md](../LANE.md) |

## Voice scripts

| Script | Settings |
|---|---|
| `/workspace/clipper/spanish/superior_iron_man_es/vo/gen.py` | Default narrator `es-DO-EmilioNeural`, default rate `+25%`, no pitch argument; per-line overrides in `/workspace/clipper/spanish/superior_iron_man_es/vo/lines.json` |
| `/workspace/clipper/spanish_channel.md` | Alternate voice map used by later dubs: narrator `es-US-AlonsoNeural` at `+22%`, Doom `es-CO-GonzaloNeural` at `+4%` / `-2Hz` |

These two voice maps conflict. Use neither as a newly locked default until Gabriel resolves the voice map in [RULES.md](../RULES.md).

## OneDrive

- `Content Studio/Channels/Multiverso Que Pasaria Si/` (empty as of Dec 29, 2026). Store finished reference copies here.

## Maintaining this manifest

Add a new example only after Gabriel approves it. Record the published URL, the box and OneDrive locations, and the exact voice script and settings. Don't record private analytics.
