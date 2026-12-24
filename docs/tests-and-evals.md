# Tests & Evals

Studio playbook for format experiments. Each test isolates a changed variable, compares it with a named baseline, logs the same metric windows, and ends with one verdict: **adopt**, **iterate**, or **drop**.

This file is public-safe. It names channels, handles, public video links, and public counts only.

- Machine-readable registry: [`docs/evals.json`](evals.json)
- Schema: [`schemas/evals.schema.json`](../schemas/evals.schema.json)
- Validator: `python3 scripts/validate_evals.py`
- Dashboard: [Tests & Evals](https://cuztomizer.github.io/content-studio/#evals) on the observability page. The page reads the static registry. No daily AI token cost.

The 3-vs-1 **Production Eval** on the same dashboard compares the shared 4-station line with Crossover Clash. Tests & Evals is the separate log for content-format experiments.

## Why this exists

A Short can look right and still lose views or retention. The studio runs one isolated format test at a time, scores it against the current channel baseline, and only then changes a Style Guide or Runbook.

Comics Lane Truth stays on real `marvelcomicsapp.com` panels, face-safe framing, a story-specific closer, and zero Subscribe CTA while a test is open. A test may change packaging, pacing, captions, narration, or music for that one Short. It does not rewrite the locked channel rules until Gabriel records **adopt**.

**Vertical 9:16 framing lock (Gabriel, Dec 23, 2026):** fit the full comic page width (1080 px) so wide hero panels are never cropped horizontally. Center the active moment-in-time panel vertically. Surrounding comic panels from the page fill the top and bottom naturally instead of black letterbox bars. This is the approved studio standard for 9:16 comic Shorts. Raw un-centered or un-synced full-page dumps stay banned.

## Open a test

1. Assign the next ID: `EVAL-001`, `EVAL-002`, and so on. Never reuse an ID.
2. Name the channel, handle, and format (`Short` or `Long-form`).
3. Write one **hypothesis**: what changes, and which public result should move.
4. Name the **control / baseline**: the current live videos the test is judged against, with public URLs.
5. If a reference video inspired the format, log its public URL, title, channel, and the public snapshot used when the test opened. Reference URLs may be a public YouTube Short/watch link or a public Instagram Reel.
6. List **variables tested**. Change only those variables on the test video.
7. List **held constant** so the comparison stays fair: same channel, same canon source, same approval gate, same cadence window.
8. Set `status` to `planned` or `in_progress`. Leave `verdict` as `null`.
9. Leave every 24h / 72h / 7d metric as `null` until that window is actually read.
10. Add the object to [`docs/evals.json`](evals.json) and run `python3 scripts/validate_evals.py`.

Nothing publishes without Gabriel's OK. An eval Short still goes through the channel approval gate.

## Isolate the changed variables

Write the variables as a closed list. If two things change at once, the verdict cannot say which one moved the numbers.

Example from `EVAL-001`:

- 0.0s cold open + radial zoom-blur snap-in
- ~220–235 WPM dry forward narration, zero music and zero SFX
- ~1.5s real-comic-panel cuts with slow push-ins and intact speech bubbles
- Centered 2–4 word white captions with a single yellow keyword highlight
- Title of 5 words or fewer
- Complete micro-story ending on a punchline closer, with no Subscribe CTA

The baseline for that test is the current `@comicslanetruth` Secret Wars Shorts, not a different channel and not a long-form upload.

## Metric windows

Read the same fields at **24 hours**, **72 hours**, and **7 days** after the test video goes Public.

| Field | Where it lives | Public registry |
|---|---|---|
| Views | Public YouTube watch page | May be filled after publish |
| Likes | Public YouTube watch page | May be filled after publish |
| Stayed-to-watch % | YouTube Studio | Stays `null` here. Record with Gabriel in chat / the private store |
| Avg % viewed | YouTube Studio | Stays `null` here. Record with Gabriel in chat / the private store |
| Subscribers gained | YouTube Studio | Stays `null` here. Record with Gabriel in chat / the private store |

Public views and likes are enough for the dashboard table. Studio-only retention and subscriber-gain numbers stay out of this public repository, matching the Comics Lane Truth Runbook and the architecture lock.

Each window object looks like this until the read happens:

```json
{
  "captured_at_et": null,
  "views": null,
  "likes": null,
  "stayed_to_watch_pct": null,
  "avg_pct_viewed": null,
  "subs_gained": null
}
```

Log the test video and the baseline videos on the same windows. Compare like with like: Shorts against Shorts, same channel, similar age.

## Status and verdict

| Status | Meaning |
|---|---|
| `planned` | Hypothesis and baseline are written. Production has not started. |
| `in_progress` | The test video is being built or is waiting for Gabriel's review. |
| `published` | The test video is Public. Metric windows are still open. |
| `scoring` | 24h / 72h / 7d reads are in. The verdict is not recorded yet. |
| `complete` | A final verdict is recorded. |

| Verdict | Meaning |
|---|---|
| `adopt` | The isolated change beat the baseline on the scored windows. Update the Style Guide / Runbook. |
| `iterate` | The idea is worth another isolated test with one tighter change. |
| `drop` | The change did not beat the baseline. Keep the current format. |
| `null` | No verdict yet. Required while the test is still open. |

A `complete` test must have `adopt`, `iterate`, or `drop`. An open test keeps `verdict: null`.

Do not judge a channel format on one Short alone when a channel pass line already asks for a larger sample. Use the eval verdict for the isolated format change, then read the channel pass line on its own schedule.

## Score the result

1. Confirm the test video changed only the listed variables.
2. Fill public views and likes at 24h, 72h, and 7d for the test video and the baseline.
3. Read stayed-to-watch %, avg % viewed, and subscribers gained in YouTube Studio. Keep those numbers with Gabriel. Leave the public fields `null`.
4. Compare the test with the baseline on the same windows. Note sample size: a new channel can swing on a handful of views.
5. Record `verdict` and a short `verdict_note` that cites the windows used.
6. Set `status` to `complete`.
7. Run `python3 scripts/validate_evals.py` and the repo test suite.

## Dashboard

The GitHub Pages dashboard loads [`docs/evals.json`](evals.json) as a second static file next to [`docs/data.json`](data.json). The 30-minute YouTube refresh does not rewrite the eval registry.

Each card shows:

- Test ID, channel, and status badge
- Hypothesis
- Variables tested versus the baseline
- Reference and test links
- 24h / 72h / 7d metrics table
- Verdict

Pending numbers render as `—`. Studio-only fields stay `—` on the public page.

## Public-repo rules

- No private emails, phone numbers, vault IDs, API tokens, or bot UUIDs.
- No YouTube Studio revenue, earnings, per-video watch time, stayed-to-watch %, average percentage viewed, or subscribers gained.
- Public view and like counts are allowed.
- Reference snapshots use public titles, URLs, durations, and view counts only.

## Current tests

**EVAL-001** is open on Comics Lane Truth (`@comicslanetruth`): a ComicsThe1ne-style rapid real-panel Short. Status is `in_progress` while Test #1 is built for review. Metric windows stay `null` until that Short publishes.

**EVAL-002** is planned on Comics Lane Truth (`@comicslanetruth`): a 60–90s standalone canon **OP Upgrade** Short modeled on `@marvelxdc01`'s Instagram Reel [*Iron man made his greatest suit ever*](https://www.instagram.com/reel/DeSDMQRPRkC/) (94s, 1080×1920, 60 fps). Status is `planned`. The pilot Short is queued on the 4-station production line.

Hypothesis: strict 1-to-1 beat-to-panel cuts every 1.5–2.5s, continuous Ken Burns pan/zoom, impact camera shakes on heavy hits, and 1–2 word all-caps pop-in captions in the center third will outperform Comics Lane Truth baseline Shorts and `EVAL-001` on retention, average % viewed, and 48h/7d views. Framing follows Gabriel's Dec 23, 2026 standing rule: full comic page width (1080 px), active beat panel centered vertically, surrounding page panels filling top and bottom, no horizontal crop, no black bars.

Story arc: weird/high-curiosity 0.0s premise → rapid 3-hero power test montage → twist/threat → payoff armor/power reveal. Straight Marvel comic canon, real comic panels, $0 AI video cost.

Audio: driving orchestral bed matching Comics Lane Truth's style. Impact SFX stay **off** for this pilot and remain a named follow-up controlled variable against that dry orchestral baseline. `EVAL-001` used dry narration with zero music and zero SFX, so `EVAL-002` audio matches the live channel bed rather than `EVAL-001`.

Success metrics: swipe-away / stayed-to-watch %, average view duration and average % viewed (Studio-only, stay `null` here), public likes and comments, and public 48h/7d views. The registry still logs the locked 24h / 72h / 7d windows. Reference breakdown: [`wiki/references/marvelxdc01-mysterium-reel.md`](../wiki/references/marvelxdc01-mysterium-reel.md).

## Related docs

- [Studio Strategy Lock](STUDIO_STRATEGY.md)
- [Comics Lane Truth Runbook](../channels/comic-panel-recaps/RUNBOOK.md)
- [Observability dashboard](https://cuztomizer.github.io/content-studio/)
- [Studio wiki](../wiki/index.md)
- [marvelxdc01 Mysterium Reel reference](../wiki/references/marvelxdc01-mysterium-reel.md)
- [Interim Architecture](ARCHITECTURE.md)
