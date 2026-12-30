# History After Dark with Scarlett Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel history-after-dark --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

Runs through the 4-station production line, adapted for History After Dark. A full episode takes roughly 60-90 minutes of build time, mostly clip generation and re-takes.

## 1. Idea & script (Station 1: Script & Story)
- Pick the topic: viewer requests and Gabriel's picks come first, then the ranked backlog (history myths, geography, lost cities, strange borders). Mark the topic in progress.
- Research and write a fact sheet: each claim, 2 independent sources with URL and date opened, the exact wording to use, and the nuance or uncertainty.
- Write the spec: hook (myth-bust, on camera, ~2 s) -> intro line -> place/setup with a place tag -> 2-3 scenic beats -> "But the real story..." -> twist -> payoff -> sign-off. 45-58 s, hard cap 59 s, about 120-140 spoken words.
- Mark each shot `studio`, `location` or `scenic`, and give host shots the exact spoken line.
- Draft the title ("<myth statement> <emoji> | History After Dark with Scarlett"), description with sources and AI disclosure ending with 3 to 5 targeted niche hashtags, tags, comment asking viewers to pick the next place, short caption for Instagram/TikTok/X, and thumbnail concept. Never put hashtags in the YouTube title.
- If running an experiment, change only one variable per episode.

## 2. Optional punch-up (Comedy Studio)
- Optional: tighten the hook and the twist line while keeping the facts and hedges intact.

## 3. Fact-check gate
- Before visuals, re-check every number, date and name in the script against the fact sheet. Hedge debated points, drop unsourced claims.
- Station 4 repeats this check on the final captions and description.

## 4. Visuals & animation (Station 2)
- Make Scarlett stills from the master references (face, hair, beauty mark, glasses, approved figure, the episode's gown color), then image-to-video for host shots. Scenic shots: place footage, 6-8 s, no people or text unless needed.
- **Animate Scarlett's mouth natively while generating each speaking shot**, with her saying the exact line. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
- Make up to 3 takes per host shot and keep the best: says the line exactly, mouth in sync, on-model face and outfit.
- Check look rules: no walking, no blazer, at most one or two leans, side/3/4 framing, nothing explicit, no real-person likeness, no burned-in AI text.
- Make the custom vertical thumbnail with every title word, badge, key number, and Scarlett's face inside the desktop-safe center vertical zone, at least **18%** margin from the top and bottom of the 9:16 frame.

## 5. Audio & lip-sync (Station 3)
- Voice: Scarlett's voice timbre for on-camera lines and narration. Voice matching is audio-only and leaves the picture untouched.
- Check that each host shot's native mouth movement from Station 2 matches the line at phone size. **No post-hoc lip sync**; if it doesn't match, send the shot back to Station 2 to regenerate.
- Music only from the YouTube Audio Library if used; native ambience as a ducked bed.
- Mix to -14 LUFS, trim host clips to the speech window, keep the ending clean (tail after the last word, closing word complete).
- Run `scripts/audio_qa.py` (audible-audio QA). Must PASS.
- Word-level timestamps for the bold word-synced captions.

## 6. Assembly & QA (Station 4)
- Final 1080x1920 export, bold word-synced captions with gold keywords, place tags, "FOLLOW @SCARLETTAFTERDK" end card in the last 3 s.
- Checks: format and duration (under 59.5 s), -14 LUFS, lip sync at phone size, transcript vs script (names and numbers right), caption sync, contact sheet (on-model Scarlett in every host shot), no dead air over 0.5 s, clean ending, end card present.
- Re-run the fact-check gate on captions and description, and re-run audible-audio QA on the final file.
- Prepare the upload text: title, description with sources and AI disclosure, tags, comment, short caption, and the checklist (altered/synthetic content = Yes, not made for kids, Education).

## 7. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, custom thumbnail, title, description, comment draft, and QA results including audio QA and fact-check.
- Wait for his explicit OK. Never auto-publish.

## 8. Publish & spacing
- Publish Public only after approval, from the History After Dark channel.
- One Short per day is the plan; keep Shorts on the same channel spaced out, and never post two close together.
- Turn AI labels on. Cross-post to Instagram, TikTok and X with the short caption (no YouTube plug, no links, ends "Follow @scarlettafterdk for more"), AI labels on.

## 9. After publishing
- Post the comment from the History After Dark channel. Don't chase phone verification for pinning.
- Log the episode (topic, hook, length, experiment) and pull public stats the next day; update lessons, and promote a rule only after 3 or more agreeing videos.
- Never delete a live video or comment unless Gabriel clearly says to.
