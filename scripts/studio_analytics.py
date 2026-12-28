#!/usr/bin/env python3
"""Private YouTube Studio numbers for every channel, kept out of this public repo.

Standard library only. Nothing here writes a Studio value, a token, or an
OAuth client secret into this repository, its logs, or the public dashboard:

- The OAuth client and the refresh tokens live in the macOS Keychain (the
  default) or in a 0600 file inside the private folder. They are never printed.
- Studio numbers go to the private folder (default
  ~/.content-studio/studio-analytics, mode 0700). Any folder inside a git work
  tree is refused, so the numbers can't be committed by accident. Every
  snapshot carries a marker key that scripts/check_privacy.py rejects anywhere
  in this repo.
- Log lines name a channel slug and a status. They never carry a number, a
  token, or a secret, so the same code is safe in public GitHub Actions logs.

One Google sign-in covers one channel: a brand channel is its own identity,
and a refresh token reads only the channel that was picked on the consent
screen. The sign-in checks which channel Google returned and saves the token
only under that channel.

Commands (the runbook is docs/YT_ANALYTICS_SETUP.md):
  import-client FILE     store the Desktop OAuth client from Google's downloaded JSON
  import-registry FILE   copy the private channel list (names, account letters,
                         public channel ids) into the private folder
  sign-in                one Google consent per channel (--slug, --account, --missing)
  status                 which channels are signed in and how the last fetch went
  fetch                  pull Studio numbers for every signed-in channel
                         (--dry-run: recorded fake Google answers, no network, no writes)
  forget --slug S        revoke one channel at Google, delete its token and its numbers
  schedule / unschedule  turn the daily fetch on or off (macOS launchd); `schedule`
                         runs a copy from the private folder and does one test run
  export-secret-json     alternative path only: pipe the token map into `gh secret set`

A channel whose token can't be refreshed for 7 days loses its stored numbers
and its dead token (Google's developer policy III.D.2.c.2).
"""

from __future__ import annotations

import argparse
import base64
import copy
import hashlib
import json
import os
import plistlib
import re
import secrets
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, Optional, Tuple
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "docs" / "data.json"
FIXTURES_DIR = ROOT / "tests" / "fixtures" / "yt_analytics"
ET_TZ = ZoneInfo("America/New_York")

PRIVATE_DIR_ENV = "STUDIO_ANALYTICS_DIR"
DEFAULT_PRIVATE_DIR = Path.home() / ".content-studio" / "studio-analytics"
REGISTRY_NAME = "channels.json"
TOKEN_FILE_NAME = "tokens.json"
SIGNINS_NAME = "signins.json"
LATEST_NAME = "latest.json"
HISTORY_DIR_NAME = "history"
LOG_NAME = "fetch.log"
# What the last real fetch did (statuses only, never a number); `schedule` reads it.
LAST_RUN_NAME = "last_run.json"
# The daily job runs a copy of this script from here: launchd jobs can't read
# ~/Documents, where the checkout lives (macOS privacy protection).
JOB_BIN_DIR = "bin"
# Every private snapshot carries this key set to true; check_privacy.py rejects
# a tracked file or diff that holds it.
PRIVATE_MARKER_KEY = "content_studio_private_snapshot"
SCHEMA_VERSION = 1

CLIENT_SERVICE = "content-studio.yt-analytics.client"
TOKEN_SERVICE = "content-studio.yt-analytics.refresh-token"
CLIENT_ID_ACCOUNT = "client_id"
CLIENT_SECRET_ACCOUNT = "client_secret"
ENV_CLIENT_ID = "YT_OAUTH_CLIENT_ID"
ENV_CLIENT_SECRET = "YT_OAUTH_CLIENT_SECRET"
ENV_TOKENS_JSON = "YT_ANALYTICS_REFRESH_TOKENS_JSON"
SECURITY_BIN = "/usr/bin/security"
KEYCHAIN_TIMEOUT = 30

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels"
REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
SCOPE_ANALYTICS = "https://www.googleapis.com/auth/yt-analytics.readonly"
SCOPE_YOUTUBE_READONLY = "https://www.googleapis.com/auth/youtube.readonly"
# Final list: a Desktop client can't add scopes later without new sign-ins.
SCOPES = (SCOPE_ANALYTICS, SCOPE_YOUTUBE_READONLY)

USER_AGENT = "content-studio-studio-analytics/1"
REQUEST_TIMEOUT = 30
RETRIES = 3
RETRY_SLEEP = 1.5
SIGN_IN_TIMEOUT = 300

# YouTube Analytics data runs 48 to 72 hours behind, so windows end 3 days back.
DATA_LAG_DAYS = 3
TOTAL_METRICS = (
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "subscribersGained",
    "subscribersLost",
)
CONTENT_TYPE_METRICS = (
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
)
TOP_VIDEO_METRICS = TOTAL_METRICS
TOP_VIDEOS_MAX = 50
LONG_FORM_CONTENT_TYPES = ("VIDEO_ON_DEMAND", "LIVE_STREAM")
REPORT_NAMES = ("totals_28d", "totals_365d", "content_type_365d", "top_videos_28d")
# Per channel: one token refresh, one channel check (1 Data API unit), four reports.
REQUESTS_PER_CHANNEL = 2 + len(REPORT_NAMES)
DEFAULT_MAX_REQUESTS = 200
QUOTA_REASONS = {"quotaExceeded", "rateLimitExceeded", "userRateLimitExceeded", "dailyLimitExceeded"}

LAUNCHD_LABEL = "com.content-studio.studio-analytics"
DEFAULT_SCHEDULE_HOUR = 9
SCHEDULE_TEST_WAIT = 300
SCHEDULE_POLL_SECONDS = 2
# Google's policy III.D.2.c.2: delete the data of a channel whose token can no
# longer be refreshed (within 30 days). After 7 days of failed refreshes, the
# fetch deletes that channel's numbers and its dead token.
UNREFRESHABLE_DELETE_DAYS = 7

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
CHANNEL_ID_RE = re.compile(r"^UC[A-Za-z0-9_-]{22}$")
ACCOUNT_RE = re.compile(r"^[A-Z]$")
# Characters Google uses in client ids, client secrets and refresh tokens. Anything
# else is refused before it reaches the Keychain command line.
SAFE_SECRET_RE = re.compile(r"^[A-Za-z0-9._~+/=-]{1,4096}$")
SAFE_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
DRY_TOKEN_PREFIX = "dry-run-refresh-"
DRY_ACCESS_PREFIX = "dry-run-access-"

# (method, url, body, headers) -> (HTTP status or None on a network error, body bytes).
# typing names, not `X | None`: this alias is evaluated at import, and the Mac's
# built-in python3 is 3.9.
Transport = Callable[[str, str, Optional[bytes], Dict[str, str]], Tuple[Optional[int], bytes]]


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


class StudioError(RuntimeError):
    """A refusal or a setup problem, with a message safe to print."""


# ---------------------------------------------------------------------------
# Private folder
# ---------------------------------------------------------------------------


def git_worktree_of(path: Path) -> Path | None:
    resolved = path.expanduser().resolve()
    for candidate in (resolved, *resolved.parents):
        if (candidate / ".git").exists():
            return candidate
    return None


def resolve_private_dir(raw: str | None = None) -> Path:
    value = raw or os.environ.get(PRIVATE_DIR_ENV) or str(DEFAULT_PRIVATE_DIR)
    path = Path(value).expanduser()
    if not path.is_absolute():
        raise StudioError("the private folder must be an absolute path")
    worktree = git_worktree_of(path)
    if worktree is not None:
        raise StudioError(
            f"refusing a private folder inside the git work tree {worktree}: "
            "Studio numbers and tokens must never be committed"
        )
    return path


def ensure_private_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(path, 0o700)


def write_private_json(path: Path, data: Any) -> None:
    """Write JSON atomically with mode 0600, refusing any path inside a git work tree."""
    worktree = git_worktree_of(path.parent)
    if worktree is not None:
        raise StudioError(f"refusing to write private data inside the git work tree {worktree}")
    ensure_private_dir(path.parent)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=1, ensure_ascii=False, sort_keys=False)
            handle.write("\n")
        os.chmod(tmp, 0o600)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()


def read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None


# ---------------------------------------------------------------------------
# Channel registry: public docs/data.json plus a private file for the rest
# ---------------------------------------------------------------------------


