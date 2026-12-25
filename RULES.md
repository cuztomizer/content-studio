# Studio Rules

Canonical consolidation of standing studio rules, per-channel standards, format specs, and checks-and-balances.

Locked [`personas/`](personas/README.md) invariants remain authoritative. This file consolidates studio-wide rules consistent with those personas. If a channel folder, skill, runbook, or older studio doc disagrees with a locked persona, the persona wins until a pull request updates both. Channel docs stay in sync with this rulebook. Machine checks live in [`scripts/pre_publish_check.py`](scripts/pre_publish_check.py), [`scripts/preflight_check.py`](scripts/preflight_check.py), and the beat-sync gates.

This file is public-safe. It names channels, handles, and production rules only. Never write private emails, phone numbers, vault IDs, API tokens, or internal bot IDs here.

Mandatory pre-ship gate:

```bash
python3 scripts/pre_publish_check.py --stage pre-approval --manifest <release_manifest.json>
python3 scripts/pre_publish_check.py --stage pre-publish --manifest <release_manifest.json>
```

The gate accepts JSON or YAML. `--stage pre-approval` runs content, audio, sync, metadata, cadence, and channel gates before owner review and does not require `owner_approved`. `--stage pre-publish` (the default) requires everything in pre-approval plus `owner_approved: true`. Exit code `1` means a studio rule failed. Do not publish.

---

## 1. Governance and checks-and-balances

### Owner approval before Public

- Explicit owner OK is required before any video goes **Public**.
- Deliver the finished video or preview, the thumbnail, and the title in chat first.
- Never auto-publish without that OK.
- Never delete a live video unless the owner gives an explicit order.

### Paid generation credits

- Paid generation credits (for example Runway Dev) require **explicit per-job owner approval**.
- Never spend paid credits autonomously.

### Pull request separation of duties

1. The authoring bot opens the PR.
2. The independent **PR Reviewer** reviews it. The reviewer never authors the change under review.
3. The author fixes requested changes.
4. Merge only after the PR Reviewer approves **and** CI is green.

The PR Reviewer returns **APPROVE** or **REQUEST CHANGES**. The reviewer does not merge. Automatic merge after approval is pending owner confirmation.

### Public-repo privacy

Zero private emails, phone numbers, vault IDs, tokens, or bot UUIDs are committed. CI runs [`scripts/check_privacy.py`](scripts/check_privacy.py) on the tracked tree and the PR diff.

### Checks-and-balances matrix

| Workstream | Builder | Automated QA gate | Independent reviewer / owner approval |
|---|---|---|---|
| **(a) Code and rules PRs** | Authoring bot writes the change and opens the PR | GitHub Actions: `pytest`, JSON parse, [`scripts/check_privacy.py`](scripts/check_privacy.py) | Independent PR Reviewer. Merge only after APPROVE and green CI. |
| **(b) Shorts and long-form video production** | Channel bot + 4-station line (or the self-contained channel bot) | `preflight_check.py`, `audio_qa.py`, beat-sync gates, then [`scripts/pre_publish_check.py`](scripts/pre_publish_check.py) | Owner sees video/preview, thumbnail, and title in chat. Public only after explicit OK. |
| **(c) Dubbing and localization** | Multiverso bot mirrors the finished English master | Dub audio gate in `scripts/audio_qa.py` (contract below) plus `pre_publish_check.py` | Owner approval on the Spanish cut. Chronological mirror order, including backfill. |
| **(d) Publishing and scheduling** | Channel bot prepares metadata and the slot | Cadence, title, hashtag, thumbnail, PART N, and owner-approval checks in `pre_publish_check.py` | Owner OK required. Max 2 Shorts/day, 8 hours apart. Never delete a live video without an explicit order. |

---

## 2. Studio-wide production and QA gates

These are hard non-negotiables.

### Audio and dub QA gate (`scripts/audio_qa.py`)

Run the audible-audio QA gate named `scripts/audio_qa.py` on the exact final upload file. Until that repo-root wrapper lands, the same contract is implemented by [`skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py`](skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py). A fail never goes to approval.

On dubs:

- Strip source audio (`-an`) and mix only the clean music stem plus the new TTS.
- Hard-assert zero overlapping TTS timestamps: `beat[i].end <= beat[i+1].start`.
- Run Whisper ASR on `0:00–0:20` and on the full audio to block language bleed or doubled speech.
- Assert video/audio duration match within `0.15s`.
- Always include `0:00–0:20` in long-form review previews.
- Background music sits audibly under voices. Never mix it too low.

Also keep the existing loudness contract: about `-14 LUFS`, true peak `<= -1 dBTP`, audible audio that covers the picture.

### Strict 1-to-1 visual-to-narration sync

Whatever the narration describes must be on screen at that exact second. This applies to Shorts and long-form, on every channel.

Hard gates already in the repo:

- [`scripts/validate_beats.py`](scripts/validate_beats.py)
- [`scripts/sync_qa_sheet.py`](scripts/sync_qa_sheet.py)
- [`scripts/shippable_gate.py`](scripts/shippable_gate.py)

`pre_publish_check.py` also requires `visual_sync_verified: true`.

### No post-hoc lip sync (permanently banned)

Unmasked mouth movement is animated natively at generation time. Masked characters (Doctor Doom, Doombots) keep a still metallic mask with voice-driven eye glow. Never retrofit lip sync in post.

### Release cadence, metadata, and thumbnail gates

