# Storyline bank

The storyline bank holds comic storylines as script material. Each record is one storyline: the canon in our own words, with an issue, a source and a verification level on every fact, the inputs Comics Lane Truth needs for each part, and one scenario card per video idea for each channel.

| What | Where |
|---|---|
| Records, one per storyline | `storylines/<id>.json` |
| Schema (JSON Schema draft 2020-12) | [`schemas/storyline.schema.json`](../schemas/storyline.schema.json) |
| Tool: validate, build, search, list ideas (Python 3 standard library only) | [`scripts/storylines.py`](../scripts/storylines.py) |
| Dashboard feed (generated) | [`docs/storylines.json`](storylines.json) |
| Wiki pages (generated) | [`wiki/storylines/index.md`](../wiki/storylines/index.md) and `wiki/storylines/<id>.md` |
| Example record (test fixture) | [`tests/fixtures/storylines/valid/fixture-secret-wars-2015.json`](../tests/fixtures/storylines/valid/fixture-secret-wars-2015.json) |

Edit only the records. `docs/storylines.json` and `wiki/storylines/*.md` are rebuilt from them, and CI fails when they are stale.

```
python3 scripts/storylines.py validate                 # every record in storylines/
python3 scripts/storylines.py validate storylines/secret-wars-2015.json
python3 scripts/storylines.py build                    # rewrite the feed and the wiki pages
python3 scripts/storylines.py build --check            # what CI runs: fail if they are stale
python3 scripts/storylines.py search "doom kills strange" --verified-only
python3 scripts/storylines.py ideas --channel multiverse-what-ifs
```

Every command reads from the repo root. `search` and `ideas` take `--json` for bots.

## How writers use the bank

Search is plain-text and ranked. It ignores case and accents, so `que pasaria` finds `¿Qué Pasaría?`. Results can be storylines, issues, beats, cast, world rules, canon cautions, film links, Comics Lane Truth parts, idea cards and ruled-out pitches. Filters:

| Filter | What it keeps |
|---|---|
| `--verified-only` | Drops `single-source` and `unverified` facts. Use it when you are writing lines a narrator will say. |
| `--character NAME` | Results that involve that cast entry, matched on id, on-air name, household name or alias (`--character "Victor von Doom"` finds Doom). |
| `--publisher Marvel` or `DC` | One publisher. |
| `--storyline ID` | One record. |
| `--kind KIND` | One kind of result: `storyline`, `issue`, `beat`, `cast`, `rule`, `caution`, `film`, `part`, `idea`, `ruled_out`. |
| `--channel SLUG`, `--frame FRAME` | Idea cards only. `--channel multiverso-que-pasaria-si` also lists Multiverse What Ifs cards that carry a Spanish title, marked as mirrors. |
| `--limit N` | How many results (default 10). |

### Comics Lane Truth

Straight canon, issue by issue, third person, past tense, no viewer questions and no Doom closer. Each part has a `clt_parts` entry with the six-point story checklist, the cold open and the must-keep beats.

```
python3 scripts/storylines.py search "part 5" --kind part --storyline secret-wars-2015
python3 scripts/storylines.py search "strange" --storyline secret-wars-2015 --kind beat --verified-only
python3 scripts/storylines.py search "neck" --kind caution
python3 scripts/storylines.py ideas --channel comics-lane-truth
```

Read the part's canon cautions before writing. On the wiki page each part lists the cautions for its issue and the idea cards that package it or spin off it (from any record), so read those cards' notes too: a card may say a published Short already covers part of the issue. The validator refuses a part whose beats come from a later issue, so a script built from a part's `short_beats` never spoils ahead.

### Multiverse What Ifs

One real divergence from a verified canon beat, and Doom gets the win or the last word. Start from the canon beat, check what is ruled out, then read the cards.

```
python3 scripts/storylines.py search "doom" --kind beat --verified-only --storyline secret-wars-2015
python3 scripts/storylines.py search "phoenix" --kind ruled_out
python3 scripts/storylines.py search "reed" --character "Reed Richards" --verified-only
python3 scripts/storylines.py ideas --channel multiverse-what-ifs
```

Every Multiverse What Ifs What-If spins off one Comics Lane Truth Short and publishes after it, so it names that Short (`source_clt_episode`), and its canon beat must come from that part's issue. `ideas` prints the pairing on each card, and the wiki index has a Pairs with column. When two cards pair with the same part, pick one. If Doom's name is the only household name in the opening line, validate warns: Doom passes the hook gate on every pitch, so name the challenger or its `household_bridge` too.

