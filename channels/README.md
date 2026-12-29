# Channels

Each channel (or studio brand) gets its own folder with the same core files:

| File | What it holds |
|---|---|
| `README.md` | Quick metadata card: handle, channel ID, status, schedule, closer, links to the Style Guide and Runbook |
| `STYLE_GUIDE.md` | Channel feel and identity, tone boundaries, visual and audio standards, explicit Do's and Don'ts |
| `RUNBOOK.md` | Step-by-step production from idea/script -> optional punch-up -> visuals & animation -> audio & lip-sync (with audible-audio QA) -> assembly & QA -> pre-publish approval -> publish & spacing |
| `channel.json` | Machine-readable locked rules: slug, handle, language, status, closer, voices, video, audio, dub rules, approval. Used by [`scripts/preflight_check.py`](../scripts/preflight_check.py) |

## Mandatory startup files

Before any video build, follow [START_HERE.md](../START_HERE.md). Every channel has these files in addition to the ones below:

| File | What it holds |
|---|---|
| `RULES.md` | Rules of operation; wins if an older channel file differs |
| `VIDEO_STRUCTURE.md` | Hook, beat order, pacing, runtime, ending |
| `CREATION_GUIDE.md` | Step-by-step build with exact scripts |
| `DO_AND_DONTS.md` | Always-do and never-do rules |
| `REFERENCE/REFERENCE.md` | Text-only manifest of approved examples and voice scripts |

For a new channel, copy `channels/_TEMPLATE/`. Run `python3 tools/preflight.py <channel>` before building.

