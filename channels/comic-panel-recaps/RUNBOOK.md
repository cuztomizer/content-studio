# Comic-Panel Recaps Runbook (draft)

**Status: planned.** Nothing is published until the owner has created the channel and the pass line below is written down. The first Shorts are a pilot, made by hand with the skills the studio already has.

## 0. Before the first upload
- **Page source (owner).** Confirm where page images come from and that a cropped panel is still sharp at 1080 px wide. Marvel Unlimited's library import closes on 2026-12-21. Its successor app (run by WEBTOON) blocked screenshots at launch; one report (Comics Beat, 2026-11-20) says an update two days later restored screenshots and screen recording. Nobody has re-tested today's app. No page image goes in this repo.
- **Channel (owner).** The owner creates the channel and decides its account. See [Channel & Account Groupings](../../docs/ACCOUNT_GROUPINGS.md).
- **Pass line, written before upload 1.** Suggested: after 14 Shorts, **go** if median day-7 views reach 3x the flagship's at the same age. **Stop** if they are below the flagship's, at any copyright strike, or at two blocked uploads. Otherwise make 10 more and read it again. The owner sets the final numbers.
- **Summary pilot, written before upload 1** (from [`ans-2026-12-20-iora-lab-battleworld-summary`](../../handoffs/from-arbiter/2026-12-20-iora-lab-battleworld-study.md)). The first 14 Shorts alternate: 7 summary Shorts ("What is X?", [Style Guide](STYLE_GUIDE.md), Summary variant) and 7 full-story Shorts, starting with a summary. Tie both kinds to the film the same way: X, or the full story's title character, appears in Avengers: Doomsday. Read it with the pass line above, when the 14th Short is 7 days old:
  - **Go** if the summaries' median day-7 views is at least the full stories' median, and at least 2 of the 7 summaries reach 10,000 views by day 7. Then every other upload is a summary while the film is in theaters; after that, a summary only when a new film, trailer or show raises a "What is X?" question.
  - **Stop** if the summaries' median day-7 views is under half the full stories'. Then make full stories only.
  - Otherwise make 4 more of each, alternating, and read again.
  - Why 10,000: in YouTube search in December, 14 of 58 recent "What is X?" and "X explained" Marvel Shorts from channels under 10K subscribers (24%) had passed it, and 8 of the 21 at least 48 hours old (38%). 2 of 7 is 29%.
  - Second measure, outside the pass line: subscribers gained per Short at day 7 (Studio; private store only). Why: the model's accounts gained few followers per view (0.28 per 1,000 Instagram views, 0.57 per 1,000 YouTube views).
  - Why 7 of each: the film's window is short. 7 per kind only shows a large gap, like the model's (its 7 YouTube explainers had a median of 33.2K views, 16x the 2.0K of its 19 other Shorts), not a 2x one.
- **Log** in place (step 8).

## 1. Pick and score the story (Station 1: Script & Story)
- One complete, self-contained story, usually one issue. Log series and issue.
- Score it on the six-point checklist in the [Style Guide](STYLE_GUIDE.md). Points 1 and 2 are required. Log the full score and one line of proof per point.
- **Summary Short:** pick X from what Avengers: Doomsday has just shown or named. First look at YouTube's Shorts results for "what is X", signed out: if most results uploaded in the last 7 days by channels under 10K subscribers sit under 1,000 views, pick another X. Why: in December, small channels' incursion Shorts had a median of 750 views (10 Shorts, none at 10K), against 3.6K for their Battleworld Shorts (16). Then log X, the film tie and the story inside X (series, issue), and score the checklist on the script (Style Guide, Summary variant).

## 2. Script (Station 1)
- About **375-600 words** for 100-160 s. One narrator, third person, past tense. No "you", no questions to the viewer, no quoted dialogue.
- Default outline (a starting point, not a gate): the story's strangest fact first, with the character's name; rewind on "because"; the threat; the rule; the stakes said aloud; two or three try-and-fail steps; the big move; a twist or bigger threat in the last 15-25 s; stop.
- Checked: the main answer comes after **70%** of the runtime; no call to action.
- Write one line per panel: about 8 words, with the page and panel it sits on.
- Draft 3 titles (one named character, present-tense verb, the event; under 40 characters), a thumbnail concept and a description.
- **Summary Short:** about **200-270 words** for 60-80 s. Default outline (a starting point, not a gate): the title question and a one-line "In the comics," answer with the strangest fact; how X came to be, naming the one character; up to three concrete examples, one line and one panel each; what the character wants; the turn after 70% of the runtime; one line that says what X really was; stop. Present tense is allowed for what X is. Titles: "What is X?" (Style Guide, Summary variant).

## 3. Narration (Station 3: Audio), before the panels are timed
- One narrator at **190-230 words per minute**. Make a pronunciation list for every proper name and check each one by ear.
- No silence of 0.3 s or more. No music bed. Sound effects on action lines only.
- Mix to **-14 LUFS**, true peak <= -1 dBTP. Run `studio-audible-audio-qa`; it must PASS. Its script only fails gaps over 2.5 s, so also test the final mix for silence of 0.3 s at -30 dB.
- Save word timings for the captions.

## 4. Panels (Station 2: Visuals)
- One cropped panel per line of narration. Pick the 9:16 window and the move (pan; zoom rarely) for each.
- Nothing is generated or animated, so there is no lip sync on this channel. **No post-hoc lip sync** (studio rule).
- Make a labelled contact sheet for review, and the custom vertical thumbnail.
- **Summary Short:** frame 1 and the panel under the last line are the same panel: the comic's clearest image of X, cropped to 9:16.

## 5. Assembly & QA (Station 4)
- Final 1080x1920, 30 fps. Captions from the word timings.
- QA against the Style Guide: 0 bars, 0 blurred borders, 0 full pages, 0 static panels; no caption gap over 0.5 s; first word within 0.1 s; ends within 0.5 s of the last story word; no closer.
- `studio-final-assembly-qa`, skipping its closer and lip-sync checks. Re-run audible-audio QA on the final file.

## 6. Pre-publish approval (mandatory)
- Send the owner in chat: final video, custom thumbnail, title (+ alternates), description, QA results.
- Wait for an explicit OK. Never auto-publish.

## 7. Publish & spacing
- At most **1 Short a day** during the pilot; at least **8 hours** since the last Short on the channel.
- Check on the first upload whether YouTube added dubbed audio tracks. YouTube can refuse to dub speech that is too fast.

## 8. After publishing: log every Short
- Before upload: story source (series, issue), subject, checklist score with proof, opening type (strangest panel first, or story order), test arm (summary or full story; for a summary, X and its film tie), length, words per minute.
- After: views at day 1, 7 and 28; any claim, block or strike.
- Studio-only numbers ("viewed vs swiped away", average percentage viewed, subscribers gained, views by audio language) go in the private store, never in this repo.
- **Any copyright strike: stop and tell the owner. Any blocked upload: log it; no re-upload.**
- Never delete a live video or comment unless the owner clearly says to.

## Reviews
- Read the pass line after 14 Shorts, together with the summary pilot (step 0). Review again at 20 and 40. Never judge the format on one Short.
- Time every step during the pilot. New skills are written afterwards, for the slow steps only.
