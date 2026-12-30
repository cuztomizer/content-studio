# Mandatory Publish Checklist — All Channels

Every upload on every channel must complete this checklist: Shorts, long-form, ambience, dubs, compilations, cross-posts, scheduled videos, and retries of an existing draft. It applies to browser uploads through YouTube Studio and to API uploads. Existing owner-approval and QA requirements still apply. This checklist is shared publishing procedure only; the thumbnail's visual style comes exclusively from the destination channel.

## 1. Before upload: prepare and check the thumbnail

- The video's build folder must contain a readable custom thumbnail file.
  - **Long-form:** 1280x720 or larger, horizontal 16:9.
  - **Shorts:** 1080x1920.
  - **File size:** JPEG or PNG, no larger than **50 MB**, the cap documented in [`thumbnail-design`](../skills/visuals-and-animation/thumbnail-design/SKILL.md).
- Open the image and confirm that it meets **that channel's own** thumbnail style in `channels/<channel>/` (`STYLE_GUIDE.md`, `RUNBOOK.md`, and `RULES.md` where present). For Shorts, keep title text, badges, and key faces at least 18% from the top and bottom edges. The automated check cannot judge visual style.
- Prefer `thumbnail.jpg` or `thumbnail.png` at the top of the build folder. Other top-level JPEG/PNG images whose filenames contain `thumb` are also detected. Keep the approved thumbnail with the build; do not commit copyrighted thumbnails to this public repository.
- Prepare a thumbnail even when the destination channel currently cannot upload custom ones.
- Run the publish preflight from the repository root. It requires only the channel, build folder, and format:

```bash
python3 scripts/preflight_check.py --channel <channel-slug> --publish-dir <build-dir> --format short
python3 scripts/preflight_check.py --channel <channel-slug> --publish-dir <build-dir> --format long-form
```

- Builds using the assembly gate must also pass `python3 scripts/shippable_gate.py --build-dir <build-dir>`, which now requires a thumbnail too.
- If any check fails, **stop before uploading**, fix the build, and rerun the check. If several valid thumbnails exist, select the approved one with `--thumbnail <path-inside-build-dir>`.

## 2. Check the destination channel's capabilities

As recorded on December 30, 2026. Check the destination channel separately for every cross-post or dub.

<!-- thumbnail-capabilities:start -->
| Channel | Slug | Phone-verified (custom thumbnails allowed) | Shorts can take an uploaded thumbnail | Notes |
|---|---|---|---|---|
| Multiverse What Ifs | `multiverse-what-ifs` | Yes | check in Studio | — |
| Comics Lane Truth | `comic-panel-recaps` | No | No | Verification is on hold. |
| Multiverso ¿Qué Pasaría Si? | `multiverso-que-pasaria-si` | No | No | — |
| Nuvo Cuts | `nuvo-cuts` | No | No | Do not change this channel's verification status. |
| Crossover Clash | `crossover-clash` | No | No | Not phone-verified per the phone-verification map. |
| StillWaterAfterDark | `stillwater-after-dark` | Yes | check in Studio | Verified per the phone-verification map; custom thumbnails enabled. |
| Melodic Sessions | `melodic` | check in Studio | check in Studio | — |
| Serene Serenity Sounds | `serene-serenity-sounds` | check in Studio | check in Studio | — |
| Timeless Nocturne | `timeless-nocturne` | check in Studio | check in Studio | — |
| Synapse | `synapse` | check in Studio | check in Studio | — |
| Mystic Retreat | `mystic-retreat` | check in Studio | check in Studio | — |
| Mythic Sanctums | `mythic-sanctums` | check in Studio | check in Studio | Not phone-verified as of Dec 30, 2026; may not allow custom thumbnails. 15-minute upload cap until verified. |
| Bobble Battles | `bobble-battles` | check in Studio | check in Studio | — |
| History After Dark with Scarlett | `history-after-dark` | check in Studio | check in Studio | — |
| Streamer Clips | `streamer-clips` | check in Studio | check in Studio | — |
| What If You | `what-if-you` | check in Studio | check in Studio | — |
| Untold Files | `untold-files` | check in Studio | check in Studio | — |
| Miami Moms | `miami-moms` | check in Studio | check in Studio | — |
| Flipped Classics | `flipped-classics` | check in Studio | check in Studio | — |
| Dumbest Day in History | `dumbest-day-in-history` | check in Studio | check in Studio | — |
| Unsolved History | `unsolved-history` | check in Studio | check in Studio | — |
| Any channel not listed above | — | check in Studio | check in Studio | Add the channel to this table before publishing. |
<!-- thumbnail-capabilities:end -->

