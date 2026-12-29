# Reference library

Every reference video Gabriel sends, in one place, organised by sector. Each one is ranked by how fast it is collecting views, and tagged by what kind of video it is, so the difference between the high performers and the rest shows at a glance.

It answers three asks from 2026-12-21 and 2026-12-22: rank references by views per day instead of total views, tag each with its sector and format, and organise them by sector.

## What is here

| File | What it holds | Who writes it |
|---|---|---|
| [`catalog.json`](catalog.json) | One object per reference: link, sector, public numbers, per-day rate, rank, format tags | Content Creation Lead adds links; `scripts/refresh_references.py` fills numbers; Claude/Arbiter fills tags at study time |
| [`RANKED.md`](RANKED.md) | The catalog as ranked tables, one section per sector | Written by the script. Do not edit by hand |
| `<sector>/README.md` | The sector's scan: what is drawing attention, which formats work for small channels, channels that broke out, what does not work, a proposed first test | Claude/Arbiter, from a dated scan |
| [`scripts/refresh_references.py`](../scripts/refresh_references.py) | Re-reads public numbers and re-ranks | Anyone; it uses public pages only |

## Sectors

Scanned on 2026-12-22. "Test" means small or new channels are breaking out with at least one format this studio can make, on evidence that is real but thin. No sector earned a plain "go".

| Sector | Scan verdict | Strongest format found for a small channel | Page |
|---|---|---|---|
| Comics (Marvel and DC) | Test | Long comic-panel explainers that answer a question the film raised, 10 to 20 minutes | [comics](comics/README.md) |
| Politics and news | Test | Long narrated explainer of one hearing or record | [politics](politics/README.md) |
| Gaming | Test | AI anime versions of famous game moments and fights | [gaming](gaming/README.md) |
| Comedy | Test, as a tone on an existing channel | Comic-panel character sketch, two characters arguing, 27 to 31 seconds | [comedy](comedy/README.md) |
| Clips of famous people | Test | Narrated cast-moment compilations, 8 to 12 minutes | [celebrity-clips](celebrity-clips/README.md) |
| History | Test | Long list documentaries built on first-hand accounts, 17 to 26 minutes | [history](history/README.md) |
| Finance and business | Test | Long narrated story about a brand people pay every week | [finance](finance/README.md) |
| Other (wildcard scan) | Test | Wordless AI story films; second-person stories; court and bodycam cases | [other](other/README.md) |

One pattern runs through every sector: where a channel that was small or new broke out, it was almost always with a long narrated video, not with Shorts. Shorts were open mainly when tied to an event in its first days.

## Detailed studies

- [Nuvo Cuts reference videos, December 28, 2026](../docs/research/nuvo-cuts/reference-videos-2026-12-28.md): Santa Doom Short, Doom throne-room ambience and Battleworld explainer, with an original Nuvo Cuts concept.

## Adding a reference

1. Append an object to the `references` list in `catalog.json`:

   ```json
   {
     "id": "ref-2026-023",
     "url": "https://youtube.com/shorts/XXXXXXXXXXX",
     "sector": "comics",
     "sent_on": "2026-12-23",
     "logged_in": "chat",
     "what_it_is": "One plain sentence, once someone has watched it."
   }
   ```

   `id` is the next free number. `sector` is one of `comics`, `politics`, `gaming`, `comedy`, `celebrity-clips`, `history`, `finance`, `other`. `logged_in` is the handoff id that logged it, or `chat`.

2. Run `python3 scripts/refresh_references.py`. It fills the public numbers, the upload date, the age, the per-day rate and the rank, and rewrites `RANKED.md`. It needs `yt-dlp` and reads public pages with `--no-cookies`.
3. Tags are optional at this point. If the Lead adds them, set `"tags_status": "provisional, one coder"`. When Claude/Arbiter studies a batch, two coders tag every video without seeing its numbers and the provisional tags are replaced.
4. Commit `catalog.json` and `RANKED.md` together. `python3 scripts/refresh_references.py --check` validates the catalog without reading any page; CI runs the same check in `tests/test_refresh_references.py`.

A reference is something to learn from. It is logged here whether it did well or badly: a creator's flop in the same style as their hit is the most useful row in the table.

## Fields

