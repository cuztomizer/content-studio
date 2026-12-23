#!/usr/bin/env python3
"""Push docs/data.json to the owner's private console as its content snapshot.

Maps the observability data file to the console's content ingest payload (its
POST /api/ingest/domain/content route and ContentPayload schema) and posts it
to CONSOLE_INGEST_URL with the bearer token in CONSOLE_INGEST_TOKEN. Both are
GitHub secrets: this repo is public, so the console's address is not in it.
Standard library only.

What it sends, per active YouTube channel (status "Active" with a channel id:
the same set data.json counts in kpis.active_channels):

- subscribers, or subscribersHidden when YouTube hides the count
- totalViews: the channel's lifetime views (total_views); a 0 that the
  channel's own video views contradict (the About page lags a new channel) is
  left out
- shortsShare: Shorts views / all tracked video views, from videos[]
- viewsPerDay: the change in total_views since the version of docs/data.json
  about 7 days earlier in git history (the newest one at least 7 days older,
  else the oldest there is), divided by the exact elapsed days. Omitted, never
  guessed, without an earlier version, with less than a day between the two
  (the console asks for the same), or when the count went down.
- shortsViews90d only when it is exact (a channel 90 days old or younger, whose
  lifetime Shorts views are its 90-day window)
- watchHours365 only when YouTube Analytics reported it, or 0 for a channel with
  no long-form uploads

It never sends dollar figures. data.json's projected revenue divides lifetime
views by days since first upload and uses per-niche long-form RPMs, which is
not how the console projects (views/day from stored daily totals times its own
cited RPM ranges), so the console computes its own "projected if monetized".

Each snapshot carries source "content-studio", which the console accepts only
with its content-only token: it treats this feed as the source of truth for
content and refuses content from other senders while this one is fresh.

Usage:
  python3 scripts/console_feed.py                     # post the current docs/data.json
  python3 scripts/console_feed.py --dry-run           # print the payload, post nothing
  python3 scripts/console_feed.py --backfill          # one snapshot per historical version, oldest first
  python3 scripts/console_feed.py --backfill --dry-run

Environment (both required unless --dry-run):
  CONSOLE_INGEST_URL    the console's content ingest URL (https; http only for localhost)
  CONSOLE_INGEST_TOKEN  the console's content-only token (its CONTENT_INGEST_TOKEN): it
                        writes the content domain and nothing else, so a leak from this
                        public repo cannot touch the console's other data

Safety: redirects are never followed (urllib would re-send the token to wherever
a 3xx points), and only the status and the console's error code are logged,
never a response body.
"""

from __future__ import annotations

import argparse
import functools
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable


ROOT = Path(__file__).resolve().parents[1]
DATA_REL = "docs/data.json"
DATA_PATH = ROOT / DATA_REL
TOKEN_ENV = "CONSOLE_INGEST_TOKEN"
URL_ENV = "CONSOLE_INGEST_URL"
SOURCE = "content-studio"
USER_AGENT = "content-studio-console-feed/1"

VIEWS_PER_DAY_WINDOW = timedelta(days=7)
MIN_ELAPSED_DAYS = 1.0
# The console refuses an "at" older than 7 days; a margin covers the time a backfill takes.
CONSOLE_MAX_AGE = timedelta(days=7) - timedelta(minutes=30)
# History read from git: the console's 7-day window, plus the 7-day views/day base of its oldest
# snapshot, plus slack. data.json gets up to 48 commits a day, so older history is never read.
HISTORY_WINDOW = timedelta(days=16)
# The console's body limit, in UTF-16 code units (JavaScript string length), as it measures it.
MAX_BODY_CHARS = 256 * 1024
MAX_CHANNELS = 20
MAX_VIDEOS = 400
MAX_QUEUE = 40
EXACT_90D_METHOD = "lifetime_public_shorts_views"
ROLLING_WINDOW_DAYS = 90
WATCH_HOURS_EXACT_BASES = (
    "youtube_analytics_365d_long_form",
    "youtube_analytics_365d_long_form_per_video",
    "no_public_long_form_uploads",
)

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_USAGE = 2


def log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


@dataclass(frozen=True)
class Version:
    """One observation of docs/data.json: when its data was pulled, and the data."""

    at: datetime
    data: dict[str, Any]
    ref: str

    @functools.cached_property
    def totals(self) -> dict[str, int]:
        """Each channel's lifetime views as reported (channel_total_views), read once per version."""
        out: dict[str, int] = {}
        for channel in self.data.get("channels") or []:
            slug = channel.get("slug") if isinstance(channel, dict) else None
            if isinstance(slug, str):
                total = channel_total_views(self.data, slug)
                if total is not None:
                    out[slug] = total
        return out


