# Channel phone-verification map

Label-only map of YouTube phone verification for studio channels. This file tracks **neutral Vault labels and slot counts only**.

Last updated: Dec 30, 2026.

This file is public-safe. It names channels, handles, and neutral phone labels. It contains **no raw phone numbers, personal or family phone labels, emails, vault IDs, tokens, or internal bot IDs**.

## YouTube Intermediate Features rule

YouTube unlocks **Intermediate Features** after phone verification. Those features include:

- custom thumbnails
- uploads longer than 15 minutes
- live streaming

YouTube's published limit: **a phone number can be associated with 2 channels per year**. Studio tracking uses that same cap as **2 channels per phone number per rolling 12 months**. A third verification on the same number fails until a slot ages out of the 12-month window. Official help: [Verify your YouTube account](https://support.google.com/youtube/answer/171664) and [feature access for YouTube Creators](https://support.google.com/youtube/answer/9890437).

Pinned comments sit on YouTube's **Advanced** tier (phone verification plus channel history, or ID / video verification). Phone verification is still the first gate.

Account placement is a separate map: [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md).

## Privacy rule

Actual phone numbers and personal labels live strictly in the owner's private Vault. This public repo records:

- the neutral label (`Phone A`, `Phone B`, `Phone C`)
- which channels used a slot on that label
- slots left
- verification dates when they are known

Never write a phone number, personal or family phone label, recovery email, vault ID, or SMS code into this file, a PR, a commit message, or a review comment.

## Current Phone-to-Channel Slot Map

As of Dec 23, 2026.

| Neutral label | Verified channels | Slots left | Notes |
|---|---|---|---|
| `Phone A` (Primary Personal) | `Multiverse What Ifs` (`@MultiverseWhatIfs`) | `1` | Confirm whether `Nuvo Cuts` used slot 2 |
| `Phone B` (Secondary Personal) | `StillWaterAfterDark` (`@StillWaterAfterDark`, verified Dec 22, 2026) | `1` | One slot remains on this label |
| `Phone C` (Business, added Dec 22, 2026) | None logged yet | `2` | Recommended for `Comics Lane Truth` (slot 1) and `Multiverso ¿Qué Pasaría Si?` (slot 2) |

## Current Channel Verification Status

| Channel | Handle | Status | Notes |
|---|---|---|---|
| [Multiverse What Ifs](../channels/multiverse-what-ifs/README.md) | `@MultiverseWhatIfs` | Verified (`Phone A`) | Custom thumbnails and >15 min enabled |
| [StillWaterAfterDark](../channels/stillwater-after-dark/README.md) | `@StillWaterAfterDark` | Verified (`Phone B`, Dec 22, 2026) | Custom thumbnails and >15 min enabled |
| [Comics Lane Truth](../channels/comic-panel-recaps/README.md) | `@comicslanetruth` | **Not verified** | Blocked on custom thumbnails and >15 min (needed for FULL STORY mega-cuts). Assign `Phone C` slot 1 |
| [Multiverso ¿Qué Pasaría Si?](../channels/multiverso-que-pasaria-si/README.md) | `@MultiversoQuePasariaSi` | **Not verified** | Blocked on custom thumbnails and pinned comments. Assign `Phone C` slot 2 |
| [Crossover Clash](../channels/crossover-clash/README.md) | `@CrossoverClashes` | **Not verified** | Halted (Dec 23, 2026 — format overhaul pending) |
| [Nuvo Cuts](../channels/nuvo-cuts/README.md) | `@Nuvocuts` | On hold | Verification phone unconfirmed |
| [History After Dark with Scarlett](../channels/history-after-dark/README.md) | `@scarlettafterdk` | Paused | Verification phone unconfirmed |
| [Mythic Sanctums](../channels/mythic-sanctums/README.md) | `@MythicSanctums` | **Not verified** (as of Dec 30, 2026) | 15-minute upload cap; may not allow custom thumbnails. Needed for the planned 3h20m Doom Library ambience |

## Update checklist

Whenever a channel is phone-verified:

1. Confirm the neutral Vault label used (`Phone A`, `Phone B`, or `Phone C`). Do not record the phone number or a personal label.
2. Open a PR that updates [`wiki/channel-phone-map.md`](channel-phone-map.md):
   - add the channel to that label's verified list
   - decrement **Slots left**
   - set the channel row to **Verified**, with the neutral label and verification date
   - clear any "assign slot" recommendation that the new verification consumed
3. Keep the PR public-safe. The independent [PR Reviewer](../personas/pr-reviewer.md) checks CI and the privacy gate before merge.
4. If a slot count is uncertain (for example whether `Nuvo Cuts` used `Phone A` slot 2), leave the open question in **Notes** until it is confirmed.

Wiki home: [`wiki/index.md`](index.md).

For current thumbnail upload requirements and per-format capabilities, see the [mandatory publish checklist](../docs/PUBLISH_CHECKLIST.md). Update its capability table whenever a channel's verification changes.
