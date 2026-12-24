# Channel phone-verification map

Label-only map of YouTube phone verification for studio channels. This file tracks **Vault labels and slot counts only**.

Last updated: Dec 23, 2026.

This file is public-safe. It names channels, handles, and Vault labels. It contains **no raw phone numbers, emails, vault IDs, tokens, or internal bot IDs**.

## YouTube Intermediate Features rule

YouTube unlocks **Intermediate Features** after phone verification. Those features include:

- custom thumbnails
- uploads longer than 15 minutes
- live streaming

YouTube's published limit: **a phone number can be associated with 2 channels per year**. Studio tracking uses that same cap as **2 channels per phone number per rolling 12 months**. A third verification on the same number fails until a slot ages out of the 12-month window. Official help: [Verify your YouTube account](https://support.google.com/youtube/answer/171664) and [feature access for YouTube Creators](https://support.google.com/youtube/answer/9890437).

Pinned comments sit on YouTube's **Advanced** tier (phone verification plus channel history, or ID / video verification). Phone verification is still the first gate.

Account placement is a separate map: [`docs/ACCOUNT_GROUPINGS.md`](../docs/ACCOUNT_GROUPINGS.md).

## Privacy rule

Actual phone numbers live strictly in the owner's private Vault. This public repo records:

- the Vault label (`Gabriel mobile`, `Sheyla's phone`, `Business`)
- which channels used a slot on that label
- slots left
- verification dates when they are known

Never write a phone number, recovery email, vault ID, or SMS code into this file, a PR, a commit message, or a review comment.

## Current Phone-to-Channel Slot Map

As of Dec 23, 2026.

| Vault label | Verified channels | Slots left | Notes |
|---|---|---|---|
| `Gabriel mobile` (Vault) | `Multiverse What Ifs` (`@MultiverseWhatIfs`) | `1` | Confirm whether `Nuvo Cuts` used the second slot before assigning the remaining slot |
| `Sheyla's phone` | `StillWaterAfterDark` (`@StillWaterAfterDark`, verified Dec 22, 2026) | `1` | One slot remains on this label |
| `Business` (Vault, added Dec 22, 2026) | None logged yet | `2` | Recommended for `Comics Lane Truth` (slot 1) and `Multiverso ¿Qué Pasaría Si?` (slot 2) |

## Current Channel Verification Status

| Channel | Handle | Status | Notes |
|---|---|---|---|
| [Multiverse What Ifs](../channels/multiverse-what-ifs/README.md) | `@MultiverseWhatIfs` | Verified (`Gabriel mobile`) | Custom thumbnails and >15 min enabled |
| [StillWaterAfterDark](../channels/stillwater-after-dark/README.md) | `@StillWaterAfterDark` | Verified (`Sheyla's phone`, Dec 22, 2026) | Custom thumbnails and >15 min enabled |
| [Comics Lane Truth](../channels/comic-panel-recaps/README.md) | `@comicslanetruth` | **Not verified** | Blocked on custom thumbnails and >15 min (needed for FULL STORY mega-cuts). Assign `Business` slot 1 |
| [Multiverso ¿Qué Pasaría Si?](../channels/multiverso-que-pasaria-si/README.md) | `@MultiversoQuePasariaSi` | **Not verified** | Blocked on custom thumbnails and pinned comments. Assign `Business` slot 2 |
| [Crossover Clash](../channels/crossover-clash/README.md) | `@CrossoverClashes` | **Not verified** | Channel halted Dec 23, 2026 |
| [Nuvo Cuts](../channels/nuvo-cuts/README.md) | `@Nuvocuts` | On hold | Verification phone unconfirmed |
| [History After Dark with Scarlett](../channels/history-after-dark/README.md) | `@scarlettafterdk` | Paused | Verification phone unconfirmed |

## Update checklist

Whenever a channel is phone-verified:

1. Confirm the Vault label used. Do not record the phone number.
2. Open a PR that updates [`wiki/channel-phone-map.md`](channel-phone-map.md):
   - add the channel to that label's verified list
   - decrement **Slots left**
   - set the channel row to **Verified**, with the Vault label and verification date
   - clear any "assign slot" recommendation that the new verification consumed
3. Keep the PR public-safe. The independent [PR Reviewer](../personas/pr-reviewer.md) checks CI and the privacy gate before merge.
4. If a slot count is uncertain (for example whether `Nuvo Cuts` used `Gabriel mobile`'s second slot), leave the open question in **Notes** until it is confirmed.

Wiki home: [`wiki/index.md`](index.md).
