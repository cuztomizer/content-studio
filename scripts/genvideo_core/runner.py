"""Run a plan: make the stills in order, then the clips, saving everything per video.

Money rules, enforced here:
- A live run spends at most the approved amount. Before every paid call the runner
  adds that call's list price to what this run has spent; if it would pass the
  approval, the run stops there.
- Live clips are made only from stills recorded as approved (approvals.json), with
  the exact bytes that were approved.
- A Kling task is written to clips/<id>.task.json (status "creating", with our own
  external id) before the create call is sent, and gets Kling's task id once Kling
  answers. An interrupted run (lost answer, cut-off answer, Ctrl-C, crash) therefore
  leaves a record, and the next run collects the task instead of paying twice.
- Only an explicit Kling refusal (a 1xxx code) means "no task". Any other failed
  answer to a create is unclear: the runner looks the task up by its external id.
  It books the clip back only when a lookup confirms Kling has no such task; if it
  cannot tell, it keeps the charge and the record for the next run to look up.
- Nothing is retried automatically when a model refuses (safety block, failed task).
  Kling "busy" answers (nothing charged) are retried after a pause. While some of this
  run's clips are running, a busy answer means Kling's limit on running tasks is lower
  than --kling-parallel: the clip waits for a running one to finish instead.
- A Kling task that fails is not charged, so the ledger books it back.
- Superseded stills and clips move to old/ instead of being overwritten. So does the
  record of a paid Kling task made from an earlier version of a clip; its clip is
  saved in old/clips/ if it finishes while the run is waiting.
"""
from __future__ import annotations

import base64
import hashlib
import math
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
from .plan import (COPY, RESUME, SAVED, SUPPLIED, WAIT_APPROVAL, WAIT_FILE, Plan, approved_hashes, clip_cost,
                   clip_fingerprint, decide_clip, decide_still, still_cost, still_fingerprint)
from .shotlist import ShotList
from .store import MODE_FAKE, MODE_LIVE, VideoFolder, sha256_file

MIME_BY_SUFFIX = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}
BUSY_WAITS = (30, 60, 120)  # seconds to wait when Kling is busy, then give up on that clip for this run
LOOKUP_WAITS = (5, 20)  # seconds before each lookup by external id after an unclear create answer


class BudgetStop(RuntimeError):
    pass


@dataclass
class _Flight:
    """A Kling task this run is waiting for."""
    node: object
    fp: str
    began: float
    usd: float
    charged_here: bool  # False for a task an earlier run paid for (resumed)
    old_path: Path | None = None  # set for a superseded task: its archived record in old/clips/


