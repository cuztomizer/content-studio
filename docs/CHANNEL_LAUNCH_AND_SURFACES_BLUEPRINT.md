# Channel Launch & Multi-Surface YouTube Growth Blueprint

Canonical playbook for every studio bot that launches or grows a YouTube channel. Ambient, instrumental-music, and Marvel lore channels follow this same surface map, originality checklist, packaging lock, and isolation rules. Channel Style Guides still own niche identity. This file owns the shared launch sequence.

This file is public-safe. It names channels, handles, Channel IDs, public video IDs, public view counts, and production rules only.

Last updated: Dec 25, 2026.

Related:
- Channel & Profile Setup Pipeline: [`pipelines/channel-setup-pipeline.md`](../pipelines/channel-setup-pipeline.md)
- New Channel Launch Checklist: [`pipelines/new-channel-launch-checklist.md`](../pipelines/new-channel-launch-checklist.md)
- Account isolation: [`ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md)
- Strategy lock: [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md)
- Growth playbook: [`YOUTUBE_GROWTH_PLAYBOOK.md`](YOUTUBE_GROWTH_PLAYBOOK.md)
- Channel index: [`channels/README.md`](../channels/README.md)

---

## 0. How every studio bot uses this file

1. Read this blueprint before the first upload on a new or reused channel.
2. Open that channel's `channels/<slug>/` folder and follow its Style Guide, Runbook, and `channel.json`.
3. Light up all **five YouTube surfaces** (Videos, Podcasts, Courses, Playlists, Posts) as soon as the channel has enough public uploads.
4. Keep audio, visuals, and packaging inside that channel's crystal-clear lane.
5. Send every finished video, thumbnail, and title to Gabriel for approval before publishing. Never auto-publish.
6. Keep this repository public-safe: no emails, phone numbers, vault IDs, API tokens, personal paths, or internal bot IDs.

---

## 1. Verified reference study: Cabin Coffee Jazz

Study model: **Cabin Coffee Jazz** (`@CabinCoffeeJazz-z3f`, Channel ID `UC9PA4zNGsFyc84SjYq5Rkxw`). Public page joined **Nov 11, 2026**. Saved study snapshot used for this blueprint: **6 weeks old, 301 subscribers, 199.5K views across 15 videos, 1 breakout at 128.7K views**.

Public re-check on Dec 25, 2026 confirmed the same channel shape:

| Signal | Public observation |
|---|---|
| Handle / ID | `@CabinCoffeeJazz-z3f` / `UC9PA4zNGsFyc84SjYq5Rkxw` |
| Age | Joined Nov 11, 2026 |
| Subscribers | 301 |
| Videos | 15 |
| Surfaces lit | Home, Videos, **Podcasts**, **Courses**, Playlists, Posts |
| Podcast | *Cabin Coffee Jazz Radio ☕ Cozy Winter Cabin Sessions* |
| Course | *Winter Cabin Jazz ☕ Cozy Fireplace Ambience & Relaxing Jazz for Cold Winter Days* |
| Playlist | *Cozy Winter Cabin Jazz ☕❄️ Relaxing Piano Jazz & Warm Fireplace Ambience* |
| Typical runtime | Most long-form sessions sit at **3:20:00** (`3 hours, 20 minutes`) |
| Breakout | [`054dTslzqt0`](https://www.youtube.com/watch?v=054dTslzqt0) — *Cozy Winter Cabin Ambience \| Smooth Jazz Piano & Crackling Fireplace for Sleep and Deep Relax* — about 3:20:00, ~128K–129K public views |
| Originality proof | [`frE595F4rKs`](https://www.youtube.com/watch?v=frE595F4rKs) — *From MidJourney to Final Artwork: Creating a Cozy Winter Cabin Jazz Scene* — ~16 minutes, low views, still public |

What to copy: the **five-surface setup**, the **3:00:00–3:20:00** session length, a **distinct scene per upload**, a **public behind-the-scenes originality video**, and a **named series** that can be flagged as both a Podcast and a Course.

What not to copy: Cabin Coffee Jazz titles, footage, audio, branding, fireplace-jazz identity, or hashtag stuffing. Studio titles stay `<= 40` characters. Studio descriptions keep **3 to 5** hashtags. Fireplace + winter-cabin jazz belongs to **StillWaterAfterDark**, not to Melodic Sessions or Serene Serenity Sounds.

---

## 2. Full 5-Surface YouTube Channel Setup

Every studio YouTube channel lights up these five surfaces. Extra tabs are free distribution. They do not replace daily uploads.

### Surface 1 — Videos

Long-form is the watch-hour engine.

**Ambient and music channels**

- Mix **1-hour** sessions and **3-hour** sessions. The 3-hour lock is **`3:00:00`–`3:20:00`**. Cabin Coffee Jazz's public catalog is dominated by `3:20:00`; studio channels may ship either a clean 3:00:00 or a 3:20:00 master, never a random runtime outside that band unless a later owner lock says otherwise.
- **Locked camera.** Open with a **2-second fade-in from black**. No handheld shake, no smash cuts, no talking-head host.
- **Animated natural elements.** Fire, snow, rain, water, mist, leaves, lamp glow, dust in a light beam. A frozen still is not a session.
- **Distinct visual scene per upload.** Reviewers and browse both punish interchangeable loops. Change the room, weather, time of day, or landscape on every public video.
- Master near **`-13.5` to `-14.0 LUFS`**, true peak at or under **-1.0 dBTP**. Channel configs lock **-14.0 LUFS** unless a later owner note tightens the window.
- Encode ambient / music long-form at **1080p, 30 fps, 4–5 Mbps**, audio **256k AAC**, unless that channel's `channel.json` names a higher resolution.
- No burned-in captions on ambient / music long-form. Marvel long-form still follows the studio `.srt` lock in [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md).

**Marvel lore channels**

- Keep the studio daily cadence: at least 1 long-form per day plus 2 Shorts at 7:00 AM ET and 5:00 PM ET.
- Videos stay in that channel's canon / What-If / recap lane. Do not park ambient loops on a Marvel channel to farm watch hours.

### Surface 2 — Podcasts tab

Flag the channel's **main series playlist** as a **YouTube Podcast**.

YouTube treats a podcast as a playlist with podcast features. Official setup notes: [Create a podcast in YouTube Studio](https://support.google.com/youtubemusic/answer/12751636).

Required studio steps:

1. Create or choose the main series playlist (example names: *StillWater After Dark Radio*, *Melodic Sessions Radio*, *Serene Nature Radio*, *Comics Lane Truth Full Issues*).
2. In YouTube Studio → Content → Playlists, add **podcast features**.
3. Upload a **1:1 square cover**. YouTube recommends **1280×1280**. The cover is the show art on YouTube and YouTube Music.
4. Keep the podcast playlist full-length episodes only. Do not flag Shorts clip playlists as podcasts.
5. After the flag is live, every new long-form upload added to that playlist populates the **Podcasts** tab and becomes eligible for **YouTube Podcasts** and **YouTube Music** discovery, including background listening for commuters.

Confirm the public channel shows a Podcasts tab before calling launch complete.

### Surface 3 — Courses tab

Flag a **curated series playlist** as a **YouTube Course** so the channel lights up the Courses tab and gets structured shelf distribution with zero extra production.

Official setup notes: [Create a course in YouTube Studio](https://support.google.com/youtube/answer/15128409). YouTube currently requires a Course to **teach something**, stay **accessible to all ages**, and contain **at least 3 videos** from this channel only.

Studio course examples:

| Lane | Course playlist |
|---|---|
| Ambient / fireplace | *Cozy Fireplace & Instrumental Focus Sessions* |
| Instrumental music | *Classical Piano Deep Focus Sessions* |
| Nature soundscapes | *Scenic Nature Soundscape Sessions* |
| Marvel lore | *Secret Wars 2015 Complete Saga* |
| Marvel lore | *Doctor Doom Origin Lore Guide* |

Write the Course description as a learning path: what the viewer will be able to do or follow after the series (focus routine, saga order, origin sequence). Keep at least 3 public videos in the Course before relying on the tab. If YouTube converts a Course back to a standard playlist, fix the teaching frame and video count; do not spam duplicate Courses.

Confirm the public channel shows a Courses tab.

### Surface 4 — Playlists tab

Group uploads by **mood, season, or story arc** so binge paths exist even when a viewer lands on one video.

Ambient / music playlist examples:

- `Radio`
- `Winter Cabin`
- `Classical Focus`
- `Nature Water`
- `Forest Mist`
- `Ocean Night`

Marvel playlist examples:

- `Full Arcs`
- `Secret Wars 2015`
- `Doctor Doom Origin`
- `What If Battles`

Every public long-form upload goes into the main Podcast playlist, the matching mood/arc playlist, and the Course playlist when it belongs to that series.

### Surface 5 — Posts tab (Community Posts)

Use Posts for channel presence, not for spam.

- On every new channel, publish a **welcome post** as soon as Posts is available.
- At **1,000 subscribers**, publish a **milestone / thank-you post**.
- Ambient / music channels: run **scene polls** (next landscape, next weather, fireplace vs snow vs rain — always inside that channel's lane).
- Marvel channels: run **interactive matchup polls** (who wins, which arc next, which origin to cover).
- Keep post copy advertiser-friendly. No Subscribe-bait spam. No private information.

Cabin Coffee Jazz already shows a public Posts tab with niche hashtags. Studio Posts still follow the 3-to-5 hashtag discipline when a post carries tags.

---

## 3. YPP Originality & Cross-Channel Safety Checklist

YouTube Partner Program review looks at original, authentic work. The July 15, 2025 monetization-policy update renamed "repetitious content" to **inauthentic content** and kept the separate **reused content** rule. Reviewers sample the channel theme, most-viewed videos, newest videos, watch-time bulk, metadata, and the About section. Official page: [YouTube channel monetization policies](https://support.google.com/youtube/answer/1311392).

### Behind-the-scenes originality proof

Before applying for YPP at **1,000 subscribers**, publish a short public **behind-the-scenes "how we create our scenes"** video.

- Show the real production path: scene brief, locked camera, animated natural elements, distinct artwork, mix, and master.
- Cabin Coffee Jazz already published this pattern as [`frE595F4rKs`](https://www.youtube.com/watch?v=frE595F4rKs). Sleep viewers may skip it. Human reviewers can still open it.
- Keep the video public. Do not unlist or delete it during YPP review.
- The BTS video does **not** excuse templated, interchangeable session uploads. Each monetizable session still needs a distinct scene and a living picture.

### Cross-channel demonetization: 3 cascade triggers

A single-video **Content ID claim** is not the same event as a channel-level cascade. Treat these three triggers as able to jump across linked channels:

1. **AdSense suspension.** If the AdSense for YouTube account that pays the channel is suspended or disabled, every channel paid through that account can lose monetization together. Official note: [Monetization is disabled for my channel](https://support.google.com/adsense/answer/1727191). Severe monetization-policy violations may permanently disable monetization on related accounts.
2. **Related-channel severe violation / strike suspension.** Community Guidelines strikes, copyright strikes, and reused-content findings can contribute to monetization suspension on related accounts. A YPP suspension on one channel is a reason **not** to apply with related channels during the suspension window. YouTube's monetization policy warns that creating or using other channels to get around a demonetization or termination can lead to termination of all channels.
3. **Channel termination / Circumvention policy.** If a channel or Google account is terminated, associated channels on that account go down with it. A terminated creator is prohibited from using, possessing, or creating other YouTube channels, including channels where they are repeatedly or prominently featured. Official page: [Channel or account terminations](https://support.google.com/youtube/answer/2802168). The studio already recorded this blast radius on the terminated legacy account in [`ACCOUNT_GROUPINGS.md`](ACCOUNT_GROUPINGS.md).

**Single-video Content ID claims** stay on that video unless they escalate into strikes, reused-content findings, or a pattern of uploading work the channel does not own. Dispute or trim a claim. Do not treat one claim as permission to keep shipping risky audio.

### Audio lock for monetizable music / ambient channels

Mandate **100% public-domain, CC0, or original audio** on every monetizable music or ambient channel.

Forbidden on those channels:

- Copyrighted modern covers, including Billy Joel's *Piano Man*
- Commercial recordings the studio does not own
- Karaoke flips or genre rewrites of living copyrighted songs
- Ripped film, TV, game, or label audio

A public-domain **composition** is not proof that a specific **recording** is claim-free. Verify the recording license before the mix ships. Keep clean monetizable channels strictly isolated from any risky copyright experiments. `@FlippedClassics` is the terminated cautionary case: do not revive modern song-flip experiments on studio or personal Google accounts.

---

## 4. SEO & Packaging Standards

These rules apply to **every** studio YouTube channel.

### Thumbnails

- Ambient / music channels: **zero-text photoreal thumbnails**. No title words, badges, or logos burned into the art.
- Use **warm-vs-cool contrast** so the scene reads at small size (amber lamp or fire against blue dusk; sunlit water against deep forest shade).
- **Unique scene every episode.** Do not recycle last week's thumbnail with a new title overlay.
- Marvel Shorts thumbnails still follow the desktop-safe 18% margin lock in [`STUDIO_STRATEGY.md`](STUDIO_STRATEGY.md).

### Titles and tags

- Titles stay short, punchy, and **`<= 40` characters**. Zero hashtags in titles.
- On instrumental music sessions, use **"Instrumental"** as a core title and tag keyword.
- Runtime belongs in the title only when it still fits the 40-character lock (example: `Classical Piano | 1 Hour Instrumental`).
- Tags support search. They do not replace the description hashtag lock.

### Description hashtags (mandatory)

**Every description on every channel ends with 3 to 5 targeted hashtags.** Never fewer than 3. Never spammy. **Zero hashtags in titles.**

YouTube surfaces the first 3 description hashtags as clickable topic tags. That classifies a new channel without cluttering the title.

Ambient / music examples: `#Instrumental` `#DeepFocus` `#NatureSounds` `#WinterCabin` `#OceanWaves`  
Marvel examples: `#SecretWars` `#DoctorDoom` `#MarvelComics` `#WhatIf`

---

## 5. Horizontal Scaling Strategy

Scale by opening a **new crystal-clear lane**, not by cloning the same fireplace loop onto three channels.

### Non-overlapping ambient / music lanes

| Channel | Handle / ID | Lane | Keep out |
|---|---|---|---|
| **StillWaterAfterDark** | `@StillWaterAfterDark` | Cozy Fireplace + Smooth Jazz / Winter Cabin Ambience + Seasonal Live Streams | Pure classical recitals, dry piano-study rooms, and nature-only soundscapes with no cabin identity |
| **Melodic Sessions** | `@melodic-session`, `UC33k1iLxb9SgtxaCc4vufpg` | Pure Instrumental Classical & Focus Piano. 100% public domain: Beethoven *Für Elise*, Mozart, *Moonlight Sonata*, Debussy, Satie, Chopin, Scott Joplin | Rain beds, fireplace beds, cabin jazz, nature-only ambience |
| **Serene Serenity Sounds** | `@serene-serenity-sounds`, `UCTpvhG_0KG55cy7-erDbXxA` | Scenic Nature Soundscapes: waterfalls, misty forests, mountain lakes, ocean waves | Fireplaces, cabin jazz, classical recital rooms, Marvel footage |

If a pitch does not fit one row, it does not ship. Open a new lane only after Content Creation Lead locks the identity.

Marvel lore channels stay on their own flywheel (Comics Lane Truth → Multiverse What Ifs → Multiverso). They use this blueprint for surfaces, originality, packaging, and isolation. They do not absorb ambient watch-hour formats.

### Reusing aged channels

When an older channel is reused for a new niche:

1. Confirm the Channel ID before any YouTube Studio edit.
2. Set **unrelated old videos to Private** before uploading the new niche. Do not leave a mixed public catalog that confuses reviewers or viewers.
3. Refresh banner, avatar, bio, and handle display name through the Channel & Profile Setup Pipeline, including the owner review gate.
4. Keep **clean monetizable channels strictly isolated** from any risky copyright experiments. A claim-prone test channel never shares a Google account or AdSense path with a channel that is meant to stay monetizable.
5. Follow the Account Isolation Rule: experimental, new, or higher-risk channels never share a Google account with flagship active channels.

---

## 6. Launch sequence (studio bots)

Copy this sequence into the channel Runbook notes and tick it in order.

1. Lock name, handle, Channel ID, one-line identity, and lane from the table above.
2. Run the Channel & Profile Setup Pipeline through owner approval before touching YouTube Studio.
3. Publish the first distinct living-scene (or lore) long-form only after Gabriel's OK.
4. Create the main series playlist, flag it as a Podcast, upload the 1:1 cover.
5. After 3 qualifying videos, flag the curated series as a Course.
6. Build mood / season / arc playlists and file every upload.
7. Publish the welcome Post. Add scene polls or matchup polls on cadence.
8. Before YPP at 1,000 subscribers, publish the behind-the-scenes originality video and the 1,000-subscriber milestone Post.
9. Confirm public tabs: Videos, Podcasts, Courses, Playlists, Posts.
10. Keep audio 100% PD / CC0 / original on monetizable music and ambient channels.

---

## 7. Per-channel application snapshot

| Channel | Videos | Podcast series | Course series | Playlists | Posts |
|---|---|---|---|---|---|
| StillWaterAfterDark | 1h + 3:00:00–3:20:00 fireplace / cabin / seasonal Lives | Main cabin-jazz radio playlist | *Cozy Fireplace & Instrumental Focus Sessions* | Radio, Winter Cabin, Seasonal Live | Welcome, 1,000-sub milestone, scene polls |
| Melodic Sessions | 1h + 3h instrumental classical / focus piano | Main instrumental radio playlist | *Classical Piano Deep Focus Sessions* | Classical Focus, Instrumental, Seasonal Classics | Welcome, 1,000-sub milestone, repertoire polls |
| Serene Serenity Sounds | 1h + 3:20:00 nature soundscapes | Main nature radio playlist | *Scenic Nature Soundscape Sessions* | Nature Water, Forest Mist, Ocean Night, Radio | Welcome, 1,000-sub milestone, landscape polls |
| Comics Lane Truth | Daily canon long-form + Shorts | Full-issue walkthrough series | *Secret Wars 2015 Complete Saga* | Full Arcs, Secret Wars 2015 | Welcome, 1,000-sub milestone, matchup / next-issue polls |
| Multiverse What Ifs | Daily What-If long-form + Shorts | What-If series playlist | *Doctor Doom Origin Lore Guide* when the episode set teaches that arc | Full Arcs, What If Battles | Welcome, 1,000-sub milestone, matchup polls |
| Multiverso ¿Qué Pasaría Si? | Spanish mirror of Multiverse What Ifs | Spanish series playlist | Spanish Course of the same saga path | Full Arcs | Welcome, 1,000-sub milestone, Spanish matchup polls |

Channel folders remain the source of truth for encoding, cadence, and approval. If a channel `channel.json` and this blueprint ever disagree on a niche production spec, the channel config wins until a PR updates both.
