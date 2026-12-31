"""Mask keys and signed tokens before any text reaches the screen or a file."""
from __future__ import annotations

import re

MASK = "[redacted]"
# A signed JWT: three base64url segments, the first two starting with '{"' encoded.
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.eyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{10,}")
_AUTH_RE = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._\-+/=]{8,}")
_GOOGLE_KEY_RE = re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")


class Redactor:
    """Replaces every registered secret, and anything shaped like a token, with a mask."""

    def __init__(self) -> None:
        self._secrets: set[str] = set()

    def add(self, value: str) -> None:
        if value and len(value) >= 6:
            self._secrets.add(value)

    def __call__(self, text: str) -> str:
        if not text:
            return text
        for secret in sorted(self._secrets, key=len, reverse=True):
            if secret in text:
                text = text.replace(secret, MASK)
        text = _JWT_RE.sub(MASK, text)
        text = _AUTH_RE.sub(lambda m: f"{m.group(1)} {MASK}", text)
        text = _GOOGLE_KEY_RE.sub(MASK, text)
        return text
