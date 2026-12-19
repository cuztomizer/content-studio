# Interim Architecture: Direct Path (locked Dec 19, 2026)

On Dec 19, 2026, Gabriel locked the interim setup for how the studio runs and learns. It is meant to last for months, until Marketiz is deployed in production.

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
- **Production:** owns the 4-station production line, orchestrated by Multiverse Studio: Script & Story (optional Comedy Studio punch-up), Visuals & Animation, Audio & Lip-Sync, Assembly & QA.
- **Observability:** owns YouTube Studio analytics and the dashboard, published as [`docs/data.json`](data.json) on GitHub Pages at https://cuztomizer.github.io/content-studio/.
- **Knowledge base:** owns this git-backed Markdown vault: skills catalog, channel Style Guides and Runbooks, and persona knowledge.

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

## Publishing rules (unchanged)
- **Human-in-the-loop pre-publish approval:** every finished Short (video, thumbnail, title) goes to Gabriel in chat for review and approval before it is published Public. Never auto-publish.
- **Spacing:** keep at least **8 hours** between any two Shorts on the same channel, counting manual, approved and scheduled posts.
- **Daily cap:** at most **2 Shorts per day** on Multiverse What Ifs.

See also: [ACCOUNT_GROUPINGS.md](ACCOUNT_GROUPINGS.md).
