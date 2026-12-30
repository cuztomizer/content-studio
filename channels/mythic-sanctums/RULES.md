# Mythic Sanctums — Rules of Operation

These are the canonical rules for Mythic Sanctums builders and for the independent Video QA Reviewer. The other files in this folder follow this one; if they differ, this file wins.

## Channel

| Field | Value |
|---|---|
| Channel | Mythic Sanctums |
| Slug | `mythic-sanctums` |
| Handle | [@MythicSanctums](https://www.youtube.com/@MythicSanctums) |
| Channel ID | `UC4zyA8S7wMrKRcPCIY2ljsA` |
| Account | Gabriel's personal Google account (the owner account of @MythicSanctums), created Dec 29, 2026. Not Studio Account A (Nuvo Cuts and Multiverse What Ifs) |
| Niche | Clean, all-fandom character ambience: Marvel, DC, The Lord of the Rings, Star Wars and seasonal character worlds |
| Verification | Not phone-verified as of Dec 30, 2026. Uploads are capped at 15 minutes until the channel is phone-verified |
| First planned upload | Doom Library New Year's Eve ambience, 3 hours 20 minutes: Doom reading in his library while Thor and Iron Man visit |

**Brand separation:** the "*After Dark" brand family stays exclusively on its own account, Studio Account B (the account that owns @scarlettafterdk). Mythic Sanctums is a clean original ambience channel on Gabriel's personal Google account. Do not upload it to Studio Account A or Studio Account B, and do not mix After Dark branding into it. Account addresses are kept out of this public repository; see [Channel & Account Groupings](../../docs/ACCOUNT_GROUPINGS.md).

## Before you start

1. Load the current `cuztomizer/content-studio` repository.
2. Read `START_HERE.md` when it is present on the checked-out branch, otherwise [channels/README.md](../README.md).
3. Read this file and [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md), then the remaining files listed below.
4. Every build brief points only to `channels/mythic-sanctums/`, plus the shared startup and publishing procedure. Do not borrow another channel's style files or overlays.

## Style files to load

- [README.md](README.md)
- [VIDEO_STRUCTURE.md](VIDEO_STRUCTURE.md)
- [CREATION_GUIDE.md](CREATION_GUIDE.md)
- [DO_AND_DONTS.md](DO_AND_DONTS.md)
- [STYLE_GUIDE.md](STYLE_GUIDE.md)
- [RUNBOOK.md](RUNBOOK.md)
- [LANE.md](LANE.md)
- [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md)
- [channel.json](channel.json)

## Hero scene and production limits

- **Hero scene first.** Show Gabriel the hero scene and get his approval before animating or rendering the full video.
- **Zero new Runway spend.** This has no exceptions, including for fixes, retries or regenerations. Other paid services may be used only when Gabriel explicitly orders it for a specific job, after receiving a price quote. Never use paid services on a bot's own initiative, including for fixes, retries or regenerations.
- **Visual sources.** No commercial film or TV footage. Characters must be original renders or animations. Environments must also be original or royalty-free.
- **Assets.** Store copyrighted assets, including character artwork, generated scenes featuring copyrighted characters, videos, thumbnails and QA frame captures, in OneDrive. Never commit them to this public repository. Only text documentation belongs here.

## Rendering

All renders, including previews, fixes and full-length videos, must use the shared render lock: `flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2 ...`. Only one heavy render runs at a time.

## Video formats

### Long-form

- 1920x1080, 16:9, 30 fps.

### Shorts

- 1080x1920, 30 fps, 100% full-bleed 9:16, with the subject centered.
- No letterboxing, pillarboxing or blurred bars. Compose or reframe the scene for vertical viewing so the subject remains centered.
- All character animation, source, approval and QA rules in this file apply to Shorts.
- Shorts thumbnails follow the same photoreal, zero-text rule; see the [publish checklist](../../docs/PUBLISH_CHECKLIST.md).

## Character animation

Apply every rule to every character and every occurrence, across all fandoms.

| ID | Rule |
|---|---|
| A1 | **Solid characters.** Characters never turn see-through, fade, flicker or disappear. This includes feet and legs. A character may be correctly hidden by furniture or a doorway, or leave fully through a doorway or off screen; that is occlusion or a continuous exit, not disappearing. |
| A2 | **Consistent scale.** Characters never shrink or change size unnaturally while walking, sitting or standing. The only allowed size change is smooth, natural perspective as a character moves deeper into or out of the room, such as entering or leaving through a doorway. |
| A3 | **Doorway fit.** Characters are scaled correctly for doorways and the room. A character must fit through the doorway it uses, with headroom. |
| A4 | **No foot sliding.** Planted feet stay fixed on the floor while the body moves. Legs alternate in a real walking cycle that matches the speed of travel. |
| A5 | **Continuous, fluid walks.** Use continuous walks only. No jump cuts, teleporting, popping in or out, or skipping from one position to another. Never use reversed clips, which make characters walk backwards. Characters face the direction they travel. Make the walking more fluid: smooth starts, natural strides and smooth stops. |
| A6 | **Gradual turns.** Every turn happens gradually over about 1 second or more (about 30 frames at 30 fps), through continuous in-between poses such as three-quarter and front views. Never snap between facing directions in one frame or two. |
| A7 | **Furniture layering.** Characters walk behind chairs and cross in front only when going to sit. Furniture correctly covers the parts of the character that are behind it. When the character is seated, the chair, body and table layering must still be physically correct. |
| A8 | **Locked room.** Furniture and the room never move or drift. The camera stays locked. Chair pixels stay locked while a character sits down and stands up. |
| A9 | **Doors.** Every door and doorway in the approved scene is present on every frame and does not disappear, flicker or move. |
| A10 | **Capes.** Capes stay attached and move naturally with the character. A cape is never left behind, detached, frozen in place while the character moves, or dropped from the frame. |
| A11 | **Iron Man flight.** Iron Man flies in with his thrusters glowing throughout the flight, fits through the doorway, and transitions continuously to landing. |
| A12 | **Fireworks.** Fireworks are never drawn over characters. Keep them behind characters and within the outdoor area or windows of the scene. |
| A13 | **Page turns.** A reading character visibly turns a page about every 25 seconds (for example, Doom in his library). The page movement must be readable on screen. |
| A14 | **Browsing.** Visitors browse unhurriedly before taking a book. They do not grab a book immediately. Taking, holding and returning a book are continuous, with the book in the hand until it is placed back. |
| A15 | **Returned books.** A returned book stays on the shelf in the same place for the rest of the video, including across loop seams, unless a character visibly takes it again. |

Sitting and standing are also gradual, continuous actions with stable hair, face and costume.

## Voice settings

- No narrator, host or character dialogue by default. Use ambient sound and soft music. Use only original or royalty-free audio, or YouTube Audio Library tracks, for music and ambient sound.
- Fire sound is soft and gentle, never harsh, sharp or piercing.
- If speech is ever added with approval, follow the studio narrator lock (`docs/NARRATOR_VOICE_LOCK.md` on branches that contain it). It does not add narration to this channel.

## QA proof expectations

Before sending any cut to the independent Video QA Reviewer, the builder must run scripted checks on **every frame of the rendered output** and attach the evidence. Sampled frames, still contact sheets alone, or a statement that something "looks fine" do not clear a check. **Any missing, failed or uncleared check blocks a PASS.**

Keep the evidence with the build outside this public repository, and store copyrighted frames or videos in OneDrive. Include:

- The version, SHA-256, resolution, frame rate and frame count of each reviewed file. Evidence from an earlier version does not clear a new cut unless the script proves the relevant frames are unchanged and the reviewer accepts that proof.
- The script used and the command to rerun it.
- A machine-readable per-frame log (CSV or JSON) and a summary with PASS or FAIL for each item below, listing every failing frame number and timestamp.
- An inventory of every walk, turn, entrance, exit, flight, sit, stand, browse, book transfer and page turn.

| Check | Required per-frame scripted evidence |
|---|---|
| A1 Solidity | Opacity or alpha of each character and of its feet and legs; flag transparency, fading, flicker or unexpected absence. |
| A2, A3 Scale | Bounding-box height and scale per character over time, compared with depth position; compare each character with the doorway height while passing through it. |
| A4 Foot contact | For every walk, track both feet; report displacement of each planted foot during every ground-contact interval. |
| A5 Continuity | For every walk, per-frame position, frame-to-frame change, facing direction versus direction of travel, and source-clip playback order; flag jumps, cuts, reversals and abrupt motion. |
| A6 Turns | For every turn, start and end frame, duration, and the sequence of intermediate poses; flag single-frame or near-single-frame changes. |
| A7 Layering | For every pass near furniture, overlap the character mask with the furniture mask and report any character pixels drawn in front of furniture except when moving in to sit or while seated. |
| A8, A9 Room and doors | Compare unoccluded furniture, chair and room pixels and each door or doorway against the approved background; report presence, position shift and pixel difference, especially through every sit and stand. |
| A10 Capes | Track cape presence and the attachment point to the character's body; flag separation, lag that leaves the cape behind, or a static cape on a moving character. |
| A11 Flight | For every frame of Iron Man's flight, measure visible thruster glow at his boots or repulsors. |
| A12 Fireworks | Compute the overlap between the fireworks layer and every character mask; the fireworks must never be composited over a character. |
| A13 Page turns | List every page-turn interval and the time between turns; measure visible change in the book area during each turn. |
| A14, A15 Books | Time each browse separately from the reach and take. Track each book through taking, holding and returning. After each return, verify the book remains in its shelf position on every frame through the end. |
| Audio | Measure integrated loudness, true peak, silence and sharp high-frequency transients in the fire sound, across the mix and at segment joins. Also listen to confirm the fire is soft. |

If a check does not apply to a scene (for example, no fireworks or no books), mark it not applicable and give the reason. For a full-length video assembled from repeated segments, check every frame of every unique segment and every frame across every join, and prove by script that the full video contains only those checked segments.

## Approval gates

1. Gabriel approves the hero scene.
2. The builder completes the per-frame evidence above.
3. **Every cut passes the independent Video QA Reviewer before it is sent to Gabriel.** If the reviewer returns FAIL, fix the cut and resubmit the new cut to the Video QA Reviewer.
4. **Before publishing an ambience video, Gabriel must see and approve a preview showing every animation**: fire, fireworks, character entrances and exits, walks, turns, sitting, standing, flight, capes, browsing, page turns and any other motion. Gabriel does not need to watch the full-length ambience render.
5. The full-length render must use only the approved animations. If any animation changes, the new cut goes back through the Video QA Reviewer and then to Gabriel.
6. Any non-ambience video requires Gabriel to watch the exact full final cut and explicitly approve it.

Never auto-publish.

## Titles, thumbnails and publishing

- Never put "No Ads", "No Mid-Roll Ads" or similar wording in titles.
- Titles are 40 characters or fewer, with no hashtags. Put 3 to 5 niche hashtags at the bottom of the description.
- Thumbnails are **photoreal with zero text**: no words, letters, numbers, badges or text overlays.
- A custom thumbnail is mandatory for every upload wherever the channel allows it. Follow the [mandatory publish checklist](../../docs/PUBLISH_CHECKLIST.md) and run `scripts/preflight_check.py`. The checklist's capability table is the source for thumbnail support; `mythic-sanctums` is registered there, and the preflight script reads that table.
- Unverified channels may not allow custom thumbnails. As of Dec 30, 2026, the publish checklist records this channel as not phone-verified. Prepare the thumbnail anyway. While the checklist says **No**, use YouTube's available fallback and record the reason as the checklist requires. Once the channel is phone-verified, update the checklist and [phone-verification map](../../wiki/channel-phone-map.md), and upload the prepared thumbnail. Do not start phone verification unless Gabriel asks.
- **The planned 3 hour 20 minute upload exceeds the 15-minute limit of an unverified channel.** Do not upload it until the channel is phone-verified or Gabriel explicitly decides otherwise. Do not silently shorten it.
- Before uploading, confirm the destination is Mythic Sanctums (`UC4zyA8S7wMrKRcPCIY2ljsA`) on Gabriel's personal Google account.
- Never mark a publish done until the thumbnail requirement is satisfied and the publish report passes.

## Live videos and streams

- Never stop or interrupt a running live ambience stream.
- Never delete or unlist a live video without an explicit order from Gabriel.

## Open items

- Phone verification is still needed before the 3 hour 20 minute Doom Library New Year's Eve video can be uploaded.
- No approved reference video is recorded yet. The Doom Library previews in [REFERENCE/REFERENCE.md](REFERENCE/REFERENCE.md) are review examples only.
