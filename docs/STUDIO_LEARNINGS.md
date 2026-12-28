# Studio Learnings

Living playbook of channel positioning, verified audience findings, winning reference formats, and postmortems. Studio bots read this file before planning the next upload so the same mistakes do not ship twice.

This file is public-safe. It names channels, handles, public video IDs, public view counts, and production rules only.

Last updated: Dec 25, 2026.

Related:
- Channel index: [`channels/README.md`](../channels/README.md)
- Melodic Sessions profile: [`channels/melodic/`](../channels/melodic/README.md)
- StillWaterAfterDark live and music playbook: [`channels/stillwater-after-dark/LIVE_AND_MUSIC_PLAYBOOK.md`](../channels/stillwater-after-dark/LIVE_AND_MUSIC_PLAYBOOK.md)
- Account isolation: [`ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md)
- Strategy lock: [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md)

---

## 1. Channel portfolio and positioning map

| Channel | Handle | Status (Dec 2026) | Positioning |
|---|---|---|---|
| Multiverse What Ifs | `@MultiverseWhatIfs` | Active | English Marvel What-If Shorts and long-form. Household MCU hook. Doctor Doom stays central. |
| Multiverso ¿Qué Pasaría Si? | `@MultiversoQuePasariaSi` | Active | Spanish mirror of Multiverse What Ifs. Swap VO, captions, and thumbnail only. |
| Comics Lane Truth | `@comicslanetruth` | Active | Straight-canon real comic-panel walkthroughs. Upstream of the flywheel. |
| StillWaterAfterDark | `@StillWaterAfterDark` | Active (Launching) | Fireplace, snowfall, rain, and tranquil sleep ambience. Isolated on Studio Account B. |
| Melodic Sessions | `@melodic-session` | Active (Launching) | Pure instrumental playlists: Classical Piano & Deep Focus, Late-Night Jazz / Café Lounge, Seasonal Classics. Warm study / piano keys / brass lamp. Zero rain or fireplace beds. No Shorts. 1-hour and 3:00:00–3:20:00 sessions. Channel ID `UC33k1iLxb9SgtxaCc4vufpg`. Renamed Dec 25, 2026 from Melodic / `@melodic950`. |
| Crossover Clash | `@CrossoverClashes` | Halted (Dec 23, 2026 — format overhaul pending) | Cross-universe battle Shorts. Do not resume the old format without a new lock. |
| Nuvo Cuts | `@Nuvocuts` | On hold | Clips and original story series. |
| History After Dark with Scarlett | `@scarlettafterdk` | Paused | History storytelling. Conserving credits. |
| Flipped Classics | `@FlippedClassics` | Terminated | Genre flips of classic songs. Terminated for Terms of Service violations. Do not revive this format on studio or personal Google accounts. |

Keep Melodic Sessions and StillWaterAfterDark visually separate. Fireplace + snow + cabin jazz is StillWaterAfterDark. Piano keys + brass lamp + dry instrumental mix is Melodic Sessions. Melodic Sessions keeps full expressive piano dynamics. StillWaterAfterDark felt-piano sleep mixes use a gentler sleep-safe loudness and EQ.

---

## 2. Verified audience and engagement findings (Dec 2026)

### Multiverso Shorts: comedy skits vs VS battles

On Multiverso ¿Qué Pasaría Si? Shorts:

- **Comedy Skits** pull **2x–5x higher like-to-view ratio (4.7%–11.8%)**.
- **VS Battles** pull **~2x higher raw views (1.5K–2.7K)**.

Blend both. Battles buy reach. Comedy skits buy engagement. A slate that ships only one format leaves either views or likes behind.

### Holiday Live streams and cozy cabin jazz

High-upside watch-hour accelerators for StillWaterAfterDark:

| Reference | Public ID | Saved public snapshot | What it proves |
|---|---|---|---|
| Holiday Live stream | [`sBJW3l6D4-8`](https://www.youtube.com/watch?v=sBJW3l6D4-8) | 2.2K-sub channel hitting 73.3K concurrent viewers and 2.74M views | Holiday fireplace + music Lives can spike concurrent viewers far above subscriber count. |
| Cozy Winter Cabin Jazz + Fireplace | [`054dTslzqt0`](https://www.youtube.com/watch?v=054dTslzqt0) | 301-sub channel hitting 6,076 views in 24h | A small channel can still clear thousands of views in a day with cabin jazz + fireplace. |

Operating rules from those references:

- Keep Live streams **under 12 hours** so YouTube archives them as public replay VODs that count toward **4,000 watch hours**.
- Keep **every visual scene unique** so the upload can pass YPP Reused Content checks.
- Full StillWaterAfterDark operating notes live in [`LIVE_AND_MUSIC_PLAYBOOK.md`](../channels/stillwater-after-dark/LIVE_AND_MUSIC_PLAYBOOK.md).

### Deadpan MCU absurdity + rewatch-loop Shorts

Winning reference: [`KMhb_-0QJd8`](https://www.youtube.com/shorts/KMhb_-0QJd8) — *What If Doctor Strange Gave Thanos a FAKE Time Stone?* — **4.62M views**.

Locked format:

- **25–30 seconds**
- **0.0s iconic-scene hook**
- **~75–80 words**
- **single clean narrator**
- **rule-of-three escalation**
- **seamless loop payoff**
- **zero CTA**

Copy the structure. Do not copy the footage.

### Fast-cut pacing lesson

A **+45% narration speedup with ~1.5s cuts** was rejected as unwatchably fast. Fast-cut evals must stay followable. Speed is not a substitute for a clear hook, a readable beat, and a payoff the viewer can track.

### Voice and script lessons

- Cut the separate corny Doctor Doom character voice on movie-clip + comic Shorts. Use a **single clean narrator**.
- Avoid repeated transitions such as **"just like"**.
- Avoid confusing closing asides.
- Keep background music **audibly under voices**.
- Never use **`es-CU-ManuelNeural`** on Spanish dubs.

---

## 3. Postmortems and guardrails

Each row is **what broke → how we fixed it permanently**.

### Doubled intro audio on live Spanish long-form

- **What broke:** [`6eD2a4290ZE`](https://www.youtube.com/watch?v=6eD2a4290ZE) (*Secret Wars: Prólogo a Battleworld*) shipped with doubled opening audio after a late splice mismatch.
- **Permanent fix:** hard `audio_qa.py` gates:
  - strip source audio with `-an`
  - zero-overlap TTS assert
  - duration match `<= 0.15s`
  - cold-open `0:00–0:20` Whisper ASR bleed/doubling check
  - always include `0:00–0:20` in long-form previews

### Clipped Short captions

- **What broke:** [`q8BsPm2faiE`](https://www.youtube.com/shorts/q8BsPm2faiE) shipped with `EMPEROR DOOM'S BEYONDER` overflowing both sides of the 9:16 frame.
- **Permanent fix:** hard `caption_qa.py` safe-margin gate:
  - 90 px side margins
  - batched libass measurement
  - `fit_caption_lines()` auto-wrap/shrink

### Content ID flags on public-domain tracks

- **What broke:** *A Winter Prelude* on StillWaterAfterDark Ep 3 drew a Content ID flag. *Open Goldberg Variations* on Melodic Sessions Ep 1 drew a false classical match.
- **Permanent fix:**
  - Exclude *A Winter Prelude* from Live streams.
  - Prefer Studio trim/swap, or verify claim-free tracks, before 24/7 Live loops.
  - On Melodic Sessions, always verify Wikimedia Commons PD/CC0 and treat Kimiko Ishizaka *Open Goldberg Variations* vs Stadtfeld as a known false-match trap.

### Encoding and speed optimization

- **What broke:** 1–3 hour ambience/music renders at ~13 Mbps took about 45 minutes and wasted bitrate on slow living scenes.
- **Permanent fix:**
  - Encode 1080p 30 fps ambience/music at **4–5 Mbps**, not 13 Mbps.
  - Encode a seamless **12–15s loop ONCE** at **CBR 4.5 Mbps** (`-g 60`).
  - Stream-copy mux with `-stream_loop -1 -c copy`.
  - Target render time drops from ~45 min to ~60 seconds.

---

## 4. Winning reference formats (keep these nearby)

| Format | Channel home | Reference | Rule |
|---|---|---|---|
| Comedy Skit Short | Multiverso | Channel Shorts, Dec 2026 | Higher like-to-view. Blend with battles. |
| VS Battle Short | Multiverso | Channel Shorts, Dec 2026 | Higher raw views. Blend with comedy. |
| Holiday Live | StillWaterAfterDark | `sBJW3l6D4-8` | Under 12 hours. Unique scenes. Public replay VOD. |
| Cabin jazz + fireplace | StillWaterAfterDark | `054dTslzqt0` | High 24h upside even on a small channel. |
| Deadpan MCU loop Short | Multiverse What Ifs | `KMhb_-0QJd8` | 25–30s, 0.0s hook, 75–80 words, single narrator, rule of three, seamless loop, zero CTA. |
| Classical piano deep-focus hour | Melodic Sessions | [`TOPxBDfY3Nw`](https://www.youtube.com/watch?v=TOPxBDfY3Nw) | Warm study, PD/CC0 credits, no ambience beds. Use **Instrumental** as a core title and tag keyword. |

---

## 5. How bots should use this file

1. Read the portfolio map before pitching a new format on the wrong channel.
2. Read the matching finding before repeating a rejected pace, voice, or caption treatment.
3. Read the matching postmortem before muxing audio, burning captions, looping a Live, or encoding a long ambience file.
4. After a new public failure or a verified win, add a dated row here in a pull request. Keep the entry public-safe.
