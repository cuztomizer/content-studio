# Comics Lane Truth Runbook (draft)

**Before publishing (mandatory):** follow the [publish checklist](../../docs/PUBLISH_CHECKLIST.md). Every build needs a custom thumbnail in this channel's style; run `python3 scripts/preflight_check.py --channel comic-panel-recaps --publish-dir <build-dir> --format <short|long-form>`. Upload the thumbnail wherever this channel supports custom thumbnails, and verify it on the Studio Details page before marking the publish done.

**Status: channel live** at [@comicslanetruth](https://www.youtube.com/@comicslanetruth) (`UC0sx8Nhw-RDfvFj2TK7yDmg`). Comics Lane Truth now runs on the shared **4-station production line** with Multiverse What Ifs and Multiverso ¿Qué Pasaría Si?. Script & Story writes the straight-canon full-issue walkthroughs and Shorts scripts. Visuals & Animation captures the real comic-panel footage once for the flywheel. The Comics Lane Truth bot owns channel strategy, final QC, metadata, and publishing. Profile refresh follows the [Channel & Profile Setup Pipeline](../../pipelines/channel-setup-pipeline.md).

## 0. Before the first upload
- **Page source (locked Dec 22, 2026).** Capture untouched real comic panels from Marvel Comics powered by WEBTOON at `https://www.marvelcomicsapp.com`. Never AI-generated comic art. Never legacy `read.marvel.com`. No page image goes in this repo. Face-safe crops only: never crop heads or faces.
- **Channel.** Comics Lane Truth is live at `@comicslanetruth`. Account placement: [Channel & Account Groupings](../../docs/ACCOUNT_GROUPINGS.md).
- **Channel profile.** Banner, avatar, bio and display-name changes go through the Channel & Profile Setup bot: owner review in chat, then YouTube Studio, then a live check of `youtube.com/@comicslanetruth`.
- **Pass line, written before upload 1.** Suggested: after 14 Shorts, **go** if median day-7 views reach 3x the flagship's at the same age. **Stop** if they are below the flagship's, at any copyright strike, or at two blocked uploads. Otherwise make 10 more and read it again. The owner sets the final numbers.
- **Summary pilot, written before upload 1** (from [`ans-2026-12-20-iora-lab-battleworld-study`](../../handoffs/from-arbiter/2026-12-20-iora-lab-battleworld-study.md)). The first 14 Shorts alternate: 7 summary Shorts ("What is X?", [Style Guide](STYLE_GUIDE.md), Summary variant) and 7 full-story Shorts, starting with a summary. Tie both kinds to the film the same way: X, or the full story's title character, appears in Avengers: Doomsday. Read it with the pass line above, when the 14th Short is 7 days old. The channel's pass line reads all 14 Shorts, both kinds together; its stop (or a strike, or two blocked uploads) ends both kinds. The numbers below are suggestions; the owner sets the final ones:
  - **Go** if the summaries' median day-7 views is at least the full stories' median, and at least 2 of the 7 summaries reach 10,000 views by day 7. Then every other upload is a summary while the film is in theaters; after that, a summary only when a new film, trailer or show raises a "What is X?" question.
  - **Stop** if the summaries' median day-7 views is under half the full stories'. Then make full stories only.
  - Otherwise make 4 more of each, alternating (if the channel's pass line asks for 10 more, make those 10, alternating), and read once more on every Short of each kind with the same lines; go then needs 3 summaries at 10,000. If it is still neither, make full stories only.
  - Why 10,000: in YouTube search in December, 9 of 46 recent small-channel (under 10K subscribers) Shorts about a comics subject ("What is X?", "X explained"; Shorts about the film's ending left out, since summaries don't make them) had passed it (20%), and 6 of the 19 at least 48 hours old (32%). 2 of 7 is 29%. Outside Battleworld only 3 of 30 had, so this condition depends mostly on the subjects picked.
  - Second measure, outside the pass line: subscribers gained per Short at day 7 (Studio; private store only). Why: the model's accounts gained few followers per view (0.28 per 1,000 Instagram views, 0.57 per 1,000 YouTube views).
  - Why 7 of each: the film's window is short. 7 per kind only shows a large gap, like the model's (its 7 YouTube explainers had a median of 33.2K views, 16x the 2.0K of its 19 other Shorts; its 5 question-titled ones alone, 13.6K, about 7x), not a 2x one.
- **Log** in place (step 8).

## 1. Pick and score the story (Station 1: Script & Story)
- One complete, self-contained story, usually one issue. Log series and issue.
- Slate: start with *Secret Wars (2015) #1*, then #2, #3, #4, #5, and the rest of *Secret Wars (2015)* in issue-by-issue order. Never jump ahead to a later issue before the earlier parts are produced and published. After that run: Battleworld domains, then 1990s *Age of Apocalypse* starting with *Legion Quest* and Professor X. This channel builds the walkthrough first so Multiverse What Ifs can reuse the face-safe panels.
- Score it on the six-point checklist in the [Style Guide](STYLE_GUIDE.md). Points 1 and 2 are required. Log the full score and one line of proof per point.
- During the summary pilot, a full story's title character appears in Avengers: Doomsday (step 0), confirmed from a published plot summary or review (log the link).
- **Summary Short:** pick X from what Avengers: Doomsday has just shown or named, confirmed from a published plot summary or review (log the link). First open YouTube's Shorts search for "what is X" (or "who is X" for a person), signed out, look at the first 20 Shorts, and keep those whose titles ask about X. Open each one from a channel under 10K subscribers that was uploaded in the last 7 days (any age within that) and note its views. If there are at least 4 such Shorts and half or more sit under 1,000 views, pick another X; with fewer than 4, keep X. Why: in December, small channels' incursion Shorts had a median of 750 views (10 Shorts, 5 under 1,000, none at 10K), against 3.6K for their Battleworld Shorts (16, 4 under 1,000). Then log X, the film tie and the story inside X (series, issue), and score the checklist on that story before scripting (Style Guide, Summary variant); check point 1 again on the finished script in step 2.

## 2. Script (Station 1)
- About **375-600 words** for 100-160 s. One narrator, third person, past tense. No "you", no questions to the viewer, no quoted dialogue.
- Default outline (a starting point, not a gate): the story's strangest fact first, with the character's name; rewind on "because"; the threat; the rule; the stakes said aloud; two or three try-and-fail steps; the big move; a twist or bigger threat in the last 15-25 s; stop.
- Checked: the main answer comes after **70%** of the runtime; the Short ends on a story-specific closer that explains the stakes or pumps the next part; **no Subscribe CTA and no Doom closer**.
- Long-form scripts map every chapter: land the canon beat, explain why it matters in plain high-stakes terms, pump curiosity into the next chapter.
- Write one line per panel: about 8 words, with the page and panel it sits on.
- Draft 3 titles (one named character, present-tense verb, the event; <= 40 characters, no hashtags), a thumbnail concept, and a description ending with 3 to 5 targeted niche hashtags.
- **Summary Short:** about **200-270 words** for 60-80 s; if the two disagree, the time wins. Default outline (a starting point, not a gate): the title question and a one-line "In the comics," answer with the strangest fact; how X came to be, naming the one character; up to three concrete examples, one line and one panel each; what the character wants; the turn after 70% of the runtime; one line that says what X really was; stop. Present tense is allowed for what X is. Titles: "What is X?" (Style Guide, Summary variant).

## 3. Narration (Station 3: Audio), before the panels are timed
- One narrator at **190-230 words per minute**. Make a pronunciation list for every proper name and check each one by ear.
- No silence of 0.3 s or more. Dramatic narration over a **sweeping orchestral music bed** from the **YouTube Audio Library only** (no Pixabay, no code-generated scores). **Zero SFX**: no explosions, lasers, footsteps or other sound-effect clutter.
- Mix to **-14 LUFS**, true peak <= -1 dBTP. Run `studio-audible-audio-qa`; it must PASS. Its script only fails gaps over 2.5 s, so also test the final mix for silence of 0.3 s at -30 dB.
- Save word timings for the captions.

## 4. Panels (Station 2: Visuals)
- Visuals & Animation captures and renders the real comic-panel footage once for the whole flywheel. Comics Lane Truth canon comes first; Multiverse What Ifs reuses those face-safe panels; Multiverso mirrors the finished English What-If picture with zero duplicate video generation.
- This channel's picture stays 100% real Marvel Comics / WEBTOON panels. Do not add cartoon/animated clips, MCU clips, or AI-generated comic art.
- One cropped panel per line of narration. Pick the 9:16 window and the move (pan; zoom rarely) for each.
- Nothing is generated or animated, so there is no lip sync on this channel. **No post-hoc lip sync** (studio rule).
- Make a labelled contact sheet for review, and the custom vertical thumbnail.
- **Summary Short:** frame 1 and the panel under the last line are the same panel: the comic's clearest image of X, cropped to 9:16.

## 5. Assembly & QA (Station 4)
- Shorts: final 1080x1920, 30 fps. Captions from the word timings.
- Long-form: final 1920×1080, 30 fps, clean 16:9, **NO burned-in captions**, matching `.srt` upload.
- QA against the Style Guide: 0 bars, 0 blurred borders, 0 full pages, 0 static panels; face-safe crops; no caption gap over 0.5 s; first word within 0.1 s; ends within 0.5 s of the last story word; **no Subscribe CTA and no Doom closer**.
- `studio-final-assembly-qa`: confirm the Short ends on the story-specific closer with no Subscribe CTA. Skip lip-sync checks. Re-run audible-audio QA on the final file.
- Run `python3 scripts/preflight_check.py --channel comic-panel-recaps --manifest <episode_manifest.json>` against [channel.json](channel.json).

## 6. Channel bot final QC, metadata, and pre-publish approval
- The Comics Lane Truth bot owns channel strategy, final QC, metadata, and publishing.
- Confirm titles stay short, punchy, and **<= 40 characters**, with no hashtags in the title. Confirm the description ends with **3 to 5 targeted, niche-relevant hashtags**. Confirm Shorts thumbnails keep every title word, badge, and key face inside the desktop-safe center zone with at least **18%** margin from top and bottom.
- Send the owner in chat: final video, custom thumbnail, title (+ alternates), description, QA results.
- Wait for an explicit OK. Never auto-publish.

## 7. Publish & spacing
- Shorts twice daily: **7:00 AM ET** and **5:00 PM ET**; at most **2 Shorts a day**; at least **8 hours** since the last Short on the channel.
- Long-form: at least **1 per day**, ramping to **1–2/day**.
- Check on the first upload whether YouTube added dubbed audio tracks. YouTube can refuse to dub speech that is too fast.

## 8. After publishing: log every Short
- Before upload: story source (series, issue), subject, checklist score with proof, opening type (strangest panel first, or story order), test arm (summary or full story) and, for both kinds, the film tie (with its link); for a summary, X; length, words per minute.
- After: views at day 1, 7 and 28; any claim, block or strike.
- Format experiments follow [Tests & Evals](../../docs/tests-and-evals.md): log public views and likes at 24h, 72h, and 7d in [`docs/evals.json`](../../docs/evals.json).
- Studio-only numbers ("viewed vs swiped away", average percentage viewed, subscribers gained, views by audio language) go in the private store, never in this repo. Channel-level watch-hour totals may be published on the observability dashboard.
- **Any copyright strike: stop and tell the owner. Any blocked upload: log it; no re-upload.**
- Never delete a live video or comment unless the owner clearly says to.

## Reviews
- Read the pass line after 14 Shorts, together with the summary pilot (step 0). Review again at 20 and 40. Never judge the format on one Short.
- Time every step during the pilot. New skills are written afterwards, for the slow steps only.
