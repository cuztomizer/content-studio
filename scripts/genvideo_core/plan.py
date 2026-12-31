"""Decide what each still and clip needs (make, reuse, wait) and what it will cost.

The same decision functions run twice: once up front for the estimate, and again
during the run as each still is made, so a run never makes more than its estimate.

Live clips wait for still approval: a clip is made only when its start still (and
end frame) is recorded in approvals.json with the exact bytes Gabriel approved.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .catalog import Catalog
from .shotlist import Node, ShotList
from .store import MODE_LIVE, VideoFolder, fingerprint, sha256_file

MAKE = "make"
SAVED = "saved"  # made earlier with the same inputs; reused, no cost
SUPPLIED = "supplied"  # an image file you gave; copied, no cost
COPY = "copy"  # the same still as another shot; copied, no cost
RESUME = "resume"  # a Kling task already paid for; only checked and downloaded
WAIT_FILE = "no file"  # a supplied image is not in the inputs folder yet
WAIT_APPROVAL = "approve"  # a clip waiting for its still(s) to be approved
FREE = (SAVED, SUPPLIED, COPY, RESUME)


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
    old_task: str = ""  # a paid Kling task for an earlier version of this clip, not collected


@dataclass
class Plan:
    items: list = field(default_factory=list)
    still_selected: set = field(default_factory=set)
    clip_selected: set = field(default_factory=set)

    def to_make(self, step: str | None = None) -> list:
        return [i for i in self.items if i.status == MAKE and (step is None or i.step == step)]

    def total_usd(self) -> float:
        """What this run may spend now."""
        return round(sum(i.usd for i in self.items if i.status == MAKE), 4)

    def after_approval_usd(self) -> float:
        """Clips held until their stills are approved."""
        return round(sum(i.usd for i in self.items if i.status == WAIT_APPROVAL), 4)

    def waiting(self, status: str) -> list:
        return [i for i in self.items if i.status == status]

    def resumes(self) -> list:
        return self.waiting(RESUME)


def cents_up(usd: float) -> float:
    """Round up to the next cent, so an approval of the shown total always covers the run."""
    return math.ceil(round(usd * 100, 6)) / 100


def still_fingerprint(node: Node, catalog: Catalog, aspect_ratio: str, input_hashes: list) -> str:
    spec = node.still
    if spec.kind in ("file", "use"):
        return fingerprint({"kind": spec.kind, "sha256": input_hashes[0] if input_hashes else ""})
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
        "resolution": clip.resolution,
        "duration": clip.duration,
        "audio": clip.audio,
        "settings": model.settings,
        "prompt": clip.prompt,
        "start": start_sha,
        "end": end_sha,
    })


def still_cost(node: Node, catalog: Catalog) -> float:
    if node.still.kind not in ("generate", "edit"):
        return 0.0
    m = catalog.still_models[node.still.model]
    return round(m.size_usd[node.still.size] + m.input_image_usd * len(node.inputs()) + m.thinking_allowance_usd, 4)


def clip_cost(node: Node, catalog: Catalog) -> float:
    c = node.clip
    return catalog.clip_models[c.model].price(c.resolution, c.duration, c.audio)


def still_detail(node: Node) -> str:
    s = node.still
    if s.kind == "file":
        return f"your file {s.file_name}"
    if s.kind == "use":
        return f"same still as {s.source}"
    n = len(node.inputs())
    what = f"edit of {s.source}" if s.kind == "edit" else "new"
    extra = f", {n} image{'s' if n != 1 else ''} in" if n else ""
    return f"{what}, {s.size}{extra}"


def clip_detail(node: Node) -> str:
    c = node.clip
    parts = [c.resolution, f"{c.duration} s", "audio" if c.audio else "silent"]
    if c.end_frame:
        parts.append(f"ends on {c.end_frame}")
    return ", ".join(parts)


def decide_still(node: Node, sl: ShotList, catalog: Catalog, folder: VideoFolder, known: dict) -> Item:
    """known: id -> sha256 of that still's bytes when certain, else None."""
    model = node.still.model if node.still.kind in ("generate", "edit") else "-"
    item = Item(node.id, node.role, "still", model, still_detail(node), MAKE, still_cost(node, catalog))
    kind = node.still.kind
    if kind == "file":
        item.usd = 0.0
        if not node.still.file.is_file():
            item.status = WAIT_FILE
            known[node.id] = None
            return item
        sha = sha256_file(node.still.file)
        item.status = SUPPLIED
        item.fp = still_fingerprint(node, catalog, sl.aspect_ratio, [sha])
        known[node.id] = sha
        return item
    if kind == "use":
        item.usd, item.status = 0.0, COPY
        sha = known.get(node.still.source)
        item.fp = still_fingerprint(node, catalog, sl.aspect_ratio, [sha]) if sha else ""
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


