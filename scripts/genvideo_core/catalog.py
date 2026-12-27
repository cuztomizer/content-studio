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
    aspect_ratios: tuple
    status: str
    source: str


@dataclass(frozen=True)
class ClipModel:
    name: str
    api_model: str
    prices: dict  # mode -> {duration seconds (str) -> USD}
    end_frame_modes: tuple
    takes_cfg_scale: bool
    status: str
    source: str
    notes: str = ""

    def durations(self, mode: str) -> list:
        return sorted(int(d) for d in self.prices.get(mode, {}))

    def price(self, mode: str, duration: int) -> float:
        return float(self.prices[mode][str(duration)])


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
    default_clip_mode: str = "std"
    default_clip_duration: int = 5
    kling_image_max_bytes: int = 10 * 1024 * 1024
    kling_prompt_max_chars: int = 2500
    sources: dict = field(default_factory=dict)
    caveats: tuple = ()


def load_catalog(path: Path = CATALOG_PATH) -> Catalog:
    raw: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    stills = {
        name: StillModel(
            name=name,
            api_model=m["api_model"],
            size_usd={k: float(v) for k, v in m["size_usd"].items()},
            default_size=m["default_size"],
            sends_size=bool(m.get("sends_size", False)),
            max_inputs=int(m["max_inputs"]),
            input_image_usd=float(m.get("input_image_usd", 0.0)),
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
            prices={mode: {str(d): float(p) for d, p in per.items()} for mode, per in m["prices"].items()},
            end_frame_modes=tuple(m.get("end_frame_modes", [])),
            takes_cfg_scale=bool(m.get("takes_cfg_scale", False)),
            status=m.get("status", ""),
            source=m.get("source", ""),
            notes=m.get("notes", ""),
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
        default_clip_mode=defaults.get("clip_mode", "std"),
        default_clip_duration=int(defaults.get("clip_duration", 5)),
        kling_image_max_bytes=int(raw.get("kling_image_max_bytes", 10 * 1024 * 1024)),
        kling_prompt_max_chars=int(raw.get("kling_prompt_max_chars", 2500)),
        sources=raw.get("sources", {}),
        caveats=tuple(raw.get("caveats", [])),
    )