@dataclass
class Outcome:
    made_stills: list = field(default_factory=list)
    made_clips: list = field(default_factory=list)
    problems: list = field(default_factory=list)  # (id, step, message)
    pending: list = field(default_factory=list)  # (id, task id) still running when we stopped waiting
    old_pending: list = field(default_factory=list)  # (id, task id, record) superseded tasks still running
    held: list = field(default_factory=list)  # clips waiting for still approval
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
                 kling_parallel: int = 3, poll_seconds: float = 30.0, wait_minutes: float = 30.0):
        if not isinstance(approved_usd, (int, float)) or not math.isfinite(approved_usd) or approved_usd < 0:
            raise ValueError(f"the approved amount must be a finite number of USD, 0 or more, not {approved_usd!r}")
        self.sl = sl
        self.catalog = catalog
        self.folder = folder
        self.plan = plan
        self.nano = nano
        self.kling = kling
        self.approved = float(approved_usd)
        self.say = say
        self.clock = clock
        self.sleep = sleep
        self.run_id = run_id or time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(clock()))
        self.parallel = max(1, kling_parallel)
        self.poll_seconds = poll_seconds
        self.wait_seconds = wait_minutes * 60
        self.out = Outcome()
        self.inflight: dict = {}  # task id -> _Flight

    # -- money ----------------------------------------------------------------
    def _charge(self, node_id: str, step: str, model: str, usd: float, extra: dict | None = None) -> None:
        # Written so that anything odd (NaN) stops the run instead of passing the check.
        if not round(self.out.spent_usd + usd, 4) <= round(self.approved, 4) + 1e-9:
            self.out.stopped_for_budget = True
            raise BudgetStop(
                f"{node_id} {step} would bring this run to ${self.out.spent_usd + usd:.2f}, "
                f"over the approved ${self.approved:.2f}. Stopping here."
            )
        self.out.spent_usd = round(self.out.spent_usd + usd, 4)
        self._ledger(node_id, step, model, usd, extra)

    def _refund(self, node_id: str, step: str, model: str, usd: float, why: str, this_run: bool = True) -> None:
        """Book back a charge that was not billed. The ledger row is always written, so
        totals across runs stay right; this run's spend drops only for its own charges."""
        if this_run:
            self.out.spent_usd = round(self.out.spent_usd - usd, 4)
        self._ledger(node_id, f"{step} refund", model, -usd, {"why": why})

    def _ledger(self, node_id, step, model, usd, extra=None) -> None:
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
                    self.out.problems.append((node.id, "still", "skipped: an image it builds on is missing"))
                    known[node.id] = None
                    continue
                item = decide_still(node, self.sl, self.catalog, self.folder, known)
                if item.status == SAVED:
                    continue
                if item.status == WAIT_FILE:
                    failed.add(node.id)
                    self.out.problems.append((node.id, "still", f"{node.still.file_name} is not in "
                                              f"{self.sl.inputs_dir} yet"))
                    continue
                if item.status in (SUPPLIED, COPY):
                    self._copy_still(node, item.fp, known)
                    continue
                if not self._make_still(node, known):
                    failed.add(node.id)
            self._make_clips(known, failed)
        except BudgetStop as stop:
            self.out.problems.append(("-", "budget", str(stop)))
            self.say(str(stop))
        return self.out

    def _copy_still(self, node, fp: str, known: dict) -> None:
        """A supplied file, or the same still as another shot: copied in, no cost."""
        if node.still.kind == "file":
            src = node.still.file
        else:
            src = self.folder.still_file(self.sl.nodes[node.still.source].role, node.still.source)
            fp = still_fingerprint(node, self.catalog, self.sl.aspect_ratio, [sha256_file(src)])
        current = self.folder.still_file(node.role, node.id)
        note = self.folder.read_json(self.folder.still_note(node.role, node.id))
        if current is None or not note or note.get("fingerprint") != fp:
            mime = MIME_BY_SUFFIX.get(src.suffix.lower(), "image/png")
            current = self.folder.save_still(node.role, node.id, src.read_bytes(), mime)
            self.folder.write_json(self.folder.still_note(node.role, node.id), {
                "id": node.id, "role": node.role, "kind": node.still.kind,
                "source": node.still.file_name or node.still.source, "fingerprint": fp,
                "mode": MODE_LIVE,  # a copied image is the same in fake and live runs
                "usd": 0.0, "run_id": self.run_id, "made_at": _iso(self.clock()),
            })
        known[node.id] = sha256_file(current)

    def _make_still(self, node, known: dict) -> bool:
        spec = node.still
        model = self.catalog.still_models[spec.model]
        inputs = node.inputs()
        images = []
        for dep in inputs:
            path = self.folder.still_file(self.sl.nodes[dep].role, dep)
            if path is None or not known.get(dep):
                self.out.problems.append((node.id, "still", f"input still '{dep}' is missing"))
                known[node.id] = None
                return False
            images.append((path.read_bytes(), MIME_BY_SUFFIX.get(path.suffix, "image/png")))
        fp = still_fingerprint(node, self.catalog, self.sl.aspect_ratio, [known[d] for d in inputs])
        usd = still_cost(node, self.catalog)
        self._charge(node.id, "still", spec.model, usd, {"size": spec.size, "inputs": len(images)})
        self.say(f"{node.role} {node.id}: {spec.kind} still, {spec.model} {spec.size} (${usd:.3f})")
        try:
            result = self.nano.make(model.api_model, spec.prompt, images, self.sl.aspect_ratio,
                                    spec.size if model.sends_size else None)
        except StillRefused as exc:
            if not exc.billed:
                self._refund(node.id, "still", spec.model, usd, "a blocked prompt is not billed")
            self.out.problems.append((node.id, "still", f"no image: {exc}"))
            self.say(f"  no image for {node.id}: {exc}. Change the prompt and run again.")
            known[node.id] = None
            return False
        except StillApiError as exc:
            self._refund(node.id, "still", spec.model, usd, "Google does not bill an HTTP error answer")
            self.out.problems.append((node.id, "still", str(exc)))
            self.say(f"  {node.id} failed: {exc}")
            known[node.id] = None
            return False
        except (NetworkError, HttpError) as exc:  # the call may have been billed: the charge stays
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
        self.say(f"  saved {self.folder.rel(path)}")
        return True

    # -- clips -------------------------------------------------------------------
    def _make_clips(self, known: dict, failed: set) -> None:
        approvals = self.folder.approvals()
        # A clip the estimate held for approval stays held for this whole run, so a run
        # never spends more than the estimate it was approved on.
        held_by_plan = {i.node_id for i in self.plan.items if i.step == "clip" and i.status == WAIT_APPROVAL}
        queue = []
        for node_id in self.sl.shot_order:
            if node_id not in self.plan.clip_selected:
                continue
            node = self.sl.nodes[node_id]
            end = node.clip.end_frame
            if node_id in failed or (end and end in failed) or not known.get(node_id) or (end and not known.get(end)):
                self.out.problems.append((node_id, "clip", "skipped: its still or end frame is missing"))
                continue
            item = decide_clip(node, self.catalog, self.folder, known, approvals)
            if item.status == SAVED:
                continue
            if item.status == WAIT_APPROVAL or (node_id in held_by_plan and item.status != RESUME):
                self.out.held.append(node_id)
                continue
            queue.append([node, item, 0])  # node, plan item, busy retries so far
        if not queue:
            return
        inflight = self.inflight
        no_funds = False
        limit = self.parallel  # lowered when Kling's own limit on running tasks is lower
        while queue or inflight:
            while queue and len(inflight) < limit and not no_funds:
                entry = queue.pop(0)
                node, item, tries = entry
                try:
                    started = self._start_clip(node, item, known)
                except ClipApiError as exc:
                    if exc.busy and inflight:
                        # Kling runs fewer tasks at once than we asked for. Wait for one of
                        # ours to finish; that is not a busy retry, so it never gives up here.
                        limit = max(1, len(inflight))
                        self.say(f"  Kling is busy ({exc}); nothing charged, {node.id} starts when a running "
                                 f"clip finishes (now {limit} at a time)")
                        queue.insert(0, entry)
                        break
                    if exc.busy and tries < len(BUSY_WAITS):
                        wait = BUSY_WAITS[tries]
                        self.say(f"  Kling is busy ({exc}); nothing charged, trying {node.id} again in {wait} s")
                        entry[2] += 1
                        queue.insert(0, entry)
                        self.sleep(wait)
                        break
                    self.out.problems.append((node.id, "clip", f"Kling refused the task: {exc}"))
                    self.say(f"  Kling refused {node.id}: {exc}")
                    if exc.no_funds:
                        no_funds = True
                        self.say("  The Kling account has no units left (or is not funded); "
                                 "no more clips this run.")
                    continue
                if started:
                    task_id, fp, usd, charged_here = started
                    inflight[task_id] = _Flight(node, fp, self.clock(), usd, charged_here)
            if no_funds:
                for node, _item, _tries in queue:
                    self.out.problems.append((node.id, "clip", "not started: the Kling account has no units"))
                queue.clear()
            if not inflight:
                if queue:
                    continue
                break
            self.sleep(self.poll_seconds)
            self._poll(inflight)

    def _start_clip(self, node, item, known: dict):
        """Create (or resume) a Kling task. Returns (task id, fingerprint, usd, charged here) or None."""
        if item.status == RESUME:
            return self._resume_clip(node, item)
        clip = node.clip
        model = self.catalog.clip_models[clip.model]
        start_path = self.folder.still_file(node.role, node.id)
        end_path = None
        if clip.end_frame:
            end_path = self.folder.still_file(self.sl.nodes[clip.end_frame].role, clip.end_frame)
        try:
            first = self._image_b64(start_path, model.image_max_bytes)
            last = self._image_b64(end_path, model.image_max_bytes) if end_path else None
        except ValueError as exc:
            self.out.problems.append((node.id, "clip", str(exc)))
            return None
        fp = clip_fingerprint(node, self.catalog, known[node.id], known.get(clip.end_frame, "") if clip.end_frame else "")
        usd = clip_cost(node, self.catalog)
        settings = dict(model.settings)
        if model.audio_per_second_usd:
            settings["audio"] = "native" if clip.audio else "off"
        external_id = external_task_id(self.sl.video_id, node.id, self.run_id, fp)
        body = Kling.build_request(clip.prompt, first, clip.resolution, clip.duration, settings, last, external_id)
        self._charge(node.id, "clip", clip.model, usd,
                     {"resolution": clip.resolution, "seconds": clip.duration, "audio": clip.audio})
        self.say(f"shot {node.id}: clip, {clip.model} {clip_label(clip)} (${usd:.3f})")
        # Written before the call: if the answer never arrives (or the run is stopped
        # mid-call), the next run finds this record and looks the task up by its id.
        record = {
            "id": node.id, "status": "creating", "task_id": "", "external_task_id": external_id,
            "fingerprint": fp, "mode": self.folder.mode, "model": clip.model, "api_model": model.api_model,
            "resolution": clip.resolution, "seconds": clip.duration, "audio": clip.audio, "usd": usd,
            "prompt": clip.prompt, "end_frame": clip.end_frame, "run_id": self.run_id,
            "created_at": _iso(self.clock()),
        }
        self._supersede(node)
        task_path = self.folder.task_file(node.id)
        self.folder.write_json(task_path, record)
        try:
            task_id = self.kling.create(model.api_model, body)
        except ClipApiError as exc:
            if exc.refused:  # Kling said no: there is no task and nothing is charged
                task_path.unlink(missing_ok=True)
                self._refund(node.id, "clip", clip.model, usd, "Kling did not accept the task")
                raise
            failure: Exception = exc
        except (NetworkError, HttpError) as exc:
            failure = exc
        else:
            self._record_task(task_path, record, task_id)
            return task_id, fp, usd, True
        return self._settle_unclear_create(node, record, failure)

    def _supersede(self, node) -> None:
        """A paid task for an earlier version of this clip: never overwrite its record.

        The record moves to old/clips/<id>.v<n>.task.json, and the task is polled with
        this run's tasks so its clip is saved next to it if it finishes in time.
        """
        old_path = self.folder.archive_task(node.id)
        if old_path is None:
            return
        record = self.folder.read_json(old_path) or {}
        task_id = str(record.get("task_id") or "")
        external_id = str(record.get("external_task_id") or "")
        self.say(f"  {node.id} has a paid Kling task for an earlier version ({task_id or external_id}); "
                 f"its record is kept in {self.folder.rel(old_path)}")
        if not task_id and external_id:
            found, checked = self._lookup(external_id, (0,))
            if found is not None:
                task_id = found.task_id
                self._record_task(old_path, record, task_id)
            elif checked:
                self._refund(node.id, "clip", str(record.get("model", node.clip.model)), float(record.get("usd", 0.0)),
                             "Kling has no task under this id: the earlier create never went through", this_run=False)
                record["status"] = "not made"
                self.folder.write_json(old_path, record)
                return
        if task_id and task_id not in self.inflight:
            self.inflight[task_id] = _Flight(node, str(record.get("fingerprint", "")), self.clock(),
                                             float(record.get("usd", 0.0)), False, old_path)

    def _settle_unclear_create(self, node, record: dict, failure: Exception):
        """The create call got no clear answer, so Kling may have made (and billed) the task."""
        task_path = self.folder.task_file(node.id)
        found, checked = self._lookup(record["external_task_id"], LOOKUP_WAITS)
        if found is not None:
            self.say(f"  the answer was lost or unclear ({failure}), but Kling has task {found.task_id}; "
                     "continuing with it")
            self._record_task(task_path, record, found.task_id)
            return found.task_id, record["fingerprint"], record["usd"], True
        if checked:  # Kling confirms it has no task under our id: nothing was made or billed
            task_path.unlink(missing_ok=True)
            self._refund(node.id, "clip", record["model"], record["usd"], "Kling has no task under this id")
            if isinstance(failure, ClipApiError) and failure.busy:
                raise failure  # 5001/5002 with no task made: try again after a pause, like any busy answer
            self.out.problems.append((node.id, "clip", f"Kling did not make the task: {failure}"))
            self.say(f"  Kling did not make {node.id}: {failure}")
            return None
        self.out.problems.append((node.id, "clip", f"unclear whether Kling made the task ({failure}); the charge "
                                  "and its record are kept, and the next run looks it up instead of paying again"))
        self.say(f"  could not tell whether Kling made {node.id} ({failure}). Keeping the charge and "
                 f"{self.folder.rel(task_path)}; run again later and the task is looked up by its id.")
        return None

    def _resume_clip(self, node, item):
        """A task an earlier run paid for: collect it, or find it by our id if Kling never answered."""
        task_path = self.folder.task_file(node.id)
        record = self.folder.read_json(task_path) or {}
        usd = float(record.get("usd", 0.0))
        if item.task_id:
            self.say(f"shot {node.id}: collecting Kling task {item.task_id}, already paid")
            return item.task_id, item.fp, usd, False
        external_id = str(record.get("external_task_id", ""))
        self.say(f"shot {node.id}: Kling gave no clear answer when an earlier run created it; "
                 f"looking up task {external_id}")
        found, checked = self._lookup(external_id, (0,))
        if found is not None:
            self._record_task(task_path, record, found.task_id)
            self.say(f"  Kling has task {found.task_id}, already paid; collecting it")
            return found.task_id, item.fp, usd, False
        if checked:
            task_path.unlink(missing_ok=True)
            self._refund(node.id, "clip", str(record.get("model", node.clip.model)), usd,
                         "Kling has no task under this id: the earlier create never went through", this_run=False)
            self.out.problems.append((node.id, "clip", "Kling never made the task an earlier run asked for, so it "
                                      "is booked back. Run again to make it (the estimate shows the cost)."))
            self.say(f"  Kling has no task for {node.id}; the earlier charge is booked back. Run again to make it.")
            return None
        self.out.problems.append((node.id, "clip", f"could not look up Kling task {external_id}; its record "
                                  "is kept, run again later"))
        self.say(f"  could not look up {node.id} at Kling; keeping {self.folder.rel(task_path)} for the next run")
        return None

    def _lookup(self, external_id: str, waits: tuple):
        """Find a task by our external id. Returns (task or None, whether the last lookup answered clearly)."""
        checked = False
        for wait in waits:
            if wait:
                self.sleep(wait)
            try:
                found = self.kling.find_by_external_id(external_id)
            except (ClipApiError, NetworkError, HttpError) as exc:
                self.say(f"  looking up Kling task {external_id} failed ({exc})")
                checked = False
                continue
            if found is not None:
                return found, True
            checked = True
        return None, checked

    def _record_task(self, task_path: Path, record: dict, task_id: str) -> None:
        record.update({"task_id": task_id, "status": "created"})
        self.folder.write_json(task_path, record)

    def _poll(self, inflight: dict) -> None:
        try:
            states = self.kling.get_many(list(inflight))
        except (ClipApiError, NetworkError, HttpError) as exc:
            self.say(f"  checking Kling failed ({exc}); will check again")
            states = {}
        for task_id, flight in list(inflight.items()):
            node = flight.node
            state = states.get(task_id)
            if flight.old_path is not None:
                if self._poll_old(task_id, flight, state):
                    del inflight[task_id]
                continue
            if state is not None and state.status == DONE:
                if self._save_clip(node, flight.fp, task_id, state):
                    del inflight[task_id]
                    continue
            elif state is not None and state.status == FAILED:
                self.folder.task_file(node.id).unlink(missing_ok=True)
                self._refund(node.id, "clip", node.clip.model, flight.usd, "Kling does not charge for a failed clip",
                             this_run=flight.charged_here)
                reason = state.message or "no reason given"
                self.out.problems.append((node.id, "clip", f"Kling task failed: {reason}"))
                self.say(f"  Kling could not make {node.id}: {reason}")
                del inflight[task_id]
                continue
            if self.clock() - flight.began >= self.wait_seconds:
                self.out.pending.append((node.id, task_id))
                self.say(f"  {node.id} is still running at Kling (task {task_id}). Run again later to collect "
                         "it; it will not be paid for twice.")
                del inflight[task_id]

    def _poll_old(self, task_id: str, flight: _Flight, state) -> bool:
        """A superseded task: save its clip in old/clips/, never as the shot's clip. True when settled."""
        node, record = flight.node, self.folder.read_json(flight.old_path) or {}
        stem = flight.old_path.name[: -len(".task.json")]
        if state is not None and state.status == DONE and state.video_url:
            try:
                data = self.kling.download(state.video_url)
            except (NetworkError, HttpError) as exc:
                self.say(f"  download of the earlier version of {node.id} failed ({exc}); will try again")
                data = None
            if data is not None:
                path = flight.old_path.with_name(f"{stem}.mp4")
                self.folder.write_bytes(path, data)
                note = {k: record.get(k) for k in ("id", "model", "api_model", "resolution", "seconds", "audio",
                                                    "prompt", "end_frame", "task_id", "external_task_id",
                                                    "fingerprint", "mode", "usd", "run_id")}
                note.update({"kling_duration": state.video_duration, "kling_billing": state.billing,
                             "bytes": len(data), "superseded": True, "made_at": _iso(self.clock())})
                self.folder.write_json(flight.old_path.with_name(f"{stem}.json"), note)
                record.update({"status": "collected", "clip": path.name})
                self.folder.write_json(flight.old_path, record)
                self.say(f"  saved {self.folder.rel(path)}: the earlier version of {node.id}, already paid")
                return True
        elif state is not None and state.status == FAILED:
            self._refund(node.id, "clip", str(record.get("model", node.clip.model)), flight.usd,
                         "Kling does not charge for a failed clip", this_run=flight.charged_here)
            record.update({"status": "failed", "message": state.message})
            self.folder.write_json(flight.old_path, record)
            self.say(f"  the earlier version of {node.id} failed at Kling (not charged)")
            return True
        if self.clock() - flight.began >= self.wait_seconds:
            self.out.old_pending.append((node.id, task_id, self.folder.rel(flight.old_path)))
            return True
        return False

    def _save_clip(self, node, fp: str, task_id: str, state) -> bool:
        if not state.video_url:
            self.say(f"  Kling says {node.id} is done but gave no video link yet; will check again")
            return False
        try:
            data = self.kling.download(state.video_url)
        except (NetworkError, HttpError) as exc:
            self.say(f"  download of {node.id} failed ({exc}); will try again")
            return False
        path = self.folder.save_clip(node.id, data)
        task = self.folder.read_json(self.folder.task_file(node.id)) or {}
        self.folder.write_json(self.folder.clip_note(node.id), {
            "id": node.id, "model": node.clip.model, "api_model": task.get("api_model", ""),
            "resolution": node.clip.resolution, "seconds": node.clip.duration, "audio": node.clip.audio,
            "prompt": node.clip.prompt, "end_frame": node.clip.end_frame, "task_id": task_id,
            "external_task_id": task.get("external_task_id", ""), "kling_duration": state.video_duration,
            "kling_billing": state.billing, "fingerprint": fp, "mode": self.folder.mode,
            "usd": task.get("usd", 0.0), "bytes": path.stat().st_size, "run_id": self.run_id,
            "made_at": _iso(self.clock()),
        })
        self.folder.task_file(node.id).unlink(missing_ok=True)
        self.out.made_clips.append(node.id)
        self.say(f"  saved {self.folder.rel(path)} ({path.stat().st_size // 1024} KB)")
        return True

    def _image_b64(self, path: Path | None, limit: int) -> str:
        if path is None or not path.is_file():
            raise ValueError("the still for this clip is missing")
        data = path.read_bytes()
        if len(data) > limit:
            data = _to_jpeg(path, limit)
        return base64.b64encode(data).decode("ascii")


