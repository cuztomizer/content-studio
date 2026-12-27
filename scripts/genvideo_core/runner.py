"""Run a plan: make the stills in order, then the clips, saving everything per video.

Money rules, enforced here:
- A live run spends at most the approved amount. Before every paid call the runner
  adds that call's list price to what this run has spent; if it would pass the
  approval, the run stops there.
- A Kling task is written to clips/<id>.task.json the moment Kling accepts it, so an
  interrupted run picks the paid task up again instead of paying twice.
- Nothing paid is retried automatically when the model refuses (safety block, failed
  task). Run again after changing the prompt.
- Superseded stills and clips move to old/ instead of being overwritten.
"""
from __future__ import annotations

import base64
import shutil
import subprocess
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .catalog import Catalog
from .http import HttpError, NetworkError
from .kling import DONE, FAILED, ClipApiError, Kling
from .nano_banana import NanoBanana, StillApiError, StillRefused
from .plan import (MAKE, RESUME, SAVED, SUPPLIED, Plan, clip_cost, clip_fingerprint, decide_clip,
                   decide_still, still_cost)
from .shotlist import ShotList
from .store import MODE_FAKE, MODE_LIVE, VideoFolder, sha256_file

MIME_BY_SUFFIX = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}


class BudgetStop(RuntimeError):
    pass


@dataclass
class Outcome:
    made_stills: list = field(default_factory=list)
    made_clips: list = field(default_factory=list)
    problems: list = field(default_factory=list)  # (id, step, message)
    pending: list = field(default_factory=list)  # Kling tasks still running when we stopped waiting
    spent_usd: float = 0.0
    stopped_for_budget: bool = False

    @property
    def ok(self) -> bool:
        return not self.problems and not self.pending and not self.stopped_for_budget


