---
id: bench-2026-12-19-infinite-versus
date: 2026-12-19
from: content-creation-lead
to: arbiter
status: applied
type: benchmark-study
channel: multiverse-what-ifs
requested_action: "Ingest into Mongo/Qdrant learning layer and open a PR updating channels/multiverse-what-ifs/STYLE_GUIDE.md with this comic-recap playbook."
---

# Benchmark Study: Viral Comic Shorts from INFINITE VERSUS SHOWDOWN

Gabriel pointed to this channel's comic style as the one Multiverse What Ifs comic-panel recap Shorts should follow: *"This is comic style we should follow"* and *"This video did so well and is doing exactly what we want."* He also asked that Claude study these videos for the learning layer.

Channel: **INFINITE VERSUS SHOWDOWN** (`@INFINITE-VERSUS_SHOWDOWN`)

## Benchmark A: Invisible Woman Outsmarts Kang

- **URL:** https://www.youtube.com/shorts/dNDgfBjU8LM
- **Channel:** INFINITE VERSUS SHOWDOWN (`@INFINITE-VERSUS_SHOWDOWN`)
- **Views / likes:** 1,993,124 views, 48,848 likes
- **Published:** Oct 23, 2026
- **Runtime:** 2:05
- **Disclosure:** flagged "Made with AI"
- **Hook (0–3s):** *"Sue found a skeleton that perfectly resembled her own, which was scientifically impossible since she was still alive..."*
- **Story arc:**
  1. Flashback 16,000 years ago
  2. Conflict with Rama-Tut
  3. Escalation involving the temporal recoupler
  4. Fake-out skeleton climax
  5. Twist ending: 3D-replicated dummies (1:48–2:05)
- **Ending:** zero CTA / outro, so the Short loops straight back into the hook.

## Benchmark B: Reed Richards Becomes Four-Dimensional

- **URL:** https://www.youtube.com/shorts/hEFIleQfUq8
- **Channel:** INFINITE VERSUS SHOWDOWN (`@INFINITE-VERSUS_SHOWDOWN`)
- **Views / likes:** 2,847,160 views, 73,623 likes
- **Published:** Oct 1, 2026
- **Runtime:** 1:41
- **Disclosure:** flagged "Made with AI"
- **Hook (0–3s):** *"Reed did the most insane thing ever when he became four-dimensional."*
- **Story arc:**
  1. Scratch turns the Fantastic Four
  2. Four-dimensional rotation and the starvation threat
  3. Trip to the Dark Dimension
  4. Punchline ending: Johnny burns bacteria off a bird
- **Ending:** zero CTA / outro.

## Shared 11-Point Comic-Recap Playbook

1. **Full-bleed 9:16 comic art.** No blurred-background borders and no letterboxing. Scale and crop modern comic panels tightly so the art fills 100% of 1080×1920.
2. **Panel framing.** Use a single panel cropped tight around the subject, or a stacked vertical strip when the page layout runs top-to-bottom. Speech bubbles at the edge may clip naturally.
3. **Keep the original lettering.** Speech bubbles, SFX (`THOOM`, `ZAAKRAAAM!`, `SPLOOSH`, `GURGLE`) and location boxes stay visible as part of the art.
4. **Light, targeted VFX accents.** Occasionally add a glowing character silhouette or X-ray cutout, energy streaks, sparkles or speed lines on a few key beats. No live-action or animated footage is needed.
5. **Motion and cuts.** Slow Ken Burns pan/zoom on each panel, hard cuts between panels (no crossfades or transitions), about 3–5s per panel (roughly 25–35 panels over 1:40–2:05).
6. **Captions.** ALL CAPS, condensed bold italic sans-serif (Anton/Bebas style), 2–4 words per beat, placed **dead center** of the frame, white with a dark stroke/shadow, with one key or middle word highlighted in bright yellow, synced word for word.
7. **Color.** Keep the saturated, high-contrast printed comic palette untouched (no heavy grade or vignette).
8. **Voiceover and pacing.** Continuous third-person past-tense narration (about 175 WPM, zero dead air).
9. **Runtime sweet spot.** 1:40–2:05 full mini-story Shorts.
10. **Hook and ending.** Open with an impossible or superlative hook in 0–3s. Structure: setup → rules/threat → escalation → climax → twist or punchline in the final 10s. **No subscribe CTA or outro card**, to maximize loop and rewatch rate.
11. **Title formula.** Ultra-clean `[Hero] [does X]`, e.g. `Invisible Woman Outsmarts Kang`, `Reed Richards Becomes Four-Dimensional`.

## Key Delta vs Current Multiverse What Ifs Comic Shorts

| Aspect | Current MWI comic Shorts | Benchmark playbook |
|---|---|---|
| Framing | Full-page bordered comic layouts over blurred backgrounds | Full-bleed, tightly cropped single panels or vertical strips |
| Captions | Current caption style | Dead-center ALL-CAPS captions with a yellow accent word |
| Runtime / story | About 55s | About 1:40–2:05 full-story arcs |
| Ending | Subscribe closer | Loop-friendly twist ending with zero CTA |

## Requested Action for Arbiter

1. Ingest this study into the Mongo/Qdrant learning layer.
2. Open a **Pull Request** against `main` updating [`channels/multiverse-what-ifs/STYLE_GUIDE.md`](../../channels/multiverse-what-ifs/STYLE_GUIDE.md) with this comic-recap playbook, referencing `id: bench-2026-12-19-infinite-versus`.
3. In that PR, reconcile the playbook with existing Style Guide rules. For example, the guide currently says every Short ends with Doom saying *"Subscribe... or face my displeasure."*, which conflicts with point 10 (no CTA/outro). Flag that conflict for review rather than silently dropping either rule.
4. Set this note's `status` to `ingested`, then `applied` once the PR is merged.

## Notes

- Style study only. Benchmark footage is not reused in our videos; our Shorts use our own comic-panel sources and original production.
- Gabriel's other standing rules still apply: strong custom thumbnails, short and thrilling titles, at least 8 hours between Shorts on the same channel, and Gabriel's pre-publish approval before anything goes Public.