### Multiverso ¿Qué Pasaría Si?

Multiverso mirrors finished Multiverse What Ifs videos in Spanish. Its list is the English cards that carry `title_es`. A mirror keeps the English card's pass line on the card, but the Spanish upload is judged on Multiverso's own line in [`MEASURES_OF_SUCCESS.md`](MEASURES_OF_SUCCESS.md). Spanish titles use the subjunctive after si (¿Y Si Doom Salvara...?), as the channel's published titles do.

```
python3 scripts/storylines.py ideas --channel multiverso-que-pasaria-si
python3 scripts/storylines.py search "doom" --channel multiverso-que-pasaria-si
```

### Crossover Clash

One locked matchup, one condition, one named winner. Thanos with the Infinity Stones always wins. Deciding feats come from `feat` and `fight` beats.

```
python3 scripts/storylines.py search "feat" --kind beat --character thanos --verified-only
python3 scripts/storylines.py search "darkseid" --frame versus
python3 scripts/storylines.py search "stones" --kind ruled_out
```

### Nuvo Cuts

Short 2D animated answers to a film question. Start from the film links, then the comic beats they echo.

```
python3 scripts/storylines.py search "doomsday" --kind film
python3 scripts/storylines.py ideas --channel nuvo-cuts --frame film_question
```

A card that uses a film fact marked `spoiler` from *Avengers: Doomsday* must set `doomsday_spoiler`, so the thumbnail carries the spoiler badge. Nuvo Cuts cards link [EVAL-003](evals.json) with `eval_id`, because the lane's 72-hour pass also needs at least 4 times the 2-hour read.

## The rules every record follows

### Own words, no comic art

- Beats, rules, cautions, film facts and card lines are written in our own words. No comic dialogue, no captions, no sentences copied from wikis or articles. A quoted passage of five or more words fails validation.
- Before a record lands, the author runs an 8-word overlap check of the record against saved copies of its sources. No run of 8 or more words may match. The saved copies stay outside this public repo.
- Comic panels are never embedded. A beat cites the page and panel (`panels`) and describes what to look for; the picture itself comes from the Marvel Comics app at production time. Image links fail validation.
- Film facts are labelled as film facts and named, never described shot by shot.

### Verification levels

Every issue, beat, world rule, caution and film link has a `verification` level and at least one source URL.

| Level | Meaning | Can a script state it as fact? |
|---|---|---|
| `panel_checked` | Seen in the Marvel Comics app, with the page and panel recorded. When a panel and a source disagree, the panel wins and the record is corrected. | Yes |
| `verified` | Sources on two different sites agree, and at least one of them is not a wiki. For an issue's credits and dates, the publisher's page (Marvel.com, DC.com) or the Grand Comics Database alone is enough. | Yes |
| `single-source` | One site only. | No |
| `unverified` | A lead to check. | No |

Wikis copy each other, so Wikipedia, Fandom (the Marvel Database and DC Database), ComicVine and TV Tropes count as one site, and a Wayback Machine copy counts as the site it archived. Two pages on the same site are one source. Studio docs (the Secret Wars bible, dossiers, plans, anything in this repo or on its Pages site) are never sources: cite what they cite. Validation refuses a `verified` item that misses these rules; mark it `single-source` instead.

Every idea card lists the facts its script states in `facts_used`, and each one must be `verified` or `panel_checked`. The card's canon set pieces, its twist beat and its canon beat are held to the same bar without being listed again.

### Public numbers only

This repo and its Pages site are public. Records hold public view and like counts only. YouTube Studio numbers (watch time, retention, stayed-to-watch, average view duration, impressions, click-through rate, countries, traffic sources, subscribers gained per video, revenue, RPM, CPM) are refused, both as field names and as numbers in text. Pass lines are set in public views at 24 hours, 72 hours and 7 days; the 72-hour read decides.

## Ids

| Id | Pattern | Example |
|---|---|---|
| Record `id` | lowercase slug, equals the file name | `secret-wars-2015` |
| `prefix` | 2-12 lowercase letters and digits, unique in the bank | `sw2015` |
| Issue `key` | 1-8 lowercase letters and digits | `04`, `na33` |
| Story beat `id` | `<prefix>-<issue key>-b<NN>` | `sw2015-04-b03` |
| World rule `id` | `<prefix>-rule-<slug>` | `sw2015-rule-incursions` |
| Screen link `id` | `<prefix>-film-<slug>` | `sw2015-film-god-emperor` |
| Card `idea_id` | starts with `<prefix>-` | `sw2015-mwi-05` |
| Cast `id` | lowercase slug, local to the record | `doom`, `battleworld` |

