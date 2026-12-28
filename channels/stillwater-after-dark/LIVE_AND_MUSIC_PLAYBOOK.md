# StillWaterAfterDark Live and Music Playbook

This file holds the fireplace, tranquil-music, and Live-stream operating notes that must stay merge-safe while other open pull requests edit the Style Guide, Runbook, and README.

Read this with [STYLE_GUIDE.md](STYLE_GUIDE.md), [RUNBOOK.md](RUNBOOK.md), and [`docs/STUDIO_LEARNINGS.md`](../../docs/STUDIO_LEARNINGS.md).

## Positioning
StillWaterAfterDark owns luxury fireplaces, snowfall cabins, rain, and sleep ambience. Melodic Sessions (`@melodic-session`) owns dry instrumental playlists in a warm study. Do not move Melodic Sessions' piano-keys / brass-lamp identity onto this channel, and do not move this channel's fireplace beds onto Melodic Sessions.

## High-upside references (Dec 2026)
- Holiday Live: [`sBJW3l6D4-8`](https://www.youtube.com/watch?v=sBJW3l6D4-8) — saved public snapshot: 2.2K-sub channel, 73.3K concurrent viewers, 2.74M views.
- Cozy Winter Cabin Jazz + Fireplace: [`054dTslzqt0`](https://www.youtube.com/watch?v=054dTslzqt0) — saved public snapshot: 301-sub channel, 6,076 views in 24h.

Match the cozy holiday + fireplace + tranquil music feel. Do not copy footage, audio, or branding.

## Live-stream rules
- Keep every Live **under 12 hours** so YouTube archives it as a public replay VOD. Those replay hours can count toward the **4,000 watch hours** path.
- Keep **every visual scene unique**. Reused or near-identical loops fail YPP Reused Content checks.
- Build a living scene: flames, embers, snow, rain, lamp glow. A frozen still or a single flat 8-second plate is not enough for a long Live.
- End Lives cleanly. Confirm the public replay exists after the stream stops.

## Music and Content ID
- Prefer original, royalty-free, YouTube Audio Library, or verified public-domain / CC0 tracks.
- **Exclude *A Winter Prelude* from Live streams.** StillWaterAfterDark Ep 3 drew a Content ID flag on that public-domain track.
- Before a 24/7 or long Live loop, verify the exact recording is claim-free, or plan a Studio trim/swap.
- Classical false matches happen even on PD/CC0 files. Treat recording identity as part of the rights check.

## Encoding
- 1080p 30 fps ambience/music at **4–5 Mbps**, not 13 Mbps.
- Encode a seamless **12–15s loop ONCE** at **CBR 4.5 Mbps** (`-g 60`).
- Stream-copy mux the long program with `-stream_loop -1 -c copy`.
- Target: 1–3 hour renders drop from ~45 min to ~60 seconds.
- True peak stays at or under **-1.0 dBTP**.

## Loudness and sleep EQ
- Default ambient / music masters still sit near the studio **-14 LUFS** lock unless a later owner note names a different integrated target.
- The Dec 25 felt-piano sleep profile uses a **gentler sleep-safe loudness and EQ**. Keep those sleep mixes quieter and softer than a recital master. No sudden loud hits. No volume spikes.
- Do **not** copy Melodic Sessions' full expressive piano dynamics onto StillWaterAfterDark sleep uploads.
- Melodic Sessions keeps full expressive piano dynamics at its own `-14.0 LUFS` channel lock.

## Packaging
- Titles `<= 40` characters. No hashtags in the title.
- 3 to 5 targeted hashtags at the bottom of the description.
- Zero Subscribe CTA.
- Dark-screen TV thumbnails.

## Do's
- Use holiday Lives and cabin-jazz fireplace uploads as watch-hour accelerators.
- Keep Lives under 12 hours.
- Make each scene visually distinct.
- Encode the short loop once, then stream-copy.
- Keep felt-piano sleep mixes on the gentler sleep-safe loudness and EQ.

## Don'ts
- Don't run a Live past 12 hours if the goal is a public replay VOD.
- Don't put *A Winter Prelude* on a Live.
- Don't ship a reused visual loop as the whole program.
- Don't encode long ambience masters at 13 Mbps.
- Don't master a felt-piano sleep upload with Melodic Sessions recital dynamics.
- Don't add a Subscribe CTA.
