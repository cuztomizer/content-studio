"""Nano Banana: make or edit a still with the Gemini API (generateContent).

One single-turn request per still. Text first, then the input images in order: for
an edit, the still being edited comes first, then any reference images. Edits are
sent as fresh requests with the earlier still as an input image, so there is no
earlier model turn (or thought signature) to replay. The key goes in the
x-goog-api-key header, never in the URL.

Google bills nothing for HTTP 4xx/5xx answers, so 429 (rate or spend limit) and
5xx answers are retried after a pause. 402 (prepaid credit used up) is not.
"""
from __future__ import annotations

import base64
from dataclasses import dataclass, field
from typing import Callable

from .http import HttpError, Transport

RETRY_STATUSES = (429, 500, 503, 504)
RETRY_WAITS = (20, 60)  # seconds before the 2nd and 3rd attempt


class StillRefused(RuntimeError):
    """The model answered but gave no image (safety block, text-only answer).

    `billed` is False only for a blocked prompt (promptFeedback.blockReason), which
    Google does not bill. A block after generation (finishReason IMAGE_SAFETY and
    the like) still bills the input, so it counts as billed.
    """

    def __init__(self, reason: str, detail: str = "", billed: bool = True):
        self.reason = reason
        self.detail = detail
        self.billed = billed
        super().__init__(f"{reason}{': ' + detail if detail else ''}")


class StillApiError(RuntimeError):
    """The request failed (bad key, quota, server error). `status` is the HTTP status."""

    def __init__(self, status: int, message: str):
        self.status = status
        super().__init__(f"HTTP {status}: {message}")


@dataclass
class StillResult:
    data: bytes
    mime: str
    finish_reason: str = ""
    usage: dict = field(default_factory=dict)
    model_version: str = ""
    text: str = ""


class NanoBanana:
    def __init__(self, transport: Transport, base_url: str, key: Callable[[], str],
                 sleep: Callable[[float], None], log: Callable[[str], None] = lambda msg: None,
                 redact: Callable[[str], str] = lambda text: text):
        self._t = transport
        self._base = base_url.rstrip("/")
        self._key = key
        self._sleep = sleep
        self._log = log
        # Error text is masked whole, before it is shortened: a cut that falls inside an
        # echoed key would leave a piece of it that no longer matches the key.
        self._redact = redact

    def build_request(self, prompt: str, images: list, aspect_ratio: str, image_size: str | None) -> dict:
        parts: list = [{"text": prompt}]
        for data, mime in images:
            parts.append({"inline_data": {"mime_type": mime, "data": base64.b64encode(data).decode("ascii")}})
        image_config = {"aspectRatio": aspect_ratio}
        if image_size:
            image_config["imageSize"] = image_size
        return {
            "contents": [{"role": "user", "parts": parts}],
            # IMAGE only: the field is an exact match, so the model cannot answer with text alone.
            "generationConfig": {"responseModalities": ["IMAGE"], "imageConfig": image_config},
        }

    def make(self, api_model: str, prompt: str, images: list, aspect_ratio: str,
             image_size: str | None = None) -> StillResult:
        url = f"{self._base}/models/{api_model}:generateContent"
        body = self.build_request(prompt, images, aspect_ratio, image_size)
        for attempt in range(len(RETRY_WAITS) + 1):
            try:
                resp = self._t.request("POST", url, headers={"x-goog-api-key": self._key()}, body=body, timeout=600)
                return parse_response(resp)
            except HttpError as exc:
                message = self._redact(_google_message(exc.body))
                if exc.status in RETRY_STATUSES and attempt < len(RETRY_WAITS):
                    wait = RETRY_WAITS[attempt]
                    self._log(f"  Nano Banana answered HTTP {exc.status} ({message[:120]}); "
                              f"not billed, trying again in {wait} s")
                    self._sleep(wait)
                    continue
                raise StillApiError(exc.status, message[:300]) from None
        raise AssertionError("unreachable")


def _google_message(body) -> str:
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return f"{err.get('status', '')} {err.get('message', '')}".strip()
    return str(body)


def parse_response(resp: dict) -> StillResult:
    if not isinstance(resp, dict):
        raise StillRefused("BAD_RESPONSE", "the answer was not JSON")
    feedback = resp.get("promptFeedback") or {}
    if feedback.get("blockReason"):  # prompt blocked: not billed
        raise StillRefused(str(feedback["blockReason"]), str(feedback.get("blockReasonMessage", "")), billed=False)
    candidates = resp.get("candidates") or []
    if not candidates:
        raise StillRefused("NO_CANDIDATES", "the model returned nothing")
    cand = candidates[0]
    parts = (cand.get("content") or {}).get("parts") or []
    image = None
    texts = []
    for part in parts:
        if part.get("thought"):
            continue  # interim "thinking" images and text are not the answer
        blob = part.get("inlineData") or part.get("inline_data")
        if blob and blob.get("data"):
            image = blob  # the last image part is the final one
        elif part.get("text"):
            texts.append(part["text"])
    finish = str(cand.get("finishReason", ""))
    text = " ".join(texts).strip()
    if image is None:
        detail = str(cand.get("finishMessage", "")) or text
        raise StillRefused(finish or "NO_IMAGE", detail[:300])
    mime = image.get("mimeType") or image.get("mime_type") or "image/png"
    return StillResult(
        data=base64.b64decode(image["data"]),
        mime=mime,
        finish_reason=finish,
        usage=resp.get("usageMetadata") or {},
        model_version=str(resp.get("modelVersion", "")),
        text=text[:300],
    )
