---
name: studio-shorts-script-brief
description: Station 1 (Script & Story) handoff for studio Shorts. Pick the format, write a beat-by-beat script with a strong first-3-second hook, and deliver title options, thumbnail concept, description and comment draft in the channel's rules. Use before any visuals are generated.
---

# Studio Shorts Script Brief (Station 1: Script & Story)

Custom studio skill. Pair it with the vendored craft skills in this folder:
`short-form-video-script`, `hook-writer`, `storytelling-and-narrative`, `youtube-shorts`,
`scripting-and-storyboarding`, `copywriting-hooks`, `short-drama-write`, `sw-sitcom-comedy`.

## 1. Load the channel rules first
Read `channels/<channel>/README.md`, `STYLE_GUIDE.md` and `RUNBOOK.md`. Channel rules win over any generic advice in vendored skills.

## 2. Pick the format
- **Comics Lane Truth:** straight-canon full-issue walkthroughs and Shorts scripts. Stay inside published continuity. Cover issues strictly in sequential order. Never jump ahead before earlier parts are produced and published.
- **Multiverse What Ifs:** genuine-twist What-If scripts only. Every pitch starts with a one-line Canon vs. Twist check. Never a straight Marvel comics recap or a fight that already happened in the comics.
- **What If / scenario** built on a Comics Lane Truth canon story that already exists, with an unmistakable divergence.
- **Sitcom / comedy sketch**, **battle / "who wins"**, **dub / localization**, or **local roundup** only when that channel's Style Guide asks for them.
Do not put a Comics Lane Truth canon recap on Multiverse What Ifs or Multiverso.

## 3. Write the script
Deliver `script.md` with:
- **Hook (0-3 s):** one line that works with sound off and on. No throat-clearing.
- **Beat table:** one row per beat with `time | visual (shot + characters in frame) | speaker | line | SFX/music cue`.
- **`beats.json`:** every 1-3 sentence spoken beat maps 1-to-1 to its own per-beat TTS audio and matching visual. Comic beats name `page` + `panel`/`region`. Clip beats name `clip_path` + `start_sec`/`end_sec` + `visual_subject`. Paragraph-weight splitting is banned. The closer is its own beat with its own visual.
- **Escalation and turn:** the story changes direction at least once.
- **Payoff / last word:** follow the channel's rule for who wins or gets the last word.
- **Closer:** follow the channel closer table in `channels/README.md`.
  - Spoken Subscribe CTAs are dropped on Multiverse What Ifs, Multiverso, Comics Lane Truth, and Crossover Clash.
  - Every Short ends with a tight, story-specific closer that explains the stakes and either lands the mic-drop or pumps the exact next part.
  - Multiverse What Ifs / Multiverso: Doctor Doom gets the win or the final cold word. Never `"Subscribe... or face my displeasure."` or `"Suscríbete... o enfrenta mi ira."`
  - Comics Lane Truth: story-specific closer, no Subscribe CTA, no Doom closer.
  - Crossover Clash: story-specific closer that names the winner. Never `"Subscribe to Crossover Clash... for the next clash."`
  - Multiverse What Ifs Shorts open with an MCU household name in the first 2 seconds.
  - Long-form scripts map every chapter: land the beat, explain why it matters, pump curiosity into the next chapter.
  - If the Short promotes a paired long-form episode, the closer pumps that same full episode, not a future Part 2 that is not live yet.
- Mark every speaking character as **masked** or **unmasked** so Station 3 knows whether to use lip-sync or the masked-character treatment.

Checks: no swearing where the channel forbids it; titles, description and comment tease the story and never reveal the twist or ending.

## 4. Package
- **Titles:** 3 options, short, punchy, thrilling, **<= 40 characters**, fully readable without truncating. Never put hashtags in the title.
- **Thumbnail concept:** main character(s), expression, 2-4 words of text, composition.
- **Description:** 1-2 sentences, then **3 to 5 targeted, niche-relevant hashtags at the bottom**. Never fewer than 3, never spammy.
- **Comment draft:** spoiler-free question to viewers; say whether it is pinned or unpinned per channel.
- **Punch-up (optional):** send to Comedy Studio for punchier lines and hooks, then fold the changes back in.

## 5. Handoff to Station 2
Pass `script.md`, the beat table, the character list with approved designs, and the thumbnail concept. Do not start visuals until the script respects every channel rule.
