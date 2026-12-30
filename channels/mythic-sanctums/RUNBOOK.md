# Mythic Sanctums Runbook

Canonical rules: [RULES.md](RULES.md).

## 1. Startup

Load the current repository and read [RULES.md](RULES.md), [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) and the files listed under "Style files to load". Write the brief using only `channels/mythic-sanctums/`.

## 2. Hero scene

Plan the character world, the main character's activity, the visitors and the environmental animations. Create the hero scene and get Gabriel's approval before animating. **Zero new Runway spend**, with no exceptions. Other paid services may be used only when Gabriel explicitly orders it for a specific job, after receiving a price quote. Never use paid services on a bot's own initiative, including for fixes, retries or regenerations.

## 3. Optional revision

Apply Gabriel's hero-scene feedback and get approval of the revised scene.

## 4. Visuals and animation

Keep the background, furniture and doors locked. Animate continuous walks, gradual turns, sitting, standing, flight, capes, reading and browsing according to rules A1–A15. No commercial film or TV footage. Characters must be original renders or animations. Render a short preview that contains every animation.

All renders, including previews, fixes and full-length videos, must use the shared render lock: `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Only one heavy render runs at a time.

**Formats**

- **Long-form:** 1920x1080, 16:9, 30 fps.
- **Shorts:** 1080x1920, 30 fps, full-bleed 9:16, subject-centered. No letterboxing or blurred bars. Use `--format short` for the publish preflight. See [RULES.md](RULES.md#shorts).

## 5. Audio and audible-audio QA

Mix soft ambient sound and music. Use only original or royalty-free audio, or YouTube Audio Library tracks, for music and ambient sound. Fire must sound soft, not harsh. Listen to the mix and measure loudness, true peak, silence and joins.

## 6. Assembly and QA

Run the per-frame scripted checks in [RULES.md](RULES.md#qa-proof-expectations) on the rendered preview. Fix failures before sending the cut. Then send the cut and its evidence to the independent Video QA Reviewer.

## 7. Pre-publish approval

Only after the Video QA Reviewer passes the cut, show Gabriel the preview containing every animation. After Gabriel approves, render the full length from the approved animations and verify the full render and its joins. Use `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...` for this render as well.

## 8. Publish and spacing

1. Confirm the destination channel ID `UC4zyA8S7wMrKRcPCIY2ljsA` on Gabriel's personal Google account.
2. Check the duration. Until the channel is phone-verified, uploads are capped at 15 minutes, so the 3 hour 20 minute Doom Library video cannot be uploaded. Do not shorten it without Gabriel's decision.
3. Prepare the photoreal, zero-text thumbnail and follow the [mandatory publish checklist](../../docs/PUBLISH_CHECKLIST.md).

```bash
python3 scripts/preflight_check.py --channel mythic-sanctums --publish-dir <build-dir> --format long-form
python3 scripts/preflight_check.py --channel mythic-sanctums --publish-dir <build-dir> --format long-form --upload-brief <build-dir>/upload_brief.md
```

4. The channel is not phone-verified, and the publish checklist records custom thumbnails as unavailable. While it says **No**, follow the checklist's fallback and record the reason. Once the channel is phone-verified and the checklist is updated, upload the custom thumbnail and verify it on the saved Studio Details page.
5. Save and check the publish report:

```bash
python3 scripts/preflight_check.py --channel mythic-sanctums --publish-dir <build-dir> --format long-form --publish-report <build-dir>/publish_report.json
```

Daily target for an active channel: 2 Shorts and 1 long-form. Space two Shorts about 8 hours apart.

## 9. After publishing

Store copyrighted assets, final videos, thumbnails and QA captures in OneDrive, never in this public repository. Add the video to [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) as an approved example. Never stop live ambience streams. Never delete or unlist a live video without Gabriel's explicit order.
