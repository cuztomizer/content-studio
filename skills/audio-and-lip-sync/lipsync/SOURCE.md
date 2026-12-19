# Source: lipsync

- skills.sh: https://www.skills.sh/prime-skills/runcomfy-agent-skills/lipsync (installs shown: 399.2K)
- Upstream: https://github.com/prime-skills/runcomfy-agent-skills/tree/fca19ae084c2ae4667f5c8affbb99da5103d5832/lipsync
- Install: npx skills add prime-skills/runcomfy-agent-skills --skill lipsync
- Upstream license: MIT
- Security audits on skills.sh: Gen Agent Trust Hub Pass Socket Pass Snyk Pass
- Copied unmodified from upstream on Dec 18, 2026 for internal studio reference. License text: LICENSE.upstream.txt.
- Note: Routes to paid RunComfy lip-sync endpoints. Reference only; does not cover masked-character rules.
- **Studio rule (permanent, Dec 18, 2026): do NOT use this skill to retrofit lip sync onto already-generated studio video.** No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing. Mouth movement for unmasked speakers is animated natively in Station 2 at video-generation time; bad shots are regenerated there. Station 3 handles voiceover/TTS, YouTube Audio Library music, SFX, -14 LUFS mixing, voice-driven eye-glow timing for masked characters (Doctor Doom, Doombots: still metallic mask), and mandatory `audio_qa.py` verification.
