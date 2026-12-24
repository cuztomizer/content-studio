# Audio & Dub QA Gate

Mandatory checks-and-balances for every studio render. A Spanish long-form once shipped with doubled audio in the first 10 seconds after a late intro splice, and `audio_qa.json` still reported `"passed": true` because the gate only checked stream presence, LUFS, true peak, and silence. A later preview had 60.4 s of audio under 69.8 s of picture. These four points close those holes.

Public incident reference: Spanish long-form *Secret Wars: Prólogo a Battleworld*.

## The 4-point gate

Every Station 3 mix, Station 4 export, and channel-bot final QC must pass all four points. A miss blocks approval.

1. **Never splice a patched intro on top of muxed audio.** Rebuild clean stems (picture, voice, music) and remux. Overlaying a v2/v3 intro onto a file that already has a mixed soundtrack doubles the opening.
2. **Always strip source video audio with `-an` on dubs.** Multiverso and any other dub keep the approved picture and replace the soundtrack. The English (or other source) audio track must not survive into the dub mux.
3. **Always run `audio_qa.py` on the exact final upload MP4.** Run it after every late patch, including intro replacements. A PASS on an earlier export does not cover the file that will be uploaded.
4. **Always include a `0:00–0:20` cold-open clip in every long-form review handoff.** Listen for doubled lines, leftover source language, splice clicks, and a silent tail. Attach that clip next to the full video, thumbnail, and `audio_qa.json`.

## Automated hard gates

```bash
python3 scripts/audio_qa.py final.mp4 --json audio_qa.json \
  --timeline tts_timeline.json --expected-lang es
```

`audio_qa.py` keeps the original checks (audio stream present, integrated LUFS, true peak, silence gaps, picture coverage) and adds:

| Gate | Fail when |
|---|---|
| Duration match | `abs(video_duration - audio_duration) > 0.15` s |
| Single audio stream | more than one audio stream |
| Cold-open scan | splice click or short dropout in `0:00–0:20` |
| TTS timeline (`--timeline`) | any two voice beats overlap, or slack is negative |
| Cold-open ASR (`--expected-lang` / `--asr`, or when `faster-whisper` is installed) | wrong-language bleed, or a doubled opening phrase |

`--timeline` takes an explicit TTS timeline artifact such as `tts_timeline.json` (`tts_start_sec` / `tts_end_sec`, or `start` / `end`). Visual `beats.json` clip times are source-clip times, not the output TTS timeline. A visual `beats.json` with no complete TTS times is skipped with a warning rather than failed.

A video that fails this gate is never sent for approval or published. Fix the audio, re-export, and run the gate again on the new final MP4.

## Related docs

- Skill: [`skills/audio-and-lip-sync/studio-audible-audio-qa/SKILL.md`](../skills/audio-and-lip-sync/studio-audible-audio-qa/SKILL.md)
- Station 4 checklist: [`skills/assembly-and-qa/studio-final-assembly-qa/SKILL.md`](../skills/assembly-and-qa/studio-final-assembly-qa/SKILL.md)
- Channel runbooks: [`channels/README.md`](../channels/README.md)
