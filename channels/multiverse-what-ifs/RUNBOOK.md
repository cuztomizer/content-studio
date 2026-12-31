# Multiverse What Ifs Runbook

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel multiverse-what-ifs --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

Orchestrated by Multiverse Studio through the 4-station line. No History Studio check is needed.

## 1. Idea & script (Station 1: Script & Story)
- Read [WHAT_WORKS.md](WHAT_WORKS.md) first. Every pitch names the evidence line it leans on, next to its **Canon vs. Twist** line.
- Choose a genuine What-If: an alternate-timeline twist off a Comics Lane Truth canon Short that is already published, or a funny Doom What-If. Never pick a straight Marvel comics recap or a fight that already happened in the comics. Do not publish a paired What-If Short before its source Comics Lane Truth Short.
- Funny Doom What-Ifs: the line above is Gabriel's Dec 25 lock. The pilot's older Dec 22 rule ("No comedy or Doom sitcom slots", [pilot](PILOT_2026-12_RANKINGS_AND_PAYOFFS.md), "The mix" rule 3) disagrees with it. The Dec 25 text is newer, and [`docs/STUDIO_STRATEGY.md`](../../docs/STUDIO_STRATEGY.md) (line 3) says the Dec 25 lock overrides older channel notes, so this step follows the Dec 25 line (inferred). Gabriel confirming that is question 1 in [the 1,000-subscriber plan](../../docs/MWI_1000_SUBSCRIBERS_PLAN.md). A funny Doom What-If keeps every other rule: a real What-If divergence, Doom's still mask, full-bleed 9:16, YouTube Audio Library music. Copying a winner's frame where it breaks one of those, as the Dec 26 chipmunk Short did (unmasked Doom, letterbox, a song), is Proposal P1 in the plan, for Gabriel.
- Before upload, write the Short's pass line in its [pilot log](PILOT_2026-12_RANKINGS_AND_PAYOFFS.md#pilot-log) row: stalled under 3,000 views at 72 hours, pass at 10,000 (the plan's default lines until Gabriel sets others).
- Use `skills/script-and-story/studio-shorts-script-brief` plus the vendored scripting/hook skills.
- Every What-If pitch: verify exact comic canon and the current market (MCU movies, trailers, news). Put a one-line **Canon vs. Twist** check at the top. Build a genuine, unmistakable divergence point, never a thin canon retelling with MCU characters swapped in.
- Script: first-2-second MCU household-name hook, beat table, Doom central with the last word, mark masked vs unmasked speakers, end with a story-specific closer. Doctor Doom gets the win or the final cold word. Zero Subscribe CTA. Never copy a dropped Subscribe line onto another channel.
- Long-form scripts map every chapter: land the beat, explain why it matters, pump curiosity into the next chapter.
- Draft 3 titles (short, thrilling, <= 40 characters, spoiler-free, no hashtags), thumbnail concept, description ending with 3 to 5 targeted niche hashtags, comment draft.

## 2. Optional punch-up (Comedy Studio)
- Send the script for punchier lines and hooks; keep Doom deadpan and oblivious.

