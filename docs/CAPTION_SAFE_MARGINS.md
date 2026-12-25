# Shorts caption safe margins

Hard studio rule: burned-in Shorts captions stay inside the **10% left/right safe zone**. A 1080×1920 frame keeps caption ink in **x = 108..972**. Text that kisses either side edge, like an unwrapped `EMPEROR DOOM'S BEYONDER` line, fails QA and does not ship.

## Safe zone

| Frame | Left margin | Right margin | Max caption line width |
|---|---|---|---|
| 1080×1920 | 108 px (10%) | 108 px (10%) | **864 px** |
| other width `W` | `ceil(0.10 × W)` | same | `W − 2 × margin` |

ASS styles must also declare `MarginL >= 108` and `MarginR >= 108` when `PlayResX` is 1080. Shorts captions use at most **2 lines**.

The post-render frame gate is stricter at the edges: caption-colored pixels in the outer 6% strips, or connected caption components that enter the outer 8% or the frame border (`x <= 4` / `x >= width − 5`), fail the clip.

## Fit lines while rendering

Call `fit_caption_lines()` before drawing or writing ASS/SRT. It measures the real glyph width (Pillow when installed, otherwise TrueType advances) including stroke, wraps to at most two balanced lines, and shrinks the font until every line is `<= 864 px`.

```python
from scripts.caption_qa import fit_caption_lines

lines, font_size = fit_caption_lines(
    "EMPEROR DOOM'S BEYONDER",
    font_path="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    max_font_size=76,
    min_font_size=36,
    max_width_px=864,
    max_lines=2,
    stroke_width=6,
)
# Draw `lines` centered, with at least 108 px of empty frame on both sides.
```

If a single unbreakable token is still wider than 864 px at `min_font_size`, the helper raises `ValueError`. Rewrite the caption; do not render it.

## Mandatory pre-review / pre-publish gate

Run the CLI on the sidecar captions **and** the finished MP4 before review or publish. Exit code `1` is a hard fail.

```bash
python3 scripts/caption_qa.py \
  --ass captions.ass \
  --video final.mp4 \
  --width 1080 \
  --font /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf \
  --font-size 76

python3 scripts/caption_qa.py --srt captions.srt --width 1080 --font-size 76
python3 scripts/caption_qa.py --captions-json captions.json --width 1080
python3 scripts/caption_qa.py --video final.mp4 --sample-fps 2 --band-y 0.50:0.86 --json
```

The pre-render check parses every cue, strips ASS `{...}` override tags, splits on `\N` / `\n`, and reports the offending timestamp, line text, measured pixel width, and max allowed width. The video check samples frames (default 2 fps), inspects the lower-mid caption band (`y = 0.50..0.86`), and fails if yellow or white caption pixels touch the side edges.

`--json` prints a structured PASS/FAIL report. Without `--json` the same result is a human-readable report.
