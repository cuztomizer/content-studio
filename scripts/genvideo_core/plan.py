"""Decide what each shot needs (make, reuse, resume) and what it will cost.

The same decision functions run twice: once up front for the estimate, and again
during the run as each still is made, so the run never makes more than the
estimate showed.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .catalog import Catalog
from .shotlist import Node, ShotList
from .store import VideoFolder, fingerprint, sha256_file

MAKE = "make"
SAVED = "saved"  # made earlier with the same inputs; reused, no cost
SUPPLIED = "supplied"  # an image file you gave; copied, no cost
RESUME = "resume"  # a Kling task already paid for; only polled and downloaded
NOT_SELECTED = "not selected"


@dataclass
class Item:
    node_id: str
    role: str
    step: str  # "still" | "clip"
    model: str
    detail: str
    status: str
    usd: float = 0.0
    fp: str = ""
    task_id: str = ""


@dataclass
class Plan:
    items: list = field(default_factory=list)
    still_selected: set = field(default_factory=set)
    clip_selected: set = field(default_factory=set)

    def to_make(self, step: str | None = None) -> list:
        return [i for i in self.items if i.status == MAKE and (step is None or i.step == step)]

    def total_usd(self) -> float:
        return round(sum(i.usd for i in self.items if i.status == MAKE), 4)

    def resumes(self) -> list:
        return [i for i in self.items if i.status == RESUME]


def still_fingerprint(node: Node, catalog: Catalog, aspect_ratio: str, input_hashes: list) -> str:
    spec = node.still
    if spec.kind == "file":
        return fingerprint({"kind": "file", "sha256": input_hashes[0] if input_hashes else ""})
    model = catalog.still_models[spec.model]
    return fingerprint({
        "kind": spec.kind,
        "api_model": model.api_model,
        "size": spec.size if model.sends_size else "",
        "aspect_ratio": aspect_ratio,
        "prompt": spec.prompt,
        "inputs": input_hashes,
    })


def clip_fingerprint(node: Node, catalog: Catalog, start_sha: str, end_sha: str) -> str:
    clip = node.clip
    model = catalog.clip_models[clip.model]
    return fingerprint({
        "api_model": model.api_model,
        "mode": clip.mode,
        "duration": clip.duration,
        "prompt": clip.prompt,
        "negative_prompt": clip.negative_prompt,
        "cfg_scale": clip.cfg_scale,
        "start": start_sha,
        "end": end_sha,
    })


def still_cost(node: Node, catalog: Catalog) -> float:
    if node.still.kind == "file":
        return 0.0
    model = catalog.still_models[node.still.model]
    return round(model.size_usd[node.still.size] + model.input_image_usd * len(node.inputs()), 4)


def clip_cost(node: Node, catalog: Catalog) -> float:
    return catalog.clip_models[node.clip.model].price(node.clip.mode, node.clip.duration)


def still_detail(node: Node) -> str:
    if node.still.kind == "file":
        return f"your file {node.still.file.name}"
    n = len(node.inputs())
    what = "edit of " + node.still.edit_of if node.still.kind == "edit" else "new"
    extra = f", {n} image{'s' if n != 1 else ''} in" if n else ""
    return f"{what}, {node.still.size}{extra}"


def decide_still(node: Node, sl: ShotList, catalog: Catalog, folder: VideoFolder, known: dict) -> Item:
    """known: id -> sha256 of that still's bytes when certain, else None."""
    model = node.still.model if node.still.kind != "file" else "-"
    item = Item(node.id, node.role, "still", model, still_detail(node), MAKE, still_cost(node, catalog))
    if node.still.kind == "file":
        sha = sha256_file(node.still.file)
        item.status, item.usd = SUPPLIED, 0.0
        item.fp = still_fingerprint(node, catalog, sl.aspect_ratio, [sha])
        known[node.id] = sha
        return item
    inputs = node.inputs()
    if all(known.get(i) for i in inputs):
        item.fp = still_fingerprint(node, catalog, sl.aspect_ratio, [known[i] for i in inputs])
        existing = folder.still_file(node.role, node.id)
        note = folder.read_json(folder.still_note(node.role, node.id))
        if existing is not None and folder.usable(note, item.fp):
            item.status, item.usd = SAVED, 0.0
            known[node.id] = sha256_file(existing)
            return item
    known[node.id] = None
    return item


