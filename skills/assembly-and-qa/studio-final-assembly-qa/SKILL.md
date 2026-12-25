---
name: studio-final-assembly-qa
description: Station 4 (Assembly & QA) checklist for the final 1080x1920 30fps export, captions, loudness, character and lip-sync review, metadata, spacing rules, and the mandatory pre-publish approval package for Gabriel. Use on every finished studio video.
---

# Final Assembly & QA (Station 4)

Custom studio skill. Pair with vendored `ffmpeg`, `ffmpeg-skill`, `vertical-shorts`, `remotion-captions`,
`youtube-publishing-and-metadata`, `youtube-seo`, `short-drama-review`.

## 1. Assemble
- Shorts: 1080x1920, 30 fps, H.264 + AAC, vertical.
- Long-form: 1920×1080, 30 fps, clean 16:9, **NO burned-in captions**. Generate and upload a matching `.srt` closed-caption track.
- Shorts captions if the channel uses them; keep them clear of faces and the Shorts UI.
- Mix to the channel loudness (default -14 LUFS, true peak <= -1 dBTP).
- End on the channel's closer rule in `channels/README.md`.
  - Spoken Subscribe CTAs are dropped studio-wide on the four active YouTube channels.
  - Every Short ends with a story-specific closer that explains the stakes and either lands the mic-drop or pumps the exact next part.
  - Multiverse What Ifs / Multiverso: Doctor Doom gets the win or the final cold word. Fail QA if a Subscribe CTA appears.
  - Comics Lane Truth: story-specific closer, **no Subscribe CTA and no Doom closer**.
  - Crossover Clash: story-specific closer that names the winner. Fail QA if a Subscribe CTA or Doom's Multiverse slogan appears.

## 2. Technical QA
```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate -of json final.mp4
python3 ../../audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py final.mp4 --json audio_qa.json --timeline tts_timeline.json
# Spanish dubs also pass --expected-lang es
```
- Resolution, frame rate and audio stream are correct. The final MP4 has **exactly one** audio stream.
- Audible-audio QA **PASS** on the **exact final upload MP4** (required), including duration match within 0.15 s and a clean `0:00–0:20` cold open.
- **4-point Audio & Dub QA Gate** ([`docs/AUDIO_DUB_QA_GATE.md`](../../../docs/AUDIO_DUB_QA_GATE.md)): never splice a patched intro on top of muxed audio; strip source video audio with `-an` on dubs; re-run `audio_qa.py` after every late patch; include a `0:00–0:20` cold-open clip in every long-form review handoff.

## 3. Visual QA
- Contact sheet, one frame per shot: characters on-model, no repeated still at different crops, characters sharing a scene are together.
- Cuts bridged; motion calm; channel-specific bans respected (see the channel STYLE_GUIDE).
- Lip-sync / masked-character eye glow checked at phone size.
- Closer check: story-specific closer, zero Subscribe CTA. Comics Lane Truth has no Doom closer. Face-safe comic panels: heads and faces stay visible.
- Long-form check: 1920×1080 30 fps, no burned-in captions, matching `.srt` present.
- **1-to-1 beat-to-visual sync (hard gates, fail the build):**
  - `python3 scripts/validate_beats.py --build-dir <build>` — reject a missing/invalid `beats.json` or any spoken beat without an explicit visual mapping. Paragraph-weight splitting is banned.
  - `python3 scripts/sync_qa_sheet.py --build-dir <build>` — write `sync_qa_sheet.png` with the exact spoken sentence under each timestamped frame.
  - `python3 scripts/shippable_gate.py --build-dir <build>` — refuse shippable status if the sheet is missing, out of date, or `sync_qa_verified` is not `true`, or if narration and visuals do not match.
  - Banned: blind MCU trailer timestamp slicing without `frames_verified: true`; unnarrated blank/text-only comic pages; audio-only closer tack-ons or freeze-holding the last frame through a new closer.

## 4. Metadata
- Title short and spoiler-free; never put hashtags in the title. Description and comment tease without revealing the twist. Every video description ends with **3 to 5 targeted, niche-relevant hashtags**.
- Custom thumbnail attached.
- Comment posted from the correct channel identity.

## 5. Pre-publish approval (mandatory)
Send Gabriel in chat: the final video, the thumbnail, the title (plus alternates), description, comment draft, and the QA results including audio QA. Long-form handoffs also include a `0:00–0:20` cold-open clip. **Do not publish without his explicit OK.**

## 6. Publish & spacing
- Only after approval. Check the channel's spacing rule first (Multiverse: at least 8 hours since the last Short, max 2 per day).
- Never delete a live video or comment unless Gabriel clearly says to.
