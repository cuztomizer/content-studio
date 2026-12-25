# Pipelines

Studio pipelines that sit beside the 4-station production line. Each pipeline is a runbook the named bot follows every time the job is spun up or refreshed.

Canonical standing rules live in [`RULES.md`](../RULES.md). Locked personas remain authoritative. Before owner review, run `python3 scripts/pre_publish_check.py --stage pre-approval --manifest <release_manifest.json>`. Right before publishing Public, run `python3 scripts/pre_publish_check.py --stage pre-publish --manifest <release_manifest.json>`.

| Pipeline | Bot | What it does |
|---|---|---|
| [Channel & Profile Setup](channel-setup-pipeline.md) | Channel & Profile Setup | Concept, provisioning, banner/avatar QA, copy, owner review, YouTube Studio rollout, production handoff |
| [New Channel Launch Checklist](new-channel-launch-checklist.md) | Channel & Profile Setup | Reusable per-channel checklist copied into the launch notes |

The Channel & Profile Setup bot reports to **Content Creation Lead**, alongside the four production stations (Script & Story, Visuals & Animation, Audio & Lip-Sync, Assembly & QA). See [ARCHITECTURE.md](../docs/ARCHITECTURE.md).

Custom skill: [`skills/channel-and-profile-setup/studio-channel-profile-setup`](../skills/channel-and-profile-setup/studio-channel-profile-setup/SKILL.md).

This repo is public. Pipeline notes use channel names, handles, Channel IDs and Studio Account labels only. Never write emails, vault IDs, passwords, tokens or bot UUIDs here.