def approved_hashes(approvals: dict) -> set:
    return {a.get("sha256") for a in approvals.values() if isinstance(a, dict) and a.get("sha256")}


def stills_approved(node: Node, folder: VideoFolder, known: dict, approvals: dict) -> bool:
    """Live runs: the clip's start still and end frame must be approved exactly as they are now.

    Approval is by image bytes, so a shot that reuses another shot's still ("use") is
    covered by that still's approval, and remaking a still voids its approval.
    """
    if folder.mode != MODE_LIVE:
        return True
    ok = approved_hashes(approvals)
    needed = [node.id] + ([node.clip.end_frame] if node.clip.end_frame else [])
    return all(known.get(still_id) and known[still_id] in ok for still_id in needed)


def decide_clip(node: Node, catalog: Catalog, folder: VideoFolder, known: dict, approvals: dict) -> Item:
    clip = node.clip
    item = Item(node.id, node.role, "clip", clip.model, clip_detail(node), MAKE, clip_cost(node, catalog))
    start = known.get(node.id)
    end = known.get(clip.end_frame) if clip.end_frame else ""
    task = folder.read_json(folder.task_file(node.id))
    task_ref = str((task or {}).get("task_id") or (task or {}).get("external_task_id") or "")
    if start and end is not None:
        item.fp = clip_fingerprint(node, catalog, start, end)
        note = folder.read_json(folder.clip_note(node.id))
        if folder.clip_file(node.id).is_file() and folder.usable(note, item.fp):
            item.status, item.usd = SAVED, 0.0
            return item
        # A task file is written before the create call. Without a task id, the answer
        # never came: the run looks the task up by our external id instead of paying again.
        if task_ref and folder.usable(task, item.fp):
            item.status, item.usd, item.task_id = RESUME, 0.0, str(task.get("task_id") or "")
            return item
    # A task for other inputs (the prompt, settings or still changed) was paid for and
    # is not collected; making the new clip keeps its record and collects it into old/.
    item.old_task = task_ref
    if not stills_approved(node, folder, known, approvals):
        item.status = WAIT_APPROVAL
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
    clip_ids = set() if stills_only else {i for i in wanted if i in shot_ids and sl.nodes[i].clip is not None}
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


def build_plan(sl: ShotList, catalog: Catalog, folder: VideoFolder, only: list | None = None,
               stills_only: bool = False) -> Plan:
    still_ids, clip_ids = select(sl, only, stills_only)
    plan = Plan(still_selected=still_ids, clip_selected=clip_ids)
    approvals = folder.approvals()
    known: dict = {}
    for node in sl.nodes.values():
        if node.id in still_ids:
            plan.items.append(decide_still(node, sl, catalog, folder, known))
    for node_id in sl.shot_order:
        if node_id in clip_ids:
            plan.items.append(decide_clip(sl.nodes[node_id], catalog, folder, known, approvals))
    return plan