@dataclass
class Channel:
    slug: str
    name: str
    channel_id: str | None
    account: str | None = None
    public: bool = False
    channel_id_guess: str | None = None

    def label(self) -> str:
        account = f", account {self.account}" if self.account else ""
        return f"{self.name} ({self.slug}{account})"


def valid_channel_id(value: Any) -> str | None:
    return value if isinstance(value, str) and CHANNEL_ID_RE.fullmatch(value) else None


def load_registry(data_path: Path = DATA_PATH, registry_path: Path | None = None) -> list[Channel]:
    """Every live YouTube channel: data.json's channels, then the private registry's.

    The private registry (channels.json in the private folder) adds account letters
    and the channels that are not on the public dashboard. Its format:
    {"channels": [{"slug", "name", "account", "channel_id", "channel_id_guess", "status"}]}
    """
    channels: dict[str, Channel] = {}
    data = read_json(data_path) if data_path.exists() else None
    for row in (data or {}).get("channels") or []:
        if not isinstance(row, dict):
            continue
        slug = row.get("slug")
        channel_id = valid_channel_id(row.get("id"))
        if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug) or not channel_id:
            continue
        if row.get("status") == "Terminated":
            continue
        channels[slug] = Channel(slug, str(row.get("name") or slug), channel_id, public=True)

    if registry_path is not None and registry_path.exists():
        private = read_json(registry_path)
        if not isinstance(private, dict):
            raise StudioError(f"{registry_path} is not a JSON object")
        for row in private.get("channels") or []:
            if not isinstance(row, dict):
                continue
            slug = row.get("slug")
            if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug):
                log(f"Skipping a private registry row with an invalid slug: {slug!r}")
                continue
            if row.get("status") == "Terminated":
                channels.pop(slug, None)
                continue
            account = row.get("account")
            account = account if isinstance(account, str) and ACCOUNT_RE.fullmatch(account) else None
            channel_id = valid_channel_id(row.get("channel_id"))
            guess = valid_channel_id(row.get("channel_id_guess"))
            existing = channels.get(slug)
            if existing is not None:
                existing.account = account or existing.account
                if channel_id and existing.channel_id and channel_id != existing.channel_id:
                    log(f"{slug}: the private registry's channel id differs from data.json; using data.json's")
                existing.channel_id = existing.channel_id or channel_id
                continue
            channels[slug] = Channel(
                slug,
                str(row.get("name") or slug),
                channel_id,
                account=account,
                # True for the dashboard's channels that `import-registry` or
                # `schedule` copied in, so a run outside the checkout still knows them.
                public=row.get("public") is True,
                channel_id_guess=guess,
            )
    return list(channels.values())


REGISTRY_ROW_KEYS = ("slug", "name", "account", "channel_id", "channel_id_guess", "status", "public")


def clean_registry_row(row: Any) -> dict[str, Any] | None:
    """Keep only the known registry fields, so a Studio number can't ride along."""
    if not isinstance(row, dict):
        return None
    slug = row.get("slug")
    if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug):
        return None
    clean: dict[str, Any] = {"slug": slug}
    name = row.get("name")
    if isinstance(name, str) and name.strip():
        clean["name"] = name.strip()[:200]
    account = row.get("account")
    if isinstance(account, str) and ACCOUNT_RE.fullmatch(account):
        clean["account"] = account
    for key in ("channel_id", "channel_id_guess"):
        value = valid_channel_id(row.get(key))
        if value:
            clean[key] = value
    if row.get("status") == "Terminated":
        clean["status"] = "Terminated"
    if row.get("public") is True:
        clean["public"] = True
    return clean


def merge_registry(existing: Any, incoming: list[dict[str, Any]]) -> dict[str, Any]:
    """Incoming rows win, except that a channel id confirmed at sign-in is kept."""
    old: dict[str, dict[str, Any]] = {}
    for raw in (existing.get("channels") if isinstance(existing, dict) else None) or []:
        row = clean_registry_row(raw)
        if row is not None:
            old[row["slug"]] = row
    merged: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in incoming:
        if row["slug"] in seen:
            continue
        seen.add(row["slug"])
        previous = old.get(row["slug"]) or {}
        if "channel_id" not in row and previous.get("channel_id"):
            row = {**row, "channel_id": previous["channel_id"]}
            row.pop("channel_id_guess", None)
        merged.append(row)
    merged.extend(row for slug, row in old.items() if slug not in seen)
    return {"channels": merged}


def sync_public_channels(registry: dict[str, Any], data_path: Path = DATA_PATH) -> int:
    """Copy the dashboard's channels (name, public channel id, status) into the private registry.

    Then a run outside the checkout, like the daily job, never needs docs/data.json.
    Returns how many dashboard channels the registry now carries.
    """
    data = read_json(data_path) if data_path.exists() else None
    rows = registry.setdefault("channels", [])
    by_slug = {row.get("slug"): row for row in rows if isinstance(row, dict)}
    count = 0
    for item in (data or {}).get("channels") or []:
        if not isinstance(item, dict):
            continue
        slug = item.get("slug")
        channel_id = valid_channel_id(item.get("id"))
        if not isinstance(slug, str) or not SLUG_RE.fullmatch(slug) or not channel_id:
            continue
        row = by_slug.get(slug)
        if item.get("status") == "Terminated":
            if row is not None:
                row["status"] = "Terminated"
            continue
        if row is None:
            row = {"slug": slug}
            rows.append(row)
            by_slug[slug] = row
        row["name"] = str(item.get("name") or row.get("name") or slug)
        row["channel_id"] = channel_id
        row.pop("channel_id_guess", None)
        row["public"] = True
        count += 1
    return count


def record_channel_id(registry_path: Path, channel: Channel, channel_id: str) -> None:
    """Save a channel id that Gabriel confirmed at sign-in into the private registry."""
    registry = read_json(registry_path) if registry_path.exists() else None
    if not isinstance(registry, dict):
        registry = {"channels": []}
    rows = registry.setdefault("channels", [])
    for row in rows:
        if isinstance(row, dict) and row.get("slug") == channel.slug:
            row["channel_id"] = channel_id
            row.pop("channel_id_guess", None)
            break
    else:
        rows.append({"slug": channel.slug, "name": channel.name, "account": channel.account, "channel_id": channel_id})
    write_private_json(registry_path, registry)
    channel.channel_id = channel_id


# ---------------------------------------------------------------------------
# Secret stores: macOS Keychain (default), a 0600 file, or the environment
# ---------------------------------------------------------------------------


def _check_safe(service: str, account: str, value: str | None = None) -> None:
    if not SAFE_NAME_RE.fullmatch(service) or not SAFE_NAME_RE.fullmatch(account):
        raise StudioError("refusing an unexpected Keychain service or account name")
    if value is not None and not SAFE_SECRET_RE.fullmatch(value):
        raise StudioError("refusing a value with unexpected characters (nothing was stored)")


class KeychainStore:
    """macOS Keychain through /usr/bin/security. Values go in over stdin, never argv."""

    name = "macOS Keychain"

    def __init__(
        self,
        runner: Callable[..., subprocess.CompletedProcess] = subprocess.run,
        keychain: str | None = None,
        security: str = SECURITY_BIN,
    ) -> None:
        self.runner = runner
        self.keychain = keychain
        self.security = security

    def _args(self, *args: str) -> list[str]:
        return [self.security, *args, *([self.keychain] if self.keychain else [])]

    def _run(self, argv: list[str], stdin: str | None = None) -> subprocess.CompletedProcess:
        # A locked keychain makes `security` wait for a password dialog; never hang on it.
        try:
            return self.runner(argv, input=stdin, capture_output=True, text=True, check=False, timeout=KEYCHAIN_TIMEOUT)
        except subprocess.TimeoutExpired:
            raise StudioError("the Keychain did not answer (it may be locked); unlock it and run again") from None

    def get(self, service: str, account: str) -> str | None:
        _check_safe(service, account)
        result = self._run(self._args("find-generic-password", "-s", service, "-a", account, "-w"))
        if result.returncode != 0:
            return None
        value = (result.stdout or "").rstrip("\n")
        return value or None

    def has(self, service: str, account: str) -> bool:
        _check_safe(service, account)
        return self._run(self._args("find-generic-password", "-s", service, "-a", account)).returncode == 0

    def put(self, service: str, account: str, value: str, label: str) -> None:
        _check_safe(service, account, value)
        if not SAFE_NAME_RE.fullmatch(label.replace(" ", "_")):
            raise StudioError("refusing an unexpected Keychain label")
        line = f'add-generic-password -U -s "{service}" -a "{account}" -l "{label}" -w "{value}"'
        if self.keychain:
            line += f' "{self.keychain}"'
        self._run([self.security, "-i"], stdin=line + "\n")
        if self.get(service, account) != value:
            raise StudioError("the Keychain did not keep the value (is the login keychain locked?)")

    def delete(self, service: str, account: str) -> bool:
        _check_safe(service, account)
        return self._run(self._args("delete-generic-password", "-s", service, "-a", account)).returncode == 0