- **Yes:** upload the custom thumbnail. There is no optional skip.
- **No:** do not try to upload a custom thumbnail for that format. Use YouTube's available fallback and record the reason in the publish report. This checklist does not authorize starting phone verification.
- **check in Studio:** open that channel's upload or video Details page and check whether it accepts an uploaded thumbnail for this format. If it does, upload the file. For a Short, check all thumbnail options available for that channel; a limit in desktop Studio alone does not mean the Short cannot take an uploaded thumbnail. If no upload option exists, use the best available frame or thumbnail option and record exactly what Studio showed, but leave the publish report incomplete and escalate rather than silently treating an unknown capability as unsupported. Update this table once the capability is confirmed.
- An unknown capability is **not** permission to skip the thumbnail. Only a recorded **No** for that channel and format exempts the upload.
- Update this table by pull request whenever verification or thumbnail support changes, and keep [the phone-verification map](../wiki/channel-phone-map.md) consistent. The preflight script reads this table directly. Never record phone numbers or account credentials here.

## 3. Write the upload brief

- Every browser upload brief, including retries and cross-posts, must include the full thumbnail path and an explicit instruction to upload that file to YouTube Studio.
- Never write "no thumbnail", "no custom thumbnail", "the thumbnail is optional", or an equivalent skip instruction unless the capability table above says that channel cannot take a custom thumbnail for that format.
- If the capability is **check in Studio**, still include the path and tell the uploader to check and upload it.
- The publish preflight prints the thumbnail lines to copy into the brief. Example:

```text
Thumbnail: /path/to/build/thumbnail.jpg
Upload thumbnail: Upload the thumbnail file above in YouTube Studio. Do not mark this publish done until the Studio Details page shows this custom thumbnail.
```

- For a channel and format marked **No**, the brief must cite that row of the capability table as the reason.
- Validate the saved brief before sending it:

```bash
python3 scripts/preflight_check.py --channel <channel-slug> --publish-dir <build-dir> --format short --upload-brief <build-dir>/upload_brief.md
```

## 4. Upload and verify

1. Confirm the correct destination channel in YouTube Studio and select the approved video.
2. **Upload the thumbnail as a required part of the upload**, before publishing or scheduling. On channels that support custom thumbnails, this step is mandatory for every upload.
3. If the thumbnail upload fails or Studio differs from the capability table, keep the video as a draft where possible, fix the problem or escalate, and retry the same draft. Do not create a duplicate video.
4. Save, then open or reload that video's **YouTube Studio Details** page. Confirm that the Thumbnail section shows the approved custom thumbnail, not an auto-generated frame.
5. A publish is **not done** until the Studio Details page shows the custom thumbnail. This includes scheduled and unlisted uploads.

## 5. Record the publish report

Record the result in `<build-dir>/publish_report.json` and include the thumbnail result in the message reporting the upload:

```json
{
  "channel": "multiverse-what-ifs",
  "format": "short",
  "video_url": "https://youtube.com/shorts/<video-id>",
  "thumbnail": "/path/to/build/thumbnail.jpg",
  "thumbnail_status": "verified",
  "studio_details_verified": true,
  "thumbnail_evidence": "Reloaded Studio Details page shows the approved custom thumbnail. Screenshot: <local screenshot path>",
  "thumbnail_checked_at": "2026-12-30T16:00:00-05:00"
}
```

`video_url` must be an HTTP or HTTPS URL, and `thumbnail_checked_at` must be an ISO 8601 date and time.

For a channel and format marked **No**, set `thumbnail_status` to `"unsupported"`, set `studio_details_verified` to `false`, and explain the exception in `thumbnail_evidence`.

Check the report before marking the upload done:

```bash
python3 scripts/preflight_check.py --channel <channel-slug> --publish-dir <build-dir> --format short --publish-report <build-dir>/publish_report.json
```

If the thumbnail is missing or unverified, mark the item **thumbnail pending**, add the thumbnail to the existing video, and verify again. Never report the publish as done while the thumbnail is pending.