## Current channels
| Folder | Channel | Status |
|---|---|---|
| [multiverse-what-ifs](multiverse-what-ifs/README.md) | Multiverse What Ifs (@MultiverseWhatIfs) | Active |
| [crossover-clash](crossover-clash/README.md) | Crossover Clash (@CrossoverClashes) | Halted (Dec 23, 2026 — format overhaul pending) |
| [multiverso-que-pasaria-si](multiverso-que-pasaria-si/README.md) | Multiverso ¿Qué Pasaría Si? (@MultiversoQuePasariaSi) | Active, Spanish dubs on the 4-station line |
| [nuvo-cuts](nuvo-cuts/README.md) | Nuvo Cuts (@Nuvocuts) | On hold |
| [comic-panel-recaps](comic-panel-recaps/README.md) | Comics Lane Truth (@comicslanetruth) | Live: real-comic-panel Shorts on the 4-station line |
| [miami-moms](miami-moms/README.md) | Miami Moms (Sheyla's local parenting brand) | Active brand |
| [history-after-dark](history-after-dark/README.md) | History After Dark with Scarlett (@scarlettafterdk) | Paused |
| [stillwater-after-dark](stillwater-after-dark/README.md) | StillWaterAfterDark (@StillWaterAfterDark) | Active (Launching). Isolated on Studio Account B (Isolated — History & Experimental) |
| [flipped-classics](flipped-classics/README.md) | Flipped Classics (@FlippedClassics) | Terminated on YouTube |
| [untold-files](untold-files/README.md) | Untold Files (Instagram & X @getuntoldfiles) | Active brand, no YouTube yet |

| [streamer-clips](streamer-clips/README.md) | Streamer Clips | Planned |
| [what-if-you](what-if-you/README.md) | What If You | Planned |

Future studios (Comedy, News) get a new folder from the template below. New YouTube channels and profile refreshes follow the [Channel & Profile Setup Pipeline](../pipelines/channel-setup-pipeline.md).

## Rules that apply to every channel
- Spin-up and profile refresh go through the Channel & Profile Setup bot and the [7-stage pipeline](../pipelines/channel-setup-pipeline.md). Banner, avatar and bio need explicit owner approval before YouTube Studio is touched.
- Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, and Comics Lane Truth run the shared 4-station line: Script & Story -> (optional Comedy Studio punch-up) -> Visuals & Animation -> Audio & Lip-Sync -> Assembly & QA. Those channel bots own strategy, final QC, metadata, and publishing.
- Crossover Clash stays self-contained. Its channel bot owns the full production path.
- Every finished video passes the audible-audio QA gate (`skills/audio-and-lip-sync/studio-audible-audio-qa`).
- Before approval, run `python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>` against that channel's `channel.json`.
- Before shippable status, run the 1-to-1 beat-to-visual sync gates: `python3 scripts/validate_beats.py --build-dir <build>`, `python3 scripts/sync_qa_sheet.py --build-dir <build>`, and `python3 scripts/shippable_gate.py --build-dir <build>`. Missing `beats.json`, a stale `sync_qa_sheet.png`, or `sync_qa_verified` other than `true` fails the build.
- Every finished video goes to Gabriel in chat (video, thumbnail, title) for approval before publishing. Never auto-publish.
- Never delete a live video or comment unless Gabriel clearly says to.
- Paid generation (e.g. Runway credits) only when Gabriel explicitly approves it for that job.
- **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.** Masked characters (Doctor Doom, Doombots) keep a still metallic mask with voice-driven eye glow.

## Daily cadence (Gabriel, Dec 22, 2026)

Every active YouTube channel — Comics Lane Truth, Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, and Crossover Clash — ships:

- at least **1 long-form video per day**, ramping to **1–2/day**
- **2 daily Shorts** at **7:00 AM ET** and **5:00 PM ET**, with an **8-hour minimum gap**

Long-form 16:9 videos are **1920×1080**, **30 fps**, clean widescreen, **NO burned-in captions**, with a matching `.srt` track. Full lock: [`docs/STUDIO_STRATEGY.md`](../docs/STUDIO_STRATEGY.md).

## Packaging lock (Gabriel, Dec 22, 2026)

- Titles on every channel, Shorts and long-form: short, punchy, **<= 40 characters** (40 chars max), fully readable without truncating.
- Shorts thumbnails: every title word, badge, and key face stays inside the desktop-safe center vertical zone, at least **18%** from the top and bottom of the 9:16 frame.
- Paired Shorts pump their own full long-form episode. Do not tease a future Part 2 that is not live yet.
- Multiverse What Ifs blends Marvel cartoon/animated clips where they fit, including X-Men: The Animated Series ('92) and X-Men '97, especially Sinister Origin Story and X-Men / Age of Apocalypse storylines. Comics Lane Truth stays 100% real comic panels.

## Marvel workflow lock (Gabriel, Dec 25, 2026)

- **Comics Lane Truth** (`@comicslanetruth`, `UC0sx8Nhw-RDfvFj2TK7yDmg`) publishes the real-canon Short first, strictly issue-by-issue. Produce and publish *Secret Wars* #1, then #2, then #3, then #4, then #5, and so on. Never jump ahead to a later issue before the earlier parts are live.
- **Multiverse What Ifs** (`@MultiverseWhatIfs`, `UCRbYHjbJT5u35Bpfda4BSUA`) then publishes a genuine What-If Short spun directly off that Comics Lane Truth Short. **Multiverso ¿Qué Pasaría Si?** (`@MultiversoQuePasariaSi`, `UCXJit2g4C45BTTIlIadGiVQ`) mirrors the finished English What-If. Never publish a straight canon comic recap, or a fight that already happened in Marvel comics, on either What-If channel. Every Multiverse What Ifs video needs an unmistakable What-If divergence. A paired What-If Short cannot publish before its source Comics Lane Truth Short.
- **Multiverse What Ifs only:** mix short, transformative Marvel movie clips and classic Marvel cartoon/animated clips (*Avengers: Earth's Mightiest Heroes*, *X-Men*, *Fantastic Four*, *Spider-Man*, and similar) with comic panels and custom visuals. Multiverso keeps those clips only when they are already in the English master.
- **Comics Lane Truth picture:** 100% real Marvel Comics / WEBTOON panels. No movie clips, no cartoon/animated clips, no AI-generated comic art.
- Sequence ledger: [`docs/marvel_paired_pipeline.json`](../docs/marvel_paired_pipeline.json).
- Zero Subscribe CTA on these three channels. Titles stay <= 40 characters with zero hashtags. Every description ends with 3 to 5 targeted niche hashtags.

## Description hashtags (Gabriel, Dec 22, 2026)

Every video, Shorts and long-form, on every studio YouTube channel includes **3 to 5 targeted, niche-relevant hashtags at the bottom of the video description**. Never stuff hashtags into the video title. YouTube surfaces the first 3 description hashtags as clickable topic/discovery tags right above or below the title, which helps classify new channels and capture niche search/browse traffic without cluttering titles. Keep the count strictly between 3 and 5: never fewer than 3, never spammy.

## Channel closers (Gabriel, Dec 22, 2026)

Spoken Subscribe CTAs are **dropped** on every active YouTube channel. Every Short ends with a tight, story-specific closer that explains the stakes and either lands the mic-drop or pumps the exact next part. If the Short promotes a paired long-form episode, that closer pumps the same full episode, not a future Part 2 that is not live yet.

| Channel | Handle | Closer | Who may speak it |
|---|---|---|---|
| Multiverse What Ifs | @MultiverseWhatIfs | Story-specific last line. Doom gets the win or the final cold word. Zero Subscribe CTA | **Doctor Doom** for the final cold word |
| Multiverso ¿Qué Pasaría Si? | @MultiversoQuePasariaSi | Spanish story-specific last line. Zero Subscribe CTA | **Doctor Doom** for the final cold word |
| Crossover Clash | @CrossoverClashes | Story-specific closer that names the winner. Zero Subscribe CTA | This channel's narrator or declared winner voice. Never Doom's Multiverse line |
| Comics Lane Truth | @comicslanetruth | Story-specific closer that explains the stakes or pumps the next part. Zero Subscribe CTA | Narrator. Never Doom's line |
| History After Dark with Scarlett | @scarlettafterdk | `"Follow me... every map has a secret."` plus the follow end card | Scarlett Vale. Never Doom's line |
| StillWaterAfterDark | @StillWaterAfterDark | None spoken. Shorts funnel to the matching 3-hour upload or Live. Zero Subscribe CTA | No host voice |
| Every other channel or brand | see that folder | That channel's Style Guide / README only | Never a dropped Subscribe CTA from the four active YouTube channels |

---

## Template: `channels/<channel-slug>/README.md`

```markdown
# <Channel Name>

| Field | Value |
|---|---|
| Handle | @<handle> |
| Channel ID | <UC...> |
| Platform(s) | YouTube Shorts / Instagram / blog |
| Status | Active / On hold |
| Owner / studio | <studio bot> |
| Schedule | <cadence and times, ET> |
| Closer | "<story-specific closer, or none — follow the Channel closers table above>" |
| Comments | pinned / unpinned, posted from <channel> |

- Style Guide: [STYLE_GUIDE.md](STYLE_GUIDE.md)
- Runbook: [RUNBOOK.md](RUNBOOK.md)
```

## Template: `channels/<channel-slug>/STYLE_GUIDE.md`

```markdown
# <Channel Name> Style Guide

## Feel and identity
<one paragraph: what the channel is, who it is for, the signature character/voice>

## Tone boundaries
<humor level, language, topics to avoid>

## Visual standards
<format, resolution, fps, art style, character designs, motion, cuts, thumbnails>

## Audio standards
<voices, music source, loudness target, lip-sync rules>

**No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**

## Do's
- ...

## Don'ts
- ...
- Don't add or fix lip sync in post-processing on already-generated video.
```

## Template: `channels/<channel-slug>/RUNBOOK.md`

```markdown
# <Channel Name> Runbook

1. Idea & script (Station 1: Script & Story)
2. Optional punch-up (Comedy Studio)
3. Visuals & animation (Station 2): animate speaking characters' mouth movement natively while generating each shot
4. Audio & lip-sync + audible-audio QA (Station 3): voices, music, mix, masked-character eye-glow timing; no post-hoc lip sync
5. Assembly & QA (Station 4)
6. Pre-publish approval (Gabriel in chat: video, thumbnail, title)
7. Publish & spacing rules
8. After publishing (comment, logging, learnings)
```
