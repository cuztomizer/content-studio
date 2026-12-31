# content-studio

Shared skills, workflows, and production-line tooling for Gabriel Jimenez's content studios (Multiverse, History, Comedy, Hollywood, Music, News) and channel brands.

## Channel & Profile Setup

Before a channel enters the production line, the **Channel & Profile Setup** bot runs the [7-stage Channel & Profile Setup Pipeline](pipelines/channel-setup-pipeline.md): concept brief, OneDrive and repo provisioning, banner and avatar QA, bio and schedule, owner review, YouTube Studio rollout, and handoff. It reports to Content Creation Lead, alongside the four production stations. Reusable checklist: [New Channel Launch Checklist](pipelines/new-channel-launch-checklist.md). Skill: [`studio-channel-profile-setup`](skills/channel-and-profile-setup/studio-channel-profile-setup).

## The 4-station production line

The shared 4-station production line covers **Multiverse What Ifs**, **Multiverso ¿Qué Pasaría Si?**, and **Comics Lane Truth**. **Crossover Clash** stays self-contained: its channel bot owns that channel's full production path.

On the 4-station line, every video moves through four stations, orchestrated by the studio bot:

| # | Station | Bot | What it does | Folder |
|---|---|---|---|---|
| 1 | Script & Story | Script & Story | Comics Lane Truth straight-canon full-issue walkthroughs and Shorts scripts, strictly issue-by-issue; Multiverse What Ifs genuine-twist What-If scripts only; format pick, beat-by-beat script, hook, titles, thumbnail concept, description, comment draft | [`skills/script-and-story`](skills/script-and-story) |
| – | Optional punch-up | Comedy Studio | Punchier lines and hooks | – |
| 2 | Visuals & Animation | Visuals & Animation | Capture and render real comic-panel footage once for the flywheel (Comics Lane Truth canon first, then reused by Multiverse What Ifs and mirrored in Spanish by Multiverso with zero duplicate video generation). Multiverse What Ifs also blends MCU clips and Marvel cartoon/animated clips. Comics Lane Truth stays panels only. On-model character stills and clips (1080x1920), calm motion, bridged cuts, custom vertical thumbnail, **native generation-time mouth movement for speaking characters** | [`skills/visuals-and-animation`](skills/visuals-and-animation) |
| 3 | Audio & Lip-Sync | Audio & Lip-Sync | Voiceover/TTS, YouTube Audio Library music, SFX, -14 LUFS mix, voice-driven eye-glow timing for masked characters, **mandatory audible-audio QA**. No post-hoc lip sync | [`skills/audio-and-lip-sync`](skills/audio-and-lip-sync) |
| 4 | Assembly & QA | Assembly & QA | Final 1080x1920 30 fps export, captions, full video + audio QA | [`skills/assembly-and-qa`](skills/assembly-and-qa) |
| ✓ | Pre-publish approval | Gabriel | Finished video, thumbnail and title go to Gabriel in chat. Nothing publishes without his OK | – |

**Lip-sync rule (permanent, Dec 18, 2026):** No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing. Masked characters (Doctor Doom, Doombots) keep a completely still metallic mask with voice-driven eye glow on the spoken words.

**Studio strategy lock (Gabriel, Dec 22, 2026):** Every active YouTube channel ships at least **1 long-form video per day** (ramping to 1–2/day) plus **2 daily Shorts** at **7:00 AM ET** and **5:00 PM ET**, with an 8-hour minimum gap. The goal, per channel, is 1,000 subscribers plus: 4,000 public long-form hours (12 months) or 10M Shorts views (90 days); from Feb 1, 2027, 8,000 hours (365 days) or 20M (90 days). Comics Lane Truth builds the straight-canon full-issue walkthrough first from `marvelcomicsapp.com` panels, strictly issue-by-issue; Multiverse What Ifs reuses those face-safe panels plus short transformative movie clips and Marvel cartoon/animated clips for genuine What-If twists; Multiverso mirrors the finished English What-If video with Spanish VO, captions, and thumbnail only. Comics Lane Truth, Multiverse What Ifs, and Multiverso run on the shared 4-station line. Channel bots on that line own strategy, final QC, metadata, and publishing.

