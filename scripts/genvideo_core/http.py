"""A minimal JSON-over-HTTPS transport (urllib), swappable for a fake one in tests."""
from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Mapping, Protocol

USER_AGENT = "content-studio-genvideo/1"
MAX_DOWNLOAD_BYTES = 1024 * 1024 * 1024  # 1 GiB, far above any 10 s clip


class HttpError(RuntimeError):
    """The server answered with an error status. `body` is the parsed JSON or text."""

    def __init__(self, status: int, body: Any):
        self.status = status
        self.body = body
        super().__init__(f"HTTP {status}: {_short(body)}")


class NetworkError(RuntimeError):
    """The request never got an answer (DNS, refused, timeout)."""


def _short(body: Any, limit: int = 400) -> str:
    text = body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)
    return text if len(text) <= limit else text[:limit] + "..."


class Transport(Protocol):
    def request(
        self, method: str, url: str, headers: Mapping[str, str] | None = None,
        body: Any = None, timeout: float = 120.0,
    ) -> Any:
        """Send JSON, return parsed JSON. Raises HttpError or NetworkError."""

    def fetch(self, url: str, timeout: float = 600.0) -> bytes:
        """GET a file with no auth headers. Raises HttpError or NetworkError."""


class UrllibTransport:
    def request(self, method, url, headers=None, body=None, timeout=120.0):
        if not url.startswith("https://"):
            raise NetworkError("refusing a non-HTTPS URL")
        data = None
        all_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            all_headers["Content-Type"] = "application/json"
        all_headers.update(headers or {})
        req = urllib.request.Request(url, data=data, method=method, headers=all_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            raise HttpError(exc.code, _parse(exc.read())) from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise NetworkError(f"{method} {url.split('?')[0]}: {getattr(exc, 'reason', exc)}") from None
        return _parse(raw) if raw else {}

    def fetch(self, url, timeout=600.0):
        if not url.startswith("https://"):
            raise NetworkError("refusing a non-HTTPS download URL")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read(MAX_DOWNLOAD_BYTES + 1)
        except urllib.error.HTTPError as exc:
            raise HttpError(exc.code, "download failed") from None
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise NetworkError(f"download: {getattr(exc, 'reason', exc)}") from None
        if len(data) > MAX_DOWNLOAD_BYTES:
            raise NetworkError("download is larger than 1 GiB; refusing")
        return data


def _parse(raw: bytes) -> Any:
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except ValueError:
        return text
