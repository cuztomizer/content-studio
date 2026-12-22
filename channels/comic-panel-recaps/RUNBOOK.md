# Comics Lane Truth Runbook (draft)

**Status: channel live** at [@comicslanetruth](https://www.youtube.com/@comicslanetruth) (`UC0sx8Nhw-RDfvFj2TK7yDmg`). The first Shorts are a pilot, made by hand with the skills the studio already has. Profile refresh follows the [Channel & Profile Setup Pipeline](../../pipelines/channel-setup-pipeline.md).

## 0. Before the first upload
- **Page source (owner).** Confirm where page images come from and that a cropped panel is still sharp at 1080 px wide. Press reports say Marvel Unlimited's library import closes on 2026-12-21 and that its successor app does not allow screenshots. No page image goes in this repo.
- **Channel.** Comics Lane Truth is live at `@comicslanetruth`. Account placement: [Channel & Account Groupings](../../docs/ACCOUNT_GROUPINGS.md).
- **Channel profile.** Banner, avatar, bio and display-name changes go through the Channel & Profile Setup bot: owner review in chat, then YouTube Studio, then a live check of `youtube.com/@comicslanetruth`.
- **Pass line, written before upload 1.** Suggested: after 14 Shorts, **go** if median day-7 views reach 3x the flagship's at the same age. **Stop** if they are below the flagship's, at any copyright strike, or at two blocked uploads. Otherwise make 10 more and read it again. The owner sets the final numbers.
- **Log** in place (step 8).

## 1. Pick and score the story (Station 1: Script & Story)
- One complete, self-contained story, usually one issue. Log series and issue.
- Score it on the six-point checklist in the [Style Guide](STYLE_GUIDE.md). Points 1 and 2 are required. Log the full score and one line of proof per point.

## 2. Script (Station 1)
- About **375-600 words** for 100-160 s. One narrator, third person, past tense. No "you", no questions to the viewer, no quoted dialogue.
- Default outline (a starting point, not a gate): the story's strangest fact first, with the character's name; rewind on "because"; the threat; the rule; the stakes said aloud; two or three try-and-fail steps; the big move; a twist or bigger threat in the last 15-25 s; stop.
- Checked: the main answer comes after **70%** of the runtime; the Short ends on the final story beat or twist; **no call to action and no Doom closer**.
- Write one line per panel: about 8 words, with the page and panel it sits on.
- Draft 3 titles (one named character, present-tense verb, the event; under 40 characters), a thumbnail concept and a description.

## 3. Narration (Station 3: Audio), before the panels are timed
- One narrator at **190-230 words per minute**. Make a pronunciation list for every proper name and check each one by ear.
- No silence of 0.3 s or more. Dramatic narration over a **sweeping orchestral music bed** from the **YouTube Audio Library only** (no Pixabay, no code-generated scores). **Zero SFX**: no explosions, lasers, footsteps or other sound-effect clutter.
- Mix to **-14 LUFS**, true peak <= -1 dBTP. Run `studio-audible-audio-qa`; it must PASS. Its script only fails gaps over 2.5 s, so also test the final mix for silence of 0.3 s at -30 dB.
- Save word timings for the captions.

## 4. Panels (Station 2: Visuals)
- One cropped panel per line of narration. Pick the 9:16 window and the move (pan; zoom rarely) for each.
- Nothing is generated or animated, so there is no lip sync on this channel. **No post-hoc lip sync** (studio rule).
- Make a labelled contact sheet for review, and the custom vertical thumbnail.

## 5. Assembly & QA (Station 4)
- Final 1080x1920, 30 fps. Captions from the word timings.
- QA against the Style Guide: 0 bars, 0 blurred borders, 0 full pages, 0 static panels; no caption gap over 0.5 s; first word within 0.1 s; ends within 0.5 s of the last story word; **no CTA and no Doom closer**.
- `studio-final-assembly-qa`: confirm the Short ends on the final story beat or twist with no CTA. Skip lip-sync checks. Re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel comic-panel-recaps --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Pre-publish approval (mandatory)
- Send the owner in chat: final video, custom thumbnail, title (+ alternates), description, QA results.
- Wait for an explicit OK. Never auto-publish.

## 7. Publish & spacing
- Twice daily: **7:00 AM ET** and **5:00 PM ET**; at most **2 Shorts a day**; at least **8 hours** since the last Short on the channel.
- Check on the first upload whether YouTube added dubbed audio tracks. YouTube can refuse to dub speech that is too fast.

## 8. After publishing: log every Short
- Before upload: story source (series, issue), subject, checklist score with proof, opening type (strangest panel first, or story order), test arm, length, words per minute.
- After: views at day 1, 7 and 28; any claim, block or strike.
- Studio-only numbers ("viewed vs swiped away", average percentage viewed, subscribers gained, views by audio language) go in the private store, never in this repo.
- **Any copyright strike: stop and tell the owner. Any blocked upload: log it; no re-upload.**
- Never delete a live video or comment unless the owner clearly says to.

## Reviews
- Read the pass line after 14 Shorts. Review again at 20 and 40. Never judge the format on one Short.
- Time every step during the pilot. New skills are written afterwards, for the slow steps only.
