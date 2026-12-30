# Mythic Sanctums — Creation Guide

Follow the [runbook](RUNBOOK.md) for the full production sequence and [RULES.md](RULES.md) for the locked requirements.

## Build order

1. Read the channel files and [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md).
2. Create a build folder outside this repository. Keep source assets and renders there and in OneDrive.
3. Obtain Gabriel's hero-scene approval.
4. Build the scene in separate layers: locked background and doors, furniture foreground masks, characters, capes, props, and environmental effects. Separate layers make it possible to measure occlusion, chair stability and fireworks overlap.
5. Render the preview with every animation. All renders, including previews, fixes and full-length videos, must use the shared render lock: `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Only one heavy render runs at a time.
6. Run per-frame checks against the rendered preview and save the script, per-frame data and summary in the build folder.
7. Submit to the independent Video QA Reviewer, then to Gabriel.
8. Render the full length, verify joins, and publish through the [publish checklist](../../docs/PUBLISH_CHECKLIST.md).

## Useful media commands

All renders, including previews, fixes and full-length videos, must use the shared render lock: `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Only one heavy render runs at a time. Use the same wrapper for FFmpeg audio analysis and frame extraction.

Render example:

```bash
flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 -i <frames> -i <audio> <encoding-options> <output>
```

Inspect a render:

```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate,nb_frames -show_entries format=duration -of json <video>
sha256sum <video>
```

Measure audio:

```bash
flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 -hide_banner -i <video> -af ebur128=peak=true -f null -
```

The inspection and audio commands only check the file. They do not replace the per-frame animation checks.
