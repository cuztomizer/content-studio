# Shorts caption safe margins

Hard studio rule: burned-in Shorts captions stay inside the **90 px left/right safe zone** used by every `channels/*/channel.json` `caption_margins` entry and by `scripts/preflight_check.py`. A 1080×1920 frame keeps caption ink in **x = 90..990**. Text that kisses either side edge, like an unwrapped `EMPEROR DOOM'S BEYONDER` line, fails QA and does not ship.

## Safe zone

| Frame | Left margin | Right margin | Max caption line width |
|---|---|---|---|
| 1080×1920 | 90 px | 90 px | **900 px** |
| other width `W` | `round(90 × W / 1080)` | same | `W − 2 × margin` |

Pass `--min-margin-px 108` to tighten the gate to a 10% / 864 px inset. ASS styles must declare `MarginL` and `MarginR` at least as large as the active minimum (90 px by default on 1080-wide frames). Shorts captions use at most **2 lines**.

The post-render frame gate looks for **caption-scale stroked glyphs**: bright yellow/white text at least 32 px tall on a 1080×1920 frame, with a dark outline and a glyph-like fill ratio. Small speech-bubble lettering and isolated edge artwork are ignored. A line fails only when those large glyphs overlap the center 30%–70% of the frame **and** the same horizontal line, including adjacent stroke pixels, reaches `x <= 24` or `x >= width - 25`. Glyphs join a line only across gaps of at most 104 px. A one-sided edge hit is ignored when the opposite side stays more than 120 px inside the frame, because that pattern is comic art joined onto a centered caption rather than a centered overflow.

Default inspection covers `y = 0.50..0.96` so bottom-placed Shorts captions are included. When `--ass` is passed with `--video`, the vertical band is anchored to the style `Alignment` / `MarginV` or a `\pos` tag, plus padding, and frames are sampled only during active dialogue timestamps. SRT/JSON sidecars still restrict sampling to cue timestamps.

## Fit lines while rendering

Call `fit_caption_lines()` before drawing or writing ASS/SRT. It measures the real glyph width (Pillow when installed, otherwise TrueType advances) including stroke, keeps a phrase on one line when that line already fits, wraps to at most two lines only when needed, and shrinks the font until every line is `<= 900 px`.

```python
from scripts.caption_qa import fit_caption_lines

lines, font_size = fit_caption_lines(
    "EMPEROR DOOM'S BEYONDER",
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    max_font_size=76,
    min_font_size=36,
    max_width_px=900,
    max_lines=2,
    stroke_width=6,
)
# Draw `lines` centered, with at least 90 px of empty frame on both sides.
```

If a single unbreakable token is still wider than 900 px at `min_font_size`, the helper raises `ValueError`. If `font_path` is given and the file is missing, it raises `FileNotFoundError`. Rewrite the caption; do not render it.

## Mandatory pre-review / pre-publish gate

Run the CLI on the sidecar captions **and** the finished MP4 before review or publish. Exit code `1` is a hard fail. Empty or unparseable sidecars fail unless `--allow-empty-captions` is set.

```bash
python3 scripts/caption_qa.py \
  --ass captions.ass \
  --video final.mp4 \
  --width 1080 \
  --font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf \
  --font-size 76

python3 scripts/caption_qa.py --srt captions.srt --width 1080 --font-size 76
python3 scripts/caption_qa.py --captions-json captions.json --width 1080
python3 scripts/caption_qa.py --video final.mp4 --sample-fps 2 --band-y 0.50:0.96 --json
python3 scripts/caption_qa.py --ass captions.ass --min-margin-px 108
```

The pre-render ASS check defaults to `--ass-engine auto`: when ffmpeg's `ass`/libass filter is available, every cue is baked to its peak `\fs`/`\fscx` and rendered in **one** black-canvas ffmpeg pass, then the non-black pixel bounds are compared with the 90 px side margins. Pillow metrics remain the fallback (`--ass-engine pillow`). Font lookup always requests `:slant=roman` unless the Fontname is italic or oblique. Unreadable size or scale overrides fail closed.

Standalone `--video` scans flag a burned-in caption only when a uniform yellow or white stroked line at least 32 px tall spans the center of the frame and reaches `x <= 24` or `x >= width - 25`. A wildly asymmetric one-sided join, such as a centered word more than 120 px inside the opposite edge, is treated as comic art and does not fail. When `--ass` is passed with `--video`, the 90 px margin gate uses the libass blank-canvas bounds instead of comic-frame pixels.

`--json` prints a structured PASS/FAIL report. Without `--json` the same result is a human-readable report.