Ids are stable. Never renumber a beat that a published video used; add the new beat with the next free number and keep the list in reading order. `facts_used` may cite beats, rules and film links from other records in the bank; everything else points inside its own record.

## Field guide

Required fields are marked **req**. Everything else is optional unless a rule below says when it becomes required.

### Top level

| Field | | What goes in it |
|---|---|---|
| `schema_version` | **req** | Always `1.0.0` for this schema. |
| `id` | **req** | Storyline slug; the file is `storylines/<id>.json`. |
| `prefix` | **req** | Short prefix for every id inside the record. |
| `title` | **req** | Display name with the volume year, for example Secret Wars (2015). |
| `publisher` | **req** | `Marvel` or `DC`. |
| `continuity` | **req** | Which universe or Earth, in one line. |
| `logline` | **req** | The whole story in one sentence of at most 30 words. |
| `researched_on` | **req** | Date the sources were read. Items with their own `read_on` override it. |
| `updated_on` | | Date of the last edit after the first research pass. |
| `page_basis` | | `app_screen` or `printed_page`: how panel page numbers are counted. Required once any panel has a `page`. |
| `issues` | **req** | Every issue the record cites, in reading order. |
| `story_beats` | **req** | The story in reading order, one fact-checked event per beat. |
| `cast` | **req** | Every character, team, place, object or event the beats name. |
| `world_rules` | | The rules of reality the stakes depend on. |
| `canon_cautions` | **req** | Myths and traps, with what the issues show. |
| `doom_in_canon` | Marvel: **req** | Whether Doom is in the canon story and how it ends for him. |
| `ruled_out` | **req** | Pitches not to make, with the reason and evidence. |
| `screen_links` | | Film and TV facts tied to the story. |
| `clt_parts` | | Comics Lane Truth parts, one per issue. |
| `ideas` | **req** | Scenario cards, one per video idea. May be empty. |
| `audience_demand` | | Public videos about the story with public views, dated. |
| `continuity_links` | | Stories that lead into or follow this one. |
| `open_questions` | | Things still to check, usually in the Marvel Comics app. |

### Issues (`issues[]`)

| Field | | What goes in it |
|---|---|---|
| `key` | **req** | Short key used in beat ids: two digits for the main series (`04`), a series tag plus number for others (`na33`). |
| `series` | **req** | Series name as printed, without the year. |
| `volume_year` | **req** | Year the volume started (2015). |
| `number` | **req** | Issue number as text, so `0`, `1/2` and `Annual 1` fit. |
| `issue_title` | | Story title printed in the issue. |
| `on_sale` | **req** | On-sale date. |
| `cover_date` | | Cover month, `YYYY-MM`. |
| `writers`, `artists` | | Credits. |
| `role` | **req** | `core`, `prelude`, `tie-in` or `epilogue`. |
| `reading_order` | **req** | Position in reading order, unique in the record. |
| `in_marvel_app` | | `status` (`yes`, `no`, `unknown`) and `checked_on`, required with yes or no. Comics Lane Truth schedules a part only when the issue is in the app. |
| `verification`, `sources` | **req** | How the credits and dates are checked, and where they come from. |
| `note` | | Anything odd about the issue. |

### Story beats (`story_beats[]`)

| Field | | What goes in it |
|---|---|---|
| `id` | **req** | `<prefix>-<issue key>-b<NN>`; the middle part must equal `issue`. |
| `issue` | **req** | Issue key. A beat that spans issues cites the issue where it lands. |
| `text` | **req** | What happens, in one to three sentences of our own words (at most 600 characters). |
| `kinds` | **req** | One or more of `setup`, `turn`, `reveal`, `fight`, `set_piece`, `feat`, `death`, `return`, `climax`, `aftermath`. |
| `picture` | set_piece: **req** | One line of at most 15 words: who is in frame and where. This is what an animator or panel picker needs. |
| `cast` | **req** | Cast ids in the beat. For a `feat`, the doer comes first. |
| `verification`, `sources` | **req** | Level and source URLs for this beat. |
| `sets_up` | | Later beats that pay this one off. |
| `pays_off` | | Earlier beats this one pays off. Fill either side; the build fills in the other. |
| `panels` | | Panels that show the beat (below). A `panel_checked` beat needs one with `page` and `panel` or `region`. |
| `safe_framing` | | How to show a death or injury without gore. |
| `counterpoint` | | For feats and fights: the strongest objection the canon supports. Versus scripts use it. |