def external_task_id(video_id: str, node_id: str, run_id: str, fp: str) -> str:
    """Our own id for a Kling task: fixed length, and unique per video, shot, run and clip inputs.

    Kling can look a task up by it when the answer to the create call is lost.
    """
    digest = hashlib.sha256(f"{video_id}|{node_id}|{run_id}|{fp}".encode("utf-8")).hexdigest()
    return "gv-" + digest[:40]


def clip_label(clip) -> str:
    return f"{clip.resolution}, {clip.duration} s, {'audio' if clip.audio else 'silent'}"


def _to_jpeg(path: Path, limit: int) -> bytes:
    """Re-encode a still that is over Kling's size limit as JPEG (ffmpeg or macOS sips)."""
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
    ok_hashes = approved_hashes(folder.approvals())
    shots = []
    for node_id in sl.shot_order:
        node = sl.nodes[node_id]
        still = folder.still_file(node.role, node_id)
        clip = folder.clip_file(node_id)
        approved = bool(still) and sha256_file(still) in ok_hashes
        shots.append({
            "id": node_id,
            "beat_ids": node.beat_ids,
            "note": node.note,
            "still": folder.rel(still),
            "still_approved": approved if folder.mode == MODE_LIVE else None,
            "clip": folder.rel(clip) if clip.is_file() else "",
            "clip_seconds": node.clip.duration if node.clip else 0,
            "clip_audio": node.clip.audio if node.clip else False,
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
            "clips_waiting_for_still_approval": outcome.held,
            "problems": [{"id": i, "step": s, "message": m} for i, s, m in outcome.problems],
            "pending_kling_tasks": [{"id": i, "task_id": t} for i, t in outcome.pending],
            "earlier_versions_still_at_kling": [{"id": i, "task_id": t, "record": r}
                                                for i, t, r in outcome.old_pending],
            "stopped_for_budget": outcome.stopped_for_budget,
        }
    path = folder.dir / "manifest.json"
    folder.write_json(path, manifest)
    return path
