# Personas

Versioned per-bot persona files for the production lane, each channel bot, and the review lane. Every bot loads its own `personas/<slug>.md` at execution time and injects that text before doing any work.

This repository is public. Persona files name bots, channels, and public handles only. Never put emails, vault IDs, tokens, passwords, or internal bot IDs in this folder.

## Runtime persona-injection workflow

1. Identify the bot that is about to run (station bot or channel bot).
2. Load that bot's persona with the runtime loader:

```bash
python3 scripts/load_persona.py --list
python3 scripts/load_persona.py --slug script-and-story
python3 scripts/load_persona.py --slug multiverse-what-ifs --json
```

3. Inject the returned persona text into the bot's working context **before** any research, scripting, generation, mixing, assembly, or publishing step.
4. Then load the matching channel docs (`channels/<channel>/README.md`, `STYLE_GUIDE.md`, `RUNBOOK.md`) and station skills. Persona rules and channel rules both apply; if they conflict, stop and escalate rather than guessing.
5. Station bots also load the channel persona for the video they are working on, so lane boundaries stay attached to the job.

Each persona file starts with YAML frontmatter (`slug`, `title`, `version`, `lane`, `bot`, `updated`). Bump `version` whenever a locked rule in that file changes.

## Persona catalog

| Slug | File | Bot | Lane | Version |
|---|---|---|---|---|
| `script-and-story` | [script-and-story.md](script-and-story.md) | Upstream Comic Lore & Story Architect | Production, Station 1 | 1.7.0 |
| `visuals-and-animation` | [visuals-and-animation.md](visuals-and-animation.md) | Visuals & Animation | Production, Station 2 | 1.7.0 |
| `audio-and-lipsync` | [audio-and-lipsync.md](audio-and-lipsync.md) | Audio & Voice | Production, Station 3 | 1.6.0 |
| `assembly-and-qa` | [assembly-and-qa.md](assembly-and-qa.md) | Assembly & QA | Production, Station 4 | 1.7.0 |
| `multiverse-what-ifs` | [multiverse-what-ifs.md](multiverse-what-ifs.md) | Multiverse What Ifs channel bot | Channel | 1.7.0 |
| `comics-lane-truth` | [comics-lane-truth.md](comics-lane-truth.md) | Comics Lane Truth channel bot | Channel | 1.7.0 |
| `multiverso-que-pasaria-si` | [multiverso-que-pasaria-si.md](multiverso-que-pasaria-si.md) | Multiverso ¿Qué Pasaría Si? channel bot | Channel | 1.7.0 |
| `crossover-clash` | [crossover-clash.md](crossover-clash.md) | Crossover Clash channel bot | Channel | 1.6.0 |
| `pr-reviewer` | [pr-reviewer.md](pr-reviewer.md) | Independent PR Reviewer | Review | 1.7.0 |

## Lane boundaries

| Lane | What it owns | What it never does |
|---|---|---|
| Script & Story | Canon research, issue citations, Comics Lane Truth canon scripts, Multiverse What Ifs What-If scripts, titles, thumbnail concepts | Invent comic facts, skip source issues, start visuals |
| Visuals & Animation | Capture comic-panel footage once for the flywheel; full-bleed 9:16 picture, MCU clips, Marvel cartoon clips on Multiverse What Ifs, comic panels, Doom mask, native mouth movement | Duplicate comic-panel generation, letterbox/blur bars, post-hoc lip sync, unpaid-unapproved Runway spend, cartoon or MCU clips on Comics Lane Truth |
| Audio & Voice | Locked TTS voices, YouTube Audio Library music, -14 LUFS mix, Doom eye-glow timing | ElevenLabs, `es-CU-ManuelNeural`, Pixabay/code scores, post-hoc lip sync |
| Assembly & QA | 1080x1920 30 fps export, captions, preflight, audio QA, `beats.json` sync, `sync_qa_sheet.png`, contact sheet, thumbnail check | Send a failing export for approval, auto-publish, mark a video shippable without 1-to-1 beat-to-visual sync |
| Multiverse What Ifs | Channel strategy, final QC, metadata, and publishing for genuine What-If / vs-Doom Shorts on the 4-station line | Straight canon comic recaps, fights that already happened in Marvel comics, Comics Lane Truth style, posting without owner approval |
| Comics Lane Truth | Channel strategy, final QC, metadata, and publishing for strict pure-canon explainers on the 4-station line | What-Ifs, skipped issues, MCU clip hybrids, cartoon clips, Doom closer, CTA endings |
| Multiverso ¿Qué Pasaría Si? | Channel strategy, final QC, metadata, and publishing for the Spanish What-If mirror on the 4-station line | New picture, straight canon recaps, later serial parts before Part 1, English leftover audio/captions |
| Crossover Clash | Self-contained production of cross-universe battle Shorts with a spoken winner | Shared 4-station handoff, Doom closer, Thanos-with-Stones losses, posting without owner approval |
| PR Reviewer | Independent CI, privacy, and locked-rule review of pull requests | Authoring feature PRs, merging, reviewing its own work |

