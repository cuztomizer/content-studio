# Dashboard channels: how to add one or change its status

The [observability dashboard](https://cuztomizer.github.io/content-studio/) shows one card per channel. This page says where that list comes from and how to change it.

## Where the list comes from

- **The channel rows** are the `channels` array in [`docs/data.json`](data.json). The page draws one card per row, in that order.
- **The refresh bot** ([`scripts/refresh_observability.py`](../scripts/refresh_observability.py), scheduled every 30 minutes by [`.github/workflows/refresh-observability.yml`](../.github/workflows/refresh-observability.yml); GitHub often runs it less often) reads that same array. It keeps each row's fixed fields exactly as written: `slug`, `name`, `handle`, `id`, `status`, `production_mode`, `platform`, `schedule`, `approval`, `style_guide`, `runbook` and `list_videos`. Its `validate()` step refuses to write a refresh that changes them. It rewrites only the public numbers (subscribers, views, uploads, joined date, the video list) and the scoreboards built from them (`kpis`, `analytics`, `monetization`, `revenue`).
- **The niche** each channel is benchmarked against in the revenue panel comes from `CHANNEL_SECTORS` in the refresh script. A channel missing from it falls back to "Other" (the music benchmark).

So a row you add or edit in `docs/data.json` stays put. The bot fills in its numbers on its next run.

## Status labels

Use one of the labels the page already knows:

| Label | Badge | Use it when |
|---|---|---|
| `Active` | green | The channel is publishing now, or Gabriel says it is active |
| `On hold` | grey | The channel has public uploads but nothing recent, or Gabriel paused it |
| `Onboarding` | amber | The channel has no public uploads yet, or its channel id isn't known |
| `Terminated` | grey | YouTube terminated the channel |

Any other text shows with the amber badge. A row counts as an active channel (the "Active Channels" number, and the private Console feed) only when its status is exactly `Active` and it has a channel `id`.

## Add a channel

1. **Find its public channel id and handle.** Open `https://www.youtube.com/@<handle>/about`, or search with `yt-dlp --no-cookies --skip-download --flat-playlist -J "ytsearch10:<name>"`. Check that the name, and the subscriber count where one is shown, match. If you can't be sure, leave `id` and `handle` as `null` and say "Channel id not found" in `note`. Don't guess.
2. **Add a row** to the end of `channels` in `docs/data.json`, with 1-space indent like the rest of the file:

   ```json
   {
    "slug": "my-channel",
    "name": "My Channel",
    "handle": "@mychannel",
    "id": "UCxxxxxxxxxxxxxxxxxxxxxx",
    "status": "Onboarding",
    "platform": "YouTube",
    "schedule": "No schedule (no uploads yet)",
    "approval": "Mandatory: every video goes to Gabriel for approval before publishing",
    "subscribers": null,
    "subscribers_text": null,
    "total_views": null,
    "video_count": null,
    "joined": null,
    "url": "https://www.youtube.com/channel/UCxxxxxxxxxxxxxxxxxxxxxx",
    "tracked_videos": 0,
    "sum_video_views": null,
    "sum_likes": null,
    "style_guide": "https://github.com/cuztomizer/content-studio/blob/main/channels/README.md",
    "runbook": "https://github.com/cuztomizer/content-studio/blob/main/channels/README.md",
    "note": "Why it was added, and when."
   }
   ```

   Point `style_guide` and `runbook` at the channel's own `channels/<slug>/` files once they exist; until then use `channels/README.md`, because the page always shows both links. Use `null` for numbers that aren't public. Never invent a count.
3. **Add a niche line** for the slug to `CHANNEL_SECTORS` in `scripts/refresh_observability.py` (`comics`, `gaming`, `quick-comedy`, `politics`, `celebrity-clips`, `history`, `finance` or `other`). `tests/test_dashboard_channels.py` fails if a channel with an id has no line.
4. **Fill in the numbers now (optional).** `python3 scripts/refresh_observability.py` runs the same public refresh as the bot. It reads public YouTube pages only, rewrites `docs/data.json` in your checkout and pushes nothing. If you skip this step, the next scheduled run after the merge fills the numbers. Publish dates come from YouTube's RSS feed: if the feed fails on your machine, the new videos stay undated until the bot's run. The feed lists only a channel's 15 newest uploads, so older uploads of a newly added channel stay undated. An undated upload shows in the video table but stays out of the analytics charts, which place uploads by publish time; `validate()` refuses a snapshot whose `analytics.uploads` has one.
5. **Check it:** `uvx --python 3.12 pytest -q -p no:cacheprovider` and `python3 -I scripts/check_privacy.py --diff origin/main`.

A row with no `id` is skipped by the refresh. It shows as a card but gets no numbers and no scoreboard rows until an id is added.

## Hold back a channel's videos

Add `"list_videos": false` to a row (after `status`) when the channel's own numbers may show but its videos may not, for example a personal or family channel whose titles name people. The card then shows subscribers, views and the upload count, and the refresh lists none of the channel's videos: not in the video table, the charts or the scoreboards. Set `tracked_videos` to `0` and `sum_video_views` and `sum_likes` to `null`, and say in `note` that its videos aren't listed. Ask Gabriel before removing the field: once a video title is pushed, it stays in this public repository's history. `validate()` refuses a refresh that lists a held-back channel's video or changes `list_videos`.

## Change a status

Edit the row's `status` in `docs/data.json`, and its `schedule`, `approval` and `note` if they no longer fit. The bot keeps the change. The channel's own `channels/<slug>/README.md` and `channel.json` carry their own status for the production scripts; keep them in step in the same change, or say in the PR which change updates them.

## When `docs/data.json` conflicts

The bot commits `docs/data.json` after every run, so a pull request that edits it can conflict at merge. Take `main`'s file, re-apply only your row edits and your status changes, and run step 4 again (or let the next scheduled run fill the numbers).

## Privacy

This repository is public. Rows hold channel names, handles, channel ids and public counts only. Never write email addresses, phone numbers, Google account names or passwords into a row or a note.
