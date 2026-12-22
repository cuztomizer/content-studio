---
name: studio-audible-audio-qa
description: Mandatory audible-audio gate for every studio video. Verifies the final file has an audio stream that covers the picture, is not silent, has no long silent stretches, and meets the loudness target (-14 LUFS, true peak <= -1 dBTP) using ffprobe/ffmpeg. Use after mixing and again on the final export.
---

# Audible-Audio QA (Station 3 + Station 4 gate)

Custom studio skill. A Multiverse Short once published with no audio; this gate exists so that can never happen again.

## Run it
```bash
python3 scripts/audio_qa.py final.mp4 --json audio_qa.json
# options: --target-lufs -14 --tolerance 1.0 --max-true-peak -1.0 --max-silence 2.5
```
Exit code 0 = PASS, 1 = FAIL. It checks:
1. An audio stream exists (fails with `NO AUDIO STREAM`).
2. Integrated loudness is not silent/near-silent (below -50 LUFS fails).
3. Integrated loudness is within +/-1 LU of the channel target (default -14 LUFS).
4. True peak is at or below -1 dBTP.
5. Inside the audio track, no silent stretch is longer than 2.5 s, and silent stretches add up to no more than 90% of the file's length. This check only sees audio samples that exist, so check 6 covers time with no samples at all.
6. The audio covers the picture (fails with `AUDIO STARTS LATE` or `AUDIO SHORTER THAN PICTURE`): it starts no more than 0.5 s after the video, and the decoded samples inside the picture's time span (first frame to last) add up to no more than 0.5 s less than the picture. Samples before the first frame or after the last do not count, so audio that runs past the end cannot hide a gap. This catches a short mix, audio offset from the picture, a gap in the middle, and a file cut off part way. Audio more than 0.5 s longer than the picture passes, with a note under `warnings`. The picture's length comes from the video stream, else from the file (MKV, WebM), else from the frame times (a file written to a pipe); if none gives it, the check fails with `COULD NOT READ THE PICTURE LENGTH`. A file with no picture (a mix on its own) skips this check.

The `--json` report is overwritten with `passed: false` before the first check, so a run that stops part way (for example with ffmpeg missing) never leaves an older PASS behind. If ffprobe cannot read the file, the report also has an `error` field.

## Also check by hand
- Listen to the start, middle, and end (including the closer line when the channel has one). Voices are intelligible over music.
- Music is from the channel's allowed library only (Multiverse: YouTube Audio Library only; no Pixabay, no code-generated scores).
- No static, hiss or crackle, especially under the closer.
- On Multiverse What Ifs / Multiverso, confirm Doctor Doom himself speaks the signature closer. On Comics Lane Truth, confirm the Short ends on the last story beat with no CTA and no Doom closer.

## Rule
A video that fails this check is **never** sent for approval or published. Fix the audio, re-export, and run it again. Attach `audio_qa.json` to the QA report.