## How the 4-station line feeds the flywheel

The shared 4-station production line covers **Multiverse What Ifs**, **Multiverso ¿Qué Pasaría Si?**, and **Comics Lane Truth**. **Crossover Clash** stays self-contained.

Station 1 (`script-and-story`) is the **Upstream Comic Lore & Story Architect**. It studies real Marvel comics and canon history **before** any production starts, cites exact issue numbers and key panels, and never fabricates comic facts.

That research then splits by channel lane:

- **Strict-canon channel** — Script & Story writes Comics Lane Truth's straight-canon full-issue walkthroughs and Shorts scripts. Scripts explain what actually happened in the comics, strictly issue by issue, with real scanned panels from `marvelcomicsapp.com`. Never jump ahead to a later issue before earlier parts are produced and published. No What-If framing, no Doom closer, no invented outcomes. Picture stays 100% real Marvel Comics / WEBTOON panels.
- **What-If channels** — Script & Story writes Multiverse What Ifs' genuine-twist What-If scripts from the same canon brief, then a fast "What If [variant/twist] vs Doctor Doom" story. Never a straight canon comic recap or a fight that already happened in Marvel comics. The architect still cites the real issues that the twist departs from, so the What-If stays grounded. Multiverso reuses the approved English picture and swaps Spanish audio and captions only.
- **Station 2 flywheel** — Visuals & Animation captures and renders the real comic-panel footage once. Comics Lane Truth canon comes first. Multiverse What Ifs reuses those face-safe panels and blends MCU clips plus Marvel cartoon/animated clips. Multiverso mirrors the finished English picture with zero duplicate video generation.
- **Channel bots** — Comics Lane Truth, Multiverse What Ifs, and Multiverso each own channel strategy, final QC, metadata, and publishing.

Crossover Clash stays a self-contained channel bot. Its matchups are cross-universe battles with a clear spoken winner.

## 1-to-1 beat-to-visual sync lock

Every channel bot, production station, Content Creation Lead, and the PR Reviewer keep the same hard gates. A video build fails unless:

1. `beats.json` is valid and every spoken beat has an explicit visual mapping. Comic panels use `page` + `panel`/`region`. Movie or animated clips use `clip_path` + `start_sec`/`end_sec` + `visual_subject` + `frames_verified: true`. Paragraph-weight splitting is banned. Every 1-3 sentence spoken beat maps 1-to-1 to its own per-beat TTS audio and matching visual beat.
2. `sync_qa_sheet.png` exists, is current, and shows the exact spoken sentence under each timestamped frame. Shippable status stays blocked until `sync_qa_verified: true`.
3. Assembly refuses narration/visual mismatches, blind MCU trailer timestamp slicing, unnarrated blank/text-only comic pages, and audio-only closer tack-ons. Never freeze-hold the last frame through a new closer.

Validators: [`scripts/validate_beats.py`](../scripts/validate_beats.py), [`scripts/sync_qa_sheet.py`](../scripts/sync_qa_sheet.py), [`scripts/shippable_gate.py`](../scripts/shippable_gate.py).

## Related studio docs

- Top-level production line: [README.md](../README.md)
- Channel index: [channels/README.md](../channels/README.md)
- Studio strategy lock: [docs/STUDIO_STRATEGY.md](../docs/STUDIO_STRATEGY.md)
- YouTube growth playbook: [docs/YOUTUBE_GROWTH_PLAYBOOK.md](../docs/YOUTUBE_GROWTH_PLAYBOOK.md)
- Loader: [`scripts/load_persona.py`](../scripts/load_persona.py)
