# Streamer Clips Runbook (draft)

**Planned:** nothing posts until the README's Owner-only setup is done. Times are ET. `work/` lives outside this repo; footage, transcripts and pay figures never enter the repo. Commands tested 2026-12-20 (ffmpeg 8.1.2, yt-dlp 2026.12.12).

## Time budget: 20 minutes a clip

| 2c. Pick | 3. Cut | 4. Reframe | 5. Text | 6. Audio QA | 7. Ask | 8. Post and submit |
|---|---|---|---|---|---|---|
| 4 min | 2 min | 3 min | 5 min | 1 min | 1 min | 4 min |

Steps 2a-2b run in the background; step 1 and logging take about 10 minutes a day each. No source measures this: time each step for the first 20 clips and fix the slowest.

## 1. Pick campaigns, daily (Station 1: Script & Story)
Skip campaigns with follower, application, audience-country or posting-window rules the channel can't meet. Score the rest; propose the top two. **Owner only:** Gabriel joins.

| Check | 2 points | 1 point | 0 points | Median (738 Content Rewards campaigns, 2026-12-14) |
|---|---|---|---|---|
| New footage | today | last 2 days | older | (clips go up within about 6 h) |
| YouTube rate per 1,000 views | ≥ $1.50 | $1.00-1.49 | < $1.00 | $1.50 |
| Budget left | ≥ $5,000 | $1,000-4,999 | < $1,000 | about $1,000; only 50 had $5,000+ |
| Cap per clip | ≥ $175 | $100-174 | < $100 | $175 |
| Minimum views to pay | ≤ 2,000 | 2,001-5,000 | more | 2,000 |
| Apps counted | three | two | one | (each post earns on its own count) |

Tie-breaker: fewer clippers; Lacy's $25,000 pool drew 3,076 ([Content Rewards](https://contentrewards.com/articles/which-streamers-allow-clipping)).

## 2. Find the moment within hours (Station 1)
**a. Pull new audio hourly** while a chosen streamer is live, or when a linked VOD or video appears:

```bash
yt-dlp -f "ba/b" -x --audio-format m4a --download-sections "*2:00:00-3:00:00" --force-keyframes-at-cuts -o "work/%(id)s_h3.%(ext)s" "<URL from the brief>"
```

Keep `--force-keyframes-at-cuts`: without it, a test asked for 0:03 started at 0:00, shifting every timestamp. Works on YouTube, Twitch and Kick VODs; `--live-from-start` reads live YouTube or Twitch streams (experimental). Wait 2-4 s between calls; never pass cookies.

**b. Transcribe** with [`speech-to-text`](../../skills/audio-and-lip-sync/speech-to-text/SKILL.md) (Scribe v3: word timings plus tags such as laughter). **Owner only:** the spend (README item 7).

```python
import json
from elevenlabs import ElevenLabs
with open("work/ID_h3.m4a", "rb") as f:
    r = ElevenLabs().speech_to_text.convert(file=f, model_id="scribe_v3", timestamps_granularity="word")
json.dump([{"text": w.text, "start": w.start, "end": w.end, "type": w.type} for w in r.words], open("work/ID_h3_words.json", "w"))
```

Stream time = section start + word time.

**c. Pick the strongest moment,** one point each: (1) a famous person, game or event; (2) a peak: shout, laugh, fail, win, reveal or argument; (3) works in 15-45 s with one line of context; (4) under 6 hours old; (5) not yet posted (search the name on YouTube and TikTok, newest first). Skip moments with loud music under the speech. Evidence on what spreads is thin: no controlled studies.

## 3. Cut with ffmpeg (Station 2: Visuals, nothing generated)
Download the moment with 5 s spare each side, then cut exactly; re-encoding keeps the cut frame-accurate ([`ffmpeg`](../../skills/assembly-and-qa/ffmpeg/SKILL.md)).

```bash
yt-dlp -f "bv*[height<=1080]+ba/b" --download-sections "*2:41:15-2:42:10" --force-keyframes-at-cuts --merge-output-format mp4 -o "work/%(id)s_moment.%(ext)s" "<URL>"
ffmpeg -ss 5.2 -i work/ID_moment.mp4 -t 31.0 -c:v libx264 -crf 18 -preset medium -c:a aac -b:a 192k -ar 48000 work/cut.mp4
```

`-ss`: the setup's first word, never "so" or silence. `-t`: 15-45 s (never over 60), ending within 0.5 s of the reaction's last word or laugh.