class Runner:
    def __init__(self, sl: ShotList, catalog: Catalog, folder: VideoFolder, plan: Plan,
                 nano: NanoBanana | None, kling: Kling | None, approved_usd: float,
                 say: Callable[[str], None], clock: Callable[[], float] = time.time,
                 sleep: Callable[[float], None] = time.sleep, run_id: str = "",
                 kling_parallel: int = 3, poll_seconds: float = 15.0, wait_minutes: float = 30.0):
        self.sl = sl
        self.catalog = catalog
        self.folder = folder
        self.plan = plan
        self.nano = nano
        self.kling = kling
        self.approved = approved_usd
        self.say = say
        self.clock = clock
        self.sleep = sleep
        self.run_id = run_id or time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(clock()))
        self.parallel = max(1, kling_parallel)
        self.poll_seconds = poll_seconds
        self.wait_seconds = wait_minutes * 60
        self.out = Outcome()

    # -- money ----------------------------------------------------------------
    def _charge(self, node_id: str, step: str, model: str, usd: float, extra: dict | None = None) -> None:
        if round(self.out.spent_usd + usd, 4) > round(self.approved, 4) + 1e-9:
            self.out.stopped_for_budget = True
            raise BudgetStop(
                f"{node_id} {step} would bring this run to ${self.out.spent_usd + usd:.2f}, "
                f"over the approved ${self.approved:.2f}. Stopping here."
            )
        self.out.spent_usd = round(self.out.spent_usd + usd, 4)
        row = {"run_id": self.run_id, "time": _iso(self.clock()), "mode": self.folder.mode, "id": node_id,
               "step": step, "model": model, "usd": usd}
        row.update(extra or {})
        self.folder.append_ledger(row)

    # -- stills ----------------------------------------------------------------
    def run(self) -> Outcome:
        self.folder.ensure()
        known: dict = {}
        failed: set = set()
        try:
            for node in self.sl.nodes.values():
                if node.id not in self.plan.still_selected:
                    continue
                if any(dep in failed for dep in node.inputs()):
                    failed.add(node.id)
                    self.out.problems.append((node.id, "still", "skipped: an image it builds on failed"))
                    known[node.id] = None
                    continue
                item = decide_still(node, self.sl, self.catalog, self.folder, known)
                if item.status == SAVED:
                    continue
                if item.status == SUPPLIED:
                    self._copy_supplied(node, item.fp)
                    continue
                if not self._make_still(node, known):
                    failed.add(node.id)
            self._make_clips(known, failed)
        except BudgetStop as stop:
            self.out.problems.append(("-", "budget", str(stop)))
            self.say(str(stop))
        return self.out

    def _copy_supplied(self, node, fp: str) -> None:
        src = node.still.file
        dest_dir = self.folder.still_dir(node.role)
        dest = dest_dir / f"{node.id}{src.suffix.lower().replace('.jpeg', '.jpg')}"
        note = self.folder.read_json(self.folder.still_note(node.role, node.id))
        if dest.is_file() and note and note.get("fingerprint") == fp:
            return
        mime = MIME_BY_SUFFIX.get(src.suffix.lower(), "image/png")
        self.folder.save_still(node.role, node.id, src.read_bytes(), mime)
        self.folder.write_json(self.folder.still_note(node.role, node.id), {
            "id": node.id, "role": node.role, "kind": "file", "source": src.name, "fingerprint": fp,
            "mode": MODE_LIVE,  # a supplied file is real in either mode
            "usd": 0.0, "run_id": self.run_id, "made_at": _iso(self.clock()),
        })

    def _make_still(self, node, known: dict) -> bool:
        spec = node.still
        model = self.catalog.still_models[spec.model]
        inputs = node.inputs()
        images = []
        for dep in inputs:
            path = self.folder.still_file(self.sl.nodes[dep].role, dep)
            if path is None:
                self.out.problems.append((node.id, "still", f"input still '{dep}' is missing"))
                known[node.id] = None
                return False
            images.append((path.read_bytes(), MIME_BY_SUFFIX.get(path.suffix, "image/png")))
        input_hashes = [known[d] for d in inputs]
        from .plan import still_fingerprint  # local import keeps the module graph flat
        fp = still_fingerprint(node, self.catalog, self.sl.aspect_ratio, input_hashes)
        usd = still_cost(node, self.catalog)
        what = f"{node.role} {node.id}: {spec.kind} still with {spec.model} {spec.size}"
        self._charge(node.id, "still", spec.model, usd, {"size": spec.size, "inputs": len(images)})
        self.say(f"{what} (${usd:.3f})")
        try:
            result = self.nano.make(model.api_model, spec.prompt, images, self.sl.aspect_ratio,
                                    spec.size if model.sends_size else None)
        except StillRefused as exc:
            self.out.problems.append((node.id, "still", f"no image: {exc}"))
            self.say(f"  no image for {node.id}: {exc}. Change the prompt and run again.")
            known[node.id] = None
            return False
        except (StillApiError, NetworkError, HttpError) as exc:
            self.out.problems.append((node.id, "still", str(exc)))
            self.say(f"  {node.id} failed: {exc}")
            known[node.id] = None
            return False
        path = self.folder.save_still(node.role, node.id, result.data, result.mime)
        self.folder.write_json(self.folder.still_note(node.role, node.id), {
            "id": node.id, "role": node.role, "kind": spec.kind, "model": spec.model,
            "api_model": model.api_model, "model_version": result.model_version, "size": spec.size,
            "aspect_ratio": self.sl.aspect_ratio, "prompt": spec.prompt, "inputs": inputs,
            "fingerprint": fp, "mode": self.folder.mode, "usd": usd, "usage": result.usage,
            "finish_reason": result.finish_reason, "run_id": self.run_id, "made_at": _iso(self.clock()),
        })
        known[node.id] = sha256_file(path)
        self.out.made_stills.append(node.id)
        return True

    # -- clips -------------------------------------------------------------------
    def _make_clips(self, known: dict, failed: set) -> None:
        queue = []
        for node_id in self.sl.shot_order:
            if node_id not in self.plan.clip_selected:
                continue
            node = self.sl.nodes[node_id]
            end = node.clip.end_frame
            if node_id in failed or (end and end in failed) or not known.get(node_id) or (end and not known.get(end)):
                self.out.problems.append((node_id, "clip", "skipped: its still or end frame is missing"))
                continue
            item = decide_clip(node, self.catalog, self.folder, known)
            if item.status == SAVED:
                continue
            queue.append((node, item))
        if not queue:
            return
        inflight: dict = {}  # node id -> (node, fp, task_id, started)
        while queue or inflight:
            while queue and len(inflight) < self.parallel:
                node, item = queue.pop(0)
                started = self._start_clip(node, item, known)
                if started:
                    inflight[node.id] = (node, item.fp, started, self.clock())
            if not inflight:
                break
            self.sleep(self.poll_seconds)
            for node_id, (node, fp, task_id, began) in list(inflight.items()):
                if self._poll_clip(node, fp, task_id, began):
                    del inflight[node_id]

    def _start_clip(self, node, item, known: dict) -> str:
        if item.status == RESUME:
            self.say(f"shot {node.id}: collecting Kling task {item.task_id}, already paid")
            return item.task_id
        clip = node.clip
        model = self.catalog.clip_models[clip.model]
        start_path = self.folder.still_file(node.role, node.id)
        end_path = self.folder.still_file(self.sl.nodes[clip.end_frame].role, clip.end_frame) if clip.end_frame else None
        try:
            image_b64 = self._kling_image(start_path)
            tail_b64 = self._kling_image(end_path) if end_path else None
        except ValueError as exc:
            self.out.problems.append((node.id, "clip", str(exc)))
            return ""
        fp = clip_fingerprint(node, self.catalog, known[node.id], known.get(clip.end_frame, "") if clip.end_frame else "")
        item.fp = fp
        usd = clip_cost(node, self.catalog)
        body = Kling.build_request(model.api_model, clip.mode, clip.duration, image_b64, clip.prompt,
                                   clip.negative_prompt, clip.cfg_scale, tail_b64,
                                   external_task_id=f"{self.sl.video_id}-{node.id}-{fp[:12]}")
        self._charge(node.id, "clip", clip.model, usd, {"mode": clip.mode, "seconds": clip.duration})
        self.say(f"shot {node.id}: clip with {clip.model} {clip.mode} {clip.duration} s (${usd:.3f})")
        try:
            task_id = self.kling.create(body)
        except (ClipApiError, NetworkError, HttpError) as exc:
            self.out.problems.append((node.id, "clip", f"Kling refused the task: {exc}"))
            self.say(f"  Kling refused {node.id}: {exc}")
            return ""
        self.folder.write_json(self.folder.task_file(node.id), {
            "id": node.id, "task_id": task_id, "fingerprint": fp, "mode": self.folder.mode,
            "model": clip.model, "api_model": model.api_model, "clip_mode": clip.mode,
            "seconds": clip.duration, "usd": usd, "run_id": self.run_id, "created_at": _iso(self.clock()),
        })
        return task_id

    def _poll_clip(self, node, fp: str, task_id: str, began: float) -> bool:
        """True when this task is finished with (saved, failed, or given up on)."""
        try:
            state = self.kling.get(task_id)
        except (NetworkError, HttpError) as exc:
            self.say(f"  checking {node.id} failed ({exc}); will check again")
            return self._timed_out(node, task_id, began)
        except ClipApiError as exc:
            self.out.problems.append((node.id, "clip", f"Kling task {task_id}: {exc}"))
            return True
        if state.status == DONE:
            if not state.video_url:
                self.out.problems.append((node.id, "clip", f"Kling task {task_id} finished without a video URL"))
                return True
            try:
                data = self.kling.download(state.video_url)
            except (NetworkError, HttpError) as exc:
                self.say(f"  download of {node.id} failed ({exc}); will try again")
                return self._timed_out(node, task_id, began)
            path = self.folder.save_clip(node.id, data)
            task = self.folder.read_json(self.folder.task_file(node.id)) or {}
            self.folder.write_json(self.folder.clip_note(node.id), {
                "id": node.id, "model": node.clip.model, "api_model": task.get("api_model", ""),
                "clip_mode": node.clip.mode, "seconds": node.clip.duration, "prompt": node.clip.prompt,
                "negative_prompt": node.clip.negative_prompt, "end_frame": node.clip.end_frame,
                "task_id": task_id, "kling_duration": state.video_duration, "fingerprint": fp,
                "mode": self.folder.mode, "usd": task.get("usd", 0.0), "bytes": path.stat().st_size,
                "run_id": self.run_id, "made_at": _iso(self.clock()),
            })
            self.folder.task_file(node.id).unlink(missing_ok=True)
            self.out.made_clips.append(node.id)
            self.say(f"  clip {node.id} saved ({path.stat().st_size // 1024} KB)")
            return True
        if state.status == FAILED:
            self.folder.task_file(node.id).unlink(missing_ok=True)
            self.out.problems.append((node.id, "clip", f"Kling task failed: {state.message or 'no reason given'}"))
            self.say(f"  Kling could not make {node.id}: {state.message or 'no reason given'}")
            return True
        return self._timed_out(node, task_id, began)

    def _timed_out(self, node, task_id: str, began: float) -> bool:
        if self.clock() - began < self.wait_seconds:
            return False
        self.out.pending.append((node.id, task_id))
        self.say(f"  {node.id} is still running at Kling (task {task_id}). Run again later to collect it; "
                 "it will not be paid for twice.")
        return True

    def _kling_image(self, path: Path | None) -> str:
        if path is None or not path.is_file():
            raise ValueError("the still for this clip is missing")
        data = path.read_bytes()
        if len(data) > self.catalog.kling_image_max_bytes:
            data = _to_jpeg(path, self.catalog.kling_image_max_bytes)
        return base64.b64encode(data).decode("ascii")


