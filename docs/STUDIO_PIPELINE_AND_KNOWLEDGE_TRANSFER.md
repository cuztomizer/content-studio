# Studio Pipeline, Bot Roster & Orchestrator Knowledge-Transfer Handbook

**Snapshot date:** December 26, 2026  
**Audience:** Claude (architecture / workflow / token-efficiency audit) and any future orchestrator that takes over this studio.  
**Owner:** Gabriel Jimenez  
**Repo:** [`cuztomizer/content-studio`](https://github.com/cuztomizer/content-studio)  
**Public command center:** [https://cuztomizer.github.io/content-studio/](https://cuztomizer.github.io/content-studio/)

This handbook is the self-contained operating picture of the studio as of **December 26, 2026**. It is written so a new orchestrator can run the shop with **zero hidden tribal knowledge**. Secret **values** never belong in this public repo. Only secret **environment-variable names** are listed.

Two jobs for this file:

1. Let **Claude** audit the whole operation and propose concrete architectural, workflow, and token-efficiency changes.
2. Transfer knowledge if Gabriel moves the studio to another orchestrator.

---

## How to read this handbook against older repo files

Several locked files in this repo still describe an earlier operating model. This handbook records the **Dec 26, 2026 operating brief** used for the Claude audit and orchestrator handoff. When this handbook and an older file disagree on **roster, cadence clock, auto-publish, or Nuvo Cuts status**, a successor must **stop and escalate to Gabriel** rather than guess. Older CI tests, `channel.json` files, and [`docs/ARCHITECTURE.md`](ARCHITECTURE.md) still require owner pre-publish approval and 7:00 AM / 5:00 PM ET slots. Public `docs/data.json` publish times for Dec 23–26 do **not** cluster at 12:10 PM or 8:10 PM ET. Confirm the approval model with Gabriel before treating silence as publish.

| Older file | What it still says | Current operating picture (this handbook) |
|---|---|---|
| [`README.md`](../README.md), [`docs/STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md), [`docs/ARCHITECTURE.md`](ARCHITECTURE.md), [`personas/`](../personas/README.md), channel `channel.json` files | Shared **4-station** line: Script & Story, Visuals & Animation, Audio & Lip-Sync, Assembly & QA. Shorts at **7:00 AM ET** and **5:00 PM ET**. **Never auto-publish.** Pre-publish approval in chat. | **12-bot roster** with Writers' Room + 6-phase pipeline. Dec 26 brief records a **12:10 PM ET** / **8:10 PM ET** clock. That auto-publish clock is **unapproved / pending Gabriel's written decision**. Until he changes the rule in writing, **pre-publish approval in chat stays the default**. Review packages go out at **8:00 PM ET** the evening before. |
| [`channels/nuvo-cuts/README.md`](../channels/nuvo-cuts/README.md), [`docs/ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md) | Nuvo Cuts **On hold**; older AI-story / clip identity. | **Active** as of the **Dec 26, 2026** rebrand: dedicated flat **2D vector chibi superhero Shorts**. Older 11 Shorts set to **Private**. Zero deleted. |
| [`docs/ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md) | Studio Account A / B labels; Music Studio still “planned”. | Three isolated Google accounts (labels below). Ambience & Music channels are live or paused on the third account. |
| [`wiki/channel-phone-map.md`](../wiki/channel-phone-map.md) | Last updated Dec 23, 2026. | Comics Lane Truth and Multiverso remain **not phone-verified**. Hold verification until Gabriel runs it. |

Privacy rule that still applies: this public repo uses **Studio Account labels**, channel names, handles, and Channel IDs. Mailbox addresses, phone numbers, vault IDs, tokens, passwords, and bot UUIDs stay in Gabriel’s private Vault. CI runs [`scripts/check_privacy.py`](../scripts/check_privacy.py) and fails on private mailbox addresses.

---

## 1. Executive org chart & complete 12-bot roster

**Content Creation Lead** sits at the top and manages **every channel across the entire studio**: Marvel, Spanish, 2D Chibi / Nuvo Cuts, and all Ambience & Music channels.

```
Gabriel Jimenez (owner; human approval, holds, verification, paid-credit spend)
        │
        ▼
Content Creation Lead
  Top-level studio orchestrator over ALL channels
  Daily scoreboard · QA enforcement · publishing · observability
  Direct ops: Marvel channels + Nuvo Cuts
        │
        ├── Ambience Studio Lead
        │     StillWaterAfterDark · Melodic Sessions · Serene Serenity Sounds
        │     + paused unverified ambience/music channels
        │
        ├── Writers' Room (group chat)
        │     Hook & Comedy Writer
        │     Lore & Stakes Writer
        │     Retention Critic (Showrunner)
        │
        ├── Dedicated Marvel channel bots
        │     Comics Lane Truth
        │     Multiverse What Ifs
        │     Multiverso ¿Qué Pasaría Si?
        │
        ├── Nuvo Cuts  → managed directly under Content Creation Lead
        │                 (no dedicated Nuvo Cuts channel bot in the 12)
        │
        └── Production & support specialists
              Visuals & Animation
              Channel & Profile Setup
              PR Reviewer
              Partnerships  → reports to Content Creation Lead
```

### Exact 12 active studio bots

#### Studio Leads (2)

| # | Bot | Reports to | Owns |
|---|---|---|---|
| 1 | **Content Creation Lead** | Gabriel | Top-level studio orchestrator over **all** channels. Daily scoreboard, QA enforcement, publishing, observability. Direct ops for Marvel + Nuvo Cuts. |
| 2 | **Ambience Studio Lead** | Content Creation Lead | All ambient and music channels: `StillWaterAfterDark`, `Melodic Sessions`, `Serene Serenity Sounds`, plus paused unverified channels. |

#### Writers' Room (3, seated in the `Writers' Room` group chat)

| # | Bot | Owns |
|---|---|---|
| 3 | **Hook & Comedy Writer** | Viral 2-second scroll-stop hooks, visual gags, live corner counters/timers, twist endings, rewatch loops. |
| 4 | **Lore & Stakes Writer** | Canon-grounded Marvel/comic What-If premises, authentic stakes, fan-service payoffs. |
| 5 | **Retention Critic** (Showrunner) | Grades pitches 1–10 on the **7-Point Scorecard**. Kills multi-faction bloat on sight. Enforces one-premise / one-build / one-payoff simplicity. |

#### Dedicated channel bots (3 active Marvel channels)

| # | Bot | Handle | Channel ID |
|---|---|---|---|
| 6 | **Comics Lane Truth** | `@comicslanetruth` | `UC0sx8Nhw-RDfvFj2TK7yDmg` |
| 7 | **Multiverse What Ifs** | `@MultiverseWhatIfs` | `UCRbYHjbJT5u35Bpfda4BSUA` |
| 8 | **Multiverso ¿Qué Pasaría Si?** | `@MultiversoQuePasariaSi` | `UCXJit2g4C45BTTIlIadGiVQ` |

**Nuvo Cuts** (`@Nuvocuts`, `UCftHhEWVfIMmV73M3w5LLbQ`) was rebranded on **Dec 26, 2026** as the dedicated flat 2D vector chibi superhero Shorts channel. It is managed **directly under Content Creation Lead**. It is **not** one of the 12 named bots.

#### Production & support specialists (4)

| # | Bot | Owns |
|---|---|---|
| 9 | **Visuals & Animation** | Station 2 of the production line: character consistency, comic panels, visuals. |
| 10 | **Channel & Profile Setup** | Brand kits, logos, banners, channel metadata setup. Runbook: [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md). |
| 11 | **PR Reviewer** | Independent PR code/doc review on `cuztomizer/content-studio`. Never authors the feature PR it reviews. Persona: [`personas/pr-reviewer.md`](../personas/pr-reviewer.md). |
| 12 | **Partnerships** | Monetization and sponsorships. Reports to Content Creation Lead. |

**Count check:** 2 leads + 3 Writers' Room + 3 Marvel channel bots + 4 specialists = **12**.

### Bots / channels that exist in older docs but are outside the active 12

| Name | Status on Dec 26, 2026 | Notes |
|---|---|---|
| Crossover Clash (`@CrossoverClashes`) | Halted (Dec 23, 2026 — format overhaul pending) | Older docs still list a self-contained channel bot. Not in the active 12. |
| History After Dark with Scarlett | Paused | Isolated on Studio Account B with StillWaterAfterDark. |
| Script & Story / Audio & Lip-Sync / Assembly & QA | Named in older 4-station personas | Current 6-phase model routes concept/script through Writers' Room and assembly/QA through Lead + channel/ambience bots. Older persona files remain in `personas/` until a follow-up PR retires or remaps them. |
| Arbiter / Claude learning layer | Async via [`handoffs/`](../handoffs/README.md) | Rule changes still come back as PRs. This handbook is the audit packet for that loop. |

---

## 2. Channel portfolio & Google account isolation map

**Account Isolation Rule:** experimental, new, or higher-risk channels never share a Google account with flagship active channels. A Google account termination takes down every channel on that account at once. Case study: [`docs/ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md) (Blast-Radius / terminated legacy account, Dec 9, 2026).

Mailbox addresses for the three Google accounts live in Gabriel’s private Vault. Public docs use the labels below.

### Studio Account A — Marvel, Spanish, and Nuvo Cuts hub

Resolve the mailbox from the Vault. This account owns the flagship Marvel flywheel and Nuvo Cuts.

| Channel | Handle | Channel ID | State | Phone verification | Format |
|---|---|---|---|---|---|
| **Multiverse What Ifs** | `@MultiverseWhatIfs` | `UCRbYHjbJT5u35Bpfda4BSUA` | **Active** | **Phone-verified** | Genuine alternate-timeline Marvel What-If twists. Mixes short transformative movie/cartoon clips + comic panels + custom visuals. **Doctor Doom stays central.** |
| **Comics Lane Truth** | `@comicslanetruth` | `UC0sx8Nhw-RDfvFj2TK7yDmg` | **Active** | **NOT phone-verified.** Hold verification until Gabriel runs it. | 100% real Marvel Comics / WEBTOON panels **only**, in strict sequential issue order. Secret Wars 2015 **#1–#9**, then Battleworld Domains lore series starting with *How Battleworld Was Created*, then *The Wastelands / Old Man Logan*, *Greenland / Planet Hulk & Red Hulk & Maestro*, *Domain of Apocalypse / Age of Apocalypse*, and so on. Narrator: `en-US-BrianMultilingualNeural`. Orchestral YouTube Audio Library music. **Zero SFX.** |
| **Multiverso ¿Qué Pasaría Si?** | `@MultiversoQuePasariaSi` | `UCXJit2g4C45BTTIlIadGiVQ` | **Active** | **NOT phone-verified** | Spanish mirror of Multiverse What Ifs. Free Edge-TTS voices: **Jorge / Gonzalo / Tomas**. Never `es-CU-ManuelNeural`. |
| **Nuvo Cuts** | `@Nuvocuts` | `UCftHhEWVfIMmV73M3w5LLbQ` | **Active** (rebranded Dec 26, 2026) | Confirm from Vault / phone map before any verification attempt | Dedicated flat **2D vector chibi superhero Shorts**. Tagline: `Tiny heroes. Massive chaos. Animated comic stories.` Older **11 Shorts set to Private**. **Zero deleted.** |
| **Mythic Sanctums** | `@MythicSanctums` | *(channel not created yet)* | **On hold** | n/a | Planned all-fandom “living-room character ambience” channel with subtle timed character cameos. Wait until Gabriel creates the channel. |

Paired Marvel flywheel (locked Dec 25, 2026, still in force):

1. Comics Lane Truth publishes the canon Short **first**, issue-by-issue.
2. Multiverse What Ifs spins a genuine alternate-timeline twist off that exact Short.
3. Multiverso dubs the finished English What-If. Zero duplicate video generation.

Ledger: [`docs/marvel_paired_pipeline.json`](marvel_paired_pipeline.json). Validator: `python3 scripts/validate_marvel_pipeline.py`.

### Studio Account B — StillWaterAfterDark (isolated)

Resolve the mailbox from the Vault. Completely separate from Studio Account A.

| Channel | Handle | Channel ID | State | Notes |
|---|---|---|---|---|
| **StillWaterAfterDark** | `@StillWaterAfterDark` | `UCfhaFhBVjcTti-7Pk5tx9VQ` | **Active** | `*After Dark` brand home. Phone-verified Dec 22, 2026 (`Phone B` on the wiki map). Includes the protected **24/7 live stream** [`-6tdza-PdAA`](https://www.youtube.com/watch?v=-6tdza-PdAA). **Never interrupt or delete its MP4.** |

Public live title observed Dec 26, 2026: *24/7 Gothic Castle Christmas Fireplace ❄️ Soft Piano Instrumental & Snow for Deep Sleep & Calm*.

### Studio Account C — Ambience & Music hub

Resolve the mailbox from the Vault. Isolated from Accounts A and B.

| Channel | Handle | Channel ID | State | Format / rule |
|---|---|---|---|---|
| **Melodic Sessions** | `@melodic-session` | `UC33k1iLxb9SgtxaCc4vufpg` | **Active** | Clean public-domain instrumental / Nordic / Viking music sessions. Never modern copyrighted song flips. |
| **Serene Serenity Sounds** | `@serene-serenity-sounds` | `UCTpvhG_0KG55cy7-erDbXxA` | **Active** | Scenic nature ambience. Moving multi-vista tours modeled on `@LamtaeAmerica`. **Zero-text thumbnails.** |
| **Timeless Nocturne** | `@timeless-nocturne` | `UCbNPq5cSmRKWTwhdOkpBPcA` | **PAUSED** | Unverified for >15m uploads. Do not poke phone verification. Do not post 14-minute workarounds until Gabriel says resume. |
| **Synapse** | `@synapse_1` | `UCq3h7jtzo8FeDXzmdZPF8Ig` | **PAUSED** | Same pause rule as Timeless Nocturne. |
| **Mystic Retreat** | `@Mystic-Retreat` | *(Channel ID not recorded in this public snapshot)* | **PAUSED** | Same pause rule. Confirm Channel ID from YouTube Studio / Vault before any edit. |

### Other brands still in the repo (not in the Dec 26 active YouTube slate)

| Brand | Status | Notes |
|---|---|---|
| Crossover Clash | Halted | Format overhaul pending. |
| History After Dark with Scarlett | Paused | Studio Account B. |
| Untold Files | Active brand, no YouTube yet | Instagram & X. |
| Miami Moms | Onboarding | Local parenting brand. |
| Flipped Classics / Video Game What Ifs | Terminated Dec 9, 2026 | Shared terminated Google account. |

### Phone-verification map (public, label-only)

Full map: [`wiki/channel-phone-map.md`](../wiki/channel-phone-map.md). YouTube Intermediate Features (custom thumbnails, uploads longer than 15 minutes, live streaming) require phone verification. A phone number can be associated with **2 channels per rolling 12 months**.

As of the Dec 26 operating snapshot:

- Multiverse What Ifs: verified.
- StillWaterAfterDark: verified.
- Comics Lane Truth: **not verified**. Hold until Gabriel runs it. Blocks custom thumbnails and >15m uploads.
- Multiverso: **not verified**. Blocks custom thumbnails and pinned comments.
- Paused Account C channels: unverified. Do not poke verification.

Never write a raw phone number into this repo.

---

## 3. End-to-end 6-phase production pipeline

### Summary table — exact bot count per phase

| Phase | Marvel / Nuvo Cuts bot count | Ambience / Music bot count | Bots that act | Gate that must clear |
|---|---|---|---|---|
| **1. Concept Selection & Gate 1 Debate** | **4** | **2** | Marvel/Nuvo: Content Creation Lead + 3 Writers' Room bots. Ambience: Content Creation Lead + Ambience Studio Lead. | Marvel: 7-Point Scorecard **8+/10**, max **2** debate rounds. Ambience: **Scene-First Approval Gate** (hero 1920×1080 still approved by Gabriel **before** any 3-hour render). |
| **2. Script Lock & Gate 2 Debate** | **4–5** | **2** | Content Creation Lead + 3 Writers' Room bots + relevant Channel Bot (Marvel). Ambience: Lead + Ambience Studio Lead. | Retention Critic: 1 premise, 1 clean two-sided build, 1 punchy payoff. Zero 3-faction politics in a ~50s Short. |
| **3. Voice, Audio & Visual Assembly** | **2–3** | **2** | Marvel/Nuvo: Lead + Channel Bot and/or Visuals & Animation. Ambience: Content Creation Lead + Ambience Studio Lead. | Channel format locks (panels vs What-If mix vs Spanish dub vs 2D chibi vs 3h20m loop). |
| **4. Hard QA & Pre-Upload Duplicate Gate** | **1–2** | **2** | Lead + Channel Bot, or Lead + Ambience Studio Lead. | Audio QA, caption safe-margin, ambience animation-realism QA, **Hard Pre-Upload Duplicate-Topic/Title Gate**. |
| **5. Review & Unified Publishing Clock** | **1–2** | **2** | Content Creation Lead + Channel Bot or Ambience Studio Lead. | Review package timing. **Default: pre-publish approval in chat.** The 12:10 PM / 8:10 PM auto-publish clock is **unapproved / pending Gabriel's written decision**. |
| **6. Archiving, Tracking & Observability** | **2–3** | **2–3** | Content Creation Lead + PR Reviewer + Ambience Studio Lead (when ambience shipped). | Linear board, YouTube Scheduled previews, OneDrive archive, GitHub Pages dashboard. |

Human owner **Gabriel** is outside the bot counts. He still owns: Scene-First still approval, duplicate keep-vs-replace decisions, phone verification, paid-credit spend, live-stream protection, any hold on the publishing clock, and the still-open question of whether a video may go Public without his explicit OK.

### Mapping: 6-phase model ↔ older 4-station line

The 6-phase model and the older 4-station line describe the same Marvel work at different zoom levels:

| 6-phase | Older 4-station equivalent |
|---|---|
| Phase 1 Concept + Phase 2 Script Lock | Station 1 Script & Story, plus the Writers' Room debate that now sits in front of drafting |
| Phase 3 Voice, Audio & Visual Assembly | Station 2 Visuals & Animation + Station 3 Audio & Lip-Sync + Station 4 Assembly |
| Phase 4 Hard QA | Station 4 Assembly & QA gates, plus the duplicate-topic stop |
| Phase 5 Review & Publishing | Pre-publish approval in chat, then publish |
| Phase 6 Archive & Observability | After-publish tracking; not a production station |

Ambience stays off the Marvel 4-station line. Channel & Profile Setup stays a separate 7-stage pipeline.

---

### Phase 1 — Concept Selection & Gate 1 Debate

**Marvel / Nuvo Cuts: 4 bots** — Content Creation Lead + Hook & Comedy Writer + Lore & Stakes Writer + Retention Critic.  
**Ambience / Music: 2 bots** — Content Creation Lead + Ambience Studio Lead.

#### Marvel / Nuvo Cuts track

Writers' Room pitches and battle-tests concepts against the **7-Point Scorecard**:

1. **Trend & Timing Heat**
2. **2-Second Scroll-Stop Hook**
3. **One-Breath Simplicity**
4. **Visible Escalation / Counter**
5. **Mute Test Visual Motion**
6. **Twist & Rewatch Loop**
7. **Natural Comment Bait**

Rules:

- Retention Critic grades each pitch **1–10**.
- Strict **2-round debate cap**.
- A concept must clear **8+/10** before drafting.
- Multi-faction bloat dies on sight.
- What-If pitches still carry a one-line **Canon vs. Twist** check ([`docs/STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md) §6).
- Comics Lane Truth concepts stay straight canon, issue-by-issue. They never jump ahead.

**Inputs:** live channel slate, paired-pipeline ledger, Secret Wars bible, current MCU / trailer / news market, prior evals.  
**Outputs:** one approved concept with score, Canon vs. Twist line (What-If), and assigned channel.

#### Ambience / Music track — Scene-First Approval Gate

1. Ambience Studio Lead proposes the scene.
2. Produce a **hero 1920×1080 scene picture**.
3. Send that still to Gabriel.
4. **Gabriel must approve the still BEFORE any 3-hour render starts.**

Serene Serenity Sounds stills stay **zero-text**. StillWaterAfterDark stills stay dark-screen, living-scene, TV-readable.

**Inputs:** scenery rotation, reference set, channel Style Guide.  
**Outputs:** Gabriel-approved hero still + scene brief.

---

### Phase 2 — Script Lock & Gate 2 Debate

**Marvel: 4–5 bots** — Content Creation Lead + 3 Writers' Room bots + the relevant Channel Bot.  
**Nuvo Cuts: 4 bots** — Content Creation Lead + 3 Writers' Room bots (no dedicated Nuvo channel bot).  
**Ambience: 2 bots** — Content Creation Lead + Ambience Studio Lead (scene brief / title / description lock; no talking-head script).

#### Paired Marvel flywheel order

1. **Comics Lane Truth** canon goes first, in issue order.
2. **Multiverse What Ifs** spins a genuine alternate-timeline twist off that canon beat.
3. **Multiverso ¿Qué Pasaría Si?** dubs the finished English What-If.

A paired What-If Short cannot publish before its source Comics Lane Truth Short.

#### Retention Critic lock (dead-simple Short storytelling)

- **1 premise**
- **1 clean two-sided build**
- **1 punchy payoff**
- Zero 3-faction politics in a ~50-second Short

Every Short still ends with a tight, story-specific closer. Subscribe CTAs stay dropped on Marvel channels. If a Short promotes a paired long-form episode, the closer pumps **that same** full episode.

**Inputs:** Gate 1 approved concept.  
**Outputs:** locked script / scene brief, title (≤40 characters on Marvel, zero hashtags in titles), thumbnail concept, description with 3–5 niche hashtags at the bottom.

---

### Phase 3 — Voice, Audio & Visual Assembly

**Marvel / Nuvo Cuts: 2–3 bots** — Content Creation Lead + Channel Bot and/or Visuals & Animation.  
**Ambience / Music: 2 bots** — Content Creation Lead + Ambience Studio Lead.

#### Marvel Shorts / long-form

- Edge-TTS narration.
- English narrator lock: `en-US-BrianMultilingualNeural`.
- Doctor Doom (Multiverse / Multiverso): distinct character voice; still metallic mask; voice-driven eye glow. English Doom lock in older personas: `en-US-ChristopherNeural` pitched down with mask EQ/reverb.
- Comics Lane Truth: Brian narrator, orchestral YouTube Audio Library music, **zero SFX**, 100% real panels from `marvelcomicsapp.com`.
- Multiverse What Ifs: short transformative movie clips + classic Marvel cartoon/animated clips + reused face-safe comic panels + custom visuals.
- Multiverso: reuse the finished English picture. Swap Spanish VO, captions, and thumbnail only. The Dec 26 operating brief names free Edge-TTS voices **Jorge / Gonzalo / Tomas**. The tracked lock in [`channels/multiverso-que-pasaria-si/channel.json`](../channels/multiverso-que-pasaria-si/channel.json) currently sets narrator `es-DO-EmilioNeural`, Doom/Doombot `es-MX-JorgeNeural`, and other character voices, with **no Gonzalo or Tomas**. Preflight enforces `channel.json`. Never `es-CU-ManuelNeural`. Never ElevenLabs. Escalate the voice-set mismatch before a successor dubs.
- Music: YouTube Audio Library only. Mix target **-14 LUFS**, true peak **≤ -1.0 dBTP**.
- Picture: full-bleed 9:16 Shorts (1080×1920, 30 fps). Long-form 1920×1080, 30 fps, **no burned-in captions**, matching `.srt`.
- Face-safe comic panels: never crop heads or faces.
- **No post-hoc lip sync.** Mouths are generated natively. Masked characters keep a still mask.
- 1-to-1 beat-to-visual sync still fails the build without valid `beats.json`, current `sync_qa_sheet.png`, and `sync_qa_verified: true`. Validators: `scripts/validate_beats.py`, `scripts/sync_qa_sheet.py`, `scripts/shippable_gate.py`.

#### Nuvo Cuts 2D chibi

- **$0-credit** flat 2D vector Cairo/Pillow engine.
- Known engine modules (operating names): `characters.py`, `vector.py`, `timeline.py`, `mix_audio.py`, `build_video.py`.
- Future 3D eval: **$0-credit headless Blender (`bpy`)** rigged chibi action benchmark. Do not spend paid 3D credits for that eval.

#### Ambience / Music

- **3h20m** seamless animated loop + original instrumental / ambient music.
- Living motion only: dancing flames, rising steam, snow/rain, water, lights.
- Melodic Sessions: public-domain instrumental / Nordic / Viking only.
- Never interrupt the StillWaterAfterDark 24/7 live MP4 at `/tmp/stillwater_balcony/ep_snowy_balcony_christmas_village_3h20m.mp4`.

**Paid generation lock:** never spend Runway / Higgsfield credits without **explicit per-job approval** from Gabriel.

**Inputs:** locked script or approved scene still.  
**Outputs:** assembled master, thumbnail, captions/SRT, audio mix.

---

### Phase 4 — Hard QA & Pre-Upload Duplicate Gate

**1–2 bots:** Content Creation Lead + Channel Bot, or Content Creation Lead + Ambience Studio Lead.

Hard checks:

1. **Audio:** LUFS / true-peak / clipping. Audible-audio QA must PASS. On `main`, the script lives at [`skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py`](../skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py). There is no `scripts/audio_qa.py` on `main`.
2. **Short captions:** hard safe-margin check. Tracked channel configs still use left/right caption margins of 90 px on 1080-wide Shorts. Desktop-safe thumbnails keep 18% top/bottom margin. Caption QA tooling is not on `main`.
3. **Universal ambience animation-realism QA:**
   - dancing flames
   - rising mug steam
   - snow / rain strictly **outside** roofs and glass
   - zero loop jump
   - pixel-diff verification
   - **No dedicated realism / pixel-diff script exists on `main`.** The gate is operating procedure until a tool lands.
4. **Hard Pre-Upload Duplicate-Topic/Title Gate:**
   - Check the **live channel first**.
   - If the same topic or title is already live: **HARD STOP**.
   - Wait until Gabriel chooses **keep** vs **hide/replace**.
   - Prefer Unlisted / Private over delete. Never delete or unlist a live video unasked.
   - **No dedicated duplicate-check script exists on `main`.** The gate is a live-channel read until a tool lands.

Also run channel preflight: `python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>`.

**Inputs:** assembled master + live channel listing.  
**Outputs:** QA-passed package, or a blocked job with the failing gate named.

---

### Phase 5 — Review & Unified Publishing Clock

**1–2 bots:** Content Creation Lead + Channel Bot or Ambience Studio Lead.

#### Clock (America/New_York)

| When | What happens |
|---|---|
| **8:00 PM ET**, evening before | Next-day QA-passed videos are sent for review. |
| **9:00 AM ET**, day-of | Day-of package is ready. |
| **12:10 PM ET** | **Unapproved / pending Gabriel's written decision.** Dec 26 brief: auto-publish **Public** for Slot 1 + long-forms + morning ambience, unless Gabriel holds. **Default until that written change: do not publish; wait for Gabriel's OK in chat.** |
| **8:10 PM ET** | **Unapproved / pending Gabriel's written decision.** Dec 26 brief: auto-publish **Public** for Slot 2 + evening ambience, unless Gabriel holds. **Default until that written change: do not publish; wait for Gabriel's OK in chat.** |

The Dec 26 operating brief records the 12:10 PM / 8:10 PM auto-publish clock. That clock is **unapproved / pending Gabriel's decision**. Older repo files, CI tests, and every `channels/*/channel.json` still say 7:00 AM / 5:00 PM and require owner pre-publish approval. Public publish timestamps in `docs/data.json` for Dec 23–26 do not cluster at 12:10 PM or 8:10 PM ET. **Pre-publish approval in chat stays the default** until Gabriel changes the rule in writing. Silence is a hold.

#### Hard publishing rules (all channels)

- **Zero hashtags in titles** across ALL channels.
- Marvel titles: **≤ 40 characters**, punchy.
- Never put **"No Ads"** in ambience titles.
- **3–5 targeted niche hashtags** at the **bottom of EVERY description**.
- **Zero Subscribe CTA** on Marvel channels.
- Never delete / unlist live videos unasked. Prefer Unlisted / Private over delete.
- Never spend paid credits (Runway / Higgsfield) without explicit per-job approval.
- Shorts thumbnails: title words, badges, and key faces inside the desktop-safe center zone, ≥18% margin from top and bottom of the 9:16 frame.
- Comics Lane Truth stays panels only. What-If channels never publish straight canon recaps.

**Inputs:** QA-passed package.  
**Outputs:** After Gabriel's chat OK, a Scheduled or Public YouTube upload, Linear card moved to `Scheduled` / `Published`. Auto-publish without that OK stays blocked until Gabriel approves the clock in writing.

---

### Phase 6 — Archiving, Tracking & Observability

**2–3 bots:** Content Creation Lead + PR Reviewer + Ambience Studio Lead (when an ambience title shipped).

#### Zero-Token Studio Board

Keep daily tracking off the LLM token meter wherever possible:

- **Linear** as the unified schedule board. Statuses: `Planned`, `Building`, `Ready for Review`, `Scheduled`, `Published`, `Blocked`.
- **YouTube Scheduled** previews for the next clock slots.
- **OneDrive** archive of large published renders, then **local cleanup** of those files.
- **GitHub Pages** command center: [https://cuztomizer.github.io/content-studio/](https://cuztomizer.github.io/content-studio/). Feed: [`docs/data.json`](data.json). The workflow cron is `*/30 * * * *`. Observed scheduled runs on Dec 24–26 fired about **4 times a day**, several hours apart, not every 30 minutes. Refresh uses **no daily AI token cost**.

PR Reviewer stays independent on repo changes. The Dec 26 operating brief also lists PR Reviewer in Phase 6; the tracked persona still limits that bot to PR review. CI on `main` runs pytest, eval validation, Marvel ledger validation, beat-sync CLI checks, JSON parse checks, and the privacy scan.

#### Time-normalized velocity analytics

Compare every eval / video apples-to-apples over **matching elapsed time**:

- views per hour
- 1h / 6h / 24h checkpoints
- % vs channel baseline
- Viewed-vs-Swiped-Away %
- Avg % Viewed

Lifetime raw totals are a lagging vanity number. Tests & Evals playbook: [`docs/tests-and-evals.md`](tests-and-evals.md). Studio-only retention fields stay out of public `docs/data.json`.

#### RPM / monetization context (planning ranges, not Studio payouts)

These are studio planning ranges supplied for the Dec 26 operating picture. They are **industry / planning context**, not this studio’s YouTube Studio actuals. Public dashboard actuals stay `null` / `Pre-monetization` until YPP unlocks. Do not paste real earnings into this repo.

| Lane | Planning RPM context | Role |
|---|---|---|
| English long-form | ~$3–$6 RPM | Core revenue engine |
| Spanish | ~$0.60–$1.50 blended; higher for US / Spain | Low-cost incremental upside |
| No-talking ambience | Captures Tier-1 global RPMs without dubbing | Watch-hour / session-time engine |

Monetization bars (per channel): 1,000 subscribers plus 4,000 public long-form hours (12 months) or 10M Shorts views (90 days); from Feb 1, 2027, 8,000 hours (365 days) or 20M Shorts views (90 days).

---

## 4. Orchestrator knowledge-transfer checklist

A new orchestrator should be able to run the studio from this section plus the linked repo files.

### 4.1 First-hour boot sequence

1. Read this handbook end to end.
2. Read [`docs/STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md), [`docs/MARVEL_PAIRED_PIPELINE.md`](MARVEL_PAIRED_PIPELINE.md), [`docs/ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md), [`wiki/channel-phone-map.md`](../wiki/channel-phone-map.md).
3. Load personas with `python3 scripts/load_persona.py --list` (older 4-station slugs still live here).
4. Open the channel folder for the job: `README.md`, `STYLE_GUIDE.md`, `RUNBOOK.md`, `channel.json`.
5. Confirm Google account label **before** opening YouTube Studio.
6. Confirm the live-stream MP4 is untouched before any StillWaterAfterDark disk cleanup.
7. Pull Linear board state. Do not invent a second schedule.

### 4.2 Workspace folder conventions

Production work lives on the studio machine under `/workspace`. On some agent VMs `/workspace` may be a symlink to the git checkout; the **operating** folders below are the studio conventions, not necessarily present on every cloud agent disk.

| Path | What lives there |
|---|---|
| `/workspace/clipper/` | Marvel / Shorts clip capture, panel crops, episode builds, render lock. |
| `/workspace/clipper/RENDER.lock` | Heavy ffmpeg wrapper lock. Older PR Reviewer persona: `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2`. |
| `/workspace/ambience/` | Ambience / music scene stills, 3h20m loops, audio beds, QA pixel-diff artifacts. |
| `/workspace/brand/` | Brand kits, logos, banners, channel metadata drafts for Channel & Profile Setup. |
| `/tmp/stillwater_balcony/ep_snowy_balcony_christmas_village_3h20m.mp4` | **Protected** 24/7 live-stream source MP4. Never interrupt, overwrite, or delete. |

OneDrive holds the long-term archive (including the MCU Clip Vault noted on the Multiverse What Ifs dashboard card). After a published ambience render is archived, delete the local 18–22 GB copy.

### 4.3 Key scripts and pipelines in this repo

| Script / pipeline | Job |
|---|---|
| `scripts/load_persona.py` | Load a persona by slug. |
| `scripts/preflight_check.py` | Validate an episode manifest against `channel.json`. |
| `scripts/validate_beats.py` | Fail a build without valid 1-to-1 `beats.json` sync. |
| `scripts/sync_qa_sheet.py` | Write `sync_qa_sheet.png`. |
| `scripts/shippable_gate.py` | Refuse shippable status unless beat-sync gates pass. |
| `scripts/validate_marvel_pipeline.py` | Validate the paired Short-first ledger. |
| `scripts/validate_evals.py` | Validate [`docs/evals.json`](evals.json). |
| `scripts/refresh_observability.py` | Public YouTube metrics → `docs/data.json`. Optional Analytics OAuth. |
| `scripts/refresh_references.py` | Re-rank the public reference library. |
| `scripts/yt_analytics_oauth_setup.py` | One-time YouTube Analytics OAuth helper. |
| `scripts/console_feed.py` | Push `docs/data.json` to the owner’s private console. |
| `scripts/check_privacy.py` | CI privacy gate. |
| [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md) | 7-stage channel spin-up / refresh. |
| [`pipelines/new-channel-launch-checklist.md`](../pipelines/new-channel-launch-checklist.md) | Reusable launch checklist. |

Nuvo Cuts 2D engine module names (operating, may live outside this public repo): `characters.py`, `vector.py`, `timeline.py`, `mix_audio.py`, `build_video.py`.

### 4.4 Required secret environment-variable **names only**

Never commit values. Never paste tokens into issues, PRs, chat logs, or tracked files.

| Name | Used for |
|---|---|
| `GITHUB_TOKEN` | GitHub API / PR / Actions as needed by the orchestrator. |
| `YT_OAUTH_CLIENT_ID` | YouTube Analytics / Data API desktop OAuth client ID. |
| `YT_OAUTH_CLIENT_SECRET` | Matching OAuth client secret. |
| `YT_ANALYTICS_REFRESH_TOKENS_JSON` | JSON map of channel slug → refresh token. |
| `CONSOLE_INGEST_URL` | Private console ingest URL. |
| `CONSOLE_INGEST_TOKEN` | Private console content-only token. |
| `RUNWAYML_API_SECRET` | Runway. Spend only after explicit per-job approval. |
| `HIGGSFIELD_API_KEY` | Higgsfield. Spend only after explicit per-job approval. |

Setup notes for the YouTube Analytics trio: [`docs/YT_ANALYTICS_SETUP.md`](YT_ANALYTICS_SETUP.md). The refresh workflow is wired to read `YT_OAUTH_CLIENT_ID`, `YT_OAUTH_CLIENT_SECRET`, `YT_ANALYTICS_REFRESH_TOKENS_JSON`, `CONSOLE_INGEST_URL`, and `CONSOLE_INGEST_TOKEN` from repository secrets. Current public `docs/data.json` still shows channel watch hours as `N/A — public API`, so Analytics OAuth is not filling hours yet. Even after OAuth works, the refresh currently requests only `estimatedMinutesWatched`; it does not store 1h/6h/24h view checkpoints.

Also keep in Vault (not env-var values in git): Google account mailbox addresses, phone numbers for verification, browser profile cookies, OneDrive credentials, Linear API access, YouTube Studio session.

### 4.5 Browser profile / account-switching rules

- Only **one** YouTube Studio browser automation may run at a time (single-screen serialization).
- Before any Studio action, confirm the Channel ID on the page matches the job.
- Switch Google accounts by a full account switch, then re-check Channel ID. Do not assume the previous tab is still on the right brand channel.
- Never run two Studio uploads in parallel across Studio Account A / B / C.
- Multi-hour 18 GB ambience uploads can drop the tab. Stay on one account until the upload finishes.
- Sign in to the **brand channel**, not a personal channel, when authorizing Analytics OAuth.

### 4.6 24/7 live-stream protection

- Channel: StillWaterAfterDark (`UCfhaFhBVjcTti-7Pk5tx9VQ`).
- Live video ID: `-6tdza-PdAA`.
- Source file: `/tmp/stillwater_balcony/ep_snowy_balcony_christmas_village_3h20m.mp4`.
- Never interrupt the live stream.
- Never delete or overwrite that MP4.
- Disk-cleanup jobs must exclude this path.

### 4.7 Standing “never do this” list

- Never publish a paired What-If before its Comics Lane Truth source Short.
- Never jump Comics Lane Truth ahead in issue order.
- Never put movie/cartoon clips or AI comic art on Comics Lane Truth.
- Never use `es-CU-ManuelNeural` or ElevenLabs.
- Never spend Runway / Higgsfield credits without per-job approval.
- Never poke phone verification on Comics Lane Truth, Multiverso, or paused Account C channels until Gabriel says to.
- Never post 14-minute workaround uploads on paused unverified channels.
- Never delete live videos unasked.
- Never write mailbox addresses, phones, tokens, or bot UUIDs into this public repo.

### 4.8 Related review packet

Seasonal parody reference for Claude, alongside the unposted `CLI-60` Short:  
[`docs/references/FF7IlePAYz8_doomsday_christmas_review.md`](references/FF7IlePAYz8_doomsday_christmas_review.md).

---

## 5. Known bottlenecks & Claude optimization audit questions

Claude should propose **concrete** architectural, workflow, and token-efficiency changes. Do not invent metrics that are not in this handbook or the linked public dashboards.

### Bottleneck 1 — Weekly token / usage burn

Multi-bot coordination and long background runs burn weekly tokens. The studio needs leaner handoffs, batching, and **zero-token** Linear / YouTube / OneDrive workflows.

**Ask Claude:**

- Which Phase 1–2 Writers' Room turns can collapse into one batched debate packet?
- Which status checks can move entirely onto Linear + YouTube Scheduled + GitHub Actions with no LLM poll loop?
- Where are bots re-reading the whole repo instead of this handbook + one channel folder?

### Bottleneck 2 — Single-screen browser upload serialization

Only one YouTube Studio browser automation can run at a time. Multi-hour 18 GB ambience uploads risk tab drops or Google account-switch collisions across tabs.

**Ask Claude:**

- Evaluate **YouTube Data API v3 resumable OAuth uploads** versus Studio browser automation.
- What is the smallest safe upload path for 3h20m ambience files?
- How should the orchestrator queue Slot 1 / Slot 2 / ambience so account switches cannot collide?

### Bottleneck 3 — Local disk pressure on `/workspace`

Ambience renders of **18–22 GB** sit on local disk before OneDrive archival.

**Ask Claude:**

- What is the earliest safe archive-and-delete point after publish?
- How should the live-stream MP4 be excluded from every cleanup job?
- Can renders write straight to an archive volume instead of filling `/workspace`?

### Bottleneck 4 — Phone-verification gating

Unverified channels (`Comics Lane Truth`, `Multiverso`, paused ambience channels) cannot use custom thumbnails or >15m uploads.

**Ask Claude:**

- Which packaging path still works **without** custom thumbnails?
- What is the exact Gabriel-run verification sequence that spends the remaining Phone C slots without touching paused channels?
- Which long-form jobs must wait rather than shipping a 14-minute workaround?

### Bottleneck 5 — Automated analytics ingestion

YouTube Analytics OAuth is not fully completing, so Viewed-vs-Swiped-Away %, Avg % Viewed, and 1h/6h/24h velocity do not auto-populate the observability dashboard.

**Ask Claude:**

- What is blocking token completion per brand channel?
- Which Studio-only fields can land in a **private** store while public `docs/data.json` stays public-safe?
- How should 1h/6h/24h checkpoints be scheduled with zero daily LLM cost?

### Bottleneck 6 — Writers' Room automation vs token cost

The studio needs a high script hit rate while debate rounds stay strictly bounded.

**Ask Claude:**

- How should the 7-Point Scorecard be scored so a pitch either clears 8+/10 or dies inside **2 rounds**?
- Which Lore vs Hook disagreements actually change retention, and which are token waste?
- Can Retention Critic issue a structured kill/pass card that Channel Bots execute without a third debate?

### Extra audit prompts

- Which older 4-station persona files should be remapped onto the 12-bot roster?
- Should Nuvo Cuts get a dedicated channel bot, or stay under Content Creation Lead?
- What is the minimum observability stack if Linear is unavailable?
- How should seasonal parody Shorts (see the Doomsday Christmas review) enter Gate 1 without breaking the paired canon flywheel?

---

## 6. Document control

| Item | Value |
|---|---|
| Handbook path | `docs/STUDIO_PIPELINE_AND_KNOWLEDGE_TRANSFER.md` |
| Reference review | `docs/references/FF7IlePAYz8_doomsday_christmas_review.md` |
| Snapshot | Dec 26, 2026 |
| Next update trigger | Roster change, publishing-clock change, account-map change, Nuvo Cuts engine change, Gabriel's approval-model confirmation, or orchestrator migration |
| Claude audit on PR #40 | Review comments of Dec 26, 2026. Suggestions only. This handbook keeps the Dec 26 operating brief and now flags the repo conflicts Claude verified. |

When this handbook changes a locked rule, update the older strategy / channel / persona files in the same PR or a stacked follow-up so the public repo stops disagreeing with itself.
