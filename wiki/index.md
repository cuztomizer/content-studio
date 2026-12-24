---
title: Studio wiki
tags: [wiki, index, rag, evals, playbooks]
---

# Studio wiki

Master map for studio bots. Plain Markdown in git is the source of truth. Update pages through pull requests.

This folder is public-safe. Pages name channels, handles, Studio Account labels, and neutral phone labels only. Actual phone numbers, personal labels, emails, vault IDs, tokens, and internal bot IDs stay in the owner's private Vault.

## How this wiki works

1. Start here, then open the page that owns the question.
2. Treat git as the source of truth. If a wiki page and a locked studio doc disagree, the locked doc wins until a PR updates both.
3. Change a page by opening a PR. Do not keep a private copy of operating facts.
4. Link to existing docs, evals, and playbooks. Copy a file into `wiki/` only when the wiki page is the working reference, as with [`references/marvelxdc01-mysterium-reel.md`](references/marvelxdc01-mysterium-reel.md).
5. Keep every page public-safe. Use neutral labels such as `Phone A` (Primary Personal), `Phone B` (Secondary Personal), and `Phone C` (Business). Never paste a raw phone number or a personal phone label into this repo.

Arbiter's Mongo + Qdrant layer remains the learning store for metrics. This wiki plus the local BM25 index is the $0 retrieval path studio bots can use without that layer. Architecture: [`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md).

## RAG search (stdlib, $0)

Studio bots retrieve exact Markdown/JSON chunks with citations. No embeddings, no API keys, no paid vector DB.

```bash
python3 scripts/wiki_rag.py build
python3 scripts/wiki_rag.py query "mysterium framing eval" --top-k 5 --json
python3 scripts/wiki_rag.py check
```

The index lives at [`wiki/search-index.json`](search-index.json). Each hit returns `path`, heading `breadcrumb`, `tags`, BM25 `score`, and a text snippet.

Indexed sources:

- `wiki/**/*.md`
- `docs/*.md` and [`docs/evals.json`](../docs/evals.json)
- `channels/**/*.md` and `channels/**/channel.json`
- `pipelines/**/*.md`
- `personas/**/*.md`

Rebuild the index in the same PR that edits those files. `python3 scripts/wiki_rag.py check` fails CI when the committed index is stale.

## Wiki pages

| Page | What it holds |
|---|---|
| [Channel phone-verification map](channel-phone-map.md) | Label-only YouTube Intermediate Features slot map, per-channel verification status, and the PR checklist for updating the map |
| [@marvelxdc01 Mysterium Reel](references/marvelxdc01-mysterium-reel.md) | Shot pacing, framing, captions, audio/SFX, and OP Upgrade story-arc blueprint, plus the Dec 23, 2026 full-page-width and 1-to-1 beat-to-panel adaptation |

## Channel playbooks

| Channel | Playbook |
|---|---|
| Channel index | [`channels/README.md`](../channels/README.md) |
| Comics Lane Truth | [`channels/comic-panel-recaps/README.md`](../channels/comic-panel-recaps/README.md) · [Style Guide](../channels/comic-panel-recaps/STYLE_GUIDE.md) · [Runbook](../channels/comic-panel-recaps/RUNBOOK.md) · [`channel.json`](../channels/comic-panel-recaps/channel.json) |
| Multiverse What Ifs | [`channels/multiverse-what-ifs/`](../channels/multiverse-what-ifs/) |
| Multiverso ¿Qué Pasaría Si? | [`channels/multiverso-que-pasaria-si/`](../channels/multiverso-que-pasaria-si/) |
| Crossover Clash | [`channels/crossover-clash/`](../channels/crossover-clash/) |
| Account groupings | [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md) |
| Phone verification | [`wiki/channel-phone-map.md`](channel-phone-map.md) |

## Format rules

- Studio strategy lock: [`docs/STUDIO_STRATEGY.md`](../docs/STUDIO_STRATEGY.md)
- YouTube Growth & Monetization Playbook: [`docs/YOUTUBE_GROWTH_PLAYBOOK.md`](../docs/YOUTUBE_GROWTH_PLAYBOOK.md)
- Comics Lane Truth visual/audio standards: [`channels/comic-panel-recaps/STYLE_GUIDE.md`](../channels/comic-panel-recaps/STYLE_GUIDE.md)
- 1-to-1 beat-to-visual sync: [`docs/STUDIO_STRATEGY.md`](../docs/STUDIO_STRATEGY.md) §7, validators `scripts/validate_beats.py`, `scripts/sync_qa_sheet.py`, `scripts/shippable_gate.py`
- Full-page-width 9:16 framing (Gabriel, Dec 23, 2026): [`wiki/references/marvelxdc01-mysterium-reel.md`](references/marvelxdc01-mysterium-reel.md)

## Tests and evals

- Playbook: [`docs/tests-and-evals.md`](../docs/tests-and-evals.md)
- Registry: [`docs/evals.json`](../docs/evals.json)
- Schema: [`schemas/evals.schema.json`](../schemas/evals.schema.json)
- Validator: `python3 scripts/validate_evals.py`
- Dashboard: [Tests & Evals](https://cuztomizer.github.io/content-studio/#evals)
- Open tests: `EVAL-001` (ComicsThe1ne-style rapid real-panel Short), `EVAL-002` (OP Upgrade Canon Short, planned)

## References

- Format reference: [`wiki/references/marvelxdc01-mysterium-reel.md`](references/marvelxdc01-mysterium-reel.md)
- Ranked reference library: [`references/README.md`](../references/README.md) · [`references/RANKED.md`](../references/RANKED.md) · [`references/catalog.json`](../references/catalog.json)
- Comics sector scan: [`references/comics/README.md`](../references/comics/README.md)
- Secret Wars canon: [`docs/SECRET_WARS_2015_BIBLE.md`](../docs/SECRET_WARS_2015_BIBLE.md)
- Doctor Doom saga: [`docs/DOCTOR_DOOM_SAGA_PLAN.md`](../docs/DOCTOR_DOOM_SAGA_PLAN.md)

## Operations

- Observability dashboard: [https://cuztomizer.github.io/content-studio/](https://cuztomizer.github.io/content-studio/)
- Data feed: [`docs/data.json`](../docs/data.json)
- Eval feed: [`docs/evals.json`](../docs/evals.json)
- Watch-hour setup: [`docs/YT_ANALYTICS_SETUP.md`](../docs/YT_ANALYTICS_SETUP.md)
- Channel & Profile Setup Pipeline: [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md)
- New Channel Launch Checklist: [`pipelines/new-channel-launch-checklist.md`](../pipelines/new-channel-launch-checklist.md)
- Pipeline index: [`pipelines/README.md`](../pipelines/README.md)
- Handoffs: [`handoffs/README.md`](../handoffs/README.md)
- Persona catalog: [`personas/README.md`](../personas/README.md)
- Independent PR Reviewer: [`personas/pr-reviewer.md`](../personas/pr-reviewer.md)
- Privacy scanner: [`scripts/check_privacy.py`](../scripts/check_privacy.py)
- Wiki RAG: [`scripts/wiki_rag.py`](../scripts/wiki_rag.py)
- CI: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

The PR Reviewer never authors feature PRs, never merges, and returns **APPROVE** or **REQUEST CHANGES** after checking CI, the privacy gate, and Gabriel's locked studio rules.