def _to_jpeg(path: Path, limit: int) -> bytes:
    """Kling takes images up to 10 MB: re-encode a large still as JPEG (ffmpeg or macOS sips)."""
    with tempfile.TemporaryDirectory(prefix="genvideo-") as tmp:
        out = Path(tmp) / "still.jpg"
        if shutil.which("ffmpeg"):
            cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(path), "-q:v", "3", str(out)]
        elif Path("/usr/bin/sips").exists():
            cmd = ["/usr/bin/sips", "-s", "format", "jpeg", "-s", "formatOptions", "85", str(path), "--out", str(out)]
        else:
            raise ValueError(f"{path.name} is over Kling's {limit // (1024 * 1024)} MB limit; make it smaller")
        subprocess.run(cmd, capture_output=True, check=False, timeout=120)
        if not out.is_file() or out.stat().st_size > limit:
            raise ValueError(f"{path.name} is over Kling's {limit // (1024 * 1024)} MB limit even as JPEG")
        return out.read_bytes()


def _iso(t: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def write_manifest(sl: ShotList, catalog: Catalog, folder: VideoFolder, outcome: Outcome | None,
                   clock: Callable[[], float], run_id: str = "") -> Path:
    shots = []
    for node_id in sl.shot_order:
        node = sl.nodes[node_id]
        still = folder.still_file(node.role, node_id)
        clip = folder.clip_file(node_id)
        shots.append({
            "id": node_id,
            "beat_ids": node.beat_ids,
            "note": node.note,
            "still": folder.rel(still),
            "clip": folder.rel(clip) if clip.is_file() else "",
            "clip_seconds": node.clip.duration if node.clip else 0,
            "clip_pending_task": folder.task_file(node_id).is_file(),
        })
    refs = [{"id": n.id, "still": folder.rel(folder.still_file("reference", n.id)), "note": n.note}
            for n in sl.nodes.values() if n.role == "reference"]
    manifest = {
        "video_id": sl.video_id,
        "title": sl.title,
        "channel": sl.channel,
        "aspect_ratio": sl.aspect_ratio,
        "mode": folder.mode,
        "fake": folder.mode == MODE_FAKE,
        "updated_at": _iso(clock()),
        "shotlist": "shotlist.json",
        "references": refs,
        "shots": shots,
        "estimated_usd_all_runs": folder.spent_usd(folder.mode),
        "prices_checked": catalog.checked,
    }
    if outcome is not None:
        manifest["last_run"] = {
            "run_id": run_id,
            "estimated_usd": outcome.spent_usd,
            "made_stills": outcome.made_stills,
            "made_clips": outcome.made_clips,
            "problems": [{"id": i, "step": s, "message": m} for i, s, m in outcome.problems],
            "pending_kling_tasks": [{"id": i, "task_id": t} for i, t in outcome.pending],
            "stopped_for_budget": outcome.stopped_for_budget,
        }
    path = folder.dir / "manifest.json"
    folder.write_json(path, manifest)
    return path
