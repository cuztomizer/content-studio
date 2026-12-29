# Start Here — Mandatory Gate for Every Video Build

**No script, render, sourcing or generation step begins until this gate is complete.** This applies to every channel, every new video, every rebuild, dub, Long-form, Short and ambience video.

## 1. Load the repo

```bash
cd /workspace/content-studio
git pull --ff-only
```

If the repo is not on your machine, clone [cuztomizer/content-studio](https://github.com/cuztomizer/content-studio) first. If the pull fails, resolve it before building; don't build from memory.

## 2. Read in this order

Pick one channel slug from the table below.

1. **`START_HERE.md`** (this file).
2. **`channels/<channel>/RULES.md`** — the channel's rules of operation.
3. **`channels/<channel>/VIDEO_STRUCTURE.md`** — hook, beats, pacing, runtime and ending.
4. **`channels/<channel>/CREATION_GUIDE.md`** — the build steps and exact scripts.
5. **`channels/<channel>/DO_AND_DONTS.md`** — always-do and never-do rules.
6. **`channels/<channel>/REFERENCE/REFERENCE.md`** — approved examples and the exact voice scripts. Open or watch the relevant references.
7. **`docs/NARRATOR_VOICE_LOCK.md`** — the English narrator lock.
8. The channel's own remaining style files listed under **Style files to load** in its `RULES.md` (`LANE.md`, `STYLE_GUIDE.md`, `RUNBOOK.md`, `channel.json`, as applicable).

## 3. Run preflight and confirm

```bash
python3 tools/preflight.py <channel>
```

If it exits non-zero, stop. The script only checks that the files exist; it does not replace reading them. After reading, print a short confirmation in the build log, for example:

```text
Startup confirmed
Channel: <channel>
Voice settings: <voice>, rate <rate>, pitch <pitch>
Style files loaded: <files>
```

## Build briefs and channel isolation

- Every build brief points **only to that channel's folder**, `channels/<channel>/`, plus this startup file and the shared `docs/NARRATOR_VOICE_LOCK.md`. Never write a generic brief or combine style files from several channels.
- Example brief: `Build for channels/multiverse-what-ifs/. Follow START_HERE.md and channels/multiverse-what-ifs/RULES.md.`
- Cross-channel assets are forbidden unless the channel's own files explicitly allow them.
- Corner counters, text pills and tags belong **only to Nuvo Cuts**.
- Generated still images are retired everywhere, including slideshows and zooms over generated stills.
- Multiverse What Ifs uses real movie/trailer clips and real comic panels. Stories weave in real comic book lore.
- Before rendering, print the actual narrator voice, rate and pitch. Stop and flag any drift from the lock.
- If a needed item is marked **TODO: confirm with Gabriel**, ask Gabriel before continuing with that item.
- This repo is **public**. Never commit Marvel footage, trailer stills, comic pages or other copyrighted media. Keep them in OneDrive (`Content Studio/`) or on the box.

## Channels

| Channel | Rules | Reference |
|---|---|---|
| Multiverse What Ifs | [RULES](channels/multiverse-what-ifs/RULES.md) | [REFERENCE](channels/multiverse-what-ifs/REFERENCE/REFERENCE.md) |
| Multiverso ¿Qué Pasaría Si? | [RULES](channels/multiverso-que-pasaria-si/RULES.md) | [REFERENCE](channels/multiverso-que-pasaria-si/REFERENCE/REFERENCE.md) |
| Comics Lane Truth | [RULES](channels/comic-panel-recaps/RULES.md) | [REFERENCE](channels/comic-panel-recaps/REFERENCE/REFERENCE.md) |
| Nuvo Cuts | [RULES](channels/nuvo-cuts/RULES.md) | [REFERENCE](channels/nuvo-cuts/REFERENCE/REFERENCE.md) |
| StillWaterAfterDark | [RULES](channels/stillwater-after-dark/RULES.md) | [REFERENCE](channels/stillwater-after-dark/REFERENCE/REFERENCE.md) |
| Crossover Clash (halted) | [RULES](channels/crossover-clash/RULES.md) | [REFERENCE](channels/crossover-clash/REFERENCE/REFERENCE.md) |
| History After Dark (paused) | [RULES](channels/history-after-dark/RULES.md) | [REFERENCE](channels/history-after-dark/REFERENCE/REFERENCE.md) |
| Streamer Clips (planned) | [RULES](channels/streamer-clips/RULES.md) | [REFERENCE](channels/streamer-clips/REFERENCE/REFERENCE.md) |
| What If You (planned) | [RULES](channels/what-if-you/RULES.md) | [REFERENCE](channels/what-if-you/REFERENCE/REFERENCE.md) |
| Untold Files | [RULES](channels/untold-files/RULES.md) | [REFERENCE](channels/untold-files/REFERENCE/REFERENCE.md) |
| Miami Moms | [RULES](channels/miami-moms/RULES.md) | [REFERENCE](channels/miami-moms/REFERENCE/REFERENCE.md) |
| Flipped Classics (terminated) | [RULES](channels/flipped-classics/RULES.md) | [REFERENCE](channels/flipped-classics/REFERENCE/REFERENCE.md) |

If a channel has no folder here, **stop**: create and approve its folder before building.

## New channels

Copy `channels/_TEMPLATE/` to `channels/<channel-slug>/`, fill in every file, get Gabriel's approval, add the channel to the table above and to [channels/README.md](channels/README.md), and run `python3 tools/preflight.py <channel-slug>`. Also follow the [Channel & Profile Setup Pipeline](pipelines/channel-setup-pipeline.md). Never build directly from the template.
