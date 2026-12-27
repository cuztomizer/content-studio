"""The per-video folder: where stills, clips, notes and the spend ledger are saved.

<root>/<video_id>/            live runs (<video_id>-fake for --fake runs)
  shotlist.json               copy of the shot list used by the last run
  refs/<id>.png  + <id>.json  reference stills and their notes
  stills/<id>.png + <id>.json shot stills and their notes
  clips/<id>.mp4 + <id>.json  Kling clips and their notes
  clips/<id>.task.json        a Kling task that was paid for but not downloaded yet
  old/                        superseded stills, clips and task records (never overwritten)
  approvals.json              stills Gabriel approved, by their exact bytes (live only)
  manifest.json               every shot with its files, status and cost, for assembly
  ledger.jsonl                one line per paid (or, in a fake run, simulated) call
  runs/<run_id>.log           what each run did, with keys masked

Each note (sidecar) holds a fingerprint of everything sent to the model. A still or
clip is reused only when its file exists and the fingerprint still matches, so
editing one prompt remakes only that shot and the shots built from it.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from pathlib import Path
from typing import Any

from .redact import Redactor

MODE_LIVE = "live"
MODE_FAKE = "fake"
MIME_SUFFIX = {"image/png": ".png", "image/jpeg": ".jpg", "image/webp": ".webp"}
# Task record statuses: "creating" (create sent, no answer yet), "created" (Kling's
# task id known), then, for archived records only, one of these settled ones.
TASK_SETTLED = ("collected", "failed", "not made")
DEFAULT_ROOT = Path.home() / "Movies" / "content-studio"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(payload: dict) -> str:
    return hashlib.sha256(json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


class VideoFolder:
    def __init__(self, root: Path, video_id: str, mode: str, redactor: Redactor):
        self.mode = mode
        self.redact = redactor
        suffix = "-fake" if mode == MODE_FAKE else ""
        self.dir = Path(root).expanduser() / f"{video_id}{suffix}"

    # -- paths -----------------------------------------------------------
    def still_dir(self, role: str) -> Path:
        return self.dir / ("refs" if role == "reference" else "stills")

    def still_note(self, role: str, node_id: str) -> Path:
        return self.still_dir(role) / f"{node_id}.json"

    def still_file(self, role: str, node_id: str) -> Path | None:
        """The saved still, whatever its image type, or None."""
        folder = self.still_dir(role)
        for suffix in (".png", ".jpg", ".webp"):
            p = folder / f"{node_id}{suffix}"
            if p.is_file():
                return p
        return None

    def clip_file(self, node_id: str) -> Path:
        return self.dir / "clips" / f"{node_id}.mp4"

    def clip_note(self, node_id: str) -> Path:
        return self.dir / "clips" / f"{node_id}.json"

    def task_file(self, node_id: str) -> Path:
        return self.dir / "clips" / f"{node_id}.task.json"

    def rel(self, path: Path | None) -> str:
        if path is None:
            return ""
        try:
            return str(Path(path).relative_to(self.dir))
        except ValueError:
            return str(path)

    # -- reading ----------------------------------------------------------
    def read_json(self, path: Path) -> dict | None:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (FileNotFoundError, ValueError):
            return None
        return data if isinstance(data, dict) else None

    def usable(self, note: dict | None, fp: str) -> bool:
        """A saved result counts when its fingerprint matches and, for live runs, it was made live."""
        if not note or note.get("fingerprint") != fp:
            return False
        return self.mode == MODE_FAKE or note.get("mode") == MODE_LIVE

    def approvals(self) -> dict:
        """still id -> {"sha256", "approved_at", "by", "note"}; empty for fake runs."""
        if self.mode != MODE_LIVE:
            return {}
        data = self.read_json(self.dir / "approvals.json") or {}
        stills = data.get("stills")
        return stills if isinstance(stills, dict) else {}

    def record_approval(self, still_id: str, sha: str, when: str, by: str, note: str = "") -> None:
        data = self.read_json(self.dir / "approvals.json") or {}
        stills = data.get("stills") if isinstance(data.get("stills"), dict) else {}
        stills[still_id] = {"sha256": sha, "approved_at": when, "by": by, "note": note}
        self.write_json(self.dir / "approvals.json", {"stills": stills})

    # -- writing ----------------------------------------------------------
    def ensure(self) -> None:
        for sub in ("refs", "stills", "clips", "runs"):
            (self.dir / sub).mkdir(parents=True, exist_ok=True)

    def write_bytes(self, path: Path, data: bytes) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".part")
        tmp.write_bytes(data)
        os.replace(tmp, path)

    def write_json(self, path: Path, data: Any) -> None:
        text = self.redact(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".part")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, path)

    @staticmethod
    def next_version(dest_dir: Path, stem: str) -> int:
        """One version counter per id across every file type (image, note, task record),
        so a still that changes from PNG to JPEG and back never lands on an older note."""
        pattern = re.compile(rf"^{re.escape(stem)}\.v(\d+)\.")
        used = [int(m.group(1)) for m in (pattern.match(p.name) for p in dest_dir.iterdir()) if m]
        return max(used, default=0) + 1

    def archive(self, path: Path) -> Path | None:
        """Move a superseded paid file (and its note) to old/ instead of overwriting it."""
        if not path.is_file():
            return None
        dest_dir = self.dir / "old" / path.parent.name
        dest_dir.mkdir(parents=True, exist_ok=True)
        n = self.next_version(dest_dir, path.stem)
        dest = dest_dir / f"{path.stem}.v{n}{path.suffix}"
        os.replace(path, dest)
        note = path.with_suffix(".json")
        if note.is_file():
            os.replace(note, dest_dir / f"{path.stem}.v{n}.json")
        return dest

    def archive_task(self, node_id: str) -> Path | None:
        """Move clips/<id>.task.json to old/clips/<id>.v<n>.task.json: a paid task's record is
        never overwritten. Its clip, if collected later, goes next to it as <id>.v<n>.mp4."""
        path = self.task_file(node_id)
        if not path.is_file():
            return None
        dest_dir = self.dir / "old" / "clips"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / f"{node_id}.v{self.next_version(dest_dir, node_id)}.task.json"
        os.replace(path, dest)
        return dest

    def old_task_records(self) -> list:
        """Archived task records in old/clips/ whose clip was never collected: [(path, record)]."""
        folder = self.dir / "old" / "clips"
        if not folder.is_dir():
            return []
        out = []
        for path in sorted(folder.glob("*.task.json")):
            record = self.read_json(path)
            if record and record.get("status") not in TASK_SETTLED:
                out.append((path, record))
        return out

    def save_still(self, role: str, node_id: str, data: bytes, mime: str) -> Path:
        suffix = MIME_SUFFIX.get(mime, ".png")
        folder = self.still_dir(role)
        for other in (".png", ".jpg", ".webp"):
            self.archive(folder / f"{node_id}{other}")
        path = folder / f"{node_id}{suffix}"
        self.write_bytes(path, data)
        return path

    def save_clip(self, node_id: str, data: bytes) -> Path:
        path = self.clip_file(node_id)
        self.archive(path)
        self.write_bytes(path, data)
        return path

    def append_ledger(self, entry: dict) -> None:
        line = self.redact(json.dumps(entry, ensure_ascii=False)) + "\n"
        with open(self.dir / "ledger.jsonl", "a", encoding="utf-8") as fh:
            fh.write(line)

    def spent_usd(self, mode: str | None = None) -> float:
        """Estimated USD of every call in the ledger, across all runs."""
        total = 0.0
        path = self.dir / "ledger.jsonl"
        if not path.is_file():
            return 0.0
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if mode is None or row.get("mode") == mode:
                total += float(row.get("usd", 0.0))
        return round(total, 4)