## 4. Reframe to 9:16 with the face in frame (Station 2)
**Method:** a manual ffmpeg `crop`, placed by eye from a gridded sheet. **Missing:** face tracking; no skill in `skills/skills.json` detects faces, and ffmpeg has no face detector. Add one by PR (candidate: ClipsAI's 16:9-to-9:16 resizer, licence unchecked).

**a. Sheet,** one frame per 5 s on a 12 x 12 grid:

```bash
ffmpeg -i work/cut.mp4 -vf "fps=1/5,drawgrid=w=iw/12:h=ih/12:t=4:c=red@0.9,scale=640:-2,tile=3x3" -frames:v 1 work/sheet.png
```

Face centre x = (column from 0, + 0.5) × source width ÷ 12; rows give y the same way.

**b. Layout A, camera only** (IRL, just chatting). The crop is 0.72 × source height wide (778 px on 1080p); X = face centre x − half that (ffmpeg keeps it in frame).

```bash
ffmpeg -i work/cut.mp4 -vf "crop=ih*1080/1500:ih:X:0,scale=1080:1500:flags=lanczos,setsar=1,pad=1080:1920:0:420:black,fps=30" -c:v libx264 -crf 18 -preset medium -c:a copy work/reframed.mp4
```

For a moving face, key X by time; to hold 300 until 8 s and reach 1000 by 10 s, X is `'if(lt(t,8),300,if(lt(t,10),300+(t-8)*350,1000))'`.

**c. Layout B, gameplay with a facecam box:** cam on top (1080x608), game below (1080x892); `CW:CH:CX:CY` is the cam box in source pixels.

```bash
ffmpeg -i work/cut.mp4 -filter_complex "[0:v]crop=CW:CH:CX:CY,scale=1080:608:force_original_aspect_ratio=increase,crop=1080:608,setsar=1[cam];[0:v]scale=1080:892:force_original_aspect_ratio=increase,crop=1080:892,setsar=1[game];[cam][game]vstack,pad=1080:1920:0:420:black,fps=30[v]" -map "[v]" -map 0:a -c:v libx264 -crf 18 -preset medium -c:a copy work/reframed.mp4
```

**d. Check:** rerun the sheet on `reframed.mp4`; the face must be in every tile.

## 5. Captions, hook and take (Station 4: Assembly & QA)
- Draw all text in Remotion ([`remotion-captions`](../../skills/assembly-and-qa/remotion-captions/SKILL.md)); the Homebrew ffmpeg 8.1.2 lacks `subtitles` and `drawtext`.
- Transcribe `cut.mp4` with the step 2b code; fix names by hand. Each `word` entry becomes a Remotion `Caption`: `text`, `startMs` = start × 1000, `endMs` = end × 1000, `timestampMs` and `confidence` null.
- **Build once (missing today):** a `StreamerClip` composition, 1080x1920 at 30 fps, playing `reframed.mp4` with the hook, take and captions per the Style Guide. Per clip:

```bash
npx remotion render StreamerClip work/rendered.mp4 --props=work/props.json
```

`props.json`: video path, captions, hook, take, take type (verdict or setup), take start.

## 6. Loudness and audible-audio QA (Station 3: Audio, on the assembled file)

```bash
ffmpeg -i work/rendered.mp4 -af "loudnorm=I=-14:TP=-1.5:LRA=11" -c:v copy -c:a aac -b:a 192k -ar 48000 work/final.mp4
python3 skills/audio-and-lip-sync/studio-audible-audio-qa/scripts/audio_qa.py work/final.mp4 --json work/audio_qa.json
```

It must PASS (studio rule); if not, fix and rerun. Listen to the start, middle and end. Then run `studio-final-assembly-qa` minus its closer, lip-sync and custom-thumbnail checks: on a sheet of `final.mp4`, the hook reads in tile one and captions clear the face.

## 7. Approval in chat, in batches
**Owner only:** Gabriel approves every clip; never auto-publish.
- One numbered message per window (README item 6): (1) this slot's clip, with video, title, description, hook, take, moment time and age, campaign rate, cap, budget left and audio QA result (thumbnail: frame one); (2) a backup clip, if ready; (3) in the first window, campaigns to join. Gabriel replies by number ("1 ok", "join 3") or "no".
- Use moments from the 6 hours before the window; finish 15 minutes ahead. After a "no" to item 1, item 2 can take the slot.
- **What the gate costs:** a clip takes about 20 minutes, then waits up to 6 hours. The default windows cover moments from 9 a.m.-3 p.m. and 5-11 p.m., 12 of 24 hours. Clips from outside them, or approved after their 6-hour mark, still post if the campaign is open, logged "late". If over a third are late in week 1, propose new windows (Owner only).
- Why speed: across 50,000 news videos, half of first-day views arrived within about 7 hours ([arXiv](https://arxiv.org/abs/2507.21187)). No source measures how fast a stream moment goes stale.

## 8. Post, then submit (Station 4)
1. On approval, post `final.mp4` to YouTube Shorts, then TikTok and Instagram within 15 minutes. YouTube first: its campaigns pay the highest median rate, $1.50 per 1,000 views against $1.20 on TikTok and $1.25 on Instagram (Arbiter research 2026-12-20).
2. Use the Style Guide's title, description and hashtags, the paid-promotion label if the brief needs it, and made for kids set truthfully: no ([`youtube-publishing-and-metadata`](../../skills/assembly-and-qa/youtube-publishing-and-metadata/SKILL.md)).
3. Submit each link within 1 hour, inside the campaign's window. Clips earn for 30 days after submission ([Content Rewards](https://contentrewards.com/articles/clipping-payouts-explained.md)), and budgets drain fast: Jynxzi's $15,000 went in 4 days (Arbiter research 2026-12-20).
4. Keep 8+ hours between YouTube posts ([studio spacing rule](../../docs/ARCHITECTURE.md)); after a late post, the next one and its TikTok and Instagram copies wait until 8 hours have passed.

## 9. Log views and payouts
- Per clip: campaign terms, streamer, source link, moment time, layout, length, hook, take, minutes per step, approval wait, post and submit times, links, "late" flag.
- Public views, likes and comments per app at 24 hours, 7 days and 30 days, in `docs/data.json`.
- Each link's campaign status (pending, approved, or rejected and why). Pay figures go to Gabriel in chat and the private store, never this repo; log only the pass mark.
- Log any claim, block, strike or account warning and tell Gabriel the same day.
- Never delete a live clip, even a rejected one (studio rule).
- Day 14 and day 30 after the first upload: write the note the handoff asks for in `handoffs/to-arbiter/`. Day 30: judge the README's pass line.
