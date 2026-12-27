"""Fake Nano Banana and Kling servers for --fake runs and tests. They cost nothing.

FakeService answers the same URLs, with the same JSON shapes, as the real APIs, so a
fake run goes through exactly the code a live run uses. It returns small coloured
PNGs and placeholder clips (or real short clips when ffmpeg is installed, for --fake
runs only).

Test switches, written anywhere in a prompt:
  [[fake-block]]     Nano Banana refuses the still (finishReason IMAGE_SAFETY)
  [[fake-prompt-block]]  Nano Banana blocks the prompt (promptFeedback.blockReason)
  [[fake-text]]      Nano Banana answers with text and no image
  [[fake-fail]]      the Kling task fails
  [[fake-reject]]    Kling refuses to create the task (HTTP 400, content policy)
  [[fake-echo-key]]  the server echoes the auth headers in an error, to test masking

Attributes tests set on a FakeService (see __init__): busy_creates,
lose_create_answers, before_create, after_create, fail_lookups, gemini_errors,
max_running.
"""
from __future__ import annotations

import base64
import hashlib
import json
import shutil
import struct
import subprocess
import tempfile
import urllib.parse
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


class FakeService:
    """One object that plays both Google's and Kling's servers."""

    def __init__(self, gemini_key: str, kling_key: str, clock: Callable[[], float],
                 clip_maker: Callable[[str, int], bytes] | None = None, polls_until_done: int = 2):
        self.gemini_key = gemini_key
        self.kling_key = kling_key
        self.clock = clock
        self.clip_maker = clip_maker or (lambda image_b64, duration: FAKE_PLACEHOLDER_MP4)
        self.polls_until_done = polls_until_done
        self.calls: list = []  # (method, url, headers, body) for tests
        self.tasks: dict = {}
        self.busy_creates = 0  # answer this many creates with code 1303 (too many tasks)
        self.lose_create_answers = 0  # accept this many creates, then fail as if the answer was lost
        # Each create pops one item: before_create items are raised before any task is
        # made; after_create items are raised (an exception) or answered (a dict) after
        # the task is made, in place of the normal answer.
        self.before_create: list = []
        self.after_create: list = []
        self.fail_lookups = 0  # fail this many lookups by external id with a network error
        self.gemini_errors: list = []  # raise these (in order) for the next generateContent calls
        self.max_running = 0  # Kling's concurrency limit: more running tasks answer 1303 (0 = no limit)
        self._next_task = 1

    # -- Transport interface ---------------------------------------------
    def request(self, method, url, headers=None, body=None, timeout=120.0):
        headers = dict(headers or {})
        self.calls.append((method, url, headers, body))
        if "generativelanguage.googleapis.com" in url and url.endswith(":generateContent") and method == "POST":
            return self._gemini(url, headers, body)
        path = url.split("://", 1)[-1].split("/", 1)[-1]
        if method == "POST" and path.startswith("image-to-video/"):
            return self._kling_create(path.split("/", 1)[1], headers, body)
        if method == "GET" and path.startswith("tasks?"):
            return self._kling_query(path.split("?", 1)[1], headers)
        raise HttpError(404, {"code": 1202, "message": "fake service: unknown URL"})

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
        if self.gemini_errors:
            raise self.gemini_errors.pop(0)
        parts = body["contents"][0]["parts"]
        text = " ".join(p.get("text", "") for p in parts if "text" in p)
        if "[[fake-echo-key]]" in text:
            raise HttpError(500, {"error": {"message": f"echo {json.dumps(headers)}"}})
        if "[[fake-prompt-block]]" in text:
            return {"promptFeedback": {"blockReason": "PROHIBITED_CONTENT"},
                    "usageMetadata": {"promptTokenCount": 20, "totalTokenCount": 20}}
        if "[[fake-block]]" in text:
            return {
                "candidates": [{"finishReason": "IMAGE_SAFETY", "index": 0}],
                "usageMetadata": {"promptTokenCount": 20, "totalTokenCount": 20},
            }
        if "[[fake-text]]" in text:
            return {
                "candidates": [{"finishReason": "STOP", "content": {"role": "model", "parts": [{"text": "I can't make that image."}]}}],
                "usageMetadata": {"promptTokenCount": 20, "candidatesTokenCount": 8},
            }
        aspect = (body.get("generationConfig", {}).get("imageConfig", {}) or {}).get("aspectRatio", "16:9")
        w, h = fake_dims(aspect)
        images = [(p.get("inline_data") or p.get("inlineData") or {}).get("data", "") for p in parts
                  if "inline_data" in p or "inlineData" in p]
        # Like the real model, a different input image gives a different result.
        png = tiny_png(w, h, text + "".join(hashlib.sha256(d.encode()).hexdigest() for d in images))
        return {
            "candidates": [{
                "content": {"role": "model", "parts": [
                    {"inlineData": {"mimeType": "image/png", "data": base64.b64encode(png).decode("ascii")}},
                ]},
                "finishReason": "STOP",
                "index": 0,
            }],
            "usageMetadata": {"promptTokenCount": 30 + 1120 * len(images), "candidatesTokenCount": 1680,
                              "thoughtsTokenCount": 400},
            "modelVersion": url.rsplit("/", 1)[-1].split(":")[0],
        }

    # -- Kling (current API design) ----------------------------------------
    def _check_key(self, headers) -> None:
        scheme, _, token = headers.get("Authorization", "").partition(" ")
        if scheme != "Bearer" or not token:
            raise HttpError(401, {"code": 1001, "message": "Authorization is empty"})
        if token != self.kling_key:
            raise HttpError(401, {"code": 1002, "message": "Authorization is invalid"})

    def _kling_create(self, model, headers, body):
        self._check_key(headers)
        contents = body.get("contents") or []
        prompt = " ".join(c.get("text", "") for c in contents if c.get("type") == "prompt")
        first = [c for c in contents if c.get("type") == "first_frame"]
        settings = body.get("settings") or {}
        if "[[fake-echo-key]]" in prompt:
            raise HttpError(500, {"code": 5000, "message": f"echo {json.dumps(headers)}"})
        if "[[fake-reject]]" in prompt:
            raise HttpError(400, {"code": 1301, "message": "Trigger the platform's content security policy"})
        if self.busy_creates > 0:
            self.busy_creates -= 1
            raise HttpError(429, {"code": 1303, "message": "parallel task over resource pack limit"})
        if self.max_running and self.running() >= self.max_running:
            raise HttpError(429, {"code": 1303, "message": "parallel task over resource pack limit"})
        if self.before_create:
            raise self.before_create.pop(0)
        if not prompt or not first or not first[0].get("url"):
            raise HttpError(400, {"code": 1201, "message": "Invalid parameter: contents"})
        if first[0]["url"].startswith("data:"):
            raise HttpError(400, {"code": 1201, "message": "fake: send raw base64 without a data: prefix"})
        if not isinstance(settings.get("duration"), int) or not settings.get("resolution"):
            raise HttpError(400, {"code": 1201, "message": "Invalid parameter: settings"})
        task_id = f"9{self._next_task:017d}"
        self._next_task += 1
        external = (body.get("options") or {}).get("external_task_id", "")
        now = int(self.clock() * 1000)
        self.tasks[task_id] = {
            "polls": 0, "fail": "[[fake-fail]]" in prompt, "image": first[0]["url"],
            "duration": settings["duration"], "created": now, "external": external, "model": model,
        }
        if self.lose_create_answers > 0:
            self.lose_create_answers -= 1
            raise NetworkError("fake: the answer to the create call was lost")
        if self.after_create:
            answer = self.after_create.pop(0)
            if isinstance(answer, BaseException):
                raise answer
            return answer
        return {"code": 0, "message": "SUCCEED", "request_id": f"req-{task_id}",
                "data": {"id": task_id, "status": "submitted", "create_time": now, "update_time": now,
                         "external_id": external}}

    def running(self) -> int:
        """Tasks Kling has not yet reported as finished."""
        return sum(1 for task in self.tasks.values() if task["polls"] < self.polls_until_done)

    def _task_row(self, task_id, task):
        task["polls"] += 1
        row = {"id": task_id, "external_id": task["external"], "create_time": task["created"],
               "update_time": int(self.clock() * 1000), "message": ""}
        if task["polls"] < self.polls_until_done:
            row["status"] = "processing"
        elif task["fail"]:
            row["status"] = "failed"
            row["message"] = "fake: generation failed"
        else:
            row["status"] = "succeeded"
            row["outputs"] = [{"type": "video", "id": f"vid-{task_id}", "url": f"{FAKE_VIDEO_HOST}{task_id}.mp4",
                               "duration": str(task["duration"])}]
            row["billing"] = [{"charge_type": "unit", "amount": 0.3 * task["duration"]}]
        return row

    def _kling_query(self, query, headers):
        self._check_key(headers)
        params = urllib.parse.parse_qs(query)
        rows = []
        if "task_ids" in params:
            for task_id in params["task_ids"][0].split(","):
                if task_id in self.tasks:
                    rows.append(self._task_row(task_id, self.tasks[task_id]))
        elif "external_task_ids" in params:
            if self.fail_lookups > 0:
                self.fail_lookups -= 1
                raise NetworkError("fake: the lookup got no answer")
            wanted = set(params["external_task_ids"][0].split(","))
            for task_id, task in self.tasks.items():
                if task["external"] in wanted:
                    rows.append(self._task_row(task_id, task))
        else:
            raise HttpError(400, {"code": 1201, "message": "task_ids or external_task_ids is required"})
        return {"code": 0, "message": "SUCCEED", "request_id": "req-query", "data": rows}
