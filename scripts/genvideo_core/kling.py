"""Kling: turn a still into a clip with the official image-to-video API.

Auth is a short-lived JWT (HS256) signed with the secret key, issuer = access key,
sent as an Authorization Bearer header to Kling's API host only. The download of the
finished clip goes to Kling's file host with no auth header at all.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
from dataclasses import dataclass
from typing import Callable

from .http import HttpError, Transport

TOKEN_TTL_SECONDS = 1800
TOKEN_NOT_BEFORE_SKEW = 5
DONE = "succeed"
FAILED = "failed"


class ClipApiError(RuntimeError):
    def __init__(self, status: int, code, message: str):
        self.status = status
        self.code = code
        super().__init__(f"HTTP {status}, Kling code {code}: {message}")


@dataclass
class TaskState:
    task_id: str
    status: str  # submitted | processing | succeed | failed
    message: str = ""
    video_url: str = ""
    video_duration: str = ""


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def make_jwt(access: str, secret: str, now: float, ttl: int = TOKEN_TTL_SECONDS) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"iss": access, "exp": int(now) + ttl, "nbf": int(now) - TOKEN_NOT_BEFORE_SKEW}
    signing_input = (
        _b64url(json.dumps(header, separators=(",", ":")).encode())
        + "."
        + _b64url(json.dumps(payload, separators=(",", ":")).encode())
    )
    sig = hmac.new(secret.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(sig)}"


class Kling:
    def __init__(self, transport: Transport, base_url: str, access: Callable[[], str],
                 secret: Callable[[], str], clock: Callable[[], float], on_token: Callable[[str], None]):
        self._t = transport
        self._base = base_url.rstrip("/")
        self._access = access
        self._secret = secret
        self._clock = clock
        self._on_token = on_token  # registers each token with the redactor

    def _headers(self) -> dict:
        token = make_jwt(self._access(), self._secret(), self._clock())
        self._on_token(token)
        return {"Authorization": f"Bearer {token}"}

    @staticmethod
    def build_request(api_model: str, mode: str, duration: int, image_b64: str, prompt: str,
                      negative_prompt: str = "", cfg_scale: float | None = None,
                      tail_b64: str | None = None, external_task_id: str = "") -> dict:
        body = {
            "model_name": api_model,
            "mode": mode,
            "duration": str(duration),
            "image": image_b64,
            "prompt": prompt,
        }
        if negative_prompt:
            body["negative_prompt"] = negative_prompt
        if cfg_scale is not None:
            body["cfg_scale"] = cfg_scale
        if tail_b64:
            body["image_tail"] = tail_b64
        if external_task_id:
            body["external_task_id"] = external_task_id
        return body

    def create(self, body: dict) -> str:
        url = f"{self._base}/v1/videos/image2video"
        try:
            resp = self._t.request("POST", url, headers=self._headers(), body=body, timeout=120)
        except HttpError as exc:
            raise _error(exc) from None
        data = _ok_data(resp, 200)
        task_id = data.get("task_id")
        if not task_id:
            raise ClipApiError(200, None, "Kling accepted the request but returned no task_id")
        return str(task_id)

    def get(self, task_id: str) -> TaskState:
        url = f"{self._base}/v1/videos/image2video/{task_id}"
        try:
            resp = self._t.request("GET", url, headers=self._headers(), timeout=60)
        except HttpError as exc:
            raise _error(exc) from None
        data = _ok_data(resp, 200)
        status = str(data.get("task_status", ""))
        videos = ((data.get("task_result") or {}).get("videos")) or []
        first = videos[0] if videos else {}
        return TaskState(
            task_id=str(data.get("task_id", task_id)),
            status=status,
            message=str(data.get("task_status_msg", "")),
            video_url=str(first.get("url", "")),
            video_duration=str(first.get("duration", "")),
        )

    def download(self, url: str) -> bytes:
        # No auth header: the file host is not Kling's API.
        return self._t.fetch(url, timeout=900)


def _ok_data(resp, status: int) -> dict:
    if not isinstance(resp, dict):
        raise ClipApiError(status, None, "the answer was not JSON")
    code = resp.get("code")
    if code not in (0, "0"):
        raise ClipApiError(status, code, str(resp.get("message", "")))
    data = resp.get("data")
    if not isinstance(data, dict):
        raise ClipApiError(status, code, "the answer had no data")
    return data


def _error(exc: HttpError) -> ClipApiError:
    body = exc.body
    if isinstance(body, dict):
        return ClipApiError(exc.status, body.get("code"), str(body.get("message", "")))
    return ClipApiError(exc.status, None, str(body)[:300])