def render_estimate(sl: ShotList, catalog: Catalog, plan: Plan, folder: VideoFolder) -> str:
    live = folder.mode == MODE_LIVE
    lines = []
    head = "LIVE" if live else "FAKE (no network, no keys, $0 spent)"
    lines.append(f"{head}: {sl.video_id}, {sl.aspect_ratio}, saving to {folder.dir}")
    lines.append(f"List prices checked {catalog.checked}, in {catalog.currency}.")
    lines.append("")
    wid = max([len("id")] + [len(i.node_id) for i in plan.items])
    wmod = max([len("model")] + [len(i.model) for i in plan.items])
    wdet = min(48, max([len("detail")] + [len(i.detail) for i in plan.items]))
    lines.append(f"  {'id':<{wid}} {'step':<5} {'model':<{wmod}} {'detail':<{wdet}} {'status':<8} {'USD':>7}")
    for i in plan.items:
        usd = f"{i.usd:.3f}" if i.status in (MAKE, WAIT_APPROVAL) else "-"
        lines.append(f"  {i.node_id:<{wid}} {i.step:<5} {i.model:<{wmod}} {i.detail[:wdet]:<{wdet}} "
                     f"{i.status:<8} {usd:>7}")
    stills = plan.to_make("still")
    clips = plan.to_make("clip")
    s_usd = sum(i.usd for i in stills)
    c_usd = sum(i.usd for i in clips)
    lines.append("")
    lines.append(f"This run: {len(stills)} still{'s' if len(stills) != 1 else ''} (${s_usd:.3f}) + "
                 f"{len(clips)} clip{'s' if len(clips) != 1 else ''} (${c_usd:.3f}) = "
                 f"${cents_up(plan.total_usd()):.2f}")
    held = plan.waiting(WAIT_APPROVAL)
    if held:
        lines.append(f"Held until the stills are approved: {len(held)} clip{'s' if len(held) != 1 else ''} "
                     f"(${cents_up(plan.after_approval_usd()):.2f}). Whole video: "
                     f"${cents_up(plan.total_usd() + plan.after_approval_usd()):.2f}.")
    free = sum(1 for i in plan.items if i.status in (SAVED, SUPPLIED, COPY))
    if free:
        lines.append(f"Reused, supplied or copied at no cost: {free}.")
    if plan.resumes():
        lines.append(f"Kling tasks already paid for, to collect: {len(plan.resumes())}.")
        unclear = [i.node_id for i in plan.resumes() if not i.task_id]
        if unclear:
            lines.append(f"  Kling gave no clear answer when these were created: {', '.join(unclear)}. "
                         "The run looks them up by their own id first; none is paid for again.")
    superseded = [i for i in plan.items if i.step == "clip" and i.old_task]
    if superseded:
        lines.append("Paid for, not collected, made from an earlier version of the clip: "
                     + ", ".join(f"{i.node_id} (Kling task {i.old_task})" for i in superseded)
                     + ". Making the new clip keeps that task's record in old/clips/ and saves its clip "
                     "there if it finishes during the run.")
    old_records = folder.old_task_records()
    if old_records:
        lines.append("Earlier paid Kling tasks kept in old/clips/, never collected: "
                     + ", ".join(f"{r.get('id', '?')} (task {r.get('task_id') or r.get('external_task_id', '?')})"
                                 for _, r in old_records) + ".")
    for node_id, name in sl.missing_files:
        lines.append(f"Waiting for file: {name} (for {node_id}) in {sl.inputs_dir}")
    for caveat in catalog.caveats:
        lines.append(f"Note: {caveat}")
    packages = sorted({catalog.clip_models[i.model].package for i in plan.items
                       if i.step == "clip" and i.status in (MAKE, WAIT_APPROVAL)})
    if packages:
        lines.append(f"Kling clips here draw on {' and '.join(packages)}.")
    if not live:
        lines.append(f"A live run would cost about ${cents_up(plan.total_usd() + plan.after_approval_usd()):.2f} "
                     "for everything listed. This fake run costs $0.")
    return "\n".join(lines)