class FileStore:
    """A 0600 JSON file in the private folder, for a Mac without the Keychain path."""

    name = "private token file"

    def __init__(self, path: Path) -> None:
        self.path = path

    def _load(self) -> dict[str, dict[str, str]]:
        if not self.path.exists():
            return {}
        mode = self.path.stat().st_mode & 0o777
        if mode & 0o077:
            os.chmod(self.path, 0o600)
        data = read_json(self.path)
        return data if isinstance(data, dict) else {}

    def get(self, service: str, account: str) -> str | None:
        value = (self._load().get(service) or {}).get(account)
        return value if isinstance(value, str) and value else None

    def has(self, service: str, account: str) -> bool:
        return self.get(service, account) is not None

    def put(self, service: str, account: str, value: str, label: str) -> None:
        _check_safe(service, account, value)
        data = self._load()
        data.setdefault(service, {})[account] = value
        write_private_json(self.path, data)

    def delete(self, service: str, account: str) -> bool:
        data = self._load()
        removed = (data.get(service) or {}).pop(account, None) is not None
        if removed:
            write_private_json(self.path, data)
        return removed


class EnvStore:
    """Read-only: YT_OAUTH_CLIENT_ID, YT_OAUTH_CLIENT_SECRET, YT_ANALYTICS_REFRESH_TOKENS_JSON."""

    name = "environment"

    def __init__(self, environ: dict[str, str] | None = None) -> None:
        self.environ = os.environ if environ is None else environ

    def _tokens(self) -> dict[str, str]:
        raw = (self.environ.get(ENV_TOKENS_JSON) or "").strip()
        if not raw:
            return {}
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        if not isinstance(parsed, dict):
            return {}
        return {k: v for k, v in parsed.items() if isinstance(k, str) and isinstance(v, str) and v}

    def get(self, service: str, account: str) -> str | None:
        if service == CLIENT_SERVICE:
            env = ENV_CLIENT_ID if account == CLIENT_ID_ACCOUNT else ENV_CLIENT_SECRET
            return (self.environ.get(env) or "").strip() or None
        if service == TOKEN_SERVICE:
            return self._tokens().get(account)
        return None

    def has(self, service: str, account: str) -> bool:
        return self.get(service, account) is not None

    def put(self, service: str, account: str, value: str, label: str) -> None:
        raise StudioError("the environment store is read-only; use the Keychain or the private file")

    def delete(self, service: str, account: str) -> bool:
        raise StudioError("the environment store is read-only")


def make_store(kind: str, private_dir: Path, keychain: str | None = None) -> Any:
    if kind == "auto":
        kind = "keychain" if sys.platform == "darwin" and Path(SECURITY_BIN).exists() else "file"
    if kind == "keychain":
        return KeychainStore(keychain=keychain)
    if kind == "file":
        return FileStore(private_dir / TOKEN_FILE_NAME)
    if kind == "env":
        return EnvStore()
    raise StudioError(f"unknown store {kind!r}")


@dataclass(frozen=True)
class OAuthClient:
    client_id: str
    client_secret: str

    def __repr__(self) -> str:  # never show the secret in a traceback
        return "OAuthClient(<hidden>)"


def load_client(store: Any) -> OAuthClient | None:
    for source in (store, EnvStore()):
        client_id = source.get(CLIENT_SERVICE, CLIENT_ID_ACCOUNT)
        oauth_secret = source.get(CLIENT_SERVICE, CLIENT_SECRET_ACCOUNT)
        if client_id and oauth_secret:
            return OAuthClient(client_id, oauth_secret)
    return None


# ---------------------------------------------------------------------------
# HTTP to Google, with a request budget and a stop on quota errors
# ---------------------------------------------------------------------------


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args: Any, **kwargs: Any) -> None:  # never re-send a bearer token
        return None


def urllib_transport(method: str, url: str, data: bytes | None, headers: dict[str, str]) -> tuple[int | None, bytes]:
    opener = urllib.request.build_opener(_NoRedirect)
    request = urllib.request.Request(
        url,
        data=data,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json", **headers},
        method=method,
    )
    try:
        with opener.open(request, timeout=REQUEST_TIMEOUT) as response:
            return int(response.status), response.read()
    except urllib.error.HTTPError as exc:
        try:
            body = exc.read() or b""
        except Exception:  # noqa: BLE001 - error bodies are optional
            body = b""
        return int(exc.code), body
    except (urllib.error.URLError, TimeoutError, OSError):
        return None, b""


def parse_json_bytes(raw: bytes) -> Any | None:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def google_error(payload: Any) -> str:
    """Google's short error reason (invalid_grant, quotaExceeded, ...). Never the message text."""
    if not isinstance(payload, dict):
        return ""
    error = payload.get("error")
    if isinstance(error, str):
        return error
    if isinstance(error, dict):
        for item in error.get("errors") or []:
            if isinstance(item, dict) and isinstance(item.get("reason"), str):
                return item["reason"]
        status = error.get("status")
        if isinstance(status, str):
            return status
    return ""


class QuotaStop(Exception):
    """Raised once the request budget is spent or Google reports a quota limit."""


@dataclass
class Budget:
    max_requests: int
    used: int = 0
    stopped: str | None = None

    def take(self) -> bool:
        if self.stopped:
            return False
        if self.used >= self.max_requests:
            self.stopped = "request_budget"
            return False
        self.used += 1
        return True


class Google:
    def __init__(self, transport: Transport, budget: Budget, sleep: Callable[[float], None] = time.sleep) -> None:
        self.transport = transport
        self.budget = budget
        self.sleep = sleep

    def call(
        self,
        method: str,
        url: str,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
    ) -> tuple[int | None, Any]:
        status: int | None = None
        payload: Any = None
        for attempt in range(1, RETRIES + 1):
            if not self.budget.take():
                raise QuotaStop(self.budget.stopped or "request_budget")
            status, raw = self.transport(method, url, data, dict(headers or {}))
            payload = parse_json_bytes(raw)
            if status == 429 or (status == 403 and google_error(payload) in QUOTA_REASONS):
                self.budget.stopped = "quota"
                raise QuotaStop("quota")
            if (status is None or status >= 500) and attempt < RETRIES:
                self.sleep(RETRY_SLEEP * attempt)
                continue
            return status, payload
        return status, payload


def form(fields: dict[str, str]) -> bytes:
    return urllib.parse.urlencode(fields).encode("utf-8")


FORM_HEADERS = {"Content-Type": "application/x-www-form-urlencoded"}


def refresh_access_token(google: Google, client: OAuthClient, refresh_token: str) -> tuple[str | None, str]:
    status, payload = google.call(
        "POST",
        TOKEN_URL,
        form(
            {
                "client_id": client.client_id,
                "client_secret": client.client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            }
        ),
        FORM_HEADERS,
    )
    if status == 200 and isinstance(payload, dict):
        access = payload.get("access_token")
        if isinstance(access, str) and access:
            return access, "ok"
    return None, google_error(payload) or (f"http_{status}" if status else "network_error")


def authorized_channel(google: Google, access_token: str) -> tuple[dict[str, str] | None, str]:
    """The channel this token reads (channels.list mine=true, 1 Data API unit)."""
    url = CHANNELS_URL + "?" + urllib.parse.urlencode({"part": "snippet", "mine": "true", "maxResults": "5"})
    status, payload = google.call("GET", url, None, {"Authorization": "Bearer " + access_token})
    if status != 200 or not isinstance(payload, dict):
        return None, google_error(payload) or (f"http_{status}" if status else "network_error")
    items = [item for item in payload.get("items") or [] if isinstance(item, dict)]
    if not items:
        return None, "no_channel_on_this_sign_in"
    if len(items) > 1:
        return None, "several_channels_on_one_token"
    channel_id = valid_channel_id(items[0].get("id"))
    if not channel_id:
        return None, "unexpected_channel_id"
    title = str((items[0].get("snippet") or {}).get("title") or "")
    return {"id": channel_id, "title": title}, "ok"


