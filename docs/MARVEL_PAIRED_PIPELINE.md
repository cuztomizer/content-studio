# Marvel paired Short-first pipeline

Machine-readable ledger: [`docs/marvel_paired_pipeline.json`](marvel_paired_pipeline.json).  
Schema: [`schemas/marvel_paired_pipeline.schema.json`](../schemas/marvel_paired_pipeline.schema.json).  
Validator: `python3 scripts/validate_marvel_pipeline.py`.

This ledger records the Secret Wars (2015) issue-by-issue sequence and each paired Multiverse What Ifs spin-off. It is public-safe: titles, public YouTube IDs, statuses, and story premises only.

## Pipeline

1. **Comics Lane Truth publishes the real-canon Short first**, strictly in sequential issue order. Picture stays **100% real comic panels**. No movie clips, no cartoon clips, no AI comic art.
2. **Multiverse What Ifs publishes a genuine What-If Short** spun directly off that Comics Lane Truth Short. The visual mix is short, transformative Marvel **movie clips** + classic Marvel **cartoon clips** + **comic panels** + **custom visuals**.
3. Multiverso ¿Qué Pasaría Si? mirrors the finished English What-If Short. It does not get its own picture search.

A paired Multiverse What Ifs Short cannot publish before its source Comics Lane Truth Short is published.

## Current Secret Wars (2015) queue

| Part | Issue | Comics Lane Truth | Multiverse What Ifs |
|---|---|---|---|
| 1 | #1 | Published Short | Held until a verified paired What-If Short exists |
| 2 | #2 | Published Short | Held until a verified paired What-If Short exists |
| 3 | #3 | Published Short | Held until a verified paired What-If Short exists |
| 4 | #4 | Publishing now | Planned; blocked until Part 4 is published |
| 5–9 | #5–#9 | Queued | Planned |

Public IDs for Parts 1–3 come from [`docs/data.json`](data.json). Earlier Secret Wars What-If uploads are not treated as paired spin-offs unless they cite the source Comics Lane Truth Short.

## Required Multiverse What Ifs fields

Every spin-off record needs:

- `source_clt_episode` — the Comics Lane Truth canon Short it spins off
- `what_if_premise` and `divergence_point` — a non-empty alternate-timeline twist, distinct from canon
- `visual_mix` — `movie_clips`, `cartoon_clips`, `comic_panels`, `custom_visuals`
- `status` — `planned`, `in_production`, `ready_for_review`, `published`, or `held_missing_what_if`

Validation fails if a Multiverse What Ifs entry is missing `what_if_premise`, or if a paired entry tries to publish before its Comics Lane Truth Short is published.
