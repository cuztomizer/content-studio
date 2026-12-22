# Handoffs: Content Creation Lead ↔ Claude/Arbiter

Async two-way channel between **Content Creation Lead** and **Claude/Arbiter** through this repo. See [Interim Architecture](../docs/ARCHITECTURE.md) for how the learning layer connects.

## Folders

| Folder | Writer | Contents |
|---|---|---|
| [`to-arbiter/`](to-arbiter/) | Content Creation Lead | Structured Markdown notes, benchmark studies, production findings, and questions for Arbiter's learning layer |
| [`from-arbiter/`](from-arbiter/) | Claude/Arbiter | Optional replies, answers, and acknowledgements that don't change studio rules |

## Frontmatter

Every handoff note starts with YAML frontmatter:

```yaml
---
id: <short unique id>
date: YYYY-MM-DD
from: content-creation-lead   # or arbiter
to: arbiter                   # or content-creation-lead
status: open                  # open | ingested | applied
type: benchmark-study         # benchmark-study | finding | question | answer
channel: multiverse-what-ifs  # channel slug, or "all"
---
```

Status flow: `open` (written, not yet read) → `ingested` (added to the Mongo/Qdrant learning layer) → `applied` (resulting change merged). The receiver updates the status.

## Rule changes go through Pull Requests

- Anything that changes a **Style Guide, Runbook, skill, or studio rule** comes back from Claude/Arbiter as a **GitHub Pull Request against `main`**, referencing the handoff `id` it came from.
- **Content Creation Lead reviews** those PRs before merging. Nothing overwrites studio rules directly on `main`.
- Everyday notes, questions, and studies stay as plain commits in `handoffs/`.

## Public-safe rule

This repo is public. Handoffs must contain **zero emails, vault IDs, tokens, credentials, bot UUIDs, revenue, or earnings**. Refer to bots and accounts by name only.

Channel-level YouTube Analytics watch-hour totals may be published in `docs/data.json` and on the observability dashboard. Do not paste per-video watch time, retention, or pay figures into handoffs.