def revoke(transport: Transport, token: str) -> bool:
    status, _ = transport("POST", REVOKE_URL, form({"token": token}), dict(FORM_HEADERS))
    return status == 200


# ---------------------------------------------------------------------------
# Fetch: four reports per channel into the private snapshot
# ---------------------------------------------------------------------------


def analytics_windows(as_of: datetime) -> dict[str, tuple[str, str]]:
    end = as_of.astimezone(ET_TZ).date() - timedelta(days=DATA_LAG_DAYS)
    return {
        "28d": ((end - timedelta(days=27)).isoformat(), end.isoformat()),
        "365d": ((end - timedelta(days=364)).isoformat(), end.isoformat()),
    }


def report_plan(windows: dict[str, tuple[str, str]]) -> list[tuple[str, dict[str, str]]]:
    def base(window: str, metrics: Iterable[str]) -> dict[str, str]:
        start, end = windows[window]
        return {"ids": "channel==MINE", "startDate": start, "endDate": end, "metrics": ",".join(metrics)}

    return [
        ("totals_28d", base("28d", TOTAL_METRICS)),
        ("totals_365d", base("365d", TOTAL_METRICS)),
        ("content_type_365d", {**base("365d", CONTENT_TYPE_METRICS), "dimensions": "creatorContentType"}),
        (
            "top_videos_28d",
            {
                **base("28d", TOP_VIDEO_METRICS),
                "dimensions": "video",
                "sort": "-views",
                "maxResults": str(TOP_VIDEOS_MAX),
            },
        ),
    ]


def parse_table(payload: Any) -> list[dict[str, Any]] | None:
    if not isinstance(payload, dict):
        return None
    headers = [h.get("name") for h in payload.get("columnHeaders") or [] if isinstance(h, dict)]
    rows = payload.get("rows")
    if rows is None:
        return []
    if not isinstance(rows, list):
        return None
    table: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, list) or len(row) != len(headers):
            return None
        table.append(dict(zip(headers, row)))
    return table


def shape_report(name: str, table: list[dict[str, Any]]) -> Any:
    if name.startswith("totals_"):
        return table[0] if table else {}
    if name.startswith("content_type_"):
        shaped: dict[str, dict[str, Any]] = {}
        for row in table:
            kind = str(row.pop("creatorContentType", "UNSPECIFIED"))
            shaped[kind] = row
        return shaped
    return table


def hours(minutes: float) -> float:
    return round(float(minutes) / 60.0 + 1e-12, 1)


def watch_hour_estimates(content_type: dict[str, dict[str, Any]]) -> dict[str, Any]:
    def minutes_for(kinds: Iterable[str]) -> float:
        total = 0.0
        for kind in kinds:
            try:
                total += float((content_type.get(kind) or {}).get("estimatedMinutesWatched") or 0)
            except (TypeError, ValueError):
                continue
        return total

    return {
        "long_form_watch_hours_365d_estimate": hours(minutes_for(LONG_FORM_CONTENT_TYPES)),
        "shorts_watch_hours_365d": hours(minutes_for(("SHORTS",))),
        "watch_hours_note": (
            "Estimate: on-demand plus live minutes from the Analytics API. It includes "
            "private and unlisted plays, which YouTube Partner Program hours leave out."
        ),
    }


def channel_stub(channel: Channel, status: str, reason: str | None = None) -> dict[str, Any]:
    stub: dict[str, Any] = {
        "name": channel.name,
        "account": channel.account,
        "channel_id": channel.channel_id,
        "public_dashboard_channel": channel.public,
        "status": status,
    }
    if reason:
        stub["reason"] = reason
    return stub


def fetch_channel(
    channel: Channel,
    store: Any,
    client: OAuthClient,
    google: Google,
    windows: dict[str, tuple[str, str]],
) -> dict[str, Any]:
    refresh_token = store.get(TOKEN_SERVICE, channel.slug)
    if not refresh_token:
        return channel_stub(channel, "not_signed_in")
    access, reason = refresh_access_token(google, client, refresh_token)
    if not access:
        status = "token_revoked_or_expired" if reason == "invalid_grant" else "token_error"
        return channel_stub(channel, status, reason)
    picked, reason = authorized_channel(google, access)
    if picked is None:
        return channel_stub(channel, "channel_check_failed", reason)
    if channel.channel_id and picked["id"] != channel.channel_id:
        return channel_stub(channel, "wrong_channel", "the token reads a different channel; sign in again")
    result = channel_stub(channel, "ok")
    if not channel.channel_id:
        result["channel_id"] = picked["id"]
    reports: dict[str, Any] = {}
    errors: dict[str, str] = {}
    headers = {"Authorization": "Bearer " + access}
    for name, params in report_plan(windows):
        status, payload = google.call("GET", REPORTS_URL + "?" + urllib.parse.urlencode(params), None, headers)
        table = parse_table(payload) if status == 200 else None
        if table is None:
            errors[name] = google_error(payload) or (f"http_{status}" if status else "network_error")
            continue
        reports[name] = shape_report(name, table)
    result["reports"] = reports
    if "content_type_365d" in reports:
        result.update(watch_hour_estimates(reports["content_type_365d"]))
    if errors:
        result["report_errors"] = errors
        result["status"] = "partial" if reports else "reports_failed"
    return result


