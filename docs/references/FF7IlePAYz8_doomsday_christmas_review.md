# Reference review: AVENGERS: DOOMSDAY but it's a CHRISTMAS movie

**For:** Claude / Arbiter seasonal-parody audit  
**Studio snapshot:** December 26, 2026  
**Companion handbook:** [`docs/STUDIO_PIPELINE_AND_KNOWLEDGE_TRANSFER.md`](../STUDIO_PIPELINE_AND_KNOWLEDGE_TRANSFER.md)

This note documents one public reference video so Claude can review it **alongside** the studio’s unposted `CLI-60` Short. It separates public metadata, caption evidence, and questions. It does **not** invent private analytics.

---

## 1. Public identity

| Field | Value | Source |
|---|---|---|
| URL | [https://www.youtube.com/watch?v=FF7IlePAYz8](https://www.youtube.com/watch?v=FF7IlePAYz8) | Studio operating brief |
| Title | *AVENGERS: DOOMSDAY but it's a CHRISTMAS movie* | Public watch page / oEmbed |
| Channel | A25 Productions | Public watch page / oEmbed |
| Channel handle | `@a25productionz` | oEmbed `author_url` |
| Channel ID | `UC-fha_bd0Ia9-z5KjZgjtzA` | Public watch-page scrape |
| Duration | **2:07** | Public watch page / operating brief |
| Published | **Sep 3, 2026** (watch-page dateText). Operating brief also recorded `2026-09-03 12:00:19 UTC`. | Public watch page |
| Format | Conceptual fan trailer / parody edit | Description |
| Channel subscribers (public, Dec 26 scrape) | 60.5 thousand subscribers | Public watch-page scrape |

### View-count snapshots (do not collapse these into one number)

| Snapshot | Views | When / who |
|---|---|---|
| Studio operating brief | **576,236** | As of Dec 26, 2026, supplied with the handbook request |
| Public watch-page scrape during handbook prep | **577,183** | Dec 26, 2026, later the same day |

Use the scrape number only as a same-day public read. Re-read the watch page before any new comparison.

---

## 2. What the public description says

The creator describes the video as a **fan-made conceptual trailer** that reimagines *Avengers: Doomsday* as a Christmas movie. Claimed tools: Premiere Pro, Photoshop, After Effects, Nano Banana, Kling AI. The description claims fair use / transformative reimagining. Music credits on the description:

- *Bethlehem - Christmas* by Kevin MacLeod (CC BY 4.0, incompetech)
- *Carol Of The Bells* by Audionautix (CC BY 4.0)

Public description hashtags include `#avengersdoomsday #avengers #mcu #marvel #doom #christmas #christmasmovie #robertdowneyjr #aiclips #ai #memes #meme #edit`.

Studio packaging rule reminder: **our** titles carry zero hashtags; 3–5 niche hashtags go at the bottom of the description.

---

## 3. Caption / transcript evidence

Public captions were available on the watch page during handbook prep. Captions can be auto-generated and imperfect. Treat the lines below as **caption evidence**, not a studio-certified transcript.

Caption themes, in order:

1. A plea to Santa: winter duty, a child who sent a letter, “do not kill the Christmas spirit,” “I don’t want to fight.”
2. A turn: “Victor used to be kind until he lost everything. He is no longer the Santa we knew.”
3. A call to protect remaining presents; a Wakanda / Yancy Street gathering beat.
4. Domestic Christmas images: ornaments, favorite meal, loved ones.
5. Threat: “you will beg for the North Pole long before I grant it.”
6. Claim of rule: “The North Pole answers to me. For I am Santa.”

Inference (not a caption fact): the parody maps Doctor Doom / Victor onto Santa, then uses Avengers-scale stakes inside a Christmas-movie grammar. Runtime is **2:07**, longer than a ~50-second studio Short and shorter than a long-form trailer essay.

Likes and comment counts were not stably readable from the public page during this pass (later scrape hit HTTP 429). Do not invent those numbers.

---

## 4. Studio comparison piece: unposted `CLI-60`

| Field | Value | Source |
|---|---|---|
| Board ID | `CLI-60` | Studio operating brief |
| Working title | *Nobody Survives Doom's Secret Santa* | Studio operating brief |
| Duration | **51.4s** | Studio operating brief |
| Cut | **v3** | Studio operating brief |
| Publish state | **Unposted** | Studio operating brief |

This public repo’s [`docs/data.json`](../data.json) had no `CLI-60` row at handbook time. The Linear workspace visible to the handbook agent listed team **Tactcil (`TAC`)** and did **not** return a `CLI-60` issue. Treat `CLI-60` as the studio-board identifier from the operating brief until Linear / the private console confirms the card.

Compare **format and pacing**, not lifetime views. The reference is a 2:07 public trailer with 576k–577k public views. `CLI-60` is an unposted ~51s Short. Apples-to-apples velocity starts only after `CLI-60` is Public, at 1h / 6h / 24h checkpoints.

---

## 5. Why this reference is in the packet

The studio is testing whether a **seasonal Doom parody** can clear Gate 1 without breaking:

- Marvel title lock (≤40 characters, zero title hashtags)
- What-If / Doom-central identity on Multiverse What Ifs
- Comics Lane Truth canon-first flywheel (a Christmas parody is **not** a Secret Wars issue Short)
- 7-Point Scorecard, especially 2-second hook, mute-test motion, twist/rewatch, comment bait
- Retention Critic simplicity: 1 premise, 1 two-sided build, 1 payoff

`CLI-60` is the studio’s own seasonal attempt. The A25 video is the public “Doomsday as Christmas movie” proof that the mashup can travel.

---

## 6. Questions for Claude

Answer from the public video, this note, the handbook, and the unposted `CLI-60` package. Do not invent retention or RPM.

### Pacing

1. The reference runs **2:07**. `CLI-60` v3 runs **51.4s**. Which beats in the reference actually need two minutes, and which are trailer padding a Short should cut?
2. Where does the reference land its first scroll-stop image, and does `CLI-60` need a harder 0–2s mute-test open?
3. Does the reference’s Santa-plea → “Victor used to be kind” turn do the same job as a studio twist/rewatch loop, or is it a slower trailer swell?

### Format

4. Is the winning format a **conceptual trailer**, a **50-second Short story**, or a **paired Short + long-form**? Which channel should own a Christmas Doom parody: Multiverse What Ifs, Nuvo Cuts 2D chibi, or neither?
5. The reference mixes conceptual AI clips and trailer grammar. How does that sit against Multiverse What Ifs’ locked mix (transformative movie/cartoon clips + comic panels + custom visuals) and against Comics Lane Truth’s panels-only rule?
6. Should Nuvo Cuts’ flat 2D chibi engine (`Tiny heroes. Massive chaos.`) carry seasonal parody better than a cinematic Doom Short?

### Seasonal parody viability

7. Is “Doomsday but Christmas” still timely on **Dec 26, 2026**, or is the seasonal window already closing?
8. What title ≤40 characters, with zero title hashtags, would package `CLI-60` without copying the reference title?
9. Which 3–5 description hashtags stay niche without stuffing `#christmas` spam?
10. Does a Secret Santa / Christmas Doom premise clear the 7-Point Scorecard at **8+/10**, or does it fail One-Breath Simplicity / Canon vs. Twist?
11. If the parody is a What-If, what is the one-line **Canon vs. Twist**? If it is a gag Short, should it stay off the paired Secret Wars ledger?
12. What comment-bait question can the Short ask without a Subscribe CTA?
13. After `CLI-60` posts, which 1h / 6h / 24h checkpoints vs the channel baseline decide **adopt / iterate / drop**?

### Production / cost

14. Can the studio match the reference’s clarity with **$0-credit** Edge-TTS + Audio Library + existing clip/panel/chibi paths, without Runway/Higgsfield spend?
15. What QA fails would a Christmas parody uniquely hit (caption safe margins, mute-test motion, duplicate-title gate against any live Doom holiday upload)?

---

## 7. Source list

- Public watch page: `https://www.youtube.com/watch?v=FF7IlePAYz8`
- oEmbed: `https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v=FF7IlePAYz8&format=json`
- Studio operating brief for `CLI-60` title, duration, cut, and unposted state
- Handbook publishing, scorecard, and flywheel rules

Re-read public numbers before citing them in a later eval. Leave Studio-only metrics out of this public file.