# ---- time ----


def parse_refreshed(data: dict[str, Any]) -> datetime | None:
    """refreshed_iso as an aware UTC datetime; None when missing or unreadable."""
    raw = data.get("refreshed_iso")
    if not isinstance(raw, str) or not raw.strip():
        return None
    text = raw.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def iso_z(moment: datetime) -> str:
    """2026-12-23T00:39:03.026Z: milliseconds and Z, as the console stores "at"."""
    utc = moment.astimezone(timezone.utc)
    return utc.strftime("%Y-%m-%dT%H:%M:%S.") + f"{utc.microsecond // 1000:03d}Z"


# ---- history ----


def git_versions(repo: Path, rel: str = DATA_REL, since: datetime | None = None) -> list[Version]:
    """Committed versions of `rel`, newest commit first: those committed since `since` (all without it).

    One `git log` and one `git cat-file --batch` read every blob, however many commits there are. Empty without git
    or history.
    """
    command = ["git", "-C", str(repo), "log", "--format=%H"]
    if since is not None:
        command.append(f"--since={since.astimezone(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')}")
    try:
        log_out = subprocess.run([*command, "--", rel], check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    shas = [line.strip() for line in log_out.splitlines() if line.strip()]
    if not shas:
        return []
    try:
        blobs = subprocess.run(
            ["git", "-C", str(repo), "cat-file", "--batch"],
            input="".join(f"{sha}:{rel}\n" for sha in shas).encode("utf-8"),
            check=True,
            capture_output=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        return []
    versions: list[Version] = []
    pos = 0
    for sha in shas:
        end = blobs.find(b"\n", pos)
        if end < 0:
            break
        header = blobs[pos:end].split()
        pos = end + 1
        if len(header) != 3 or header[1] != b"blob":
            continue  # "<object> missing": the file did not exist at that commit
        size = int(header[2])
        blob = blobs[pos : pos + size]
        pos += size + 1
        try:
            data = json.loads(blob.decode("utf-8"))
        except ValueError:
            continue
        at = parse_refreshed(data) if isinstance(data, dict) else None
        if at is not None and (since is None or at >= since):
            versions.append(Version(at=at, data=data, ref=sha[:12]))
    return versions


def distinct_versions(versions: Iterable[Version]) -> list[Version]:
    """One version per refresh time, oldest first. The first seen wins, so pass the newest first."""
    by_at: dict[datetime, Version] = {}
    for version in versions:
        by_at.setdefault(version.at, version)
    return [by_at[at] for at in sorted(by_at)]


# ---- mapping ----


def utf16_len(text: str) -> int:
    """Length in UTF-16 code units, as JavaScript and the console's zod `.max()` count it (an emoji is 2)."""
    return len(text.encode("utf-16-le")) // 2


def clip(value: Any, limit: int) -> str | None:
    """Trimmed text cut to `limit` UTF-16 units (an ellipsis marks a cut); None when empty or not text."""
    if not isinstance(value, str):
        return None
    text = " ".join(value.split())
    if not text:
        return None
    if utf16_len(text) <= limit:
        return text
    kept: list[str] = []
    used = 0
    for char in text:
        width = 2 if ord(char) > 0xFFFF else 1
        if used + width > limit - 1:  # room for the one-unit ellipsis
            break
        kept.append(char)
        used += width
    return "".join(kept).rstrip() + "…"


def count(value: Any, maximum: int | None = None) -> int | None:
    """A non-negative integer count (bools are not counts), else None."""
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    if maximum is not None and value > maximum:
        return None
    return value


def calendar_date(value: Any) -> str | None:
    if not isinstance(value, str) or not DATE_RE.match(value):
        return None
    try:
        date.fromisoformat(value)
    except ValueError:
        return None
    return value


def http_url(value: Any) -> str | None:
    if not isinstance(value, str):
        return None
    parsed = urllib.parse.urlparse(value)
    return value if parsed.scheme in ("http", "https") and parsed.netloc else None


def active_channels(data: dict[str, Any]) -> list[dict[str, Any]]:
    """Channels with status "Active" and a YouTube channel id, as data.json's kpis.active_channels counts them."""
    out = []
    for channel in data.get("channels") or []:
        if not isinstance(channel, dict):
            continue
        slug = channel.get("slug")
        if channel.get("status") == "Active" and channel.get("id") and isinstance(slug, str) and SLUG_RE.match(slug):
            out.append(channel)
    return out[:MAX_CHANNELS]


def channel_total_views(data: dict[str, Any], slug: str) -> int | None:
    """The channel's lifetime views (total_views), or None when not reported.

    A total of 0 while the channel's own tracked videos have views is YouTube's
    About page lagging behind a new channel (Comics Lane Truth read 0 with 747
    video views on Dec 22), not a count, so it is treated as not reported.
    """
    for channel in data.get("channels") or []:
        if isinstance(channel, dict) and channel.get("slug") == slug:
            total = count(channel.get("total_views"), 10_000_000_000)
            if total == 0 and any((count(v.get("views")) or 0) > 0 for v in channel_videos(data, slug)):
                return None
            return total
    return None


def views_per_day(slug: str, current: Version, earlier: list[Version]) -> float | None:
    """Lifetime-views change per day against the version about 7 days older (else the oldest), or None."""
    now_total = current.totals.get(slug)
    if now_total is None:
        return None
    candidates = [v for v in earlier if v.at < current.at and slug in v.totals]
    if not candidates:
        return None
    candidates.sort(key=lambda v: v.at)
    cutoff = current.at - VIEWS_PER_DAY_WINDOW
    older = [v for v in candidates if v.at <= cutoff]
    base = older[-1] if older else candidates[0]
    elapsed_days = (current.at - base.at).total_seconds() / 86_400
    if elapsed_days < MIN_ELAPSED_DAYS:
        return None
    gained = now_total - base.totals[slug]
    if gained < 0:
        return None
    return round(gained / elapsed_days, 1)


def channel_videos(data: dict[str, Any], slug: str) -> list[dict[str, Any]]:
    return [v for v in data.get("videos") or [] if isinstance(v, dict) and v.get("channel_slug") == slug]


def shorts_share(videos: list[dict[str, Any]]) -> float | None:
    """Shorts views / all tracked views (Shorts plus long-form), four decimals; None without views."""
    short = sum(count(v.get("views")) or 0 for v in videos if v.get("type") == "Short")
    long_form = sum(count(v.get("views")) or 0 for v in videos if v.get("type") == "Video")
    total = short + long_form
    return round(short / total, 4) if total > 0 else None


def monetization_row(data: dict[str, Any], slug: str) -> dict[str, Any]:
    for row in (data.get("monetization") or {}).get("channels") or []:
        if isinstance(row, dict) and row.get("slug") == slug:
            return row
    return {}


def exact_shorts_views_90d(row: dict[str, Any]) -> int | None:
    """The 90-day Shorts views only when exact: lifetime Shorts views of a channel 90 days old or younger."""
    age = count(row.get("channel_age_days"))
    if row.get("rolling_90d_method") != EXACT_90D_METHOD or age is None or age > ROLLING_WINDOW_DAYS:
        return None
    return count(row.get("rolling_90d_shorts_views"))


def reported_watch_hours(row: dict[str, Any]) -> float | None:
    """365-day long-form watch hours from YouTube Analytics, or 0 with no long-form uploads; else None."""
    slot = row.get("watch_hours")
    if not isinstance(slot, dict) or slot.get("basis") not in WATCH_HOURS_EXACT_BASES:
        return None
    hours = slot.get("hours")
    if isinstance(hours, bool) or not isinstance(hours, (int, float)) or hours < 0:
        return None
    return hours


def subscribers_hidden(channel: dict[str, Any], row: dict[str, Any]) -> bool:
    if row.get("subscribers_hidden") is True:
        return True
    text = channel.get("subscribers_text")
    return channel.get("subscribers") is None and isinstance(text, str) and "not shown" in text.lower()


def map_channel(channel: dict[str, Any], data: dict[str, Any], current: Version, earlier: list[Version]) -> dict[str, Any]:
    slug = channel["slug"]
    row = monetization_row(data, slug)
    out: dict[str, Any] = {"id": slug, "name": clip(channel.get("name"), 80) or slug}
    handle = clip(channel.get("handle"), 80)
    if handle:
        out["handle"] = handle
    status = clip(channel.get("status"), 40)
    if status:
        out["status"] = status
    subscribers = count(channel.get("subscribers"))
    if subscribers is not None:
        out["subscribers"] = subscribers
    elif subscribers_hidden(channel, row):
        out["subscribersHidden"] = True
    total = channel_total_views(data, slug)
    if total is not None:
        out["totalViews"] = total
    shorts_90d = exact_shorts_views_90d(row)
    if shorts_90d is not None:
        out["shortsViews90d"] = shorts_90d
    hours = reported_watch_hours(row)
    if hours is not None:
        out["watchHours365"] = hours
    vpd = views_per_day(slug, current, earlier)
    if vpd is not None:
        out["viewsPerDay"] = vpd
    share = shorts_share(channel_videos(data, slug))
    if share is not None:
        out["shortsShare"] = share
    return out


def map_video(video: dict[str, Any], slug: str) -> dict[str, Any] | None:
    video_id = clip(video.get("id"), 32)
    title = clip(video.get("title"), 200)
    if not video_id or not title:
        return None
    out: dict[str, Any] = {"id": video_id, "channelId": slug, "title": title}
    published = calendar_date(video.get("published"))
    if published:
        out["published"] = published
    if video.get("type") in ("Short", "Video"):
        out["format"] = video["type"]
    for key, limit in (("views", 10_000_000_000), ("likes", 100_000_000), ("comments", 10_000_000)):
        value = count(video.get(key), limit)
        if value is not None:
            out[key] = value
    duration = count(video.get("duration"), 86_400)
    if duration is not None:
        out["durationS"] = duration
    url = http_url(video.get("url"))
    if url:
        out["url"] = url
    return out


def map_queue(item: Any) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    title = clip(item.get("title"), 160)
    if not title:
        return None
    out: dict[str, Any] = {"title": title}
    for key, limit in (("channel", 80), ("status", 80), ("note", 400)):
        text = clip(item.get(key), limit)
        if text:
            out[key] = text
    return out


def build_payload(current: Version, earlier: list[Version]) -> dict[str, Any]:
    """The console content payload for one version of data.json; `earlier` is the history before it."""
    data = current.data
    channels = active_channels(data)
    slugs = {c["slug"] for c in channels}
    payload: dict[str, Any] = {"at": iso_z(current.at), "source": SOURCE}
    refreshed = clip(data.get("refreshed"), 80)
    if refreshed:
        payload["refreshedEt"] = refreshed
    payload["channels"] = [map_channel(c, data, current, earlier) for c in channels]
    videos = [
        mapped
        for video in data.get("videos") or []
        if isinstance(video, dict) and video.get("channel_slug") in slugs
        for mapped in [map_video(video, video["channel_slug"])]
        if mapped
    ]
    videos.sort(key=lambda v: v.get("published") or "", reverse=True)
    payload["videos"] = videos[:MAX_VIDEOS]
    queue = [q for q in (map_queue(item) for item in data.get("approval_queue") or []) if q]
    if queue:
        payload["approvalQueue"] = queue[:MAX_QUEUE]
    return payload


# ---- posting ----


def ingest_url(override: str | None) -> str:
    url = (override or os.environ.get(URL_ENV) or "").strip()
    if not url:
        raise ValueError(f"{URL_ENV} is not set; nothing posted")
    parsed = urllib.parse.urlparse(url)
    local = parsed.hostname in ("localhost", "127.0.0.1")
    if parsed.scheme != "https" and not (parsed.scheme == "http" and local):
        raise ValueError(f"refusing to send the token to {url!r}: use https (http only for localhost)")
    return url


def body_of(payload: dict[str, Any]) -> tuple[bytes, int]:
    """The request body, and its size in UTF-16 units as the console measures it."""
    text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return text.encode("utf-8"), utf16_len(text)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow a redirect. urllib would re-send a POST as a GET to wherever a 301/302/303 points, any host and
    plain http included, with the Authorization header, which would bypass the https check. A 3xx is a failure."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D102 (urllib's signature)
        return None


_NO_REDIRECT_OPENER = urllib.request.build_opener(NoRedirect())


def open_without_redirects(request: urllib.request.Request, timeout: float) -> Any:
    return _NO_REDIRECT_OPENER.open(request, timeout=timeout)


Opener = Callable[..., Any]
ERROR_CODE_RE = re.compile(r"^[a-z_]{1,40}$")


def error_code(body: bytes) -> str | None:
    """The console's `error.code` (e.g. "conflict"), the only part of a reply that is logged; None otherwise."""
    try:
        code = json.loads(body.decode("utf-8")).get("error", {}).get("code")
    except (ValueError, AttributeError):
        return None
    return code if isinstance(code, str) and ERROR_CODE_RE.match(code) else None


def post(url: str, token: str, body: bytes, opener: Opener = open_without_redirects) -> tuple[int, str | None]:
    """POST one snapshot: the HTTP status (0 without a reply) and a short, safe detail for the log."""
    request = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with opener(request, timeout=30) as response:
            return int(response.status), None
    except urllib.error.HTTPError as exc:
        try:
            reply = exc.read()
        except OSError:
            reply = b""
        return int(exc.code), error_code(reply)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, f"network error ({type(exc).__name__})"


def summary(payload: dict[str, Any]) -> str:
    channels = payload.get("channels") or []
    with_vpd = sum(1 for c in channels if "viewsPerDay" in c)
    return f"at={payload['at']} channels={len(channels)} viewsPerDay={with_vpd}/{len(channels)} videos={len(payload.get('videos') or [])}"


# ---- main ----


def load_current(path: Path) -> Version | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        log(f"Cannot read {path}: {exc}")
        return None
    at = parse_refreshed(data) if isinstance(data, dict) else None
    if at is None:
        log(f"{path} has no readable refreshed_iso; nothing to send")
        return None
    return Version(at=at, data=data, ref="working tree")


def plan(args: argparse.Namespace, since: datetime | None = None) -> list[tuple[Version, list[Version]]] | None:
    """The versions to send, each with the history before it, oldest first. History starts at `since`."""
    history = git_versions(Path(args.repo), args.rel, since)
    current = load_current(Path(args.data))
    if current is None:
        return None
    versions = distinct_versions([current, *history])
    if args.backfill:
        return [(v, versions[:i]) for i, v in enumerate(versions)]
    if len(versions) < 2:
        log("Only one version of docs/data.json in git history: viewsPerDay is left out")
    return [(current, [v for v in versions if v.at < current.at])]


def main(argv: list[str] | None = None, opener: Opener = open_without_redirects, now: datetime | None = None) -> int:
    parser = argparse.ArgumentParser(description="Push docs/data.json to the console's content ingest.")
    parser.add_argument("--dry-run", action="store_true", help="print the payload(s) as JSON and post nothing")
    parser.add_argument("--backfill", action="store_true", help="send one snapshot per historical version, oldest first")
    parser.add_argument("--data", default=str(DATA_PATH), help="the current data file (default docs/data.json)")
    parser.add_argument("--repo", default=str(ROOT), help="the git checkout whose history holds earlier versions")
    parser.add_argument("--rel", default=DATA_REL, help="the data file's path inside the repo")
    parser.add_argument("--url", default=None, help=f"ingest URL (default ${URL_ENV})")
    args = parser.parse_args(argv)

    moment = now or datetime.now(timezone.utc)
    jobs = plan(args, moment - HISTORY_WINDOW)
    if jobs is None:
        return EXIT_FAILED
    # Planned in every mode, dry run included: too old or too large is known before anything is sent.
    sendable: list[tuple[dict[str, Any], bytes]] = []
    too_large = 0
    for version, earlier in jobs:
        if moment - version.at > CONSOLE_MAX_AGE:
            log(f"skip {version.ref} at={iso_z(version.at)}: older than the console's 7-day window")
            continue
        payload = build_payload(version, earlier)
        body, size = body_of(payload)
        if size > MAX_BODY_CHARS:
            too_large += 1
            log(f"skip {version.ref} {summary(payload)}: {size} characters, the console takes at most {MAX_BODY_CHARS}")
            continue
        sendable.append((payload, body))

    if args.dry_run:
        payloads = [payload for payload, _ in sendable]
        print(json.dumps(payloads if args.backfill else (payloads[0] if payloads else None), ensure_ascii=False, indent=1))
        for payload in payloads:
            log(f"dry run, not posted: {summary(payload)}")
        return EXIT_OK if payloads and not too_large else EXIT_FAILED

    if not sendable:
        log("Nothing to send: the data is too old or too large for the console")
        return EXIT_FAILED
    token = os.environ.get(TOKEN_ENV, "").strip()
    if not token:
        log(f"{TOKEN_ENV} is not set; nothing posted")
        return EXIT_USAGE
    try:
        url = ingest_url(args.url)
    except ValueError as exc:
        log(str(exc))
        return EXIT_USAGE

    failed = too_large
    for payload, body in sendable:
        status, detail = post(url, token, body, opener)
        if status == 202:
            log(f"posted {summary(payload)} -> 202")
            continue
        failed += 1
        # Status and the console's error code only: this repo's Actions logs are public.
        log(f"failed {summary(payload)} -> {status}{f' {detail}' if detail else ''}")
        if status in (401, 403, 409) or 300 <= status < 400:
            break
    return EXIT_FAILED if failed else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
