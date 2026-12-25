---
name: studio-audible-audio-qa
description: Mandatory audible-audio gate for every studio video. Verifies the final file has one audio stream that matches the picture length, covers the picture, is not silent, has no long silent stretches, has a clean 0:00-0:20 cold open, and meets the loudness target (-14 LUFS, true peak <= -1 dBTP). Optional timeline and ASR checks catch overlapping TTS beats, doubled openings, and wrong-language bleed. Use after mixing and again on the exact final upload MP4.
---

# Audible-Audio QA (Station 3 + Station 4 gate)

Custom studio skill. A Multiverse Short once published with no audio; this gate exists so that can never happen again. A later Spanish long-form shipped with doubled opening audio, and a preview shipped with a silent tail, because the old gate stopped at stream presence, LUFS, true peak, and silence. The hard gates below close those misses.

## 4-point Audio & Dub QA Gate

1. Never splice a patched intro on top of muxed audio. Rebuild clean stems and remux.
2. Always strip source video audio with `-an` on dubs.
3. Always run this script on the exact final upload MP4, after every late patch.
4. Always include a `0:00–0:20` cold-open clip in every long-form review handoff.

Full write-up: [`docs/AUDIO_DUB_QA_GATE.md`](../../../docs/AUDIO_DUB_QA_GATE.md).

## Run it
```bash
python3 scripts/audio_qa.py final.mp4 --json audio_qa.json
# dubs / Spanish mirrors:
python3 scripts/audio_qa.py final.mp4 --json audio_qa.json --timeline tts_timeline.json --expected-lang es
# options: --target-lufs -14 --tolerance 1.0 --max-true-peak -1.0 --max-silence 2.5
#          --max-duration-delta 0.15 --timeline tts_timeline.json --expected-lang en|es --asr
```
Exit code 0 = PASS, 1 = FAIL. It checks:
1. An audio stream exists (fails with `NO AUDIO STREAM`).
2. Exactly one audio stream (fails with `EXTRA AUDIO STREAMS`). A patched intro muxed on top of a mix, or leftover source audio on a dub, leaves a second track.
3. Integrated loudness is not silent/near-silent (below -50 LUFS fails).
4. Integrated loudness is within +/-1 LU of the channel target (default -14 LUFS).
5. True peak is at or below -1 dBTP.
6. Inside the audio track, no silent stretch is longer than 2.5 s, and silent stretches add up to no more than 90% of the file's length. This check only sees audio samples that exist, so check 7 covers time with no samples at all. If ffmpeg cannot run this pass, the check fails with `COULD NOT RUN THE SILENCE CHECK`.
7. The audio covers the picture (fails with `AUDIO STARTS LATE` or `AUDIO SHORTER THAN PICTURE`): it starts no more than 0.5 s after the video, and the decoded samples inside the picture's time span (first frame to last) add up to no more than 0.5 s less than the picture. Samples before the first frame or after the last do not count, so audio that runs past the end cannot hide a gap. This catches a short mix, audio offset from the picture, and a gap in the middle.
   - The picture ends at the later of the video stream's recorded length and the end of its last frame. The recorded length alone can stop early (in MP4, a variable frame rate with B-frames), and the frames alone can look complete in a cut file. MKV, WebM and a file written to a pipe record no stream length, so their frames decide. If neither gives a length, the check fails with `COULD NOT READ THE PICTURE LENGTH`. A file with no picture (a mix on its own) skips this check.
   - A file cut off part way fails when its header still gives the full length. A cut MP4 fails: its header still gives the full length, or the cut took the header and the file cannot be read (`COULD NOT READ THE FILE`). A cut MPEG-TS or fragmented MP4 records no full length, and the gate does not use the one a cut MKV or WebM records, so all four read as a shorter whole file and can pass.
   - When no audio overlaps the picture at all, there is nothing to count, and the check fails with `COULD NOT COUNT AUDIO SAMPLES`. The same message is shown when ffmpeg fails or prints no count. More audio counted than the picture can hold fails with `AUDIO COUNT DOES NOT ADD UP`.
   - Run it on the final MP4. Two inputs measure wrong: MPEG-TS parts joined with `cat` whose clocks each restart, and MPEG-PS (`.mpg`), whose lengths are estimates.
8. Picture length and audio length match within 0.15 s (fails with `VIDEO/AUDIO DURATION MISMATCH`). Audio more than 0.5 s longer than the picture still records the older `AUDIO LONGER THAN PICTURE` warning, and the 0.15 s gate fails the file.
9. The `0:00–0:20` cold open has no abrupt splice click or short dropout (fails with `COLD-OPEN SPLICE DISCONTINUITY`).
10. Optional `--timeline`: pass an explicit TTS timeline artifact such as `tts_timeline.json` with `tts_start_sec`/`tts_end_sec` (or `start`/`end`). Voice beats must not overlap (fails with `TTS BEATS OVERLAP`). Touching beats (`end == next start`) pass. Do not treat visual `beats.json` clip `start_sec`/`end_sec` as the TTS timeline: those fields are optional and, on clip visuals, are source-clip times. If `--timeline` is a visual `beats.json` with no complete output TTS times, the overlap check is skipped with a warning instead of failing the file.
11. Cold-open ASR runs when `faster-whisper` is installed, or when `--asr` / `--expected-lang` is passed. Whisper auto-detects language (`language=None`); the gate compares the detected language to `--expected-lang` and also flags wrong-language tokens. It fails with `DOUBLED OPENING PHRASE` when a 4+ word opening repeats immediately, and ignores short rhetorical hook repetition. If ASR is requested and `faster-whisper` is missing, the gate fails closed.

The `--json` report is overwritten with `passed: false` before the first check, so a run that stops part way (for example with ffmpeg missing) never leaves an older PASS behind. If ffprobe cannot read the file, the report also has an `error` field.

## Also check by hand
- Listen to the start, middle, and end (including the closer line when the channel has one). Voices are intelligible over music.
- Listen to `0:00–0:20` for doubled lines, leftover source language, and splice clicks.
- Music is from the channel's allowed library only (Multiverse: YouTube Audio Library only; no Pixabay, no code-generated scores).
- No static, hiss or crackle, especially under the closer.
- On Multiverse What Ifs / Multiverso, confirm Doctor Doom himself speaks the signature closer. On Comics Lane Truth, confirm the Short ends on the last story beat with no CTA and no Doom closer.
- On every dub, confirm the source video was stripped with `-an` before the new mix was muxed.

## Rule
A video that fails this check is **never** sent for approval or published. Fix the audio, re-export, and run it again on the exact final upload MP4. Attach `audio_qa.json` to the QA report. Long-form handoffs also include a `0:00–0:20` cold-open clip.