**What-If twist lock (Gabriel, Dec 22, 2026):** When Multiverse What Ifs or Multiverso reuses Comics Lane Truth comic-panel footage for a paired long-form episode, Script & Story verifies exact comic canon and the current market (MCU movies, trailers, news) and builds a genuine What-If twist. Every What-If pitch starts with a one-line **Canon vs. Twist** check. Never a thin canon retelling with MCU characters swapped in.

**Closer rule (Gabriel, Dec 22, 2026):** Spoken Subscribe CTAs are dropped on Multiverse What Ifs, Multiverso ¿Qué Pasaría Si?, Comics Lane Truth, and Crossover Clash. Every Short ends with a tight, story-specific closer that explains the stakes and either lands the mic-drop (Doctor Doom gets the win / final cold word on Multiverse What Ifs) or pumps the exact next part. When a Short promotes a paired long-form episode, the closer pumps that same full episode, not a future Part 2 that is not live yet. Full closer table: [`channels/README.md`](channels/README.md). Locked strategy: [`docs/STUDIO_STRATEGY.md`](docs/STUDIO_STRATEGY.md).

**Packaging lock (Gabriel, Dec 22, 2026):** Keep YouTube titles short, punchy, and <= 40 characters on every channel, for Shorts and long-form. Shorts thumbnails keep every title word, badge, and key face inside the desktop-safe center vertical zone, with at least 18% margin from the top and bottom of the 9:16 frame. Hybrid channels blend X-Men: The Animated Series ('92) and X-Men '97 clips where they fit, especially for the Sinister Origin Story Series and X-Men / Age of Apocalypse storylines.

**Description hashtags lock (Gabriel, Dec 22, 2026):** Every video, Shorts and long-form, on every studio YouTube channel includes **3 to 5 targeted, niche-relevant hashtags at the bottom of the video description**. Never stuff hashtags into the video title. YouTube surfaces the first 3 description hashtags as clickable topic/discovery tags right above or below the title, which helps classify new channels and capture niche search/browse traffic without cluttering titles. Keep the count strictly between 3 and 5: never fewer than 3, never spammy.

**Marvel workflow lock (Gabriel, Dec 25, 2026):** Comics Lane Truth (`@comicslanetruth`, `UC0sx8Nhw-RDfvFj2TK7yDmg`) covers real Marvel comic canon first, strictly issue-by-issue (Secret Wars #1, then #2, #3, #4, #5…). Never jump ahead before earlier parts are produced and published. Multiverse What Ifs (`@MultiverseWhatIfs`, `UCRbYHjbJT5u35Bpfda4BSUA`) and Multiverso ¿Qué Pasaría Si? (`@MultiversoQuePasariaSi`, `UCXJit2g4C45BTTIlIadGiVQ`) spin genuine alternate-timeline What-If twists off those canon stories. They never publish straight canon comic recaps or fights that already happened in Marvel comics. The paired Short-first pipeline is: Comics Lane Truth publishes the canon Short first, then Multiverse What Ifs publishes a genuine What-If Short spun off that exact Short. Multiverse What Ifs mixes short, transformative Marvel movie clips and classic Marvel cartoon/animated clips (*Avengers: Earth's Mightiest Heroes*, *X-Men*, *Fantastic Four*, *Spider-Man*, and similar) with comic panels and custom visuals. Comics Lane Truth stays 100% real Marvel Comics / WEBTOON panels: no movie clips, no cartoon clips, no AI-generated comic art. Ledger: [`docs/marvel_paired_pipeline.json`](docs/marvel_paired_pipeline.json). Zero Subscribe CTA, titles <= 40 characters with no hashtags, and 3–5 description hashtags stay locked on these three channels.

## Before publishing

**Mandatory for every channel:** complete the [publish checklist](docs/PUBLISH_CHECKLIST.md), whichever method is used to upload. Every build must contain a custom thumbnail in that channel's style. Run `python3 scripts/preflight_check.py --channel <slug> --publish-dir <build-dir> --format short` (or `--format long-form`) before uploading. Include the thumbnail upload in every upload brief, and do not mark a publish done until the YouTube Studio Details page shows the custom thumbnail wherever the channel supports one.

## Repository layout

```
README.md
personas/              versioned per-bot persona files, loaded at execution time
  README.md            runtime injection workflow, catalog, and lane boundaries
scripts/
  load_persona.py      fetch a persona by slug (`--list` / `--slug <slug>`)
  preflight_check.py   validates an episode manifest against a channel's channel.json
  validate_beats.py    fail a video build without valid 1-to-1 beats.json sync
  sync_qa_sheet.py     generate sync_qa_sheet.png with the spoken sentence under each frame
  shippable_gate.py    refuse shippable status unless beat-sync gates pass and a valid thumbnail exists
  check_privacy.py     fail CI on private emails, phone numbers, vault IDs, tokens, or bot UUIDs
  validate_evals.py    validate the Tests & Evals registry (`docs/evals.json`)
  validate_marvel_pipeline.py  validate the Secret Wars paired Short-first ledger
  release_calendar.py  build and check the read-only release calendar (`docs/calendar.json`)
  release_calendar_join.py  the join of a private reader's scheduled rows to that calendar (a pure function)
  refresh_references.py  re-read public numbers for the reference library and re-rank it
  genvideo.py          shot list -> Nano Banana stills -> Kling clips, per video, cost shown first (docs/GENVIDEO.md)
  genvideo_core/       its parts: shot list, Keychain keys, API clients, fakes, plan, runner, price catalog
tests/
  test_load_persona.py loader and persona-catalog checks
  test_preflight_check.py  preflight unit tests and example valid/invalid manifests
  test_check_privacy.py privacy scanner unit tests
  test_json_files.py   tracked JSON parse checks
  test_release_calendar.py  release calendar rules, contract, fixtures and the committed `docs/calendar.json`
  test_release_calendar_join.py  the private-row join and its fixture pairs
  test_calendar_page.py  house rules of the release calendar page (`docs/calendar.html`)
  browser/calendar_page_check.mjs  browser check of that page, run by hand (needs Playwright; not in CI)
  test_refresh_references.py  reference-library ranking, validation and catalog checks
  test_audio_qa.py     audible-audio gate on tiny clips built with ffmpeg (skipped without it)
  test_genvideo.py     genvideo against fake Nano Banana and Kling servers (no network, no keys, $0)
productions/           one shot list per generated video; media files are ignored, never committed
  santa-doom/          Santa Doom parody: 3 Nano Banana edits, 4 Kling 3.0 clips
skills/
  skills.json          catalog: every skills.sh source, URL, install command, license, notes
  install-skills.sh    prints the install commands (add --run to install)
  channel-and-profile-setup/
  script-and-story/
  visuals-and-animation/
  audio-and-lip-sync/
  assembly-and-qa/
pipelines/
  README.md            pipeline index
  channel-setup-pipeline.md
  new-channel-launch-checklist.md
references/            reference videos Gabriel sends, by sector, ranked by views per day
  README.md            how to add a reference, fields, tag vocabulary, sector index
  catalog.json         one object per reference: public numbers, per-day rate, rank, format tags
  RANKED.md            ranked tables, written by scripts/refresh_references.py
  comics/ politics/ gaming/ comedy/ celebrity-clips/ history/ finance/ other/
channels/
  README.md            channel index + Style Guide / Runbook template
  multiverse-what-ifs/
  crossover-clash/
  multiverso-que-pasaria-si/
  comic-panel-recaps/    Comics Lane Truth (@comicslanetruth)
  nuvo-cuts/
  miami-moms/
  history-after-dark/
  mythic-sanctums/     Mythic Sanctums (@MythicSanctums)
  stillwater-after-dark/   StillWaterAfterDark (@StillWaterAfterDark)
  flipped-classics/
  untold-files/
handoffs/              async notes between Content Creation Lead and Claude/Arbiter
  README.md, to-arbiter/, from-arbiter/
wiki/                  Markdown LLM wiki for studio bots (git as source of truth)
  index.md             wiki entry point
  channel-phone-map.md label-only YouTube phone-verification slot map
docs/                  GitHub Pages observability dashboard + studio docs
  index.html, data.json, evals.json, marvel_paired_pipeline.json
  tests-and-evals.md   format-experiment workflow, metric windows, and verdicts
  ACCOUNT_GROUPINGS.md
  ARCHITECTURE.md
  YOUTUBE_GROWTH_PLAYBOOK.md
scripts/
  refresh_observability.py   public YouTube metrics refresh (stdlib only)
  console_feed.py            pushes each new docs/data.json to the owner's private console (stdlib only)
  yt_analytics_oauth_setup.py  one-time YouTube Analytics OAuth helper
.github/workflows/
  ci.yml                     pytest, JSON validation, and privacy scan on PRs and main
  refresh-observability.yml  refreshes docs/data.json every 30 minutes, then pushes it to the console
  console-feed.yml           manual console push: latest, backfill of every version, or dry run
```

Each channel folder has `README.md` (metadata card), `STYLE_GUIDE.md` (identity, tone, visual/audio standards, Do's and Don'ts) and `RUNBOOK.md` (step-by-step production through approval and publishing). Production channels also lock machine-readable rules in `channel.json` (closer, voices, video, audio, dub, approval).

## Studio docs
- [Mandatory Publish Checklist](docs/PUBLISH_CHECKLIST.md): custom thumbnail requirements, per-channel capabilities, upload briefs, and post-upload verification for every channel.
- [Studio wiki](wiki/index.md): Markdown LLM wiki entry point for studio bots. Label-only YouTube phone-verification map: [wiki/channel-phone-map.md](wiki/channel-phone-map.md).
- [Channel & Account Groupings](docs/ACCOUNT_GROUPINGS.md): which channels share a Google account (non-PII labels only), the terminated-account case study, and the Account Isolation Rule.
- [Studio Strategy Lock (Dec 22, 2026; Marvel workflow Dec 25, 2026)](docs/STUDIO_STRATEGY.md): daily long-form cadence, per-channel 1,000 subscribers plus the 4,000/8,000 watch-hour and Shorts-view bars, comic-panel reuse flywheel, issue-by-issue Comics Lane Truth canon, What-If-only Multiverse channels, movie-clip and cartoon-clip mix on Multiverse What Ifs, chapter retention, story-specific Shorts closers, dropped Subscribe CTAs, short titles, desktop-safe thumbnails, paired-episode pumps, and 3–5 description hashtags.
- [Marvel paired Short-first pipeline](docs/MARVEL_PAIRED_PIPELINE.md): Secret Wars (2015) Comics Lane Truth Parts 1–9 and the paired Multiverse What Ifs spin-offs. Ledger: [`docs/marvel_paired_pipeline.json`](docs/marvel_paired_pipeline.json). Validator: `python3 scripts/validate_marvel_pipeline.py`.
- [YouTube Growth & Monetization Playbook](docs/YOUTUBE_GROWTH_PLAYBOOK.md): combined 3-video study of packaging, hooks, retention, cadence, and per-channel scriptwriting application. Standing reference for Script & Story.
- [Secret Wars (2015) Master Bible](docs/SECRET_WARS_2015_BIBLE.md): verified Hickman/Ribić canon for Comics Lane Truth, plus a separate *Avengers: Doomsday* comparison lane for Multiverse What Ifs.
- [Doctor Doom Saga: Master Storyline, Curated Comics & Episode Plan](docs/DOCTOR_DOOM_SAGA_PLAN.md): 10-chapter Marvel Recap spine, 12-episode comics roadmap, season plot arc, Station 1 dossiers for *Triumph and Torment*, *Children's Crusade*, and *Secret Wars*, and the two-lane flywheel rules.
- [Doctor Doom research bank](docs/research/doctor-doom/README.md): full story bank, *Triumph and Torment* and *Children's Crusade* dossiers, and clean Marvel Recap transcripts.
- [Mister Sinister Saga Study](docs/MISTER_SINISTER_SAGA_STUDY.md): Phase 1 canon study, *X-Men: TAS* / *X-Men '97* clip map, and two-lane season map.
- [Interim Architecture: Direct Path](docs/ARCHITECTURE.md): the locked Dec 19, 2026 setup. Content Creation Lead runs production, observability and this Markdown vault; Arbiter connects directly to `content-studio` (no Marketiz in the middle yet), runs the Mongo + Qdrant learning layer, and writes approved learnings back into the Markdown knowledge base. The Channel & Profile Setup bot reports to Content Creation Lead.
- [genvideo: Nano Banana stills and Kling clips from one shot list](docs/GENVIDEO.md): how to write a shot list, store the two keys in the Mac's Keychain, read the cost estimate, approve stills, and collect clips. Paid runs, uploads and posts wait for Gabriel's yes.
- [Channel & Profile Setup Pipeline](pipelines/channel-setup-pipeline.md): 7-stage runbook for spinning up or refreshing a YouTube channel, plus the [New Channel Launch Checklist](pipelines/new-channel-launch-checklist.md).
- [Handoffs: Content Creation Lead ↔ Claude/Arbiter](handoffs/README.md): async two-way notes, benchmark studies and findings in `handoffs/to-arbiter/`; rule, Style Guide and skill updates come back as Pull Requests for Content Creation Lead to review.
- [Tests & Evals](docs/tests-and-evals.md): how to open a format experiment, isolate changed variables, log 24h / 72h / 7d metrics, and record `adopt`, `iterate`, or `drop`. Registry: [`docs/evals.json`](docs/evals.json). Dashboard section: [Tests & Evals](https://cuztomizer.github.io/content-studio/#evals).
- [Observability dashboard](https://cuztomizer.github.io/content-studio/) (data feed: [`docs/data.json`](docs/data.json); eval feed: [`docs/evals.json`](docs/evals.json)). Each channel in `docs/data.json` has `active: true|false` plus an optional `status_note`. That pair is the dashboard source of truth for Active/Inactive: flip `active` by hand, keep `status` as the YouTube lifecycle label (`Active`, `On hold`, `Terminated`, `Onboarding`), and the next Pages publish uses the new value. Refresh preserves both fields. Active channels are scored against the daily target of 2 Shorts + 1 long-form; inactive channels stay listed, greyed out, and out of Today totals. GitHub Actions refreshes that feed every 30 minutes from public YouTube pages. Optional YouTube Analytics OAuth secrets fill rolling 365-day long-form watch hours with no daily AI token cost; setup is in [YouTube Analytics watch hours](docs/YT_ANALYTICS_SETUP.md). Channel-level watch-hour totals may be published on that dashboard. You can also run **Refresh observability dashboard** from the Actions tab. The dashboard scores each YouTube channel separately against the 1,000-subscriber, 20M rolling 90-day Shorts views, and 4,000h / 8,000h watch-hour monetization goals. Daily long-form is the studio path for those watch hours. It also tracks per-channel Shorts and long-form RPM/CPM, with industry benchmark projections kept separate from actual YouTube Studio revenue. Projected revenue is shown three ways: **per day** from live public view velocity, a **30-day run-rate**, and the **lifetime cumulative** benchmark total. Daily views use a 28-day trailing window, or days since first upload when a channel is younger than that window. Studio actuals stay `null` / `Pre-monetization` until a channel unlocks YPP. A sector table compares typical US RPM and CPM ranges across Comics, Gaming, Quick Comedy, Politics, Celebrity/Streamer Clips, History, and Finance.

## Skills catalog

Vendored skills are copied from their upstream GitHub repos. Each folder has a `SOURCE.md` with the skills.sh URL, upstream commit, install command and license. Install counts are what skills.sh showed on Dec 18, 2026.

### Station 1: Script & Story
| Skill | Source | skills.sh installs | Type |
|---|---|---|---|
| [studio-shorts-script-brief](skills/script-and-story/studio-shorts-script-brief) | custom | – | Custom studio skill |
| [short-form-video-script](skills/script-and-story/short-form-video-script) | social-media-skills/skills | 5.4K | skills.sh |
| [hook-writer](skills/script-and-story/hook-writer) | social-media-skills/skills | 4.5K | skills.sh |
| [storytelling-and-narrative](skills/script-and-story/storytelling-and-narrative) | social-media-skills/skills | 2.9K | skills.sh |
| [youtube-shorts](skills/script-and-story/youtube-shorts) | social-media-skills/skills | 3.7K | skills.sh |
| [scripting-and-storyboarding](skills/script-and-story/scripting-and-storyboarding) | social-media-skills/skills | 3.0K | skills.sh |
| [copywriting-hooks](skills/script-and-story/copywriting-hooks) | samber/cc-skills | 7.3K | skills.sh |
| [short-drama-write](skills/script-and-story/short-drama-write) | zenstory-ai/drama-skills | 5.4K | skills.sh (Chinese) |
| [sw-sitcom-comedy](skills/script-and-story/sw-sitcom-comedy) | jtydhr88/screenwriting-skills | 736 | skills.sh (Chinese) |

### Station 2: Visuals & Animation
| Skill | Source | skills.sh installs | Type |
|---|---|---|---|
| [studio-character-consistency-and-thumbnails](skills/visuals-and-animation/studio-character-consistency-and-thumbnails) | custom | – | Custom studio skill |
| [thumbnail-design](skills/visuals-and-animation/thumbnail-design) | social-media-skills/skills | 3.0K | skills.sh |
| [youtube-thumbnail](skills/visuals-and-animation/youtube-thumbnail) | charlie947/social-media-skills | 3.0K | skills.sh |
| [higgsfield-youtube-thumbnail](skills/visuals-and-animation/higgsfield-youtube-thumbnail) | higgsfield-ai/skills | 184.7K | skills.sh (vendor CLI) |
| [character-consistency](skills/visuals-and-animation/character-consistency) | svenkatreddy/universal-video-skills | 162 | skills.sh |
| [baoyu-comic](skills/visuals-and-animation/baoyu-comic) | jimliu/baoyu-skills | 31.3K | skills.sh |
| [animation-principles](skills/visuals-and-animation/animation-principles) | iart-ai/motion-design-skills | 11.5K | skills.sh |
| [short-drama-storyboard](skills/visuals-and-animation/short-drama-storyboard) | zenstory-ai/drama-skills | 5.9K | skills.sh (Chinese) |

### Station 3: Audio & Lip-Sync
| Skill | Source | skills.sh installs | Type |
|---|---|---|---|
| [studio-audible-audio-qa](skills/audio-and-lip-sync/studio-audible-audio-qa) | custom | – | Custom studio skill + `scripts/audio_qa.py` |
| [studio-masked-character-lipsync](skills/audio-and-lip-sync/studio-masked-character-lipsync) | custom | – | Custom studio skill |
| [text-to-speech](skills/audio-and-lip-sync/text-to-speech) | elevenlabs/skills | 31.1K | skills.sh (official) |
| [speech-to-text](skills/audio-and-lip-sync/speech-to-text) | elevenlabs/skills | 22.3K | skills.sh (official) |
| [dubbing](skills/audio-and-lip-sync/dubbing) | elevenlabs/skills | 13.0K | skills.sh (official) |
| [sound-effects](skills/audio-and-lip-sync/sound-effects) | elevenlabs/skills | 24.4K | skills.sh (official) |
| [ai-voiceover](skills/audio-and-lip-sync/ai-voiceover) | social-media-skills/skills | 2.3K | skills.sh |
| [audio-mixing](skills/audio-and-lip-sync/audio-mixing) | iamaanahmad/agents-video-editing-skills | 435 | skills.sh |
| [audio-mixing-mastering](skills/audio-and-lip-sync/audio-mixing-mastering) | calesthio/generative-media-skills | 1.3K | skills.sh |
| [lipsync](skills/audio-and-lip-sync/lipsync) | prime-skills/runcomfy-agent-skills | 399.2K | skills.sh (vendor CLI) |
| [media-use](skills/audio-and-lip-sync/media-use) | heygen-com/hyperframes | 1.9M | skills.sh (official) |

### Station 4: Assembly & QA
| Skill | Source | skills.sh installs | Type |
|---|---|---|---|
| [studio-final-assembly-qa](skills/assembly-and-qa/studio-final-assembly-qa) | custom | – | Custom studio skill |
| [remotion-best-practices](skills/assembly-and-qa/remotion-best-practices) | remotion-dev/skills | 1.1M | skills.sh (official) |
| [remotion-captions](skills/assembly-and-qa/remotion-captions) | remotion-dev/skills | 615.5K | skills.sh (official) |
| [remotion-render](skills/assembly-and-qa/remotion-render) | remotion-dev/skills | 619.6K | skills.sh (official) |
| [ffmpeg](skills/assembly-and-qa/ffmpeg) | digitalsamba/agent-video-toolkit | 23.0K | skills.sh |
| [ffmpeg-skill](skills/assembly-and-qa/ffmpeg-skill) | kajisho5/ffmpeg-skill | 6.1K | skills.sh |
| [vertical-shorts](skills/assembly-and-qa/vertical-shorts) | iamaanahmad/agents-video-editing-skills | 411 | skills.sh |
| [youtube-publishing-and-metadata](skills/assembly-and-qa/youtube-publishing-and-metadata) | social-media-skills/skills | 2.4K | skills.sh |
| [youtube-seo](skills/assembly-and-qa/youtube-seo) | kostja94/marketing-skills | 5.2K | skills.sh |
| [short-drama-review](skills/assembly-and-qa/short-drama-review) | zenstory-ai/drama-skills | 5.3K | skills.sh (Chinese) |
| character-animation-qa | openmontageinc/openmontage | 3.3K | skills.sh, reference only (AGPL-3.0, not copied) |

### Channel & Profile Setup
| Skill | Source | Type |
|---|---|---|
| [studio-channel-profile-setup](skills/channel-and-profile-setup/studio-channel-profile-setup) | custom | Custom studio skill |

### Gaps filled with custom studio skills
- **Lip-sync for masked characters** (still Doom mask + eye glow) and phone-size mouth visibility: no skills.sh skill covers this.
- **Audible-audio QA gate**: vendored mixing skills give loudness targets, but none is a pass/fail check that a final file actually has audible audio.
- **Studio handoffs, approval and spacing rules**: specific to this production line.
- **Channel & profile setup**: banner safe-zone QA, avatar circular-crop QA, owner review before YouTube Studio, and production handoff.

### Not included
See `excluded` in [`skills/skills.json`](skills/skills.json): skills listed on skills.sh whose files are gone from GitHub (`hyperframes-audio`, `embedded-captions`, Runway `rw-generate-video`), duplicated vendor CLI wrappers, and the AGPL skill.

## Personas
Every production-lane bot, each channel bot, and the independent PR Reviewer has a dedicated persona in [`personas/`](personas/README.md). At execution time the bot loads `personas/<slug>.md` with [`scripts/load_persona.py`](scripts/load_persona.py) and injects that text before doing any work. Station 1, the Upstream Comic Lore & Story Architect, researches real Marvel comics first, writes Comics Lane Truth's straight-canon full-issue walkthroughs and Shorts scripts, and writes Multiverse What Ifs' genuine-twist What-If scripts. Station 2 captures the real comic-panel footage once for the flywheel. The PR Reviewer never authors feature PRs; it independently checks CI, the privacy gate, and Gabriel's locked studio rules before returning APPROVE or REQUEST CHANGES.

GitHub Actions CI (`.github/workflows/ci.yml`) runs on pull requests targeting `main` and on pushes to `main`. It executes `pytest` across the repo, validates every tracked `.json` file, and runs [`scripts/check_privacy.py`](scripts/check_privacy.py).

## Rebuild the release calendar

The [release calendar](docs/calendar.html) is read-only. It draws [`docs/calendar.json`](docs/calendar.json), which [`scripts/release_calendar.py`](scripts/release_calendar.py) builds from four things already in this repo: the public uploads in `docs/data.json`, the roster and slot periods in [`docs/calendar_config.json`](docs/calendar_config.json), the paired ledger, and each `channels/*/channel.json` (read only to warn about drift). It reads no private source, no network and no clock: "now" is the feed's own refresh time, so the same inputs give the same bytes. The design is in [`docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md`](docs/RELEASE_CALENDAR_AND_WRITERS_ROOM.md).

Nothing rebuilds the file on its own yet, so after a refresh of `docs/data.json` it is rebuilt in a pull request:

1. Run `python3 scripts/release_calendar.py build`.
2. Read the warnings. They never stop a build: a status or slot rule that drifted from `data.json` or `channel.json`, an upload with no time, a ledger part that is already out. Errors do stop it, and nothing is written.
3. Commit `docs/calendar.json`. `python3 scripts/release_calendar.py validate` checks the inputs and the committed file without writing anything, and the tests fail if the file is not what the builder writes.

Things to know before you change an input:

- **A new channel.** Before a new channel's videos are listed in `docs/data.json`, give its slug a row or an alias in `docs/calendar_config.json`. `build` and `validate` fail on an upload slug they can't resolve. The tests skip the checks that need a build, with a loud notice, so the red build lands on the change that adds the channel.
- **A channel that stops.** Give its slot period a `to` date, the last day it was counted. A period with no end counts nothing once the channel is not active, and the days it did count would vanish.
- **Size.** The builder fails past 400 KiB. A slot row is about 530 bytes, so today's layout holds about 15 channels with slot rules. Before more channels get them, the file has to be written more compactly.
- **Readers.** The contract is [`schemas/calendar.schema.json`](schemas/calendar.schema.json), with made-up inputs and expected files in [`tests/fixtures/calendar/`](tests/fixtures/calendar/README.md). The console and Marketiz lay their own private scheduled rows over the file with the join in [`scripts/release_calendar_join.py`](scripts/release_calendar_join.py); nothing private is read or written here.
- **Not here yet.** The session index the contract names (`docs/writers_room/index.json`) comes with the writers' room pull request.
- **The page.** When `docs/calendar.html` changes, run the browser check by hand: `tests/browser/calendar_page_check.mjs` (its first lines say how).

## How studios use this repo
1. Load the bot persona from [`personas/`](personas/README.md) (`python3 scripts/load_persona.py --slug <slug>`) and inject it before any work.
2. To spin up or refresh a channel, run the [Channel & Profile Setup Pipeline](pipelines/channel-setup-pipeline.md) and tick the [launch checklist](pipelines/new-channel-launch-checklist.md).
3. Open the channel folder under [`channels/`](channels/README.md) and read its README, Style Guide, Runbook, and [`channel.json`](channels/multiverse-what-ifs/channel.json).
4. Run each station with its custom studio skill plus the vendored skills in that station folder.
5. Run the audible-audio QA gate on the final export.
6. Run the pre-flight validator: `python3 scripts/preflight_check.py --channel <slug> --manifest <episode_manifest.json>`.
7. Enforce 1-to-1 beat-to-visual sync: `python3 scripts/validate_beats.py --build-dir <build>`, generate `sync_qa_sheet.png` with `python3 scripts/sync_qa_sheet.py --build-dir <build>`, then run `python3 scripts/shippable_gate.py --build-dir <build>`. A missing `beats.json`, stale contact sheet, or banned sync failure mode fails the build.
8. Send the finished video, thumbnail and title to Gabriel for approval before publishing.

## Licenses
Vendored skills keep their upstream license (MIT or Apache-2.0; see each `LICENSE.upstream.txt`). The Remotion skills repo declares no license, so only its SKILL.md/reference files are kept for internal reference.