| Field | Meaning |
|---|---|
| `id`, `url`, `sector`, `sent_on`, `logged_in` | Required. Written by whoever adds the reference |
| `platform`, `creator`, `title`, `uploaded`, `duration_s` | Read from the public page |
| `views`, `likes`, `comments`, `channel_subscribers` | Public counts on the date in `pulled` |
| `age_days` | Days between upload and the pull |
| `views_per_day`, `likes_per_day` | Count divided by age, with a six-hour floor on the age |
| `rank_youtube_views_per_day`, `rank_instagram_likes_per_day` | Rank inside the sector, one list per platform |
| `channel_recent_median_views`, `times_channel_median` | The same channel's recent median for that kind of upload, and how many times that median this video reached. Filled at study time |
| `what_it_is` | One verified sentence saying what the video actually is |
| `tags`, `tags_status`, `tags_agreed_of_14` | Format tags, who assigned them, and how many of the 14 study tags two coders agreed on |
| `like_count_hidden` | True when the creator hides likes; the entry is then not ranked |
| `study` | The answer note that analysed it |

## Tag vocabulary

| Tag | Values |
|---|---|
| `format` | `scene-breakdown`, `deleted-or-post-credit-scene`, `theory`, `comic-story-recap`, `lore-explainer`, `series-episode`, `matchup`, `ranking`, `what-if`, `sitcom-sketch`, `fan-edit`, `longform-deep-dive`, `clip`, `news-explainer`, `story`, `other` |
| `visual_source` | `movie-clips`, `comic-panels`, `ai-animation`, `ai-stills`, `gameplay`, `mixed-movie-and-comic`, `mixed-other`, `talking-head`, `text-and-graphics`, `real-footage` |
| `narration` | `human-voice`, `ai-voice`, `uncertain-voice`, `character-dialogue`, `none` |
| `hook_type` | `cold-open-climax`, `question`, `bold-claim-or-myth-bust`, `event-anchor`, `title-card`, `character-line`, `visual-shock-only`, `slow-setup` |
| `captions` | `single-word-pop`, `phrase-pop`, `sentence-subtitles`, `title-text-only`, `none` |
| `ending` | `hard-cut-loop`, `cliffhanger-next-part`, `verdict`, `call-to-action`, `question-to-viewer`, `outro-fade` |
| `event_tie` | Free text per sector, for example `doomsday-film` (about the film's own scenes), `doomsday-adjacent` (Doom, Secret Wars or Battleworld without the film's scenes), `evergreen` |
| `length_band` | `under-30s`, `30-60s`, `60-90s`, `90-180s`, `over-180s` |

`a or b` in a tag means the two coders disagreed and both readings are kept.

## How to read the numbers

- **Per day, not total.** A video with 20,000 likes over 20 days is slower than one with 8,000 in two and a half days. Always read the age next to a count.
- **One platform at a time.** Instagram shows no play count to a signed-out reader, so Reels are ranked by likes per day in their own list. An Instagram like is not a YouTube view, and the same video can do very differently on the two: `ref-2026-005` had about 32,500 Instagram likes and 1,187 YouTube views after one day.
- **Against the creator's own norm.** `times_channel_median` says whether a video is that channel's usual result or an outlier. One 839-subscriber channel's usual Short got about 4,300 views; its reference here got 1.7 million with the same template, on the day the film opened.
- **References are winners someone noticed.** They show what a hit looks like, not what a typical upload gets. For what a new upload should expect, read the hit rates in the sector pages: how many of a channel's last 20 to 30 uploads passed 100,000 views.
- **What the video is, not what its title says.** `what_it_is` records what is actually on screen. Two references here turned out to be something other than their titles: a "deleted post-credit scene" that is an AI-animated fan scene, and a "vs" title on a single wordless shot.

## Public numbers only

This repo is public. The reference library holds only what any signed-out visitor can see: views, likes, comments, subscribers, dates, durations. Do not put other creators' Studio numbers here, and do not put our retention, impressions, click-through, viewer countries, demographics, revenue, or earnings here.

The one exception is channel-level YouTube Analytics watch-hour totals for this studio's own channels. Those rolling 365-day long-form totals may be published in [`docs/data.json`](../docs/data.json) and on the observability dashboard. Per-video watch time stays out of the repo.
