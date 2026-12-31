"""Kling: turn a still into a clip with the official image-to-video API.

Uses Kling's current API design (docs checked 2026-12-26):
  POST {base}/image-to-video/{model}        create a task, answer data.id
  GET  {base}/tasks?task_ids=a,b            check tasks, answer data[] with status and outputs
  GET  {base}/tasks?external_task_ids=x     find a task by our own id
Auth is one API key sent as "Authorization: Bearer <key>", to Kling's API host only.
The finished clip is downloaded from Kling's file host with no auth header at all.
"""
from __future__ import annotations

import urllib.parse
from dataclasses import dataclass, field
from typing import Callable

from .http import HttpError, Transport

DONE = "succeeded"
FAILED = "failed"
# Codes that mean "try later". 1302/1303 are refusals (nothing made, nothing charged);
# 5001/5002 are server errors, so the task may exist: look it up before trying again.
BUSY_CODES = {1302, 1303, 5001, 5002}
# Codes that mean the account cannot pay: stop making clips.
NO_FUNDS_CODES = {1100, 1101, 1102}


class ClipApiError(RuntimeError):
    def __init__(self, status: int, code, message: str):
        self.status = status
        self.code = code
        super().__init__(f"HTTP {status}, Kling code {code}: {message}")

    @property
    def busy(self) -> bool:
        return _int(self.code) in BUSY_CODES

    @property
    def refused(self) -> bool:
        """Kling's 1xxx codes refuse the request, so no task exists and nothing is charged.

        Any other failed answer to a create (HTTP 5xx, codes 5000-5002, no code at all,
        or a 200 with no task id) leaves it unknown whether Kling made the task.
        """
        code = _int(self.code)
        return code is not None and 1000 <= code < 2000

    @property
    def no_funds(self) -> bool:
        return _int(self.code) in NO_FUNDS_CODES


@dataclass
class TaskState:
    task_id: str
    status: str  # submitted | processing | succeeded | failed
    message: str = ""
    video_url: str = ""
    video_duration: str = ""
    billing: list = field(default_factory=list)
    external_id: str = ""  # our own id for the task, as Kling reports it


def _int(code):
    try:
        return int(code)
    except (TypeError, ValueError):
        return None


class Kling:
    def __init__(self, transport: Transport, base_url: str, key: Callable[[], str],
                 redact: Callable[[str], str] = lambda text: text):
        self._t = transport
        self._base = base_url.rstrip("/")
        self._key = key
        self._redact = redact  # applied to error text before it is shortened

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self._key()}"}

    @staticmethod
    def build_request(prompt: str, first_frame_b64: str, resolution: str, duration: int,
                      fixed_settings: dict | None = None, last_frame_b64: str | None = None,
                      external_task_id: str = "") -> dict:
        contents = [
            {"type": "prompt", "text": prompt},
            {"type": "first_frame", "url": first_frame_b64},
        ]
        if last_frame_b64:
            contents.append({"type": "last_frame", "url": last_frame_b64})
        settings = dict(fixed_settings or {})
        settings.update({"resolution": resolution, "duration": int(duration)})
        body = {"contents": contents, "settings": settings}
        if external_task_id:
            body["options"] = {"external_task_id": external_task_id}
        return body

    def create(self, api_model: str, body: dict) -> str:
        url = f"{self._base}/image-to-video/{urllib.parse.quote(api_model, safe='.-_')}"
        try:
            resp = self._t.request("POST", url, headers=self._headers(), body=body, timeout=180)
        except HttpError as exc:
            raise _error(exc, self._redact) from None
        data = _ok(resp, 200)
        if not isinstance(data, dict) or not data.get("id"):
            raise ClipApiError(200, None, "Kling accepted the request but returned no task id")
        return str(data["id"])

    def get_many(self, task_ids: list) -> dict:
        """task id -> TaskState for every id Kling knows."""
        return self._query("task_ids", task_ids)

    def find_by_external_id(self, external_id: str) -> TaskState | None:
        """The task Kling holds under exactly this id of ours, or None when it has none.

        Only an exact match counts. If Kling lists tasks without showing their
        external ids, no match can be confirmed, so this raises instead of guessing.
        """
        found = self._query("external_task_ids", [external_id])
        exact = [state for state in found.values() if state.external_id == external_id]
        if exact:
            return exact[0]
        if any(not state.external_id for state in found.values()):
            raise ClipApiError(200, None, "Kling listed tasks without their external ids; no exact match to confirm")
        return None

    def _query(self, param: str, ids: list) -> dict:
        query = urllib.parse.urlencode({param: ",".join(ids)})
        try:
            resp = self._t.request("GET", f"{self._base}/tasks?{query}", headers=self._headers(), timeout=60)
        except HttpError as exc:
            raise _error(exc, self._redact) from None
        data = _ok(resp, 200)
        rows = data if isinstance(data, list) else [data] if isinstance(data, dict) else []
        out = {}
        for row in rows:
            if not isinstance(row, dict) or not row.get("id"):
                continue
            videos = [o for o in (row.get("outputs") or []) if isinstance(o, dict) and o.get("url")]
            first = videos[0] if videos else {}
            out[str(row["id"])] = TaskState(
                task_id=str(row["id"]),
                status=str(row.get("status", "")),
                message=str(row.get("message", "")),
                video_url=str(first.get("url", "")),
                video_duration=str(first.get("duration", "")),
                billing=list(row.get("billing") or []),
                external_id=str(row.get("external_task_id") or row.get("external_id") or ""),
            )
        return out

    def download(self, url: str) -> bytes:
        # No auth header: the file host is not Kling's API.
        return self._t.fetch(url, timeout=900)


def _ok(resp, status: int):
    if not isinstance(resp, dict):
        raise ClipApiError(status, None, "the answer was not JSON")
    code = resp.get("code")
    if _int(code) != 0:
        raise ClipApiError(status, code, str(resp.get("message", "")))
    return resp.get("data")


def _error(exc: HttpError, redact: Callable[[str], str]) -> ClipApiError:
    """Mask first, then shorten: a cut inside an echoed key would hide it from the mask."""
    body = exc.body
    if isinstance(body, dict):
        return ClipApiError(exc.status, body.get("code"), redact(str(body.get("message", ""))))
    return ClipApiError(exc.status, None, redact(str(body))[:300])
