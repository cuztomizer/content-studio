---
name: studio-final-assembly-qa
description: Station 4 (Assembly & QA) checklist for the final 1080x1920 30fps export, captions, loudness, character and lip-sync review, metadata, spacing rules, and the mandatory pre-publish approval package for Gabriel. Use on every finished studio video.
---

# Final Assembly & QA (Station 4)

Custom studio skill. Pair with vendored `ffmpeg`, `ffmpeg-skill`, `vertical-shorts`, `remotion-captions`,
`youtube-publishing-and-metadata`, `youtube-seo`, `short-drama-review`.

## 1. Assemble
- 1080x1920, 30 fps, H.264 + AAC, vertical.
- Captions if the channel uses them; keep them clear of faces and the Shorts UI.
- Mix to the channel loudness (default -14 LUFS, true peak <= -1 dBTP).
- End on the channel's closer rule in `channels/README.md`.
  - Multiverse What Ifs: last line is **Doctor Doom himself** saying `"Subscribe... or face my displeasure."` Fail QA if a narrator or another character speaks it.
  - Multiverso ¿Qué Pasaría Si?: last line is **Doctor Doom himself** saying `"Suscríbete... o enfrenta mi ira."`
  - Comics Lane Truth: end on the final story beat or twist with **no CTA and no Doom closer**.
  - Crossover Clash and every other channel: use that channel's own closer only. Fail QA if Doom's Multiverse slogan appears.

## 2. Technical QA
```bash
ffprobe -v error -show_entries stream=codec_type,width,height,r_frame_rate -of json final.mp4
python3 ../../audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py final.mp4 --json audio_qa.json
```
- Resolution, frame rate and audio stream are correct.
- Audible-audio QA **PASS** (required).

## 3. Visual QA
- Contact sheet, one frame per shot: characters on-model, no repeated still at different crops, characters sharing a scene are together.
- Cuts bridged; motion calm; channel-specific bans respected (see the channel STYLE_GUIDE).
- Lip-sync / masked-character eye glow checked at phone size.
- Closer check: Doom's signature line only when Doctor Doom himself speaks it on Multiverse What Ifs or Multiverso; Comics Lane Truth ends on the final story beat or twist with no CTA.

## 4. Metadata
- Title short and spoiler-free; description and comment tease without revealing the twist.
- Custom thumbnail attached.
- Comment posted from the correct channel identity.

## 5. Pre-publish approval (mandatory)
Send Gabriel in chat: the final video, the thumbnail, the title (plus alternates), description, comment draft, and the QA results including audio QA. **Do not publish without his explicit OK.**

## 6. Publish & spacing
- Only after approval. Check the channel's spacing rule first (Multiverse: at least 8 hours since the last Short, max 2 per day).
- Never delete a live video or comment unless Gabriel clearly says to.