## 3. Visuals & animation (Station 2)
- Lock approved character designs (Doom, lean Thor, Apocalypse sheet, Magneto...).
- Mix short, transformative Marvel movie clips and classic Marvel cartoon/animated clips (*Avengers: Earth's Mightiest Heroes*, *X-Men*, *Fantastic Four*, *Spider-Man*, and similar) with reused Comics Lane Truth panels and custom visuals.
- If Gabriel asked to review stills, stop and show them before animating.
- Generate 1080x1920 shots: calm anime motion, 7-11 cuts/10 s, new keyframe per cut, bridged scene changes, characters together in shared scenes.
- Check character rules: still uncracked Doom mask, Apocalypse one portal and never runs, Magneto levitates, no boot jets or blood.
- Animate unmasked speakers' mouth/chin movement **natively while generating each shot**, timed to their line. **No post-hoc lip sync — mouth movement is animated natively at video-generation time in Station 2, never retrofitted in post-processing.**
- Make the custom vertical thumbnail.

## 4. Audio & lip-sync (Station 3)
- Generate voices; mix YouTube Audio Library music to -14 LUFS.
- Doom/Doombots: still mask + voice-driven eye glow on words (Station 3 sets the eye-glow timing).
- Unmasked: confirm the native mouth/chin sync from Station 2 is visible at phone size. **No post-hoc lip sync**; if it's bad, send the shot back to Station 2 to regenerate.
- Run `studio-audible-audio-qa` (`scripts/audio_qa.py`). Must PASS.

## 5. Assembly & QA (Station 4)
- Shorts: final 1080x1920 30 fps export, captions if used, story-specific closer last, spoken by Doctor Doom.
- Long-form: final 1920×1080 30 fps clean widescreen, **NO burned-in captions**, matching `.srt` upload.
- `studio-final-assembly-qa`: ffprobe checks, contact sheet, lip-sync check at phone size, re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel multiverse-what-ifs --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send Gabriel in chat: final video, custom thumbnail, title (+ alternates), description, comment draft, QA results incl. audio QA and the preflight output, and the pass line.
- Wait for his explicit OK. Never auto-publish.

## 7. Publish & spacing
- Shorts slots: **7:00 AM ET** and **5:00 PM ET**. Before publishing a Short, check at least **8 hours** since the last Short and fewer than 2 Shorts today.
- Long-form: at least **1 per day**, ramping to **1–2/day**.
- Publish Public only after approval.

## 8. After publishing
- Post the spoiler-free comment from the Multiverse What Ifs channel.
- Fill the upload's [pilot log](PILOT_2026-12_RANKINGS_AND_PAYOFFS.md#pilot-log) row at 48 hours, 7 days and 30 days, from public counts only. Studio numbers never go into this repo.
- Never delete a live video or comment unless Gabriel clearly says to.

## 9. Breakout watch and follow-up
- **A breakout** is any Short on this channel, in any format, with 10,000 views in its first 24 hours or 5,000 at 48 hours (`breakout_watch` in [channel.json](channel.json)). Until the refresh job raises an alarm, check the public counts of every Short under 72 hours old at least every 2 hours while the studio is working. The Dec 26 subscriber burst lasted about 7 hours.
- **Tell Gabriel the same day**: the Short, its views and the channel's subscriber count. Have a follow-up packet ready within 24 hours: 2 scripts with titles, description, thumbnail concept and a pass line each.
- **Follow-ups** keep the winner's frame and change one thing, a new variant or twist ([pilot](PILOT_2026-12_RANKINGS_AND_PAYOFFS.md), "The mix" rule 5). Ship each as soon as Gabriel approves it, and no later than 3 days after the winner crossed the line.
- **A winner that breaks a standing rule** (like the Dec 26 chipmunk Short: unmasked Doom, letterbox bars and a song): the packet holds two versions. One is a funny Doom What-If inside the rules (step 1), for example in the 25-30 s deadpan-loop format recorded as approved in open PRs #35 and #37, carrying the traits every hit shared ([WHAT_WORKS.md](WHAT_WORKS.md), section 2, item 3). The other keeps the winner's own frame and needs Gabriel's OK for that video (Proposal P1 in the plan).
- **Give the winner's viewers a next video.** Once a follow-up is live, pin a comment under the winner naming it, without the word "subscribe", set the winner's related-video link to it, and group both in one Shorts series. Channel-page layout changes need Gabriel's OK.
- Multiverso mirrors each approved follow-up the same day.
- Don't change this channel's cadence, and don't unlist or delete anything, while a Short is breaking out.

## 10. Dated film moments
- Keep the dated list of next moments the pilot asks for ("The mix" rule 4): trailers, the home release, casting news, box-office milestones.
- Put a locked-format hybrid on the channel within 72 hours of each moment. All 3 hybrids posted in the Avengers: Doomsday opening weekend beat the plateau; none of the 6 posted Dec 22-26 did ([WHAT_WORKS.md](WHAT_WORKS.md), section 2, item 4).