def run_fetch(
    channels: list[Channel],
    store: Any,
    client: OAuthClient,
    transport: Transport,
    as_of: datetime,
    max_requests: int = DEFAULT_MAX_REQUESTS,
    emit: Callable[[str], None] = log,
    sleep: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    budget = Budget(max_requests)
    google = Google(transport, budget, sleep)
    windows = analytics_windows(as_of)
    snapshot: dict[str, Any] = {
        PRIVATE_MARKER_KEY: True,
        "schema_version": SCHEMA_VERSION,
        "privacy": "YouTube Studio numbers. Private: never commit, publish, or paste into a public place.",
        "pulled_at": as_of.astimezone(ET_TZ).replace(microsecond=0).isoformat(),
        "windows": {key: {"start": start, "end": end} for key, (start, end) in windows.items()},
        "channels": {},
    }
    for channel in channels:
        if budget.stopped:
            result = channel_stub(channel, f"skipped_{budget.stopped}")
        else:
            try:
                result = fetch_channel(channel, store, client, google, windows)
            except QuotaStop as stop:
                result = channel_stub(channel, f"skipped_{stop}")
            except StudioError as exc:
                result = channel_stub(channel, "error", str(exc))
            except Exception as exc:  # noqa: BLE001 - one channel never stops the others
                result = channel_stub(channel, "error", exc.__class__.__name__)
        snapshot["channels"][channel.slug] = result
        emit(f"{channel.slug}: {result['status']}")
    snapshot["requests_used"] = budget.used
    snapshot["stopped"] = budget.stopped
    return snapshot


def save_snapshot(private_dir: Path, snapshot: dict[str, Any]) -> Path:
    day = str(snapshot.get("pulled_at") or "")[:10] or date.today().isoformat()
    write_private_json(private_dir / LATEST_NAME, snapshot)
    history = private_dir / HISTORY_DIR_NAME / f"{day}.json"
    write_private_json(history, snapshot)
    return history


def expire_unrefreshable(
    private_dir: Path,
    snapshot: dict[str, Any],
    store: Any,
    as_of: datetime,
    grace_days: int = UNREFRESHABLE_DELETE_DAYS,
) -> list[str]:
    """Delete the numbers of a channel whose token can't be refreshed any more.

    Google's policy III.D.2.c.2 asks for this within 30 days. The first failed
    refresh starts the clock in signins.json, which leaves room to sign in again;
    after grace_days the channel's numbers and its dead token are deleted.
    Returns the slugs whose numbers were deleted.
    """
    path = private_dir / SIGNINS_NAME
    signins = read_json(path) if path.exists() else None
    signins = signins if isinstance(signins, dict) else {}
    today = as_of.astimezone(ET_TZ).date()
    changed = False
    expired: list[str] = []
    for slug, row in (snapshot.get("channels") or {}).items():
        status = (row or {}).get("status")
        entry = signins.get(slug)
        if status == "token_revoked_or_expired":
            if not isinstance(entry, dict):
                entry = signins[slug] = {}
            try:
                since = date.fromisoformat(str(entry.get("unrefreshable_since")))
            except ValueError:
                since = today
                entry["unrefreshable_since"] = today.isoformat()
                changed = True
            if (today - since).days >= grace_days:
                expired.append(slug)
        elif status in {"ok", "partial"} and isinstance(entry, dict) and "unrefreshable_since" in entry:
            del entry["unrefreshable_since"]
            changed = True
    if changed:
        write_private_json(path, signins)
    for slug in expired:
        forget_channel_data(private_dir, slug)  # also drops its signins.json entry
        try:
            store.delete(TOKEN_SERVICE, slug)
        except StudioError:
            pass  # the read-only environment store
        log(f"{slug}: numbers deleted after revoke (its access could not be refreshed for {grace_days} days)")
    return expired


def forget_channel_data(private_dir: Path, slug: str) -> int:
    """Remove one channel from every stored snapshot. Returns how many files changed."""
    changed = 0
    paths = [private_dir / LATEST_NAME, *sorted((private_dir / HISTORY_DIR_NAME).glob("*.json"))]
    for path in paths:
        data = read_json(path) if path.exists() else None
        if isinstance(data, dict) and slug in (data.get("channels") or {}):
            del data["channels"][slug]
            write_private_json(path, data)
            changed += 1
    signins = read_json(private_dir / SIGNINS_NAME) if (private_dir / SIGNINS_NAME).exists() else None
    if isinstance(signins, dict) and slug in signins:
        del signins[slug]
        write_private_json(private_dir / SIGNINS_NAME, signins)
    return changed


# ---------------------------------------------------------------------------
# Recorded fake Google answers: --dry-run and the tests. No network.
# ---------------------------------------------------------------------------


class FakeGoogle:
    """Replays tests/fixtures/yt_analytics/*.json. Fake tokens map to registry channels."""

    def __init__(self, channels: list[Channel], fixtures_dir: Path = FIXTURES_DIR) -> None:
        self.answers = {
            name: read_json(fixtures_dir / f"{name}.json")
            for name in ("token_refresh", "channels_mine", "report_totals", "report_content_type", "report_top_videos")
        }
        missing = [name for name, answer in self.answers.items() if not isinstance(answer, dict)]
        if missing:
            raise StudioError(f"missing recorded fake answers: {', '.join(missing)}")
        self.channel_ids = {
            channel.slug: channel.channel_id or "UC" + hashlib.sha256(channel.slug.encode()).hexdigest()[:22]
            for channel in channels
        }
        self.calls: list[tuple[str, str]] = []

    def __call__(self, method: str, url: str, data: bytes | None, headers: dict[str, str]) -> tuple[int | None, bytes]:
        self.calls.append((method, url))
        if url == TOKEN_URL:
            fields = urllib.parse.parse_qs((data or b"").decode("utf-8"))
            slug = (fields.get("refresh_token") or [""])[0].removeprefix(DRY_TOKEN_PREFIX)
            if slug not in self.channel_ids:
                return 400, json.dumps({"error": "invalid_grant"}).encode()
            answer = copy.deepcopy(self.answers["token_refresh"])
            answer["access_token"] = DRY_ACCESS_PREFIX + slug
            return 200, json.dumps(answer).encode()
        slug = headers.get("Authorization", "").removeprefix("Bearer ").removeprefix(DRY_ACCESS_PREFIX)
        if slug not in self.channel_ids:
            return 401, json.dumps({"error": {"code": 401, "status": "UNAUTHENTICATED"}}).encode()
        if url.startswith(CHANNELS_URL):
            answer = copy.deepcopy(self.answers["channels_mine"])
            answer["items"][0]["id"] = self.channel_ids[slug]
            return 200, json.dumps(answer).encode()
        if url.startswith(REPORTS_URL):
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            dimensions = (query.get("dimensions") or [""])[0]
            name = {"": "report_totals", "creatorContentType": "report_content_type", "video": "report_top_videos"}.get(
                dimensions
            )
            if name is None:
                return 400, json.dumps({"error": {"code": 400, "status": "INVALID_ARGUMENT"}}).encode()
            return 200, json.dumps(self.answers[name]).encode()
        return 404, b"{}"


class DryRunStore:
    """Fake refresh tokens for every channel, so a dry run exercises the whole path."""

    name = "dry-run store"

    def get(self, service: str, account: str) -> str | None:
        return DRY_TOKEN_PREFIX + account if service == TOKEN_SERVICE else None

    def has(self, service: str, account: str) -> bool:
        return service == TOKEN_SERVICE


# ---------------------------------------------------------------------------
# Sign-in: loopback redirect, PKCE, scope check, channel check
# ---------------------------------------------------------------------------


def pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def authorization_url(client_id: str, redirect_uri: str, state: str, challenge: str) -> str:
    return AUTH_URL + "?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": " ".join(SCOPES),
            "access_type": "offline",
            # Always show the account chooser and a fresh consent, so each run can
            # pick a different Google account and brand channel.
            "prompt": "consent select_account",
            "state": state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )


class _CallbackHandler(BaseHTTPRequestHandler):
    server: "_CallbackServer"

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def do_GET(self) -> None:  # noqa: N802
        params = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
        error = (params.get("error") or [""])[0]
        state = (params.get("state") or [""])[0]
        code = (params.get("code") or [""])[0]
        if not (error or state or code):
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if error:
            self.server.result = {"error": error}
            body = b"Sign-in did not finish. You can close this tab."
        elif not secrets.compare_digest(state, self.server.expected_state):
            self.server.result = {"error": "state_mismatch"}
            body = b"Sign-in state did not match. You can close this tab."
        elif not code:
            self.server.result = {"error": "missing_code"}
            body = b"Google sent no code. You can close this tab."
        else:
            self.server.result = {"code": code}
            body = b"Signed in. You can close this tab and go back to the terminal."
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class _CallbackServer(HTTPServer):
    expected_state: str
    result: dict[str, str] | None


