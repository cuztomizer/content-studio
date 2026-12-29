# Interim Architecture: Direct Path (locked Dec 19, 2026)

On Dec 19, 2026, Gabriel locked the interim setup for how the studio runs and learns. It is meant to last for months, until Marketiz is deployed in production.

## Build brief rule

Every build starts with the mandatory [START_HERE.md](../START_HERE.md) gate: pull the repo, read the channel's `channels/<lane>/RULES.md`, `VIDEO_STRUCTURE.md`, `CREATION_GUIDE.md`, `DO_AND_DONTS.md`, `REFERENCE/REFERENCE.md`, `docs/NARRATOR_VOICE_LOCK.md` and the channel's own style files (including `LANE.md`), run `python3 tools/preflight.py <lane>`, and print the startup confirmation. Every build brief points only to that channel's folder. **Cross-lane assets are forbidden.** The only exceptions are those written in the lane's own file: clean comic panels that Multiverse What Ifs reuses from Comics Lane Truth captures, and the approved English picture that Multiverso mirrors.

## Overview

```
YouTube Studio ──► Content Creation Lead ──► docs/data.json (GitHub Pages)
                                                   │
                                                   ▼
                                          Arbiter (direct, no Marketiz yet)
                                          Mongo + Qdrant learning layer
                                                   │
                                                   ▼ approved learnings
                                   content-studio Markdown knowledge base
                                   (skills, style guides, runbooks, persona knowledge)
```

## Roles

### Content Creation Lead: runs the shop
- **Channel & Profile Setup:** owns channel spin-up and profile refresh through the **Channel & Profile Setup** bot. That bot reports to Content Creation Lead, alongside the four production stations. Runbook: [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md). Checklist: [`pipelines/new-channel-launch-checklist.md`](../pipelines/new-channel-launch-checklist.md).
- **Production:** owns the shared 4-station production line for Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, and Comics Lane Truth, orchestrated by Multiverse Studio: Script & Story (optional Comedy Studio punch-up), Visuals & Animation, Audio & Lip-Sync, Assembly & QA. Channel bots on that line own strategy, final QC, metadata, and publishing. Crossover Clash stays a self-contained channel bot.
- **Observability:** owns YouTube Studio analytics and the dashboard, published as [`docs/data.json`](data.json) on GitHub Pages at https://cuztomizer.github.io/content-studio/. Format experiments are logged in [`docs/evals.json`](evals.json) and shown in the dashboard Tests & Evals section. Channel-level YouTube Analytics watch-hour totals may be published there. Revenue, earnings, retention, and other Studio-only metrics stay out of this public repo.
- **Knowledge base:** owns this git-backed Markdown vault: skills catalog, channel Style Guides and Runbooks, pipelines, persona knowledge, and the studio wiki ([`wiki/index.md`](../wiki/index.md)).

### Channel & Profile Setup bot
- Reports to **Content Creation Lead**.
- Sits **alongside** the 4 production stations: Script & Story, Visuals & Animation, Audio & Lip-Sync, Assembly & QA. It is not a fifth production station and it does not make videos.
- Runs the 7-stage pipeline whenever a YouTube channel is spun up or its banner, profile picture, bio or schedule is refreshed.
- Stops at the owner review gate. Nothing is uploaded to YouTube Studio until the owner explicitly approves the banner, profile picture and bio in chat.
- After live verification, hands the channel URL, handle, Style Guide and branding kit to Content Creation Lead and the assigned production path (shared 4-station line, or Crossover Clash's self-contained bot), and registers the channel in [`docs/data.json`](data.json).
- Public-safe only: refer to accounts by Studio Account label. Never write emails, vault IDs, passwords, tokens or bot UUIDs into this repo. Channel-level watch-hour totals on the observability dashboard are allowed.

### Arbiter: learning layer, direct connection
- Connects **directly** to `content-studio`. Marketiz is **not** in the middle during the interim phase, because it is not deployed yet.
- Reads `docs/data.json` (channel, video, trending and audience metrics).
- Runs the **Mongo + Qdrant** learning layer: structured metrics, thresholds, hook and format performance patterns, and RAG.
- Writes **approved learnings** back into `content-studio`'s Markdown knowledge base, so the stations pick them up on the next video.
- Scope is limited to the learning layer. Production and publishing stay with Content Creation Lead.

### Markdown vs. database
- **Markdown (this repo):** prose the stations and personas read, such as rules, style guides, runbooks and approved learnings.
- **Mongo + Qdrant (Arbiter):** structured numbers and retrieval data, such as metric history, thresholds and embeddings.

## Future phase
Once Marketiz is deployed in production, it plugs into the same Arbiter + Mongo/Qdrant learning layer without re-architecting this repo. `content-studio` keeps the same metrics feed and Markdown knowledge base.

## Publishing rules (Dec 22, 2026)
- **Human-in-the-loop pre-publish approval:** every finished video (video, thumbnail, title) goes to Gabriel in chat for review and approval before it is published Public. Never auto-publish.
- **Shorts spacing:** keep at least **8 hours** between any two Shorts on the same channel, counting manual, approved and scheduled posts. Slots are **7:00 AM ET** and **5:00 PM ET**.
- **Daily Shorts cap:** at most **2 Shorts per day** on each active YouTube channel.
- **Daily long-form:** at least **1 long-form video per day**, ramping to **1–2/day**, on Comics Lane Truth, Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, and Crossover Clash. Per channel, the monetization goal is 1,000 subscribers plus: 4,000 public long-form hours (12 months) or 10M Shorts views (90 days); from Feb 1, 2027, 8,000 hours (365 days) or 20M (90 days).
- Full lock: [STUDIO_STRATEGY.md](STUDIO_STRATEGY.md).

See also: [ACCOUNT_GROUPINGS.md](ACCOUNT_GROUPINGS.md).