def decide_clip(node: Node, catalog: Catalog, folder: VideoFolder, known: dict) -> Item:
    clip = node.clip
    detail = f"{clip.mode}, {clip.duration} s" + (f", ends on {clip.end_frame}" if clip.end_frame else "")
    item = Item(node.id, node.role, "clip", clip.model, detail, MAKE, clip_cost(node, catalog))
    start = known.get(node.id)
    end = known.get(clip.end_frame) if clip.end_frame else ""
    if not start or end is None:
        return item  # its still (or end frame) is about to change, so the clip must be remade
    item.fp = clip_fingerprint(node, catalog, start, end)
    note = folder.read_json(folder.clip_note(node.id))
    if folder.clip_file(node.id).is_file() and folder.usable(note, item.fp):
        item.status, item.usd = SAVED, 0.0
        return item
    task = folder.read_json(folder.task_file(node.id))
    if task and task.get("task_id") and folder.usable(task, item.fp):
        item.status, item.usd, item.task_id = RESUME, 0.0, str(task["task_id"])
    return item


def select(sl: ShotList, only: list | None, stills_only: bool) -> tuple:
    """Which stills and clips this run covers. --only pulls in every still those shots need."""
    shot_ids = set(sl.shot_order)
    if only:
        unknown = [i for i in only if i not in sl.nodes]
        if unknown:
            raise ValueError(f"--only names unknown ids: {', '.join(unknown)}")
        wanted = set(only)
    else:
        wanted = set(sl.nodes)
    clip_ids = set() if stills_only else {
        i for i in wanted if i in shot_ids and sl.nodes[i].clip is not None
    }
    still_ids: set = set()

    def pull(node_id: str) -> None:
        if node_id in still_ids:
            return
        still_ids.add(node_id)
        for dep in sl.nodes[node_id].inputs():
            pull(dep)

    for node_id in wanted:
        pull(node_id)
    for node_id in clip_ids:
        end = sl.nodes[node_id].clip.end_frame
        if end:
            pull(end)
    return still_ids, clip_ids


def build_plan(sl: ShotList, catalog: Catalog, folder: VideoFolder,
               only: list | None = None, stills_only: bool = False) -> Plan:
    still_ids, clip_ids = select(sl, only, stills_only)
    plan = Plan(still_selected=still_ids, clip_selected=clip_ids)
    known: dict = {}
    for node in sl.nodes.values():
        if node.id in still_ids:
            plan.items.append(decide_still(node, sl, catalog, folder, known))
    for node_id in sl.shot_order:
        if node_id in clip_ids:
            plan.items.append(decide_clip(sl.nodes[node_id], catalog, folder, known))
    return plan


def render_estimate(sl: ShotList, catalog: Catalog, plan: Plan, folder: VideoFolder, live: bool) -> str:
    lines = []
    head = "LIVE RUN" if live else "FAKE RUN (no network, no keys, $0 spent)"
    lines.append(f"{head}: {sl.video_id}, {sl.aspect_ratio}, into {folder.dir}")
    lines.append(f"List prices checked {catalog.checked}, in {catalog.currency}.")
    lines.append("")
    lines.append(f"  {'id':<14} {'step':<5} {'model':<18} {'detail':<34} {'status':<9} {'USD':>7}")
    for i in plan.items:
        usd = f"{i.usd:.3f}" if i.status == MAKE else "-"
        lines.append(f"  {i.node_id:<14} {i.step:<5} {i.model:<18} {i.detail[:34]:<34} {i.status:<9} {usd:>7}")
    stills = plan.to_make("still")
    clips = plan.to_make("clip")
    s_usd = sum(i.usd for i in stills)
    c_usd = sum(i.usd for i in clips)
    reused = sum(1 for i in plan.items if i.status in (SAVED, SUPPLIED))
    lines.append("")
    lines.append(
        f"To make: {len(stills)} still{'s' if len(stills) != 1 else ''} (${s_usd:.2f}) + "
        f"{len(clips)} clip{'s' if len(clips) != 1 else ''} (${c_usd:.2f}) = ${plan.total_usd():.2f}"
        + (f"; reused or supplied: {reused}" if reused else "")
        + (f"; Kling tasks already paid, to collect: {len(plan.resumes())}" if plan.resumes() else "")
    )
    for caveat in catalog.caveats:
        lines.append(f"Note: {caveat}")
    if not live:
        lines.append(f"A live run of this list would cost about ${plan.total_usd():.2f}. This fake run costs $0.")
    return "\n".join(lines)
