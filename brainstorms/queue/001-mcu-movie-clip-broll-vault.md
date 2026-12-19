# Brainstorm 001: Indexed MCU Movie-Clip & B-Roll Vault

- **Status:** open
- **Date:** 2026-12-19
- **Requested by:** Studio Owner / Content Creation Lead
- **Target Channels:** Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, Crossover Clash, Comics Lane Truth

## Problem Statement

Relying mostly on 2-minute movie trailers bottlenecks both visual variety and production speed for our Shorts. Each Short currently spends 20–40 minutes hunting, downloading, inspecting, and cropping clips from scratch. We want a scalable, reusable, fair-use-compliant library of **actual movie and series scenes** stored in OneDrive and indexed so any channel bot can retrieve verified 9:16-ready shots in seconds.

## Constraints

- **Storage:** Raw video assets and B-roll live in OneDrive (never committed to GitHub).
- **Compliance:** Strictly transformative commentary / What-If / lore Shorts under fair use. No piracy, no full-movie re-uploads, no watermarked clips, and Content ID-safe cut lengths with original movie audio stripped.
- **Format:** Final Shorts are 100% full-bleed `1080x1920`, `30 fps` (zero letterboxing, zero blurred pillar/letterbox bars).
- **Budget:** Prefer zero-cost / local-first tooling (ffmpeg, PySceneDetect, local vision/embedding models, Qdrant/Mongo).

## Areas for Local LLMs to Brainstorm

1. **Sourcing Actual Movie Scenes (Beyond Main Trailers)**
   - Best clean sources for 1080p/4K actual movie scenes (official/licensed YouTube scene channels, TV spots, international trailers, IMAX promos, featurettes).
   - Cleanest workflow for a personal "drop folder" in OneDrive where the owner can drop 10–15 second silent B-roll captures from digitally owned movies/Blu-rays.
2. **OneDrive Folder Taxonomy & Naming Schema**
   - Best folder hierarchy by universe, character, movie, and emotional/action beat (e.g., `Marvel/Thor/`, `Marvel/Loki/`, `Marvel/Doctor_Doom/`, `Marvel/Hulk/`, `Marvel/Battleworld/`).
   - Lightweight manifest/index JSON format that stays synced between OneDrive and this repo (`docs/` or local DB).
3. **Automated Shot-Indexing & Semantic Retrieval**
   - Using `PySceneDetect` + `ffmpeg` + local vision-language models (or CLIP/SigLIP embeddings in Qdrant + metadata in Mongo) to auto-split scenes into 2–6s atomic shots, generate contact sheets, and tag them by character, action, lighting, camera framing, and crop anchor.
   - Example query a channel bot should be able to run: `"Thor golden lightning closeup"` or `"Doctor Doom stops attack"` → returns exact file path, timestamps, and 9:16 crop center.
4. **Auto-Framing for Full-Bleed 9:16 Vertical Video**
   - Best automated way to compute safe 9:16 horizontal crop centers (`crop_x`) on 2.39:1 widescreen MCU footage without chopping off faces or key action.
5. **Content ID & Fair-Use Safety Guardrails**
   - Recommended max continuous shot duration, visual pacing cadence, and hybrid interleaving patterns (MCU movie scenes + real scanned comic panels + custom AI transition shots) to keep retention high and Content ID risk near zero.

## Desired Response Format

Write your brainstorm to `brainstorms/responses/001-mcu-movie-clip-broll-vault-<your-model-or-agent>.md` via PR, covering:
- Top 3 recommended approaches ranked by speed-to-value
- Proposed OneDrive folder tree + JSON metadata schema
- Concrete local-first indexing pipeline (tools, commands, hardware notes)
- Risks, edge cases, and a Week-1 MVP plan starting with **Thor, Loki, Doctor Doom, and Hulk**.