- Max **2 Shorts/day** per channel, at least **8 hours** apart. Slots: **7:00 AM ET** and **5:00 PM ET**.
- Short, punchy titles, **`<= 40` characters**. Zero hashtags in titles.
- **3–5** niche hashtags at the **bottom** of descriptions.
- Custom thumbnails on all phone-verified channels.
- Desktop-safe Shorts thumbnails keep text and faces inside **`>= 18%`** top and bottom margin.
- Multi-part series show **`PART N`** on thumbnails and titles.
- Avengers: Doomsday spoiler Shorts carry a prominent spoiler badge. Allowed badge text, case-insensitive after normalizing whitespace and slashes: the locked two-line form `DOOMSDAY / SPOILER ALERT` and the single-line form `DOOMSDAY SPOILER ALERT`. Empty or missing badge text fails.
- Paired Shorts link to their long-form video via **Related Video** where the channel is verified.

Long-form 16:9 videos stay **1920×1080**, **30 fps**, clean widescreen, **no burned-in captions**, with a matching `.srt` track, except StillWaterAfterDark ambience which follows its own encode spec below.

Spoken Subscribe CTAs stay dropped studio-wide, on every current and future channel.

### Evals and observability

- New format experiments run as structured evals (hypothesis, baseline comparison, results) in observability. Playbook: [`docs/tests-and-evals.md`](docs/tests-and-evals.md).
- Track Style Type: `Comedy Skit`, `Deadpan Loop`, `VS Battle`, `Comic Breakdown`, `Clip + Comic`, `Sleep Ambience`.
- Track Like Rate %. Per-video subscriber acquisitions stay in private / studio-only storage and are never published in public `docs/data.json` unless the owner confirms otherwise.
- Prefer the cheapest zero-daily-token automation, for example GitHub Actions.

---

## 3. Per-channel standards

Keep [`channels/`](channels/README.md) in sync with this section.

### Multiverse What Ifs (`@MultiverseWhatIfs`)

- Doctor Doom stays central and normally gets the win or last word unless explicitly overridden.
- Thanos with Infinity Stones must win. Run without Stones for closer fights.
- Drop the Subscribe CTA.
- Movie-clip + comic Shorts use a **single clean narrator voice** (no separate Doom character voice) and smooth natural scripts. No forced lines, no repeated transitions such as "just like", and no confusing closing asides.
- Approved **25–30s deadpan MCU absurdity + rewatch-loop** Short format: 0.0s hook, ~75–80 words, single clean narrator, rule-of-three escalation, seamless loop payoff, zero CTA.
- Locked-in Marvel long-form series roadmap:
  1. Doctor Doom Origin 3-part + mega-cut, including *Triumph and Torment*
  2. Mister Sinister rebuilt with X-Men '92 / '97 overlays
  3. Apocalypse standalone
  4. Age of Apocalypse
  5. Onslaught
  6. House of M
- Skip Gambit, Sentry, and Xavier/Magneto as series leads.
- First 2 seconds of standard Shorts still name an MCU household name. Doomsday spoiler Shorts carry the spoiler badge.

Channel docs: [`channels/multiverse-what-ifs/`](channels/multiverse-what-ifs/README.md).

### Multiverso ¿Qué Pasaría Si? (`@MultiversoQuePasariaSi`)

- Latin American Spanish **free** voices only. Never `es-CU-ManuelNeural`. Never ElevenLabs.
- Drop the Subscribe CTA.
- Daily Spanish long-form dubs mirror Multiverse What Ifs **strictly in chronological order**, backfilling missed ones in order.
- Swap Spanish VO, captions, and thumbnail only. Zero duplicate video generation.
- Dub audio follows the Audio and dub QA gate above.

Channel docs: [`channels/multiverso-que-pasaria-si/`](channels/multiverso-que-pasaria-si/README.md).

### Comics Lane Truth (`@comicslanetruth`)

- Real Marvel Comics panels only. Never generated comic-style art. Source: `marvelcomicsapp.com`. Never legacy `read.marvel.com`.
- Narrator: Brian (`en-US-BrianMultilingualNeural`).
- Orchestral YouTube Audio Library music. Zero SFX.
- No Subscribe CTA. No Doom closer.
- Shorts stay full-bleed 9:16 with **0 bars, 0 blurred borders, 0 full pages**. One cropped panel at a time.
- **FULL STORY** dramatic reading + mega-cut format for full arcs: cold open straight into page 1, theatrical panel-by-panel narration plus brief transformative commentary, dedicated post-reading closer.
- Fast-cut eval formats must keep narration and cuts at a watchable pace. No **+45%** speedup.

Channel docs: [`channels/comic-panel-recaps/`](channels/comic-panel-recaps/README.md).

### StillWaterAfterDark (`@StillWaterAfterDark`)

- Daily tranquil nature ambience rotating world nature scenes with **non-repeating** visual compositions.
- **3-hour daily default** (**3–8 hour** overnight long-form), **1080p** **30 fps**, encoded at **4–5 Mbps**, plus a paired vertical Short.
- Gentle ambient motion. No jump scares, no host voice, zero Subscribe CTA.

Channel docs: [`channels/stillwater-after-dark/`](channels/stillwater-after-dark/README.md).

---

## 4. Related machine checks

| Check | Command |
|---|---|
| Pre-approval gate | `python3 scripts/pre_publish_check.py --stage pre-approval --manifest <release.json>` |
| Pre-publish gate | `python3 scripts/pre_publish_check.py --stage pre-publish --manifest <release.json>` |
| Channel preflight | `python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>` |
| Audio QA | `python3 scripts/audio_qa.py final.mp4 --json audio_qa.json` |
| Beat sync | `python3 scripts/validate_beats.py --build-dir <build>` |
| Privacy | `python3 scripts/check_privacy.py` |

Pipelines index: [`pipelines/README.md`](pipelines/README.md). Repo overview: [`README.md`](README.md).