Panel entries (`panels[]`) use the same keys as the visual object in [`schemas/beats.schema.json`](../schemas/beats.schema.json), so they copy straight into a video's `beats.json`:

| Field | What goes in it |
|---|---|
| `page` | Page number on the record's `page_basis`, filled in the signed-in app pass. |
| `panel` | Panel number on the page. Needed with `page` unless `region` is set. |
| `region` | Region (top half, splash) when panels are not numbered. |
| `kind` | `comic_panel`, `text_only`, `blank`, `memorial`, `memorial_page` or `void`, so special pages are narrated on purpose. |
| `scene_cue` | What to look for on the page, written during research before page numbers exist. |
| `visual_subject` | What the inspected panel actually shows, filled in the app pass. |
| `gore` | `true` when the panel is too gory for a family-friendly Short. |

### Cast (`cast[]`)

| Field | | What goes in it |
|---|---|---|
| `id` | **req** | Local slug the beats use. |
| `kind` | **req** | `character`, `team`, `place`, `object` or `event`. Factions and places live here too. |
| `on_air_name` | **req** | The name the narrator says. |
| `version` | | Which version (Earth-1610 Reed Richards). |
| `aliases` | | Other names, so search finds the entry. |
| `household_name` | | The name a film-only viewer knows, or `null`. The Multiverse What Ifs hook gate does not read this field: validate checks each opening line against the list in `channels/multiverse-what-ifs/channel.json`, and a writer who thinks a name belongs on that list asks Grok and Gabriel to add it. |
| `household_bridge` | | For obscure entries: `say` (a household name a hook can say) and `link` (the accurate phrase that connects them). |
| `wants` | | What they want in this story, in one line. |
| `look` | | Two or three details of this version's look, and whether masked. |
| `pronunciation` | | How to say a hard name, checked by ear. |
| `film_tie` | | Whether a current film shows the entry: `film`, `appears`, `source` (a review or plot summary) and `read_on`. |
| `note` | | Anything else a writer should know. |

### World rules (`world_rules[]`)

`id`, `rule` (in our own words), `issue` (the issue that shows or states it), `verification` and `sources`, all required. Comics Lane Truth's checklist point 4 (`rule_break`) points at one.

### Canon cautions (`canon_cautions`)

`checked_on` (required even when the list is empty) and `items`, a list. Each item has `risk` (what a writer might get wrong), `what_the_issues_show`, optional `issues` (issue keys it applies to), optional `do_not_say` (the line a script must not say), `verification` and `sources`. Film mixups, fan myths and deaths that are undone later all go here.

### Doom in canon (`doom_in_canon`)

Required on Marvel records. `outcome` (`wins`, `loses`, `mixed`, or `absent` when he is not in the story), `summary` (his role and result in one line, or where he could enter if he is absent), and `beats` (the beats that show his outcome; required unless he is absent). A What-If needs this to know what it has to flip: if canon Doom already wins a fight, a What-If where he wins it again is a recap.

### Ruled out (`ruled_out`)

`checked_on` (required even when empty) and `items`, a list of `pitch`, `reasons` and `evidence`, plus `video_id` when a reason is `already_made`. Reasons:

| Reason | Meaning |
|---|---|
| `canon_fight` | The fight already happened in the comics, so a What-If of it is a recap. |
| `already_made` | A studio channel already published it (give the public `video_id`). |
| `standing_rule` | A locked rule forbids it (Thanos with the Stones wins). |
| `film_replay` | The film already did it. |
| `marvel_what_if` | Marvel's own *What If?* comics or series did it. |

### Film and screen links (`screen_links[]`)

`id`, `film` (with year), `fact` (what the film shows or names, as a film fact), optional `beats` (comic beats it echoes or changes), `spoiler`, `verification`, `sources` (published reviews or plot summaries) and `read_on`. Film facts go stale fast; check the date.

### Comics Lane Truth parts (`clt_parts[]`)

