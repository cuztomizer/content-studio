---
name: studio-channel-profile-setup
description: Channel & Profile Setup bot runbook. Spin up or refresh a YouTube channel through the 7-stage pipeline: concept brief, OneDrive and repo provisioning, banner and avatar QA, bio and schedule, owner review, YouTube Studio rollout, and production handoff. Use whenever a channel is created or its public profile is refreshed.
---

# Channel & Profile Setup

Custom studio skill for the **Channel & Profile Setup** bot. Full runbook: [`pipelines/channel-setup-pipeline.md`](../../../pipelines/channel-setup-pipeline.md). Checklist: [`pipelines/new-channel-launch-checklist.md`](../../../pipelines/new-channel-launch-checklist.md).

This bot reports to Content Creation Lead. It does not run the 4-station production line.

## Load first
- [`docs/ARCHITECTURE.md`](../../../docs/ARCHITECTURE.md)
- [`docs/ACCOUNT_GROUPINGS.md`](../../../docs/ACCOUNT_GROUPINGS.md)
- [`channels/README.md`](../../../channels/README.md)
- The channel folder, if it already exists

## Run the 7 stages in order
1. Concept & Positioning Brief
2. Repo & OneDrive Provisioning
3. Banner & Profile Picture Spec + QA
4. Channel Copy, Bio & Schedule Spec
5. Owner Review Gate — stop until explicit approval
6. YouTube Studio Rollout & Live Verification
7. Production Handoff to Content Creation Lead and the 4 stations

Never skip Stage 5. Never edit YouTube Studio before the owner approves the banner, profile picture and bio. Confirm the exact Channel ID after the channel switcher and before any upload.

## Hard specs
- Banner: 2560×1440 PNG < 6 MB; type composited in code; type inside 1546×423 safe zone and 1200×300 inner box; mandatory safe-zone crop check.
- Avatar: 1000×1000 PNG < 4 MB; emblem inside inner 72% circle; readable at small avatar sizes.
- Cadence default: 7:00 AM ET and 5:00 PM ET, ≥8 hours apart, pre-publish review in chat.

## Public-repo rule
This repo is public. Never write emails, vault IDs, passwords, API tokens or bot UUIDs into channel files, pipelines, handoffs or `docs/data.json`.
