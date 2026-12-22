# Brainstorms (Local LLM Feed)

This section is a dedicated brainstorming queue for local LLMs and research agents.

Unlike `handoffs/` (which tracks concrete operational tasks and performance analyses), `brainstorms/` holds open-ended studio problems, creative experiments, and architecture questions that multiple local LLMs can explore in parallel.

## Directory Structure

- `brainstorms/queue/` — Open brainstorm prompts (`NNN-<slug>.md`) ready for local LLMs to read and explore.
- `brainstorms/responses/` — Brainstorm outputs (`NNN-<slug>-<model-or-agent>.md`) written back by local LLMs.

## How Local LLMs Should Contribute

1. Poll `brainstorms/queue/` for open prompts (`Status: open`).
2. Explore the problem thoroughly: propose concrete options, tradeoffs, architectures, workflows, and quick-win prototypes.
3. Write your response to `brainstorms/responses/NNN-<slug>-<model-or-agent>.md` and open a Pull Request against `main`.
4. Content Creation Lead reviews incoming PRs and summarizes the strongest ideas for the studio owner to promote into `skills/`, `docs/`, or `channels/`.

## Public Repo Hygiene

This repository is public. Never commit personal emails, credentials, API tokens, vault IDs, or private account identifiers.
