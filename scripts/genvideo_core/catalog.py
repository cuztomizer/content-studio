"""The model catalog: which Nano Banana and Kling models the tool knows, and their list prices.

The data lives in catalog.json next to this file, with the page each price came from
and the date it was checked. Update that file when Google or Kling change prices.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

CATALOG_PATH = Path(__file__).with_name("catalog.json")


@dataclass(frozen=True)
class StillModel:
    name: str
    api_model: str
    size_usd: dict  # size label -> USD per output image
    default_size: str
    sends_size: bool  # whether the API takes imageConfig.imageSize
    max_inputs: int
    input_image_usd: float
    thinking_allowance_usd: float  # assumed; thinking tokens are billed on top of the image
    aspect_ratios: tuple
    status: str
    source: str


@dataclass(frozen=True)
class ClipModel:
    name: str
    api_model: str  # the path segment in POST /image-to-video/<api_model>
    per_second_usd: dict  # resolution -> USD per second of video
    durations: tuple
    last_frame_resolutions: tuple
    settings: dict  # fixed settings sent with every request (e.g. multi_shot off)
    audio_per_second_usd: dict  # resolution -> USD per second with native audio; empty = no audio option
    audio_blocks_last_frame: bool
    image_max_bytes: int
    prompt_max_chars: int
    package: str
    status: str
    source: str

    def price(self, resolution: str, duration: int, audio: bool = False) -> float:
        rate = self.audio_per_second_usd[resolution] if audio else self.per_second_usd[resolution]
        return round(rate * duration, 4)


@dataclass(frozen=True)
class Catalog:
    checked: str
    currency: str
    gemini_base_url: str
    kling_base_url: str
    still_models: dict = field(default_factory=dict)
    clip_models: dict = field(default_factory=dict)
    default_still_model: str = ""
    default_clip_model: str = ""
    default_clip_resolution: str = "720p"
    default_clip_duration: int = 5
    sources: dict = field(default_factory=dict)
    caveats: tuple = ()


def load_catalog(path: Path = CATALOG_PATH) -> Catalog:
    raw: dict[str, Any] = json.loads(Path(path).read_text(encoding="utf-8"))
    stills = {
        name: StillModel(
            name=name,
            api_model=m["api_model"],
            size_usd={k: float(v) for k, v in m["size_usd"].items()},
            default_size=m["default_size"],
            sends_size=bool(m.get("sends_size", False)),
            max_inputs=int(m["max_inputs"]),
            input_image_usd=float(m.get("input_image_usd", 0.0)),
            thinking_allowance_usd=float(m.get("thinking_allowance_usd", 0.0)),
            aspect_ratios=tuple(m["aspect_ratios"]),
            status=m.get("status", ""),
            source=m.get("source", ""),
        )
        for name, m in raw["still_models"].items()
    }
    clips = {
        name: ClipModel(
            name=name,
            api_model=m["api_model"],
            per_second_usd={k: float(v) for k, v in m["per_second_usd"].items()},
            durations=tuple(int(d) for d in m["durations"]),
            last_frame_resolutions=tuple(m.get("last_frame_resolutions", [])),
            settings=dict(m.get("settings", {})),
            audio_per_second_usd={k: float(v) for k, v in m.get("audio_per_second_usd", {}).items()},
            audio_blocks_last_frame=bool(m.get("audio_blocks_last_frame", False)),
            image_max_bytes=int(float(m.get("image_max_mb", 10)) * 1024 * 1024),
            prompt_max_chars=int(m.get("prompt_max_chars", 2500)),
            package=m.get("package", ""),
            status=m.get("status", ""),
            source=m.get("source", ""),
        )
        for name, m in raw["clip_models"].items()
    }
    defaults = raw.get("defaults", {})
    return Catalog(
        checked=raw["checked"],
        currency=raw.get("currency", "USD"),
        gemini_base_url=raw["gemini_base_url"].rstrip("/"),
        kling_base_url=raw["kling_base_url"].rstrip("/"),
        still_models=stills,
        clip_models=clips,
        default_still_model=defaults.get("still_model", next(iter(stills))),
        default_clip_model=defaults.get("clip_model", next(iter(clips))),
        default_clip_resolution=defaults.get("clip_resolution", "720p"),
        default_clip_duration=int(defaults.get("clip_duration", 5)),
        sources=raw.get("sources", {}),
        caveats=tuple(raw.get("caveats", [])),
    )
