# genvideo: stills with Nano Banana, clips with Kling, from one shot list

`scripts/genvideo.py` builds a video's pictures from one place. You write a shot list. For each shot the tool:

1. makes or edits a still with **Nano Banana** (Google's Gemini image API),
2. turns the still into a clip with **Kling** (image-to-video),
3. saves everything for that video in one folder: stills, clips, the prompts sent, costs and a manifest for the edit.

It shows the estimated cost before every run. A live run needs the amount approved first. Live clips are made only from stills that Gabriel has approved.

**What waits for Gabriel's yes:** every paid run, buying credits, and any upload, post or channel change. This tool never uploads or posts anything. Grok does the final edit, and Gabriel approves the final cut before anything is posted.

The tool uses only the Python standard library. Fake runs need nothing else; `ffmpeg` is optional and only makes the fake clips playable.

## Quick start (fake, free)

```bash
python3 scripts/genvideo.py check    productions/santa-doom/shotlist.json
python3 scripts/genvideo.py estimate productions/santa-doom/shotlist.json
python3 scripts/genvideo.py run      productions/santa-doom/shotlist.json --fake --inputs <folder with the frames>
```

`--fake` talks to a built-in fake Nano Banana and fake Kling. It uses no network and no keys, and costs $0. It saves into `~/Movies/content-studio/<video_id>-fake/`, which a live run never reads.

## Store the keys

The tool reads two keys from the Mac's **Keychain** and from nowhere else. Keys never go in this repo, an environment file, a log or a chat. Neither key exists yet. When Gabriel approves the spend, create each key on its website and store it by hand like this.

**1. Gemini key (Nano Banana).**
Create it at [aistudio.google.com/apikey](https://aistudio.google.com/apikey). Image models have no free tier, so billing must be on with a prepaid balance (Google asks for at least about $5).

Open Terminal, paste this line and press Return:

```bash
security add-generic-password -a "$USER" -s content-studio.gemini-api-key -l "Gemini API key (Nano Banana)" -U -w
```

Terminal asks for the password data, and may ask again to confirm. Paste the key each time and press Return. Nothing shows while you paste; that is normal.

**2. Kling key.**
Create it in Kling's developer console (kling.ai, API section, "API keys"). Clips are paid from a resource pack bought there. Kling 3.0 uses a general pack, not a Kling 4.x pack.

```bash
security add-generic-password -a "$USER" -s content-studio.kling-api-key -l "Kling API key" -U -w
```

Paste the key when asked, as above.

**3. Check.**

```bash
python3 scripts/genvideo.py keys
```

Each key should say `stored`. The check never shows a key.

**Rules for keys:**

- Always end the command with `-w` and nothing after it, so Terminal asks for the key. A key typed into the command itself would be saved in the shell history.
- To replace a key, run the same command again (`-U` updates it).
- To remove a key: `security delete-generic-password -s content-studio.gemini-api-key` (or `content-studio.kling-api-key`).
- The tool reads a key only when a live run needs it, and masks any key that appears in an error before printing or saving it.

## How a live video is made

1. **Estimate.** `python3 scripts/genvideo.py estimate <shotlist> --inputs <frames>` lists every still and clip with its price. It shows two totals: what this run would spend now (the stills), and the clips held until the stills are approved.
2. **Gabriel says yes to the amount.**
3. **Stills.** `python3 scripts/genvideo.py run <shotlist> --live --inputs <frames> --approve-usd <amount>`. The run stops before any call that would pass the approved amount.
4. **Gabriel approves the stills.** Send him the files from `~/Movies/content-studio/<video_id>/stills/`. Record each yes:

   ```bash
   python3 scripts/genvideo.py approve <shotlist> --stills a-reed,b-thor --by "Gabriel, in chat, Dec 27"
   ```

   An approval is tied to the exact image. If a still is remade, its approval no longer counts.
5. **Clips.** Run `estimate` again (now the clips show as "make"), get the yes for that amount, then run `run --live --approve-usd <amount>` again. Stills that are already made are reused for free.
6. **Edit.** Grok cuts the clips into the video using `manifest.json`. Gabriel approves the final cut before anything is posted.

`--only a-reed,b-thor` limits a run to those shots, plus the stills they need. `--stills-only` makes stills and no clips.

## The shot list

One JSON file per video, `schema_version: "genvideo/1"`. `genvideo.py check` lists every problem at once. See [`productions/santa-doom/shotlist.json`](../productions/santa-doom/shotlist.json) for a full example.

| Field | What it is |
|---|---|
| `video_id` | Names the output folder. Lowercase letters, digits, `-`, `_`. |
| `aspect_ratio` | For example `16:9` or `9:16`. Sent to Nano Banana; Kling follows the still. |
| `look` | Text put before every still prompt, so all shots share one look. A still can turn it off with `"use_look": false`. |
| `defaults.still` / `defaults.clip` | Model, size, resolution, duration and `avoid` text used when a shot doesn't set them. |
| `references` | Character sheets, sets or film frames that shots build on. Each is a `prompt` (made new) or a `file`. |
| `shots` | In video order. Each has an `id`, a `still`, an optional `clip`, and optional `beat_ids` and `note`. |

**A still is one of:**

- `{"prompt": "...", "refs": ["id", ...]}`: made new, using those references as extra images.
- `{"edit": "<id>", "prompt": "...", "refs": [...]}`: an edit of another still or reference.
- `{"file": "scene-1.png"}`: an image you supply, read from the `--inputs` folder (default: the shot list's folder). A missing file is only a warning until a run needs it.
- `{"use": "<id>"}`: the same still as another shot, at no cost. Its approval comes with it.

**A clip has:**

- `prompt`: the motion and any spoken line.
- `avoid`: added to the prompt as "Avoid: ...". Kling's new API has no separate negative prompt.
- `audio`: `true` makes Kling's native sound and speech (costs more per second). It needs a `voice`.
- `voice`: a description of an **invented** voice. The tool adds "An original invented voice, not an imitation of any real actor or person." and refuses wording like "sounds like" or "voice of".
- `model`, `resolution`, `duration` (seconds), and `end_frame` (another still to end on, where the model allows it).

Write prompts that describe people by how they look ("the masked man in the green hooded cloak"), not by actor or character names.

## What gets saved

```text
~/Movies/content-studio/<video_id>/
  refs/        reference images (supplied frames are copied in)
  stills/      one still per shot, with a .json note: prompt, inputs, model, tokens, cost
  clips/       one clip per shot, with a .json note; <id>.task.json while Kling is working
  old/         every still or clip that was replaced (never overwritten)
  runs/        a log of each run
  approvals.json  the stills Gabriel approved
  ledger.jsonl    every paid call and its estimated cost
  manifest.json   all shots in order, with files and status, for the edit
  shotlist.json   the shot list as last run
```

## Money rules built in

- The estimate uses the list prices in [`scripts/genvideo_core/catalog.json`](../scripts/genvideo_core/catalog.json), with the date they were checked and a link to each source. Update that file when prices change.
- A live run never spends more than `--approve-usd`. It checks before every paid call.
- A still or clip made earlier with the same inputs is reused at no cost.
- A Kling task is recorded the moment Kling accepts it. If a run is stopped or times out, the next run collects that clip instead of paying for it again. If Kling's answer is lost, the tool looks the task up before giving up.
- Nothing is retried automatically after a model refuses: a safety block on a still, or a failed clip. Change the prompt and run again. Kling charges nothing for a failed clip, and the ledger books it back.
- "Kling is busy" answers cost nothing and are retried after a pause. If the Kling account has no units left, the run starts no more clips.

**List prices checked Dec 26, 2026 (USD):**

| Model | Price |
|---|---|
| Nano Banana 3 (default for stills) | $0.034 per 1K image, $0.050 per 2K, $0.113 per 4K, plus about $0.002 per input image and some thinking tokens |
| Kling 3.0, silent | $0.084 per second at 720p, $0.112 at 1080p |
| Kling 3.0, with audio | $0.126 per second at 720p, $0.168 at 1080p |
| Kling 2.6 (default for clips) | $0.042 per second at 720p, $0.07 at 1080p; audio only at 1080p, $0.14 |

Resource packs can cost less per unit than these list prices. Pack prices and free units were not confirmed.

## The look we're aiming for

The reference is a fan-made "Christmas movie" recut of a superhero trailer (Premiere Pro, Photoshop, After Effects, Nano Banana and Kling). What makes it work, in our words:

- **Photoreal film frames, edited, not invented.** Most shots start from a real frame or a locked still, and Nano Banana changes only the costume detail or prop the joke needs. Faces, poses and light stay put, so it still reads as the real trailer.
- **Short shots.** About 57 shots in 130 seconds, a median of under 2 seconds. Make 5-second clips and keep the best 1 to 3 seconds. Plan about 0.44 shots per second of runtime. Dialogue shots run longer.
- **Little motion.** Slow push-ins, small head turns, falling snow. Big action is where AI clips break.
- **Trailer grade.** Low-key teal and amber with red accents, letterboxed 2.39:1 inside 16:9, dips to black between beats. The edit adds the bars and the grade.
- **Budget resolution.** 720p for most shots, 1080p for close-ups and dialogue.

## Troubleshooting

| You see | What it means |
|---|---|
| `Not started: a live run needs --approve-usd` | Give the approved amount, at least the estimate. |
| `waiting for file` / `no file` | Put the frame in the `--inputs` folder with that exact name. |
| `approve` in the status column | The clip waits for its still to be approved (`genvideo.py approve`). |
| `no image: IMAGE_SAFETY` (or another reason) | Nano Banana refused the still. Blocked prompts are not billed. Reword it and run again. |
| `Kling task failed` | Kling couldn't make the clip; not charged. Reword it or try another still. |
| `still running at Kling` | Run the same command again later to collect it. It is not paid twice. |
| `... is missing from the Keychain` | Store the key: see "Store the keys". |