class LoopbackReceiver:
    """Waits on 127.0.0.1 at a free port for Google's redirect (no port to register)."""

    def __init__(self, state: str, port: int = 0) -> None:
        self.server = _CallbackServer(("127.0.0.1", port), _CallbackHandler)
        self.server.expected_state = state
        self.server.result = None
        self.server.timeout = 1.0

    @property
    def redirect_uri(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def wait(self, timeout: float) -> dict[str, str]:
        deadline = time.monotonic() + timeout
        try:
            while self.server.result is None and time.monotonic() < deadline:
                self.server.handle_request()
        finally:
            self.server.server_close()
        return self.server.result or {"error": "timed_out"}


@dataclass
class SignInDeps:
    transport: Transport = urllib_transport
    open_url: Callable[[str], bool] = lambda url: webbrowser.open(url, new=1, autoraise=True)
    receiver_factory: Callable[[str], Any] = LoopbackReceiver
    ask: Callable[[str], str] = input
    emit: Callable[[str], None] = log
    timeout: float = SIGN_IN_TIMEOUT
    now: Callable[[], datetime] = lambda: datetime.now(ET_TZ)


def is_yes(answer: str) -> bool:
    return answer.strip().lower() in {"y", "yes"}


def decide_target(
    channel: Channel,
    picked: dict[str, str],
    channels: list[Channel],
    deps: SignInDeps,
) -> Channel | None:
    picked_id, title = picked["id"], picked["title"]
    if channel.channel_id == picked_id:
        return channel
    other = next((c for c in channels if c.channel_id == picked_id), None)
    if other is not None and other.slug != channel.slug:
        deps.emit(f"You picked '{title}', which is {other.name}, not {channel.name}.")
        if is_yes(deps.ask(f"Save this sign-in for {other.name} instead? [y/N] ")):
            return other
        return None
    if channel.channel_id is None:
        guess = f" The registry guessed {channel.channel_id_guess}." if channel.channel_id_guess else ""
        deps.emit(f"Google says you picked '{title}' ({picked_id}).{guess}")
        return channel if is_yes(deps.ask(f"Is this {channel.name}? [y/N] ")) else None
    deps.emit(f"You picked '{title}' ({picked_id}), not {channel.name} ({channel.channel_id}).")
    return None


def exchange_code(
    google: Google, client: OAuthClient, code: str, verifier: str, redirect_uri: str
) -> tuple[dict[str, Any] | None, str]:
    status, payload = google.call(
        "POST",
        TOKEN_URL,
        form(
            {
                "code": code,
                "client_id": client.client_id,
                "client_secret": client.client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": verifier,
            }
        ),
        FORM_HEADERS,
    )
    if status == 200 and isinstance(payload, dict):
        return payload, "ok"
    return None, google_error(payload) or (f"http_{status}" if status else "network_error")


def sign_in_channel(
    channel: Channel,
    channels: list[Channel],
    client: OAuthClient,
    store: Any,
    private_dir: Path,
    deps: SignInDeps,
) -> tuple[str, Channel | None]:
    """One Google consent. Returns (outcome, channel saved or None). Never prints a token."""
    state = secrets.token_urlsafe(24)
    verifier, challenge = pkce_pair()
    receiver = deps.receiver_factory(state)
    url = authorization_url(client.client_id, receiver.redirect_uri, state, challenge)
    deps.emit(
        f"Sign-in for {channel.label()}: in the browser, choose the Google account, then pick "
        f"the channel '{channel.name}'. If Google says the app isn't verified, click Advanced, then Go to the app."
    )
    if not deps.open_url(url):
        deps.emit("Open this address in a browser:")
        deps.emit(url)
    callback = receiver.wait(deps.timeout)
    if callback.get("error"):
        return f"not_saved: {callback['error']}", None

    google = Google(deps.transport, Budget(10))
    payload, reason = exchange_code(google, client, callback["code"], verifier, receiver.redirect_uri)
    if payload is None:
        return f"not_saved: token exchange failed ({reason})", None
    refresh_token = payload.get("refresh_token")
    bearer = payload.get("access_token")
    if not isinstance(refresh_token, str) or not refresh_token or not isinstance(bearer, str) or not bearer:
        return "not_saved: Google returned no refresh token", None
    granted = set(str(payload.get("scope") or "").split())
    missing = [scope.rsplit("/", 1)[-1] for scope in SCOPES if scope not in granted]
    if missing:
        # Not revoked: the grant may belong to a channel whose saved token would die with it.
        return f"not_saved: these permissions were unticked: {', '.join(missing)}. Run again and keep both ticked", None

    picked, reason = authorized_channel(google, bearer)
    if picked is None:
        revoke(deps.transport, refresh_token)
        return f"not_saved: {reason}", None
    target = decide_target(channel, picked, channels, deps)
    if target is None:
        registered = any(c.channel_id == picked["id"] for c in channels)
        if not registered:
            # An unwanted grant for a channel outside the registry: take it back at Google.
            revoke(deps.transport, refresh_token)
        return "not_saved: wrong channel picked", None

    store.put(TOKEN_SERVICE, target.slug, refresh_token, f"content-studio YouTube Analytics {target.slug}")
    if target.channel_id is None:
        record_channel_id(private_dir / REGISTRY_NAME, target, picked["id"])
    signins_path = private_dir / SIGNINS_NAME
    signins = read_json(signins_path) if signins_path.exists() else None
    signins = signins if isinstance(signins, dict) else {}
    signins[target.slug] = {
        "channel_id": picked["id"],
        "account": target.account,
        "signed_in_at": deps.now().replace(microsecond=0).isoformat(),
        "store": store.name,
    }
    write_private_json(signins_path, signins)
    return "saved", target


# ---------------------------------------------------------------------------
# macOS launchd: the daily fetch switch
# ---------------------------------------------------------------------------


def launchd_plist(private_dir: Path, hour: int, script: Path, python: str, store: str) -> dict[str, Any]:
    return {
        "Label": LAUNCHD_LABEL,
        "ProgramArguments": [
            python,
            "-I",
            str(script),
            "fetch",
            "--private-dir",
            str(private_dir),
            "--store",
            store,
        ],
        "StartCalendarInterval": {"Hour": hour, "Minute": 15},
        "RunAtLoad": False,
        "StandardOutPath": str(private_dir / LOG_NAME),
        "StandardErrorPath": str(private_dir / LOG_NAME),
    }


def launchd_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LAUNCHD_LABEL}.plist"


def is_macos() -> bool:
    return sys.platform == "darwin"


def install_job_script(private_dir: Path) -> Path:
    """Copy this script into the private folder for the daily job.

    macOS privacy protection keeps launchd jobs out of ~/Documents, where the
    checkout lives, so the job runs this copy and reads only the private folder.
    """
    bin_dir = private_dir / JOB_BIN_DIR
    if git_worktree_of(bin_dir) is not None:
        raise StudioError("refusing to put the daily job inside a git work tree")
    ensure_private_dir(bin_dir)
    target = bin_dir / Path(__file__).name
    tmp = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        shutil.copyfile(Path(__file__).resolve(), tmp)
        os.chmod(tmp, 0o600)
        os.replace(tmp, target)
    finally:
        if tmp.exists():
            tmp.unlink()
    return target


def read_last_run(private_dir: Path) -> dict[str, Any] | None:
    path = private_dir / LAST_RUN_NAME
    run = read_json(path) if path.exists() else None
    return run if isinstance(run, dict) else None


