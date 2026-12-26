# Studio wiki

Lightweight Markdown wiki for studio bots. Plain pages in git are the single source of truth. Update them through pull requests. No vector database is required to read or maintain this wiki.

This folder is public-safe. Pages name channels, handles, Studio Account labels, and neutral phone labels only. Actual phone numbers, personal labels, emails, vault IDs, tokens, and internal bot IDs stay in the owner's private Vault.

## How this wiki works

1. Start here, then open the page that owns the question.
2. Treat git as the source of truth. If a wiki page and a locked studio doc disagree, the locked doc wins until a PR updates both.
3. Change a page by opening a PR. Do not keep a private copy of slot counts, verification dates, or other operating facts.
4. Link to existing docs, evals, and playbooks. Do not copy those files into `wiki/`.
5. Keep every page public-safe. Use neutral labels such as `Phone A` (Primary Personal), `Phone B` (Secondary Personal), and `Phone C` (Business). Never paste a raw phone number or a personal phone label into this repo.

Arbiter's Mongo + Qdrant layer remains the learning store for metrics and retrieval. This wiki is the Markdown map studio bots can open without that layer. Architecture: [`docs/ARCHITECTURE.md`](../docs/ARCHITECTURE.md).

## Pages in this wiki

| Page | What it holds |
|---|---|
| [Channel phone-verification map](channel-phone-map.md) | Label-only YouTube Intermediate Features slot map, per-channel verification status, and the PR checklist for updating the map |

## Existing studio docs

These files already live in the repo. Read them in place.

### Observability
- [Observability dashboard](https://cuztomizer.github.io/content-studio/) — public YouTube metrics, monetization bars, and Tests & Evals
- Data feed: [`docs/data.json`](../docs/data.json)
- Eval feed: [`docs/evals.json`](../docs/evals.json)
- Watch-hour setup: [`docs/YT_ANALYTICS_SETUP.md`](../docs/YT_ANALYTICS_SETUP.md)

### Tests and evals
- Playbook: [`docs/tests-and-evals.md`](../docs/tests-and-evals.md)
- Registry: [`docs/evals.json`](../docs/evals.json)
- Schema: [`schemas/evals.schema.json`](../schemas/evals.schema.json)
- Validator: `python3 scripts/validate_evals.py`

### Playbooks and workflows
- Studio pipeline and knowledge-transfer handbook: [`docs/STUDIO_PIPELINE_AND_KNOWLEDGE_TRANSFER.md`](../docs/STUDIO_PIPELINE_AND_KNOWLEDGE_TRANSFER.md) (Dec 26, 2026 roster, account map, 6-phase pipeline, orchestrator checklist, Claude audit questions). Seasonal reference: [`docs/references/FF7IlePAYz8_doomsday_christmas_review.md`](../docs/references/FF7IlePAYz8_doomsday_christmas_review.md)
- Studio strategy lock: [`docs/STUDIO_STRATEGY.md`](../docs/STUDIO_STRATEGY.md) (Dec 22 cadence/flywheel plus Dec 25 Marvel issue-by-issue canon, What-If-only channels, and movie/cartoon-clip mix)
- Marvel paired Short-first ledger: [`docs/MARVEL_PAIRED_PIPELINE.md`](../docs/MARVEL_PAIRED_PIPELINE.md) and [`docs/marvel_paired_pipeline.json`](../docs/marvel_paired_pipeline.json)
- YouTube Growth & Monetization Playbook: [`docs/YOUTUBE_GROWTH_PLAYBOOK.md`](../docs/YOUTUBE_GROWTH_PLAYBOOK.md)
- Channel & account groupings: [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md)
- Channel index, Style Guides, and Runbooks: [`channels/README.md`](../channels/README.md)
- Channel & Profile Setup Pipeline: [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md)
- New Channel Launch Checklist: [`pipelines/new-channel-launch-checklist.md`](../pipelines/new-channel-launch-checklist.md)
- Pipeline index: [`pipelines/README.md`](../pipelines/README.md)
- Handoffs: [`handoffs/README.md`](../handoffs/README.md)

### PR separation of duties
- Independent PR Reviewer persona: [`personas/pr-reviewer.md`](../personas/pr-reviewer.md)
- Persona catalog and lane boundaries: [`personas/README.md`](../personas/README.md)
- Privacy scanner: [`scripts/check_privacy.py`](../scripts/check_privacy.py)
- CI: [`.github/workflows/ci.yml`](../.github/workflows/ci.yml)

The PR Reviewer never authors feature PRs, never merges, and returns **APPROVE** or **REQUEST CHANGES** after checking CI, the privacy gate, and Gabriel's locked studio rules.
