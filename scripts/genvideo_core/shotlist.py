"""Load and check a genvideo shot list (schemas/genvideo_shotlist.schema.json).

A shot list names a video, its look and aspect ratio, optional references (frames,
character sheets, sets) and the shots. Each shot has a still and an optional clip.
A still is one of:
  {"prompt": ..., "refs": [...]}          made new by Nano Banana
  {"edit": "<id>", "prompt": ..., ...}    an edit of another still by Nano Banana
  {"file": "frame.png"}                   an image you supply (read from the inputs folder)
  {"use": "<id>"}                         the same still as another shot (free)
A clip is Kling image-to-video from that still, optionally ending on another still.

Supplied files are read from the inputs folder (--inputs, default: the shot list's
folder), so film frames and other media never need to be in the repo. A missing
file is a warning for check and estimate, and an error only when a run needs it.

All errors are collected, so one check lists every problem at once.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .catalog import Catalog

SCHEMA_VERSION = "genvideo/1"
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,39}$")
IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".webp")
MAX_STILL_PROMPT = 8000
VOICE_RULE = "An original invented voice, not an imitation of any real actor or person."
# Asking for a real person's voice breaks the studio's voice rule.
_COPY_VOICE_RE = re.compile(r"(?i)\b(sounds? like|voice of|impersonat\w*|imitat\w*|impression of|soundalike)\b")


class ShotListError(ValueError):
    def __init__(self, errors: list):
        self.errors = errors
        super().__init__("\n".join(errors))


@dataclass
class StillSpec:
    kind: str  # "generate" | "edit" | "file" | "use"
    prompt: str = ""  # the full prompt sent (look + shot prompt)
    refs: list = field(default_factory=list)  # ids of references or shots used as extra images
    source: str = ""  # for "edit": the still edited; for "use": the still reused
    file: Path | None = None  # for "file": the supplied image
    file_name: str = ""  # as written in the shot list
    model: str = ""
    size: str = ""


@dataclass
class ClipSpec:
    prompt: str  # the full prompt sent: motion, avoid sentence, voice sentence
    model: str
    resolution: str
    duration: int
    audio: bool = False
    end_frame: str = ""  # id whose still is the last frame


@dataclass
class Node:
    id: str
    role: str  # "reference" | "shot"
    still: StillSpec
    clip: ClipSpec | None = None
    beat_ids: list = field(default_factory=list)
    note: str = ""

    def inputs(self) -> list:
        """Ids whose stills must exist before this still can be made, in send order."""
        if self.still.kind == "edit":
            return [self.still.source] + [r for r in self.still.refs if r != self.still.source]
        if self.still.kind == "generate":
            return list(self.still.refs)
        if self.still.kind == "use":
            return [self.still.source]
        return []


@dataclass
class ShotList:
    path: Path
    video_id: str
    title: str
    channel: str
    aspect_ratio: str
    look: str
    nodes: dict  # id -> Node, in a safe build order (inputs first)
    shot_order: list  # shot ids in the order written
    inputs_dir: Path = Path(".")
    missing_files: list = field(default_factory=list)  # (node id, file name) not found yet

    def node(self, node_id: str) -> Node:
        return self.nodes[node_id]


def load_shotlist(path: Path, catalog: Catalog, inputs_dir: Path | None = None) -> ShotList:
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ShotListError([f"{path}: file not found"]) from None
    except ValueError as exc:
        raise ShotListError([f"{path}: not valid JSON ({exc})"]) from None
    return parse_shotlist(raw, Path(path), catalog, inputs_dir)


def parse_shotlist(raw: Any, path: Path, catalog: Catalog, inputs_dir: Path | None = None) -> ShotList:
    errors: list = []
    missing: list = []
    inputs = Path(inputs_dir).expanduser() if inputs_dir else Path(path).parent
    if not isinstance(raw, dict):
        raise ShotListError(["the shot list must be a JSON object"])

    def need_str(obj: dict, key: str, where: str, required: bool = True) -> str:
        value = obj.get(key)
        if value is None:
            if required:
                errors.append(f"{where}.{key}: required")
            return ""
        if not isinstance(value, str) or (required and not value.strip()):
            errors.append(f"{where}.{key}: must be a non-empty string")
            return ""
        return value.strip()

    known_top = {"schema_version", "video_id", "title", "channel", "aspect_ratio", "look",
                 "defaults", "references", "shots", "notes"}
    for key in raw:
        if key not in known_top:
            errors.append(f"{key}: unknown field (allowed: {', '.join(sorted(known_top))})")

    if raw.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version: must be \"{SCHEMA_VERSION}\"")
    video_id = need_str(raw, "video_id", "$")
    if video_id and not ID_RE.match(video_id):
        errors.append("video_id: use 1-40 lowercase letters, digits, '-' or '_' (it names the output folder)")
    title = need_str(raw, "title", "$", required=False)
    channel = need_str(raw, "channel", "$", required=False)
    look = need_str(raw, "look", "$", required=False)
    aspect = need_str(raw, "aspect_ratio", "$")

    defaults = raw.get("defaults") or {}
    if not isinstance(defaults, dict):
        errors.append("defaults: must be an object")
        defaults = {}
    d_still = defaults.get("still") or {}
    d_clip = defaults.get("clip") or {}
    if not isinstance(d_still, dict) or not isinstance(d_clip, dict):
        errors.append("defaults.still and defaults.clip must be objects")
        d_still, d_clip = {}, {}

    references = raw.get("references") or {}
    shots = raw.get("shots")
    if not isinstance(references, dict):
        errors.append("references: must be an object of id -> reference")
        references = {}
    if not isinstance(shots, list) or not shots:
        errors.append("shots: must be a non-empty list")
        shots = []

    nodes: dict = {}
    shot_order: list = []

    def parse_still(obj: Any, where: str, node_id: str, is_shot: bool) -> StillSpec | None:
        if not isinstance(obj, dict):
            errors.append(f"{where}: must be an object")
            return None
        allowed = {"prompt", "refs", "edit", "file", "use", "model", "size", "use_look"}
        for key in obj:
            if key not in allowed:
                errors.append(f"{where}.{key}: unknown field (allowed: {', '.join(sorted(allowed))})")
        kinds = [k for k in ("edit", "file", "use") if k in obj]
        if len(kinds) > 1:
            errors.append(f"{where}: give only one of edit, file or use")
            return None
        if kinds and kinds[0] in ("file", "use") and ({"prompt", "refs", "model", "size"} & set(obj)):
            errors.append(f"{where}: a '{kinds[0]}' still takes no prompt, refs, model or size")
        if not is_shot and kinds and kinds[0] in ("edit", "use"):
            errors.append(f"{where}.{kinds[0]}: references cannot be edits or copies; give a prompt or a file")
            return None
        if "use" in obj:
            source = obj.get("use")
            if not isinstance(source, str) or not source:
                errors.append(f"{where}.use: must be the id of another shot or reference")
                return None
            return StillSpec(kind="use", source=source)
        if "file" in obj:
            rel = obj.get("file")
            if not isinstance(rel, str) or not rel.strip():
                errors.append(f"{where}.file: must be a file name in the inputs folder")
                return None
            p = Path(rel)
            if p.is_absolute() or ".." in p.parts:
                errors.append(f"{where}.file: use a path inside the inputs folder (no '..', not absolute)")
                return None
            if p.suffix.lower() not in IMAGE_SUFFIXES:
                errors.append(f"{where}.file: must be one of {', '.join(IMAGE_SUFFIXES)}")
            full = inputs / p
            if not full.is_file():
                missing.append((node_id, rel))
            return StillSpec(kind="file", file=full, file_name=rel)
        prompt = obj.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append(f"{where}.prompt: required unless the still is a 'file' or 'use'")
            prompt = ""
        refs = obj.get("refs", [])
        if not isinstance(refs, list) or not all(isinstance(r, str) for r in refs):
            errors.append(f"{where}.refs: must be a list of reference or shot ids")
            refs = []
        if len(set(refs)) != len(refs):
            errors.append(f"{where}.refs: lists an id twice")
        use_look = obj.get("use_look", True)
        if not isinstance(use_look, bool):
            errors.append(f"{where}.use_look: must be true or false")
            use_look = True
        model = obj.get("model") or d_still.get("model") or catalog.default_still_model
        spec_model = catalog.still_models.get(model)
        if spec_model is None:
            errors.append(f"{where}.model: '{model}' is not in the catalog ({', '.join(catalog.still_models)})")
        size = obj.get("size") or d_still.get("size") or (spec_model.default_size if spec_model else "")
        if spec_model and size not in spec_model.size_usd:
            errors.append(f"{where}.size: '{size}' is not offered by {model} ({', '.join(spec_model.size_usd)})")
        full_prompt = prompt.strip()
        if use_look and look and full_prompt:
            full_prompt = f"{look.strip()} {full_prompt}"
        if len(full_prompt) > MAX_STILL_PROMPT:
            errors.append(f"{where}.prompt: longer than {MAX_STILL_PROMPT} characters with the look added")
        source = ""
        if "edit" in obj:
            source = obj.get("edit")
            if not isinstance(source, str) or not source:
                errors.append(f"{where}.edit: must be the id of another shot or a reference")
                source = ""
        return StillSpec(kind="edit" if "edit" in obj else "generate", prompt=full_prompt, refs=list(refs),
                         source=source, model=model, size=size)

    def parse_clip(obj: Any, where: str) -> ClipSpec | None:
        if obj is None:
            return None
        if not isinstance(obj, dict):
            errors.append(f"{where}: must be an object or null")
            return None
        allowed = {"prompt", "avoid", "voice", "audio", "model", "resolution", "duration", "end_frame"}
        for key in obj:
            if key not in allowed:
                errors.append(f"{where}.{key}: unknown field (allowed: {', '.join(sorted(allowed))})")
        prompt = obj.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            errors.append(f"{where}.prompt: describe the motion (required)")
            prompt = ""
        avoid = obj.get("avoid", d_clip.get("avoid", ""))
        if not isinstance(avoid, str):
            errors.append(f"{where}.avoid: must be a string")
            avoid = ""
        audio = obj.get("audio", d_clip.get("audio", False))
        if not isinstance(audio, bool):
            errors.append(f"{where}.audio: must be true or false")
            audio = False
        voice = obj.get("voice", "")
        if not isinstance(voice, str):
            errors.append(f"{where}.voice: must be a string")
            voice = ""
        if audio and not voice.strip():
            errors.append(f"{where}.voice: required when audio is on; describe an invented voice "
                          "(for example: deep, slow, cold)")
        if voice.strip() and not audio:
            errors.append(f"{where}.voice: only used when audio is on")
        if _COPY_VOICE_RE.search(voice) or _COPY_VOICE_RE.search(prompt or ""):
            errors.append(f"{where}: describe an invented voice; never ask for a real person's voice "
                          "('sounds like', 'voice of', 'impersonate', 'imitate')")
        full = prompt.strip()
        if avoid.strip() and full:
            full = f"{full} Avoid: {avoid.strip().rstrip('.')}."
        if audio and voice.strip() and full:
            full = f"{full} Voice: {voice.strip().rstrip('.')}. {VOICE_RULE}"
        model = obj.get("model") or d_clip.get("model") or catalog.default_clip_model
        resolution = obj.get("resolution") or d_clip.get("resolution") or catalog.default_clip_resolution
        duration = obj.get("duration", d_clip.get("duration", catalog.default_clip_duration))
        end_frame = obj.get("end_frame", "")
        if end_frame and not isinstance(end_frame, str):
            errors.append(f"{where}.end_frame: must be a shot or reference id")
            end_frame = ""
        cm = catalog.clip_models.get(model)
        if cm is None:
            errors.append(f"{where}.model: '{model}' is not in the catalog ({', '.join(catalog.clip_models)})")
        else:
            if resolution not in cm.per_second_usd:
                errors.append(f"{where}.resolution: '{resolution}' is not offered by {model} "
                              f"({', '.join(cm.per_second_usd)})")
            elif audio and resolution not in cm.audio_per_second_usd:
                where_ok = ", ".join(cm.audio_per_second_usd) or "no resolution"
                errors.append(f"{where}.audio: {model} makes audio only at {where_ok}")
            if not isinstance(duration, int) or isinstance(duration, bool) or duration not in cm.durations:
                allowed_d = ", ".join(str(d) for d in cm.durations)
                errors.append(f"{where}.duration: {duration!r} seconds is not offered by {model} ({allowed_d})")
            if len(full) > cm.prompt_max_chars:
                errors.append(f"{where}.prompt: {len(full)} characters with 'avoid' and 'voice' added; "
                              f"{model} takes at most {cm.prompt_max_chars}")
            if end_frame and resolution not in cm.last_frame_resolutions:
                where_ok = ", ".join(cm.last_frame_resolutions) or "no resolution"
                errors.append(f"{where}.end_frame: {model} takes an end frame only at {where_ok}")
            if end_frame and audio and cm.audio_blocks_last_frame:
                errors.append(f"{where}.end_frame: {model} cannot use an end frame with audio on")
        return ClipSpec(
            prompt=full,
            model=model,
            resolution=resolution,
            duration=duration if isinstance(duration, int) and not isinstance(duration, bool) else 0,
            audio=audio,
            end_frame=end_frame or "",
        )

    for ref_id, ref in references.items():
        where = f"references.{ref_id}"
        if not ID_RE.match(ref_id):
            errors.append(f"{where}: id must be 1-40 lowercase letters, digits, '-' or '_'")
        if not isinstance(ref, dict):
            errors.append(f"{where}: must be an object")
            continue
        note = ref.get("note", "")
        still_obj = {k: v for k, v in ref.items() if k != "note"}
        still = parse_still(still_obj, where, ref_id, is_shot=False)
        if still is not None:
            nodes[ref_id] = Node(id=ref_id, role="reference", still=still, note=note if isinstance(note, str) else "")

    for i, shot in enumerate(shots):
        where = f"shots[{i}]"
        if not isinstance(shot, dict):
            errors.append(f"{where}: must be an object")
            continue
        allowed = {"id", "still", "clip", "beat_ids", "note"}
        for key in shot:
            if key not in allowed:
                errors.append(f"{where}.{key}: unknown field (allowed: {', '.join(sorted(allowed))})")
        shot_id = shot.get("id")
        if not isinstance(shot_id, str) or not ID_RE.match(shot_id):
            errors.append(f"{where}.id: 1-40 lowercase letters, digits, '-' or '_'")
            continue
        where = f"shots[{i}] ({shot_id})"
        if shot_id in nodes:
            errors.append(f"{where}.id: '{shot_id}' is already used by another shot or reference")
            continue
        beat_ids = shot.get("beat_ids", [])
        if not isinstance(beat_ids, list) or not all(isinstance(b, str) for b in beat_ids):
            errors.append(f"{where}.beat_ids: must be a list of beats.json beat ids")
            beat_ids = []
        if "still" not in shot:
            errors.append(f"{where}.still: required")
            continue
        still = parse_still(shot["still"], f"{where}.still", shot_id, is_shot=True)
        clip = parse_clip(shot.get("clip"), f"{where}.clip")
        if still is None:
            continue
        note = shot.get("note", "")
        nodes[shot_id] = Node(id=shot_id, role="shot", still=still, clip=clip, beat_ids=beat_ids,
                              note=note if isinstance(note, str) else "")
        shot_order.append(shot_id)

    # Cross-references: every id used must exist; model input limits; aspect ratio.
    for node in nodes.values():
        where = f"{node.role} {node.id}"
        for dep in node.inputs():
            if dep and dep not in nodes:
                errors.append(f"{where}: uses '{dep}', which is not a shot or reference id")
            if dep == node.id:
                errors.append(f"{where}: cannot use its own still as an input")
        spec = catalog.still_models.get(node.still.model) if node.still.kind in ("generate", "edit") else None
        if spec is not None:
            if len(node.inputs()) > spec.max_inputs:
                errors.append(f"{where}: sends {len(node.inputs())} images; {spec.name} takes at most {spec.max_inputs}")
            if aspect and aspect not in spec.aspect_ratios:
                errors.append(f"aspect_ratio: '{aspect}' is not offered by {spec.name} ({', '.join(spec.aspect_ratios)})")
        if node.clip and node.clip.end_frame:
            if node.clip.end_frame not in nodes:
                errors.append(f"{where}.clip.end_frame: '{node.clip.end_frame}' is not a shot or reference id")
            elif node.clip.end_frame == node.id:
                errors.append(f"{where}.clip.end_frame: the end frame must be a different still")

    if aspect and any(n.clip for n in nodes.values()):
        try:
            w, h = (float(x) for x in aspect.split(":"))
            if not 1 / 2.5 <= w / h <= 2.5:
                errors.append(f"aspect_ratio: Kling takes images from 1:2.5 to 2.5:1, not {aspect}")
        except ValueError:
            errors.append(f"aspect_ratio: '{aspect}' is not of the form W:H")

    order = _build_order(nodes, errors)
    if errors:
        raise ShotListError(_dedupe(errors))
    ordered = {node_id: nodes[node_id] for node_id in order}
    return ShotList(
        path=Path(path),
        video_id=video_id,
        title=title,
        channel=channel,
        aspect_ratio=aspect,
        look=look,
        nodes=ordered,
        shot_order=shot_order,
        inputs_dir=inputs,
        missing_files=missing,
    )


def _build_order(nodes: dict, errors: list) -> list:
    """Inputs before the stills that use them; references first, then shots as written."""
    order: list = []
    state: dict = {}  # id -> "visiting" | "done"

    def visit(node_id: str, chain: list) -> None:
        if node_id not in nodes:
            return
        if state.get(node_id) == "done":
            return
        if state.get(node_id) == "visiting":
            cycle = " -> ".join(chain[chain.index(node_id):] + [node_id])
            errors.append(f"stills depend on each other in a loop: {cycle}")
            return
        state[node_id] = "visiting"
        for dep in nodes[node_id].inputs():
            visit(dep, chain + [node_id])
        state[node_id] = "done"
        order.append(node_id)

    for node_id, node in nodes.items():
        if node.role == "reference":
            visit(node_id, [])
    for node_id, node in nodes.items():
        if node.role == "shot":
            visit(node_id, [])
    return order


def _dedupe(errors: list) -> list:
    seen, out = set(), []
    for e in errors:
        if e not in seen:
            seen.add(e)
            out.append(e)
    return out
