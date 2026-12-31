"""A minimal JSON-over-HTTPS transport (urllib), swappable for a fake one in tests.

API calls carry a key, so they never follow a redirect: urllib would send every
header, the key included, on to whatever host the redirect names, even over plain
http. A redirect answer becomes an HttpError instead. Downloads carry no key and
follow redirects only to https:// links.
"""
from __future__ import annotations

import http.client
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
    """No complete answer arrived (DNS, refused, timeout, connection cut mid-answer)."""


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


class _RefuseRedirects(urllib.request.HTTPRedirectHandler):
    """API calls: a redirect is answered as an HTTP error, never followed."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class _HttpsRedirectsOnly(urllib.request.HTTPRedirectHandler):
    """Downloads (no key): follow a redirect only to an https:// link."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not str(newurl).startswith("https://"):
            return None
        return super().redirect_request(req, fp, code, msg, headers, newurl)


# A cut-off answer (IncompleteRead, BadStatusLine) is an http.client.HTTPException,
# not an OSError; it means "no complete answer", like a timeout.
_NO_ANSWER = (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError)


class UrllibTransport:
    def __init__(self, handlers: tuple = ()):
        """`handlers` are extra urllib handlers, for tests (a fake HTTPS server)."""
        self._api = urllib.request.build_opener(_RefuseRedirects, *handlers)
        self._files = urllib.request.build_opener(_HttpsRedirectsOnly, *handlers)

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
            with self._api.open(req, timeout=timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            body = _error_body(exc)
            if 300 <= exc.code < 400:
                body = "the server answered with a redirect; not followed"
            raise HttpError(exc.code, body) from None
        except _NO_ANSWER as exc:
            raise NetworkError(f"{method} {url.split('?')[0]}: {getattr(exc, 'reason', None) or exc!r}") from None
        return _parse(raw) if raw else {}

    def fetch(self, url, timeout=600.0):
        if not url.startswith("https://"):
            raise NetworkError("refusing a non-HTTPS download URL")
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with self._files.open(req, timeout=timeout) as resp:
                data = resp.read(MAX_DOWNLOAD_BYTES + 1)
        except urllib.error.HTTPError as exc:
            exc.close()
            if 300 <= exc.code < 400:
                raise HttpError(exc.code, "download redirect not followed (only https:// links are)") from None
            raise HttpError(exc.code, "download failed") from None
        except _NO_ANSWER as exc:
            raise NetworkError(f"download: {getattr(exc, 'reason', None) or exc!r}") from None
        if len(data) > MAX_DOWNLOAD_BYTES:
            raise NetworkError("download is larger than 1 GiB; refusing")
        return data


def _error_body(exc: urllib.error.HTTPError):
    try:
        return _parse(exc.read())
    except _NO_ANSWER:
        return ""
    finally:
        exc.close()


def _parse(raw: bytes) -> Any:
    text = raw.decode("utf-8", errors="replace")
    try:
        return json.loads(text)
    except ValueError:
        return text
