# Streamer Clips Style Guide (draft)

Source: Bet 1 of Arbiter research 2026-12-20 (private: figures quoted, not linked).

## Feel and identity
One clip is the single strongest moment from one stream or new video of a streamer with an open paid campaign: setup, peak, reaction, cut. We add the pick, the speed, a hook, captions and a one-line take. Single moments break out: a 14-second Kai Cenat GTA VI Short got 9.34 million views on a 36,800-subscriber channel (Arbiter research 2026-12-20).
- **15-45 s, never over 60 s, under 30 s when possible.** Streamer-clip Shorts under 30 s ran at 1.24 times their channel's median, against 0.65 at 60-119 s (Arbiter research 2026-12-20); a Short over 1 minute with any Content ID claim is blocked worldwide ([YouTube Help](https://support.google.com/youtube/answer/15424877)).

## Tone boundaries
- Every word on screen is true and shown in the clip; YouTube bans "maliciously misleading" titles and imagery ([spam policy](https://support.google.com/youtube/answer/2801973)).
- Captions keep words as spoken, swearing included, unless the brief says otherwise.

## Visual standards
1080x1920, 30 fps, H.264 + AAC; all text Montserrat ExtraBold (free, SIL Open Font License). A black bar (y 0-420) holds the hook and take; the reframed clip fills y 420-1920. The bar keeps text off the face and clear of app buttons (top 150 px, bottom 380 px; [`vertical-shorts`](../../skills/assembly-and-qa/vertical-shorts/SKILL.md)). No source compares bars with full-bleed clips; log the layout. Station 2's pacing, character-lock and custom-thumbnail checks don't apply: nothing is generated.

**Hook, frame one to the end.** 3-7 words, at most 36 characters, uppercase: the name fans search for, then what happens, present tense, e.g. KAI CENAT GETS GTA 6 EARLY (format example only; Kai Cenat had no confirmed campaign on Dec 20). 64 px, white, centred, at most 2 lines and 840 px wide, top at y 170. Why: YouTube first checks whether viewers "choose to watch it, ignore it, or click 'not interested'" ([YouTube Help](https://support.google.com/youtube/answer/11914225)). No source tests hook wording.

**Take line: one-line setup or verdict.** 3-6 words, at most 30 characters, sentence case, 48 px, yellow #FFD400, top at y 340. Default: a verdict, from the peak to the end (at least 2 s); a setup, from frame one, only when the hook can't carry the context. Say what the picture doesn't: not "He screams" but "Worst timing all stream". Why: the October 2026 reach cut doesn't count "VO descriptions of what's happening on screen" as added value ([SEJ](https://www.searchenginejournal.com/youtube-original-shorts-reposted-clips-reach/591774/)); Instagram counts "unique text on the content itself that provides more context", not subtitles ([Instagram](https://creators.instagram.com/blog/rewarding-original-creators-on-instagram)). Untested for stream clips: insurance.

**Captions, burned in.** The speakers' words from `speech-to-text` timings, names checked by hand. Uppercase, 72 px, white, 8 px black outline, no box; the spoken word turns yellow #FFD400. One line of 2-4 words, at most 16 characters, within x 120-960, centred on y 1190; clear after 0.7 s without speech. Why: the norm, on 80.2% of OpusClip's 13.5 million clips (prevalence, not effect); the comic study ruled out caption style and polish as what separates hits (Arbiter research 2026-12-20).

**End frame.** No end card, logo, subscribe ask or "part 2". Cut within 0.5 s of the reaction's last word or laugh, text still up, so the loop returns straight to frame one. Why: a Shorts view counts every start and replay ([TechCrunch](https://techcrunch.com/2025/03/26/youtube-is-changing-how-youtube-shorts-views-are-counted)), and campaigns pay on public counts ([Content Rewards](https://contentrewards.com/articles/clipping-payouts-explained.md)). Thumbnail: frame one.

## Audio standards
- Stream audio only. **No music:** a copyright claim can block a video in some countries or all ([YouTube Help](https://support.google.com/youtube/answer/6013276)). Skip moments with loud music under the speech.
- **No voice by default.** A test (Owner only) uses one stock voice from a paid ElevenLabs plan, which allows commercial use ([ElevenLabs](https://elevenlabs.io/pricing)), on the take line only. Never clone or imitate a real person: likeness claims cover AI matches of a face or voice ([YouTube Help](https://support.google.com/youtube/answer/17133929)). Never the free Edge voices: commercial use "could be a violation" ([Microsoft Q&A](https://learn.microsoft.com/en-us/answers/questions/2088770/are-opensource-edge-tts-free-for-commercial-use)). Untested in review.
- -14 LUFS, true peak ≤ -1 dBTP (studio default), mandatory audible-audio QA.

**No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.** Nothing is generated in this lane.

## Title and description
- Title: the streamer's name, then what happens; sentence case, **<= 40 characters** (40 chars max), at most one emoji, at the end, e.g. Kai Cenat gets GTA 6 early 😭 (format example only, as above). Studio-wide lock: short, punchy titles that stay fully readable without truncating.
- Description: "From <Streamer>'s <platform> stream, <Mon D, YYYY>."; the brief's link or handle; then **3 to 5 targeted, niche-relevant hashtags** at the bottom (streamer, game or event, the brief's). Never put hashtags in the title. YouTube ignores all hashtags on a video with more than 60 ([YouTube Help](https://support.google.com/youtube/answer/6390658)). Same text on all three apps.

## Campaign briefs
- A brief may require a handle tag, a link, hashtags, a length, a posting window, an audience-country share or disclosure. **The brief wins over this guide**, never over the studio rules in [channels/README.md](../README.md).
- Disclosure: if a brief names a brand or asks, turn on each app's paid-promotion label (YouTube: "paid promotion" in video details, [YouTube Help](https://support.google.com/youtube/answer/154235)). The research didn't cover disclosure; if a brief is silent, Gabriel decides (Owner only; default: label every campaign clip on all three apps, since each is paid for by the campaign).

## Do's
- Post on every app the campaign counts: each post is paid on its own public count ([Content Rewards](https://contentrewards.com/articles/clipping-payouts-explained.md)).
- Name the person in frame one and the title: people search names (576,000 median above).
- Keep flops up; judge on day 30. "An individual video's underperformance does not penalize a channel overall", though long-term performance "can be affected" if a viewer "consistently stops watching videos" ([YouTube Help](https://support.google.com/youtube/answer/16559651)).

## Don'ts
- **No AI likenesses of streamers** (generated faces, face swaps, voice clones): "Likeness claims can block a video from being viewed completely", and an AI label doesn't give permission ([YouTube Help](https://support.google.com/youtube/answer/17133929)).
- **No bought views, likes or follows:** campaigns take back unsettled pay for fake views or banned accounts (Content Rewards, above), and YouTube can strike or remove for them ([YouTube Help](https://support.google.com/youtube/answer/3399767)).
- **Don't repost another clipper's cut;** download from the source. All three apps cut reach for unoriginal reposts (SEJ and Instagram, above; [TikTok](https://www.tiktok.com/community-guidelines/en/integrity-authenticity/)).
- Don't delete a live clip: deleted posts stop earning (Content Rewards, above), and deleting needs Gabriel's say-so (studio rule).
- Don't add or fix lip sync in post-processing on already-generated video (studio rule).
