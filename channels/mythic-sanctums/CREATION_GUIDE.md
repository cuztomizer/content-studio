# Mythic Sanctums — Creation Guide

Follow the [runbook](RUNBOOK.md) for the full production sequence and [RULES.md](RULES.md) for the locked requirements.

## Build order

1. Read the channel files and [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md).
2. Create a build folder outside this repository. Keep source assets and renders there and in OneDrive.
3. Obtain Gabriel's hero-scene approval.
4. Build the scene in separate layers: locked background and doors, furniture foreground masks, characters, capes, props, and environmental effects. Separate layers make it possible to measure occlusion, chair stability and fireworks overlap.
5. Render the preview with every animation.
6. Run per-frame checks against the rendered preview and save the script, per-frame data and summary in the build folder.
7. Submit to the independent Video QA Reviewer, then to Gabriel.
8. Render the full length, verify joins, and publish through the [publish checklist](../../docs/PUBLISH_CHECKLIST.md).

## Useful media commands

Inspect a render:

```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames -show_entries format=duration -of json <video>
sha256sum <video>
```

Measure audio:

```bash
ffmpeg -hide_banner -i <video> -af ebur128=peak=true -f null -
```

These commands only inspect the file. They do not replace the per-frame animation checks.