| Field | | What goes in it |
|---|---|---|
| `part` | **req** | Part number in the series. Parts are listed in order. |
| `issue` | **req** | The issue this part walks through. Parts follow reading order. |
| `ledger_id` | | The Comics Lane Truth id in [`docs/marvel_paired_pipeline.json`](marvel_paired_pipeline.json). The ledger owns status, title and YouTube ids; the bank never copies them. |
| `checklist` | **req** | The Style Guide's story checklist: `title_character` (point 1, a cast id of kind character, **req**), `peak_event` (point 2, a beat from this issue, **req**), `stakes_aloud` (point 3), `rule_break` (point 4, a world rule id), `idea_panel` (point 5, a beat from this issue), `late_turn` (point 6, a beat from this issue held past 70% of the runtime). |
| `cold_open` | **req** | Frame 1: `beat` (the strangest moment in this issue with the title character) and `why_strangest`. |
| `short_beats` | **req** | Three to eight must-keep beats, in order. Earlier issues only as carry-ins, never a later issue. |
| `cliffhanger` | | What pumps the next part: `beat` (from this issue's end or later) and `tease`. Every part but the last has one. |
| `final` | | `true` on the last part, which has no cliffhanger. |
| `long_form_chapters` | | Chapters of the full-issue walkthrough: `beats` and `why_it_matters`. |

The closer itself is written at script time, from what is live then.

### Idea cards (`ideas[]`)

| Field | | What goes in it |
|---|---|---|
| `idea_id` | **req** | Bank-wide unique id starting with the prefix. |
| `channel` | **req** | `comics-lane-truth`, `multiverse-what-ifs`, `multiverso-que-pasaria-si`, `crossover-clash` or `nuvo-cuts`. |
| `frame` | **req** | What the script may invent (table below). |
| `title_en` | **req** | At most 40 characters, no hashtags. Comics Lane Truth follows its Style Guide: one named character, a present-tense verb and the event. Other cards may state the premise but never the twist or Doom's ending. A title that matches a published one in `docs/data.json` gets a warning. |
| `title_es` | MWI and Multiverso: **req** | Spanish title, at most 40 characters. |
| `opening_line` | **req** | The spoken first line, at most 12 words (rules below). |
| `hero_threat_stakes` | **req** | One line: hero must goal before threat acts, or loss. |
| `set_pieces` | **req** | One to three big moments: `set_piece` beat ids from this record, or, on `what_if` and `film_gap_story` cards only, invented ones (`picture`, plus `invented` set to `true`). Nuvo Cuts cards need two or three: the biggest of the 2D recipe's 3 to 4 escalating steps. List the full set of steps in `notes`. |
| `twist` | **req** | The one late turn: `beat` (the canon beat it comes from) or `invented: true` (`what_if` and `film_gap_story` only), and `flip` (what it flips). |
| `closer` | **req** | `type` and `line`, the story-specific last line. Never a Subscribe CTA or a channel's forbidden phrase. |
| `facts_used` | **req** | Every beat, rule or film link the script states as fact, from any record; all `verified` or `panel_checked`. Canon set pieces, the twist beat and the canon beat are checked too, so they need not be repeated here. |
| `doomsday_spoiler` | **req** | `true` when the card spoils *Avengers: Doomsday*. |
| `success` | **req** | How the video will be judged (below). |
| `clt_part` | canon_part: **req** | The `clt_parts` entry this card packages. |
| `what_if_premise` | what_if: **req** | One line, copied to the ledger's `what_if_premise`. |
| `canon_vs_twist` | what_if: **req** | `Canon (<series> (<year>) #<n>): ... Twist: ...`, copied to the ledger's `divergence_point`. The `#<n>` is the canon beat's issue. |
| `canon_beat_id` | what_if: **req** | The verified beat the twist departs from. |
| `divergence_type` | what_if: **req** | `choice`, `outcome`, `survival`, `knowledge`, or `arrival` (new characters dropped in, which goes to review as a possible thin retelling). |
| `doom_ending` | MWI and Multiverso what_if: **req** | `kind` (`win` or `last_word`) and `how`. Vary `how` across a run. Not allowed on other channels. |
| `source_clt_episode` | MWI and Multiverso what_if: **req** | The ledger id of the Comics Lane Truth Short the What-If spins off and publishes after; the canon beat must come from its issue. For a series the ledger does not cover yet, a planned id passes with a warning and the card stays unpublishable until that Short exists. |
| `market_check` | what_if: **req** | `checked_on`, `line` (what the film did, what fans expect, why the twist replays neither) and `sources`. Redo it before scripting. |
| `versus` | versus: **req** | `fighters` (two), `condition` (`stones`, `no_stones`, or `n/a` when Thanos is not in it), `winner` (one of the fighters) and `basis` (`thanos_rule` or `cited_feats`). |
| `notes` | | Anything else the writer needs. |

Frames, and the channels that may use them:

| `frame` | What the script may invent | Channels |
|---|---|---|
| `canon_part` | Nothing. A Comics Lane Truth part. | Comics Lane Truth |
| `what_if` | One genuine divergence from a verified canon beat. | Multiverse What Ifs, Multiverso, Nuvo Cuts |
| `film_question` | Nothing. Answers a question about a film moment from the comics. | Comics Lane Truth, Nuvo Cuts |
| `film_gap_story` | Our version of an offscreen moment, labelled as ours. | Nuvo Cuts |
| `versus` | Nothing but the verdict, which follows the cited feats or the Thanos rule. | Crossover Clash, Nuvo Cuts |
| `feats_list` | Nothing. Ranked, cited feats. | Nuvo Cuts |

Closer types, by channel: Comics Lane Truth uses `lands_final_beat`, `pumps_episode`, or `answers_question` on a film question; Multiverse What Ifs and Multiverso use `doom_last_word` only; Crossover Clash uses `names_winner`, and the line says the winner; Nuvo Cuts uses `answers_question`, `asks_viewer`, `names_winner` or `lands_final_beat`.

Opening lines: Multiverse What Ifs says a household name from the channel's hook list, ideally in the first five words. Crossover Clash names both fighters. A `film_question` opens on the question. A `canon_part` line is a statement, never a question.

### Success (`success`)

Set before publishing, in public views only. Copy the channel's pass and strong lines from [`MEASURES_OF_SUCCESS.md`](MEASURES_OF_SUCCESS.md) rather than inventing one per card, so the bank never becomes a third, competing measure. A format experiment (a rule like "at least 4 times the 2-hour read") lives in [`docs/evals.json`](evals.json), and the card links it with `eval_id`.

| Field | | What goes in it |
|---|---|---|
| `format` | **req** | `Short` or `Long-form`. |
| `baseline` | **req** | What the video is compared with: `label` (which videos), `views_72h` (`null` when there is no read yet), `source`, and optional `views_24h`. |
| `pass_views` | **req** | Pass line in public views: `72h` (required, the decision read), plus optional `24h` (an early signal only) and `7d`. Lines must not fall from one window to the next. |
| `strong_views` | | Strong lines, same keys, each at or above the pass line. |
| `eval_id` | | The format experiment in [`docs/evals.json`](evals.json) the card belongs to. |
| `result` | | After publishing: `video_id`, `outcome` (`pass`, `miss`, `too_early`, or `null`) and optional `views` (public views at `24h`, `72h` and `7d`, `null` until each window passes). |

### Audience demand, continuity and open questions

- `audience_demand[]`: public videos about the story: `title`, `url`, optional `channel`, `views`, `published` and `read_on`. Public numbers go stale fast.
- `continuity_links[]`: `storyline` (a bank id or a story name), `relation` (`leads_into`, `follows`, `tie_in` or `related`, read as "that story leads into this one") and an optional `note`.
- `open_questions[]`: what still needs checking.

## What validate checks

Errors fail CI. Warnings print `warning:` and pass, unless you add `--strict`.

Errors:

- The record matches the schema: required fields, types, enums, patterns, lengths, no unknown fields (the old `beats` name is refused; it is `story_beats`).
- The file name is `<id>.json`; the record `id`, `prefix` and every `idea_id` are unique in the bank; beat, rule, film and card ids start with the prefix; a beat id names its own issue.
- Every reference resolves: issues, cast ids, beats in `sets_up`, `pays_off`, film links, parts, chapters, cards and Doom's outcome, rules in the checklist, the card's `clt_part` and `source_clt_episode`, and `facts_used` across the bank.
- Issues and beats are in reading order; `sets_up` points later and `pays_off` earlier.
- `verified` has sources on two different sites, at least one not a wiki (an issue's credits may rest on the publisher's page or GCD alone); no source is a studio doc; a `panel_checked` beat has a located panel; a panel with a page needs `page_basis`; a `set_piece` beat has a `picture` of at most 15 words.
- Comics Lane Truth parts: in order, one per issue; checklist and cold open from the part's own issue; title character is one named character; no short beat from a later issue; a cliffhanger, or `final: true`; a `ledger_id` exists in the ledger when the ledger covers that series.
- Idea cards: frame and closer type allowed on the channel; titles at most 40 characters with no hashtags; `title_es` on Multiverse What Ifs and Multiverso; opening line at most 12 words and the channel's opening rule; no Subscribe CTA or forbidden phrase in the closer; two or three set pieces on Nuvo Cuts; invented set pieces and twists only on `what_if` and `film_gap_story`; What-If fields complete, with a verified canon beat that `canon_vs_twist` cites by issue, `doom_ending` and `source_clt_episode` on the Doom channels, and a canon beat from the paired part's issue; versus winner is a fighter, Thanos with the Stones wins, `cited_feats` cites a feat or fight beat; `canon_part` cards never use a later issue; film cards cite a film link; a Doomsday spoiler film fact sets `doomsday_spoiler`; every fact used, canon set piece and canon twist is `verified` or `panel_checked`; pass lines never fall.
- Public-repo rules: no Studio-only metric fields or numbers, no quoted passage of five or more words, no embedded images.

Warnings: a title that matches a published video in `docs/data.json` (a warning, so CI stays green once the card's own video is out; set `success.result.video_id` then); the household name after the first five words of a Multiverse What Ifs opening, or Doom as its only household name; `divergence_type` `arrival`; the same Doom ending twice in one record; a 72-hour pass line that does not beat the baseline; an `eval_id` not yet in `docs/evals.json`; an `already_made` video that is not in `docs/data.json`; a planned ledger id for a series the ledger does not cover yet.

`build` writes its files from the records alone. Editing `channel.json`, the ledger or `docs/data.json` can change what validate reports, but never makes the generated pages stale.

## How to add a storyline

1. Research from the issues and from at least two independent sources per fact. Save copies of the sources outside the repo for the overlap check.
2. Copy the fixture's shape from [`tests/fixtures/storylines/valid/fixture-secret-wars-2015.json`](../tests/fixtures/storylines/valid/fixture-secret-wars-2015.json) into `storylines/<id>.json`. Pick a new `prefix`.
3. Write the issues, cast, beats (own words, one event each, with `kinds`, `cast`, level and sources), world rules, canon cautions, `doom_in_canon` and `ruled_out` (check `docs/data.json` and the ledger first, and date it even when empty).
4. For a Comics Lane Truth series, add one `clt_parts` entry per issue with its ledger id.
5. Add idea cards. Every card states only verified facts and sets its pass lines in public views.
6. Run `python3 scripts/storylines.py validate storylines/<id>.json` until it passes, then the 8-word overlap check against the saved sources.
7. Run `python3 scripts/storylines.py build` and commit the record together with `docs/storylines.json` and `wiki/storylines/`.
8. Run `python3 scripts/check_privacy.py` and `python3 -m pytest -q` before opening the PR.

When the signed-in Marvel Comics app pass happens, fill `page_basis`, the `panels` pages and `visual_subject`, set `in_marvel_app`, and raise checked beats to `panel_checked`.

## Changes from the draft field list

The bank started from a 30-field draft that three writers (Comics Lane Truth, What-If and Crossover Clash, Nuvo) critiqued. What changed and why:

| Draft field | Now | Why |
|---|---|---|
| `beats` | `story_beats`, ids like `sw2015-04-b03` | A video's `beats.json` already means something else. Ids name the issue so every beat cites one. |
| status quo before, ending, aftermath, reveals, deaths and returns, shock facts | beat `kinds` (`setup`, `reveal`, `death`, `return`, `aftermath`, `climax`) | One list in reading order; search with `--kind beat` and the kind word. |
| feats, defeats, matchup card | `feat` and `fight` beats with the doer first and a `counterpoint`, plus the card's `versus` | One place for each fact; the verdict lives on the card. |
| factions and places | `cast` entries of kind `team` or `place` | One id space for everything a beat names. |
| collected editions, where to read | dropped; `in_marvel_app` per issue | All three writers said editions are noise; the app is the picture source that matters. |
| hooks, title ideas, viewer questions, surprises | `clt_parts.cold_open` and each card's `opening_line`, `title_en` and `title_es` | Hooks belong to a specific video, so they live on its card. |
| market tie, screen adaptations | `screen_links`, cast `film_tie` and `canon_cautions` | Film facts are dated, sourced and kept apart from comic canon. |
| success plan, published videos | each card's `success`, with `result.video_id` | Status stays in the ledger; the card holds its own pass lines in public views. |
| content flags | panel `gore`, beat `safe_framing` and the card's `doomsday_spoiler` | Flags sit on the thing they flag. |
| lanes grouped by channel | channel-scoped `ideas[]` checked by channel rules | The validator applies each lane's rules to its own cards. |
| record-level sources list | dropped; sources on every fact, `researched_on` for the date | The wiki page lists every URL the record cites. |
| first issue, undone in | derived at build; `return` beats or a canon caution | Derived values never drift from the data. |

Added from the critiques: `panel_checked` above `verified`, with wikis counted as one source; `world_rules`; `pronunciation`, `household_bridge`, `wants`, `look` and `film_tie` on cast; `reading_order` and `in_marvel_app` on issues; `clt_parts` with the checklist inputs, cold open, must-keep beats and nested long-form chapters; `doom_in_canon`; `ruled_out` with a checked date even when empty; `sets_up` and `pays_off`; `set_piece` beats with a `picture`; `safe_framing` and `counterpoint`; and the idea card, with `frame`, the What-If fields under the ledger's and preflight's own names (`what_if_premise`, `canon_vs_twist`, `canon_beat_id`, `divergence_type`, `doom_ending`, `source_clt_episode`, `market_check`, `title_es`), `doomsday_spoiler`, and a pass line in public views.

Declined from the critiques, and why:

| Asked for | Instead | Why |
|---|---|---|
| `viewer_questions[]` and a ranked `surprises[]` list | the question is the card's `opening_line` and title; demand evidence stays in optional `audience_demand` | Two of the three writers said record-level hook and shock lists go stale and invite reused lines. |
| no success block at all (Comics Lane Truth writer) | each card keeps `success`, copied from the channel's line in the measures doc | Results must attach to the idea that made the video; copying the channel line keeps it from becoming a third measure. |
| `lanes.mwi` and `lanes.clash` groups | channel-scoped cards | The groups existed to keep Doom endings away from canon lanes; validate now refuses a Doom ending outside the two Doom channels. |
| `hook.household_mcu_name` on each card, `screen_versions` on cast | validate reads the hook list itself; `film_tie` covers the current film | One list to keep current, and no yes/no flag that can disagree with the gate. |
| a separate matchup card with `deciding_feat` and `turn` | the card's `versus`, with deciding feats in `facts_used` and the turn in `twist` | Same information with fewer fields; `facts_used` may cite another record, so Marvel-vs-DC works. |
| feat `outcome` (win, loss, draw) | the doer of a `feat` beat is listed first | A defeat is the other fighter's feat, so one entry covers both. |
| `in_market_since` on film links; a record-level "no overlap with the film" note | film links carry `read_on`; every What-If carries a dated `market_check` | The newness test belongs on the pitch and is redone before scripting. |
| a `violence` rating | panel `gore` and beat `safe_framing` | The Style Guide rule is to pick a different panel, not to rate the story. |
| Nuvo Cuts rules beyond the studio-wide locks | only the 2D recipe's two or three set pieces | The channel's own docs are out of date; more Nuvo rules wait until Grok updates them. |
| a ratio pass line ("4 times the 2-hour read") | `eval_id`, pointing at `docs/evals.json` | Format experiments live in the evals registry, not a second test format in the bank. |
| `paired: true` on What-If cards | `source_clt_episode` alone | Every Multiverse What Ifs What-If spins off a Comics Lane Truth Short, so the flag added nothing. |
| a `story_beat` reference inside `beats.json` | not in this change | That is a change to `schemas/beats.schema.json`, which is Grok's call. |

## Known gaps

- Page and panel numbers wait for a signed-in Marvel Comics app pass, so `page_basis` is not set yet on any record and no beat is `panel_checked`.
- The Comics Lane Truth ledger covers Secret Wars (2015) only. On other series a `ledger_id` or `source_clt_episode` is a planned id and gets a warning until the ledger gains a series key or a second ledger (Grok's call).
- `preflight_check.py` compares integer issue numbers to stop skip-ahead. Arcs that cross series need `reading_order` positions there; Grok to confirm.
- Facts from earlier research that rest on wikis alone, or on one site, are `single-source` until a second, non-wiki source is added.
- The 8-word overlap check runs outside this repo, against saved copies of the sources, so CI does not run it.
- Validate does not yet apply the Nuvo Cuts hook gate in [`MEASURES_OF_SUCCESS.md`](MEASURES_OF_SUCCESS.md) section 4 (two household names spoken by 2 s, one sentence of 10 words or fewer). Four opening lines miss it: `bod-nuvo-01`, `dos92-nuvo-03` and `fp2011-nuvo-01` name one household name, and `fp2011-nuvo-04` is two sentences.
- Nuvo Cuts cards link EVAL-003 but do not say which arm (A, tied to *Avengers: Doomsday*, or B, evergreen) they would fill.
- The Avengers: Doomsday roots record keeps its own copies of Secret Wars (2015) beats (`adroots-sw01-b01` and on) instead of citing `sw2015-*` beats, so the two can drift apart. When they disagree, the Secret Wars (2015) record and its cautions are the fuller check.
- Comics Lane Truth cards exist for Secret Wars (2015) Part 5 only. Parts 6 to 9 have part inputs but no card (title, opening line, pass line) yet, and Parts 1 to 4 are published, so they have no `clt_parts` entry.
