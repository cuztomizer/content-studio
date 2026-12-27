"""Fake Nano Banana and Kling servers for --fake runs and tests. They cost nothing.

FakeService answers the same URLs, with the same JSON shapes, as the real APIs, so a
fake run goes through exactly the code a live run uses. It returns small coloured
PNGs and placeholder clips (or real short clips when ffmpeg is installed, for --fake
runs only).

Test switches, written anywhere in a prompt:
  [[fake-block]]     Nano Banana refuses the still (finishReason IMAGE_SAFETY)
  [[fake-text]]      Nano Banana answers with text and no image
  [[fake-fail]]      the Kling task fails
  [[fake-reject]]    Kling refuses to create the task (HTTP 400)
  [[fake-echo-key]]  the server echoes the auth headers in an error, to test masking
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import shutil
import struct
import subprocess
import tempfile
import zlib
from pathlib import Path
from typing import Any, Callable

from .http import HttpError, NetworkError

FAKE_VIDEO_HOST = "https://fake-kling-cdn.invalid/"
FAKE_PLACEHOLDER_MP4 = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + b"GENVIDEO-FAKE-CLIP"


def tiny_png(width: int, height: int, seed: str) -> bytes:
    """A solid-colour PNG, coloured by the seed so different shots look different."""
    digest = hashlib.sha256(seed.encode("utf-8")).digest()
    r, g, b = digest[0], digest[1], digest[2]
    row = b"\x00" + bytes((r, g, b)) * width
    raw = row * height

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")


def png_size(data: bytes) -> tuple:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return (0, 0)
    return struct.unpack(">II", data[16:24])


def fake_dims(aspect_ratio: str, long_side: int = 160) -> tuple:
    try:
        w, h = (int(x) for x in aspect_ratio.split(":"))
    except ValueError:
        w, h = 16, 9
    if w >= h:
        return long_side, max(1, round(long_side * h / w))
    return max(1, round(long_side * w / h)), long_side


def ffmpeg_clip_maker() -> Callable[[str, int], bytes]:
    """For --fake runs: a real, playable push-in clip from the still, if ffmpeg exists."""

    def make(task_image_b64: str, duration: int) -> bytes:
        if not shutil.which("ffmpeg"):
            return FAKE_PLACEHOLDER_MP4
        with tempfile.TemporaryDirectory(prefix="genvideo-fake-") as tmp:
            src = Path(tmp) / "in.png"
            out = Path(tmp) / "out.mp4"
            src.write_bytes(base64.b64decode(task_image_b64))
            cmd = [
                "ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(src), "-t", str(duration),
                "-vf", "scale=640:-2,format=yuv420p", "-r", "24", "-c:v", "libx264", str(out),
            ]
            proc = subprocess.run(cmd, capture_output=True, check=False, timeout=120)
            if proc.returncode != 0 or not out.is_file():
                return FAKE_PLACEHOLDER_MP4
            return out.read_bytes()

    return make


def _b64url_decode(seg: str) -> bytes:
    return base64.urlsafe_b64decode(seg + "=" * (-len(seg) % 4))


class FakeService:
    """One object that plays both Google's and Kling's servers."""

    def __init__(self, gemini_key: str, kling_access: str, kling_secret: str,
                 clock: Callable[[], float], clip_maker: Callable[[str, int], bytes] | None = None,
                 polls_until_done: int = 2):
        self.gemini_key = gemini_key
        self.kling_access = kling_access
        self.kling_secret = kling_secret
        self.clock = clock
        self.clip_maker = clip_maker or (lambda image_b64, duration: FAKE_PLACEHOLDER_MP4)
        self.polls_until_done = polls_until_done
        self.calls: list = []  # (method, url, headers, body) for tests
        self.tasks: dict = {}
        self._next_task = 1

    # -- Transport interface ---------------------------------------------
    def request(self, method, url, headers=None, body=None, timeout=120.0):
        headers = dict(headers or {})
        self.calls.append((method, url, headers, body))
        if "generativelanguage.googleapis.com" in url and url.endswith(":generateContent") and method == "POST":
            return self._gemini(url, headers, body)
        if "/v1/videos/image2video" in url:
            if method == "POST":
                return self._kling_create(headers, body)
            if method == "GET":
                return self._kling_get(url, headers)
        raise HttpError(404, {"error": "fake service: unknown URL"})

    def fetch(self, url, timeout=600.0):
        self.calls.append(("FETCH", url, {}, None))
        if not url.startswith(FAKE_VIDEO_HOST):
            raise NetworkError("fake service: unknown download URL")
        task_id = url[len(FAKE_VIDEO_HOST):].split(".")[0]
        task = self.tasks.get(task_id)
        if not task:
            raise HttpError(404, "no such fake video")
        return self.clip_maker(task["image"], int(task["duration"]))

    # -- Nano Banana -------------------------------------------------------
    def _gemini(self, url, headers, body):
        if headers.get("x-goog-api-key") != self.gemini_key:
            raise HttpError(400, {"error": {"code": 400, "message": "API key not valid.", "status": "INVALID_ARGUMENT"}})
        parts = body["contents"][0]["parts"]
        text = " ".join(p.get("text", "") for p in parts if "text" in p)
        if "[[fake-echo-key]]" in text:
            raise HttpError(500, {"error": {"message": f"echo {json.dumps(headers)}"}})
        if "[[fake-block]]" in text:
            return {
                "candidates": [{"finishReason": "IMAGE_SAFETY", "content": {"parts": []}, "index": 0}],
                "usageMetadata": {"promptTokenCount": 20, "totalTokenCount": 20},
            }
        if "[[fake-text]]" in text:
            return {
                "candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [{"text": "I can't make that image."}]}}],
                "usageMetadata": {"promptTokenCount": 20, "candidatesTokenCount": 8},
            }
        aspect = (body.get("generationConfig", {}).get("imageConfig", {}) or {}).get("aspectRatio", "16:9")
        w, h = fake_dims(aspect)
        n_images = sum(1 for p in parts if "inline_data" in p or "inlineData" in p)
        png = tiny_png(w, h, text + str(n_images))
        return {
            "candidates": [{
                "content": {"role": "model", "parts": [
                    {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(png).decode("ascii")}},
                ]},
                "finishReason": "STOP",
                "index": 0,
            }],
            "usageMetadata": {"promptTokenCount": 30 + 258 * n_images, "candidatesTokenCount": 1290},
            "modelVersion": url.rsplit("/", 1)[-1].split(":")[0],
        }

    # -- Kling --------------------------------------------------------------
    def _check_jwt(self, headers) -> dict | None:
        auth = headers.get("Authorization", "")
        scheme, _, token = auth.partition(" ")
        if scheme != "Bearer" or token.count(".") != 2:
            return {"code": 1000, "message": "Authentication failed"}
        head, payload, sig = token.split(".")
        expect = hmac.new(self.kling_secret.encode(), f"{head}.{payload}".encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_decode(sig), expect):
            return {"code": 1000, "message": "Authentication failed: signature"}
        claims = json.loads(_b64url_decode(payload))
        now = self.clock()
        if claims.get("iss") != self.kling_access:
            return {"code": 1000, "message": "Authentication failed: issuer"}
        if not (claims.get("nbf", now) <= now < claims.get("exp", 0)):
            return {"code": 1004, "message": "Authentication failed: token expired or not yet valid"}
        return None

    def _kling_create(self, headers, body):
        bad = self._check_jwt(headers)
        if bad:
            raise HttpError(401, bad)
        prompt = body.get("prompt", "")
        if "[[fake-echo-key]]" in prompt:
            raise HttpError(500, {"code": 5000, "message": f"echo {json.dumps(headers)}"})
        if "[[fake-reject]]" in prompt:
            raise HttpError(400, {"code": 1201, "message": "fake: invalid request parameters"})
        for required in ("model_name", "image", "mode", "duration"):
            if not body.get(required):
                raise HttpError(400, {"code": 1201, "message": f"fake: {required} is required"})
        if body["image"].startswith("data:"):
            raise HttpError(400, {"code": 1201, "message": "fake: send raw base64 without a data: prefix"})
        task_id = f"fake-task-{self._next_task:04d}"
        self._next_task += 1
        self.tasks[task_id] = {
            "polls": 0,
            "fail": "[[fake-fail]]" in prompt,
            "image": body["image"],
            "duration": body["duration"],
            "created": int(self.clock() * 1000),
        }
        return {"code": 0, "message": "SUCCEED", "request_id": f"req-{task_id}",
                "data": {"task_id": task_id, "task_status": "submitted",
                         "created_at": self.tasks[task_id]["created"], "updated_at": self.tasks[task_id]["created"]}}

    def _kling_get(self, url, headers):
        bad = self._check_jwt(headers)
        if bad:
            raise HttpError(401, bad)
        task_id = url.rstrip("/").rsplit("/", 1)[-1]
        task = self.tasks.get(task_id)
        if task is None:
            raise HttpError(404, {"code": 1203, "message": "task not found"})
        task["polls"] += 1
        data: dict[str, Any] = {"task_id": task_id, "created_at": task["created"], "updated_at": int(self.clock() * 1000)}
        if task["polls"] < self.polls_until_done:
            data["task_status"] = "processing"
        elif task["fail"]:
            data["task_status"] = "failed"
            data["task_status_msg"] = "fake: generation failed"
        else:
            data["task_status"] = "succeed"
            data["task_result"] = {"videos": [{"id": f"vid-{task_id}", "url": f"{FAKE_VIDEO_HOST}{task_id}.mp4",
                                               "duration": str(task["duration"])}]}
        return {"code": 0, "message": "SUCCEED", "request_id": f"req-get-{task_id}", "data": data}