def record_last_run(private_dir: Path, code: int, summary: dict[str, Any]) -> None:
    """Statuses only, never a number: what the last real fetch did."""
    try:
        write_private_json(
            private_dir / LAST_RUN_NAME,
            {
                "run_id": secrets.token_hex(8),
                "finished_at": datetime.now(ET_TZ).replace(microsecond=0).isoformat(),
                "exit_code": code,
                **summary,
            },
        )
    except (OSError, StudioError) as exc:
        log(f"Could not record the run: {exc.__class__.__name__}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def split_slugs(values: list[str] | None) -> list[str]:
    slugs: list[str] = []
    for value in values or []:
        for part in value.split(","):
            part = part.strip()
            if part and part not in slugs:
                slugs.append(part)
    return slugs


def context(args: argparse.Namespace) -> tuple[Path, list[Channel], Any]:
    private_dir = resolve_private_dir(args.private_dir)
    channels = load_registry(DATA_PATH, private_dir / REGISTRY_NAME)
    store = make_store(args.store, private_dir, getattr(args, "keychain", None))
    return private_dir, channels, store


def cmd_import_client(args: argparse.Namespace) -> int:
    private_dir, _, store = context(args)
    path = Path(args.file).expanduser()
    payload = read_json(path)
    if not isinstance(payload, dict):
        log("That file is not Google's client JSON.")
        return 1
    if "installed" not in payload:
        kind = "a Web application" if "web" in payload else "not a Desktop app"
        log(f"That client is {kind} client. Create an OAuth client of type Desktop app instead.")
        return 1
    installed = payload.get("installed") or {}
    client_id = installed.get("client_id")
    oauth_secret = installed.get("client_secret")
    if not isinstance(client_id, str) or not isinstance(oauth_secret, str) or not client_id or not oauth_secret:
        log("The client JSON has no client id or secret.")
        return 1
    store.put(CLIENT_SERVICE, CLIENT_ID_ACCOUNT, client_id, "content-studio YouTube Analytics client id")
    store.put(CLIENT_SERVICE, CLIENT_SECRET_ACCOUNT, oauth_secret, "content-studio YouTube Analytics client secret")
    log(f"Stored the Desktop OAuth client in the {store.name}. Nothing secret was printed.")
    if git_worktree_of(path.parent) is not None:
        log("That file sits inside a git checkout: delete it now so it can't be committed.")
    else:
        log("Move the downloaded client file to the Trash now; the stored copy is enough.")
    return 0


def cmd_import_registry(args: argparse.Namespace) -> int:
    """Copy the private channel list (names, account letters, public channel ids) into the private folder."""
    private_dir = resolve_private_dir(args.private_dir)
    payload = read_json(Path(args.file).expanduser())
    if not isinstance(payload, dict) or not isinstance(payload.get("channels"), list):
        log('That file is not a channel list: it needs a "channels" array.')
        return 1
    if PRIVATE_MARKER_KEY in payload:
        log("That file is a Studio snapshot, not a channel list.")
        return 1
    rows = [row for row in (clean_registry_row(raw) for raw in payload["channels"]) if row is not None]
    skipped = len(payload["channels"]) - len(rows)
    if not rows:
        log("No valid channel rows; nothing saved.")
        return 1
    registry_path = private_dir / REGISTRY_NAME
    existing = read_json(registry_path) if registry_path.exists() else None
    merged = merge_registry(existing, rows)
    public = sync_public_channels(merged, DATA_PATH)
    write_private_json(registry_path, merged)

    channels = load_registry(DATA_PATH, registry_path)
    per_account: dict[str, int] = {}
    for channel in channels:
        per_account[channel.account or "?"] = per_account.get(channel.account or "?", 0) + 1
    counts = ", ".join(f"{letter} {count}" for letter, count in sorted(per_account.items()))
    log(f"Saved the channel list: {len(channels)} live channels, {public} of them on the dashboard ({counts}).")
    if skipped:
        log(f"Skipped {skipped} row(s) with no valid slug.")
    no_letter = [c.slug for c in channels if not c.account]
    if no_letter:
        log("No account letter yet (--account won't find these): " + ", ".join(no_letter))
    no_id = [c.slug for c in channels if not c.channel_id]
    if no_id:
        log(f"{len(no_id)} channel(s) have no confirmed channel id; the sign-in asks and records it.")
    return 0


def select_channels(args: argparse.Namespace, channels: list[Channel], store: Any) -> list[Channel]:
    slugs = split_slugs(args.slug)
    if not slugs and not args.account and not args.missing:
        raise StudioError("say which channels: --slug SLUG, --account LETTER, or --missing")
    by_slug = {c.slug: c for c in channels}
    unknown = [slug for slug in slugs if slug not in by_slug]
    if unknown:
        raise StudioError(f"not in the channel registry: {', '.join(unknown)}")
    selected = [by_slug[slug] for slug in slugs] if slugs else list(channels)
    if args.account:
        letter = args.account.strip().upper()
        if not ACCOUNT_RE.fullmatch(letter):
            raise StudioError(f"an account letter is one letter, like N; got {args.account!r}")
        matching = [c for c in selected if c.account == letter]
        if not matching:
            if slugs:
                raise StudioError(f"none of those channels has account letter {letter}")
            letters = ", ".join(sorted({c.account for c in channels if c.account})) or "none"
            raise StudioError(f"no channel has account letter {letter} (letters in the channel list: {letters})")
        selected = matching
    if args.missing:
        selected = [c for c in selected if not store.has(TOKEN_SERVICE, c.slug)]
    return selected


def cmd_sign_in(args: argparse.Namespace, deps: SignInDeps | None = None) -> int:
    deps = deps or SignInDeps(timeout=args.timeout)
    if args.no_browser:
        deps.open_url = lambda url: False
    private_dir, channels, store = context(args)
    if not (private_dir / REGISTRY_NAME).exists():
        log(
            "The channel list isn't in the private folder yet, so only the dashboard's channels are known "
            "and none has an account letter. Nothing was signed in. Claude copies the list first "
            "(docs/YT_ANALYTICS_SETUP.md, step 9: import-registry)."
        )
        return 1
    client = load_client(store)
    if client is None:
        log("No OAuth client yet. Run: python3 scripts/studio_analytics.py import-client <downloaded client JSON>")
        return 1
    selected = select_channels(args, channels, store)
    if not selected:  # only --missing can empty a selection; the other filters stop with a reason
        log("Nothing to sign in: every selected channel already has a token.")
        return 0
    log(f"{len(selected)} sign-in(s), one per channel. Tokens go to the {store.name}; none is shown.")
    saved: list[str] = []
    not_saved: list[str] = []
    for index, channel in enumerate(selected, start=1):
        if len(selected) > 1:
            answer = deps.ask(f"[{index}/{len(selected)}] Press Enter to sign in {channel.label()}, or type s to skip: ")
            if answer.strip().lower() == "s":
                not_saved.append(f"{channel.slug} (skipped)")
                continue
        try:
            outcome, target = sign_in_channel(channel, channels, client, store, private_dir, deps)
        except (QuotaStop, StudioError) as exc:
            outcome, target = f"not_saved: {exc}", None
        if target is not None:
            saved.append(target.slug)
            deps.emit(f"Saved {target.label()}.")
        else:
            not_saved.append(f"{channel.slug} ({outcome.removeprefix('not_saved: ')})")
            deps.emit(f"{channel.slug}: {outcome}")
    deps.emit(f"Saved {len(saved)} of {len(selected)}.")
    if not_saved:
        deps.emit("Not saved: " + "; ".join(not_saved))
        deps.emit("Run again with --missing to retry only those.")
    return 0 if not not_saved else 1


def cmd_status(args: argparse.Namespace) -> int:
    private_dir, channels, store = context(args)
    client = load_client(store)
    latest = read_json(private_dir / LATEST_NAME) if (private_dir / LATEST_NAME).exists() else None
    last = (latest or {}).get("channels") or {}
    signins = read_json(private_dir / SIGNINS_NAME) if (private_dir / SIGNINS_NAME).exists() else None
    signins = signins if isinstance(signins, dict) else {}
    print(f"OAuth client: {'stored' if client else 'missing'} ({store.name})")
    print(f"Private folder: {private_dir}")
    if not (private_dir / REGISTRY_NAME).exists():
        print("Channel list: not in the private folder yet (import-registry); only the dashboard's channels show.")
    per_account: dict[str, list[int]] = {}
    for channel in channels:
        signed = store.has(TOKEN_SERVICE, channel.slug)
        bucket = per_account.setdefault(channel.account or "?", [0, 0])
        bucket[0] += int(signed)
        bucket[1] += 1
        status = (last.get(channel.slug) or {}).get("status") or "-"
        since = (signins.get(channel.slug) or {}).get("unrefreshable_since")
        note = f"  access lost since {since}: sign in again within {UNREFRESHABLE_DELETE_DAYS} days" if since else ""
        print(
            f"{channel.slug:34} account {channel.account or '?'}  "
            f"{'signed in' if signed else 'not signed in':14} last fetch: {status}{note}"
        )
    summary = ", ".join(f"{account}: {done}/{total}" for account, (done, total) in sorted(per_account.items()))
    print(f"Signed in per account: {summary}")
    if latest:
        print(f"Last fetch: {latest.get('pulled_at')}, {latest.get('requests_used')} requests")
    run = read_last_run(private_dir)
    if run:
        print(f"Last run: {run.get('finished_at')}, {run.get('result')}, exit code {run.get('exit_code')}")
    return 0


def cmd_fetch(args: argparse.Namespace, transport: Transport | None = None, now: datetime | None = None) -> int:
    as_of = now or datetime.now(ET_TZ)
    if args.dry_run:
        channels = load_registry(DATA_PATH, None)
        try:
            private_dir = resolve_private_dir(args.private_dir)
            channels = load_registry(DATA_PATH, private_dir / REGISTRY_NAME)
        except StudioError:
            pass
        fake = FakeGoogle(channels)
        log(
            f"Dry run: {len(channels)} channels x {REQUESTS_PER_CHANNEL} requests "
            f"= {len(channels) * REQUESTS_PER_CHANNEL} of the {args.max_requests}-request budget. "
            "Recorded fake Google answers; no network, nothing written."
        )
        snapshot = run_fetch(
            channels, DryRunStore(), OAuthClient("dry-run-client", "dry-run-secret"), fake, as_of, args.max_requests,
            sleep=lambda _: None,
        )
        ok = sum(1 for row in snapshot["channels"].values() if row["status"] == "ok")
        log(f"Dry run finished: {ok} of {len(channels)} channels ok, {snapshot['requests_used']} fake requests.")
        return 0 if ok == len(channels) else 1

    private_dir = resolve_private_dir(args.private_dir)
    summary: dict[str, Any] = {"result": "stopped"}
    code = 1
    try:
        code = fetch_into(args, private_dir, transport, as_of, summary)
        return code
    except StudioError as exc:
        summary["result"] = f"stopped: {exc}"
        raise
    finally:
        record_last_run(private_dir, code, summary)


def fetch_into(
    args: argparse.Namespace,
    private_dir: Path,
    transport: Transport | None,
    as_of: datetime,
    summary: dict[str, Any],
) -> int:
    channels = load_registry(DATA_PATH, private_dir / REGISTRY_NAME)
    store = make_store(args.store, private_dir, getattr(args, "keychain", None))
    client = load_client(store)
    if client is None:
        summary["result"] = "no_oauth_client"
        log("No OAuth client yet; nothing fetched. See docs/YT_ANALYTICS_SETUP.md.")
        return 1
    signed = [c for c in channels if store.has(TOKEN_SERVICE, c.slug)]
    if not signed:
        summary["result"] = "no_channel_signed_in"
        log("No channel is signed in yet; nothing fetched.")
        return 0
    snapshot = run_fetch(signed, store, client, transport or urllib_transport, as_of, args.max_requests)
    save_snapshot(private_dir, snapshot)
    deleted = expire_unrefreshable(private_dir, snapshot, store, as_of)
    ok = sum(1 for row in snapshot["channels"].values() if row["status"] in {"ok", "partial"})
    summary.update(
        result="saved",
        statuses={slug: row["status"] for slug, row in snapshot["channels"].items()},
        requests_used=snapshot["requests_used"],
        deleted_after_revoke=deleted,
    )
    log(f"Saved the private snapshot ({ok} of {len(signed)} channels, {snapshot['requests_used']} requests).")
    return 0 if ok else 1


def cmd_forget(args: argparse.Namespace, transport: Transport | None = None) -> int:
    private_dir, channels, store = context(args)
    slugs = split_slugs(args.slug)
    if not slugs:
        log("Say which channel: --slug SLUG")
        return 1
    for slug in slugs:
        if not SLUG_RE.fullmatch(slug):
            log(f"{slug}: not a valid slug")
            return 1
        token = store.get(TOKEN_SERVICE, slug)
        revoked = False
        if token and not args.keep_grant:
            revoked = revoke(transport or urllib_transport, token)
        deleted = store.delete(TOKEN_SERVICE, slug) if token else False
        files = forget_channel_data(private_dir, slug)
        log(
            f"{slug}: grant {'revoked at Google' if revoked else 'not revoked'}, "
            f"token {'deleted' if deleted else 'not found'}, numbers removed from {files} file(s)."
        )
    return 0


def cmd_schedule(
    args: argparse.Namespace,
    runner: Callable[..., Any] = subprocess.run,
    sleep: Callable[[float], None] = time.sleep,
) -> int:
    """Install the daily job, then start one run now and report how it went.

    The job runs a copy of this script from the private folder and reads only
    that folder, because launchd jobs can't read ~/Documents (inferred: macOS
    privacy protection), where the checkout lives.
    """
    if not is_macos():
        log("The daily switch uses macOS launchd.")
        return 1
    private_dir = resolve_private_dir(args.private_dir)
    registry_path = private_dir / REGISTRY_NAME
    registry = read_json(registry_path) if registry_path.exists() else None
    if not isinstance(registry, dict):
        log("The channel list isn't in the private folder yet (import-registry); nothing is scheduled.")
        return 1
    sync_public_channels(registry, DATA_PATH)
    write_private_json(registry_path, registry)
    script = install_job_script(private_dir)
    plist = launchd_plist(private_dir, args.hour, script, sys.executable, args.store)
    path = launchd_plist_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(plistlib.dumps(plist))
    domain = f"gui/{os.getuid()}"
    job = f"{domain}/{LAUNCHD_LABEL}"
    runner(["launchctl", "bootout", job], capture_output=True, check=False)
    result = runner(["launchctl", "bootstrap", domain, str(path)], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        path.unlink(missing_ok=True)
        log("launchctl refused the daily job; nothing is scheduled.")
        return 1

    before = (read_last_run(private_dir) or {}).get("run_id")
    runner(["launchctl", "kickstart", job], capture_output=True, check=False)
    run = None
    for _ in range(max(1, int(args.wait // SCHEDULE_POLL_SECONDS))):
        sleep(SCHEDULE_POLL_SECONDS)
        latest = read_last_run(private_dir)
        if latest and latest.get("run_id") != before:
            run = latest
            break
    log_path = private_dir / LOG_NAME
    if run is None:
        runner(["launchctl", "bootout", job], capture_output=True, check=False)
        path.unlink(missing_ok=True)
        log(
            f"The test run didn't finish within {args.wait:g} seconds, so the daily job is off again. "
            f"Its output is in {log_path}. 'Operation not permitted' there means macOS blocked a file it needed."
        )
        return 1
    statuses = run.get("statuses") or {}
    outcome = ", ".join(f"{slug}: {status}" for slug, status in statuses.items()) or str(run.get("result"))
    if run.get("exit_code") != 0:
        log(
            f"The daily job is on (every day at {args.hour}:15), but its test run failed: {outcome}. "
            f"See {log_path}. Turn it off with: unschedule"
        )
        return 1
    log(f"The daily fetch is on: every day at {args.hour}:15 local time. Test run: {outcome}. Turn it off with: unschedule")
    return 0


def cmd_unschedule(args: argparse.Namespace) -> int:
    path = launchd_plist_path()
    subprocess.run(["launchctl", "bootout", f"gui/{os.getuid()}/{LAUNCHD_LABEL}"], capture_output=True, check=False)
    path.unlink(missing_ok=True)
    log("The daily fetch is off.")
    return 0


def cmd_export_secret_json(args: argparse.Namespace) -> int:
    if sys.stdout.isatty():
        log(
            "Refusing to show tokens on the screen. Pipe it instead: "
            "python3 scripts/studio_analytics.py export-secret-json | "
            "gh secret set YT_ANALYTICS_REFRESH_TOKENS_JSON --repo cuztomizer/content-studio"
        )
        return 1
    _, channels, store = context(args)
    tokens = {}
    for channel in channels:
        if channel.public:  # only the public dashboard's channels ever leave this Mac
            token = store.get(TOKEN_SERVICE, channel.slug)
            if token:
                tokens[channel.slug] = token
    if not tokens:
        log("No public-dashboard channel has a token; nothing exported.")
        return 1
    sys.stdout.write(json.dumps(tokens))
    log(f"Exported {len(tokens)} channel token(s) to the pipe.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Private YouTube Studio numbers for every channel.")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--private-dir", help=f"private folder (default {DEFAULT_PRIVATE_DIR}, or ${PRIVATE_DIR_ENV})")
    common.add_argument("--store", choices=("auto", "keychain", "file", "env"), default="auto")
    common.add_argument("--keychain", help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("import-client", parents=[common], help="store the Desktop OAuth client")
    p.add_argument("file", help="the client JSON downloaded from Google Cloud")
    p.set_defaults(func=cmd_import_client)

    p = sub.add_parser("import-registry", parents=[common], help="copy the private channel list into the private folder")
    p.add_argument("file", help="the channel list: names, account letters and public channel ids, no Studio numbers")
    p.set_defaults(func=cmd_import_registry)

    p = sub.add_parser("sign-in", parents=[common], help="one Google consent per channel")
    p.add_argument("--slug", action="append", help="channel slug; repeat or comma-separate for several")
    p.add_argument("--account", help="every registry channel on this account letter")
    p.add_argument("--missing", action="store_true", help="only channels without a token")
    p.add_argument("--no-browser", action="store_true", help="print the sign-in address instead of opening it")
    p.add_argument("--timeout", type=float, default=SIGN_IN_TIMEOUT, help="seconds to wait for each sign-in")
    p.set_defaults(func=cmd_sign_in)

    p = sub.add_parser("status", parents=[common], help="which channels are signed in")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("fetch", parents=[common], help="pull Studio numbers into the private folder")
    p.add_argument("--dry-run", action="store_true", help="recorded fake Google answers: no network, no writes")
    p.add_argument("--max-requests", type=int, default=DEFAULT_MAX_REQUESTS)
    p.set_defaults(func=cmd_fetch)

    p = sub.add_parser("forget", parents=[common], help="revoke one channel and delete its token and numbers")
    p.add_argument("--slug", action="append", required=True)
    p.add_argument("--keep-grant", action="store_true", help="delete locally but don't revoke at Google")
    p.set_defaults(func=cmd_forget)

    p = sub.add_parser("schedule", parents=[common], help="turn the daily fetch on (macOS)")
    p.add_argument("--hour", type=int, default=DEFAULT_SCHEDULE_HOUR, choices=range(24))
    p.add_argument("--wait", type=float, default=SCHEDULE_TEST_WAIT, help="seconds to wait for the test run")
    p.set_defaults(func=cmd_schedule)

    p = sub.add_parser("unschedule", parents=[common], help="turn the daily fetch off")
    p.set_defaults(func=cmd_unschedule)

    p = sub.add_parser("export-secret-json", parents=[common], help="alternative path only: pipe tokens to gh")
    p.set_defaults(func=cmd_export_secret_json)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except StudioError as exc:
        log(f"Stopped: {exc}")
        return 1
    except KeyboardInterrupt:
        log("Stopped.")
        return 130


if __name__ == "__main__":
    sys.exit(main())
