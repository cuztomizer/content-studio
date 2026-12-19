# Channels

Each channel (or studio brand) gets its own folder with the same core files:

| File | What it holds |
|---|---|
| `README.md` | Quick metadata card: handle, channel ID, status, schedule, closer, links to the Style Guide and Runbook |
| `STYLE_GUIDE.md` | Channel feel and identity, tone boundaries, visual and audio standards, explicit Do's and Don'ts |
| `RUNBOOK.md` | Step-by-step production from idea/script -> optional punch-up -> visuals & animation -> audio & lip-sync (with audible-audio QA) -> assembly & QA -> pre-publish approval -> publish & spacing |
| `channel.json` | Machine-readable locked rules: slug, handle, language, status, closer, voices, video, audio, dub rules, approval. Used by [`scripts/preflight_check.py`](../scripts/preflight_check.py) |

## Current channels
| Folder | Channel | Status |
|---|---|---|
| [multiverse-what-ifs](multiverse-what-ifs/README.md) | Multiverse What Ifs (@MultiverseWhatIfs) | Active |
| [crossover-clash](crossover-clash/README.md) | Crossover Clash (@CrossoverClashes) | Active, posts need Gabriel's OK |
| [multiverso-que-pasaria-si](multiverso-que-pasaria-si/README.md) | Multiverso ¿Qué Pasaría Si? (@MultiversoQuePasariaSi) | Active, Spanish dubs |
| [comics-lane-truth](comics-lane-truth/README.md) | Comics Lane Truth (@comicslanetruth) | Active, no CTA / no Doom closer |
| [nuvo-cuts](nuvo-cuts/README.md) | Nuvo Cuts (@Nuvocuts) | On hold |
| [miami-moms](miami-moms/README.md) | Miami Moms (Sheyla's local parenting brand) | Active brand |
| [history-after-dark](history-after-dark/README.md) | History After Dark with Scarlett (@scarlettafterdk) | Active |
| [flipped-classics](flipped-classics/README.md) | Flipped Classics (@FlippedClassics) | Terminated on YouTube |
| [untold-files](untold-files/README.md) | Untold Files (Instagram & X @getuntoldfiles) | Active brand, no YouTube yet |
| [comic-panel-recaps](comic-panel-recaps/README.md) | Comic-panel recap channel (handle TBD) | Planned: draft Style Guide and Runbook only |

Future studios (Comedy, News) get a new folder from the template below.

## Rules that apply to every channel
- Run the 4-station line: Script & Story -> (optional Comedy Studio punch-up) -> Visuals & Animation -> Audio & Lip-Sync -> Assembly & QA.
- Every finished video passes the audible-audio QA gate (`skills/audio-and-lip-sync/studio-audible-audio-qa`).
- Before approval, run `python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>` against that channel's `channel.json`.
- Every finished video goes to Gabriel in chat (video, thumbnail, title) for approval before publishing. Never auto-publish.
- Never delete a live video or comment unless Gabriel clearly says to.
- Paid generation (e.g. Runway credits) only when Gabriel explicitly approves it for that job.
- **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.** Masked characters (Doctor Doom, Doombots) keep a still metallic mask with voice-driven eye glow.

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
| Closer | "<exact subscribe line>" |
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
