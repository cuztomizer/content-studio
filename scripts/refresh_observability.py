#!/usr/bin/env python3
"""Refresh docs/data.json from public YouTube pages, feeds, and watch pages.

Uses only the Python standard library. Public metrics need no secrets.
Optional YouTube Analytics OAuth secrets, when present, fill rolling 365-day
long-form watch hours and per-video subscribers gained / lost. Per-video watch
time is queried only as part of that Analytics report and is never written to
docs/data.json. Existing metadata that is not scraped from YouTube is
preserved. A failed fetch for one channel or video keeps the last known values.
Analytics failures never abort the refresh.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path
from statistics import median
from typing import Any
from zoneinfo import ZoneInfo

ET_TZ = ZoneInfo("America/New_York")
ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "docs" / "data.json"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)
INNERTUBE_CONTEXT = {
    "client": {
        "clientName": "WEB",
        "clientVersion": "2.20241219.01.00",
        "hl": "en",
        "gl": "US",
    }
}
REQUEST_TIMEOUT = 30
RETRY_COUNT = 3
RETRY_SLEEP = 1.5
ATOM_NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "yt": "http://www.youtube.com/xml/schemas/2015",
    "media": "http://search.yahoo.com/mrss/",
}

SOURCE_TEXT = (
    "Public YouTube channel About pages, public RSS feeds, channel listings, "
    "and public watch-page metadata, pulled live."
)

SUBSCRIBERS_TARGET = 1_000
SHORTS_VIEWS_TARGET = 20_000_000
ROLLING_WINDOW_DAYS = 90
WATCH_HOURS_TARGET_CURRENT = 4_000
WATCH_HOURS_TARGET_FEB_2027 = 8_000
WATCH_HOURS_WINDOW_DAYS = 365
REQUIRED_DAILY_PACE = SHORTS_VIEWS_TARGET / ROLLING_WINDOW_DAYS
YPP_THRESHOLD_AT = datetime(2027, 2, 1, tzinfo=ET_TZ)
WATCH_HOURS_UNAVAILABLE = "N/A — public API"
WATCH_HOURS_PUBLIC_SOURCE = "public API"
WATCH_HOURS_ANALYTICS_SOURCE = "YouTube Analytics API"
WATCH_HOURS_ANALYTICS_BASIS = "youtube_analytics_365d_long_form"
WATCH_HOURS_ANALYTICS_PER_VIDEO_BASIS = "youtube_analytics_365d_long_form_per_video"
YT_OAUTH_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_ANALYTICS_REPORTS_URL = "https://youtubeanalytics.googleapis.com/v2/reports"
YT_ANALYTICS_CONTENT_TYPE_FILTERS = (
    "creatorContentType==videoOnDemand",
    "creatorContentType==VIDEO_ON_DEMAND",
    "creatorContentType==video_on_demand",
)
YT_ANALYTICS_VIDEO_FILTER_LIMIT = 500
YT_OAUTH_CLIENT_ID_ENV = "YT_OAUTH_CLIENT_ID"
YT_OAUTH_CLIENT_SECRET_ENV = "YT_OAUTH_CLIENT_SECRET"
YT_ANALYTICS_REFRESH_TOKENS_ENV = "YT_ANALYTICS_REFRESH_TOKENS_JSON"
JOINED_DATE_FORMATS = ("%b %d, %Y", "%B %d, %Y")
LONG_FORM_8MIN_SECONDS = 8 * 60
SHORTS_CREATOR_SHARE = 0.45
PRE_MONETIZATION = "Pre-monetization"
MONETIZED = "Monetized"
ACTUAL_STUDIO_UNAVAILABLE = "null / Pre-monetization"
VELOCITY_WINDOW_DAYS = 28
MONTHLY_RUN_RATE_DAYS = 30
LIFETIME_PROJECTED_LABEL = "Lifetime cumulative (benchmark)"
DAILY_PROJECTED_LABEL = "Per day (projected)"
MONTHLY_PROJECTED_LABEL = "30-day run-rate (projected)"
STYLE_TYPE_OVERRIDES_PATH = ROOT / "docs" / "style_type_overrides.json"
STYLE_TYPES = (
    "Comedy Skit",
    "Deadpan Loop",
    "VS Battle",
    "Comic Breakdown",
    "Clip + Comic",
    "Sleep Ambience",
    "Other",
)
SUBSCRIBER_METRICS_OAUTH_PENDING = "oauth_pending"
SUBSCRIBER_METRICS_ANALYTICS = "youtube_analytics"
SUBSCRIBER_METRICS_UNAVAILABLE = "unavailable"
YT_ANALYTICS_LIFETIME_START = "2005-02-14"
YT_ANALYTICS_VIDEO_METRICS = "subscribersGained,subscribersLost,estimatedMinutesWatched"

# Industry benchmarks only. These are not this studio's YouTube Studio numbers.
# Long-form RPM P25–P75 and advertiser CPM come from AIR Media-Tech's 2026
# 300-channel Studio sample (updated Jul 1, 2026). Shorts RPM uses AIR's
# $0.07–$0.20 cluster for most niches, with published niche adjustments where
# the studio's own sector notes already cite them. Shorts CPM is implied from
# Shorts RPM and YouTube's 45% Shorts creator share.
SECTOR_BENCHMARKS: tuple[dict[str, Any], ...] = (
    {
        "id": "comics",
        "name": "Comics",
        "air_niche": "Entertainment",
        "shorts_rpm_usd": {"low": 0.07, "high": 0.20},
        "long_form_rpm_usd": {"low": 0.88, "high": 5.02},
        "long_form_cpm_usd": {"low": 6.50, "high": 8.00},
        "long_form_studio_cpm_usd": 3.98,
        "notes": (
            "Mapped to AIR Entertainment. Studio comics notes already use the "
            "$0.07–$0.20 Shorts RPM band and about $0.90–$5 long-form RPM."
        ),
    },
    {
        "id": "gaming",
        "name": "Gaming",
        "air_niche": "Gaming",
        "shorts_rpm_usd": {"low": 0.06, "high": 0.29},
        "long_form_rpm_usd": {"low": 0.70, "high": 3.62},
        "long_form_cpm_usd": {"low": 6.50, "high": 8.00},
        "long_form_studio_cpm_usd": 4.05,
        "notes": (
            "AIR Gaming long-form RPM median $2.05. Shorts RPM uses the published "
            "3–14% of long-form band. Made-for-kids gaming pays far less."
        ),
    },
    {
        "id": "quick-comedy",
        "name": "Quick Comedy",
        "air_niche": "Entertainment",
        "shorts_rpm_usd": {"low": 0.07, "high": 0.20},
        "long_form_rpm_usd": {"low": 0.88, "high": 5.02},
        "long_form_cpm_usd": {"low": 6.50, "high": 8.00},
        "long_form_studio_cpm_usd": 3.98,
        "notes": (
            "Mapped to AIR Entertainment, median long-form RPM $2.43. Comedy "
            "Shorts remain a discovery format; long-form carries the pay."
        ),
    },
    {
        "id": "politics",
        "name": "Politics",
        "air_niche": "News & Politics",
        "shorts_rpm_usd": {"low": 0.08, "high": 0.36},
        "long_form_rpm_usd": {"low": 1.79, "high": 3.62},
        "long_form_cpm_usd": {"low": 7.00, "high": 9.00},
        "long_form_studio_cpm_usd": 4.51,
        "notes": (
            "AIR News & Politics sample is small (under 10 channels). Sensitive "
            "events and reused-clip reviews can limit ads even inside this band."
        ),
    },
    {
        "id": "celebrity-clips",
        "name": "Celebrity/Streamer Clips",
        "air_niche": "Entertainment",
        "shorts_rpm_usd": {"low": 0.07, "high": 0.20},
        "long_form_rpm_usd": {"low": 0.88, "high": 5.02},
        "long_form_cpm_usd": {"low": 6.50, "high": 8.00},
        "long_form_studio_cpm_usd": 3.98,
        "notes": (
            "YouTube ad share applies only after original commentary. Unedited "
            "clips are often ineligible, and paid clipping campaigns are a "
            "separate income path from these ad RPM ranges."
        ),
    },
    {
        "id": "history",
        "name": "History",
        "air_niche": "Education & Science",
        "shorts_rpm_usd": {"low": 0.07, "high": 0.20},
        "long_form_rpm_usd": {"low": 2.31, "high": 19.50},
        "long_form_cpm_usd": {"low": 9.50, "high": 12.00},
        "long_form_studio_cpm_usd": 5.91,
        "notes": (
            "No history-only Studio RPM is public. AIR Education & Science is "
            "the closest measured band (median $10.22). Graphic war footage can "
            "drop a video into limited ads."
        ),
    },
    {
        "id": "finance",
        "name": "Finance",
        "air_niche": "Business & Finance",
        "shorts_rpm_usd": {"low": 0.06, "high": 0.28},
        "long_form_rpm_usd": {"low": 0.73, "high": 5.17},
        "long_form_cpm_usd": {"low": 7.50, "high": 9.50},
        "long_form_studio_cpm_usd": 4.84,
        "notes": (
            "AIR Business & Finance sample is small; median Studio RPM is $2.01. "
            "Advertiser-facing US personal-finance quotes often run much higher "
            "and are not used here. Some brand-story formats sit closer to Education."
        ),
    },
)

CHANNEL_SECTORS = {
    "multiverse-what-ifs": "comics",
    "crossover-clash": "comics",
    "multiverso-que-pasaria-si": "comics",
    "comics-lane-truth": "comics",
    "nuvo-cuts": "celebrity-clips",
    "history-after-dark": "history",
    "stillwater-after-dark": "other",
    "flipped-classics": "other",
}

OTHER_SECTOR = {
    "id": "other",
    "name": "Other",
    "air_niche": "Music",
    "shorts_rpm_usd": {"low": 0.07, "high": 0.20},
    "long_form_rpm_usd": {"low": 1.35, "high": 4.16},
    "long_form_cpm_usd": {"low": 6.50, "high": 8.00},
    "long_form_studio_cpm_usd": 4.05,
    "notes": "Fallback for YouTube channels outside the 7 studio sectors, including terminated music channels.",
}


class FetchError(Exception):
    """Raised when a public YouTube fetch fails after retries."""


def log(message: str) -> None:
    print(message, file=sys.stderr)


def now_et() -> datetime:
    return datetime.now(ET_TZ)


def format_refreshed(dt: datetime) -> str:
    hour = dt.strftime("%I").lstrip("0") or "0"
    return f"{dt.strftime('%b')} {dt.day}, {dt.strftime('%Y')} {hour}:{dt.strftime('%M %p')} ET"


def parse_count(text: Any) -> int | None:
    if text is None:
        return None
    if isinstance(text, (int, float)):
        return int(text)
    raw = str(text).strip()
    if not raw:
        return None
    lowered = raw.lower().replace(",", "").replace("\xa0", " ")
    if "no " in lowered and "subscriber" in lowered:
        return 0
    match = re.search(r"([0-9]*\.?[0-9]+)\s*([kmb])?", lowered)
    if not match:
        digits = re.sub(r"[^0-9]", "", raw)
        return int(digits) if digits else None
    value = float(match.group(1))
    suffix = match.group(2)
    multiplier = {None: 1, "k": 1_000, "m": 1_000_000, "b": 1_000_000_000}[suffix]
    # Compact labels such as 1.2K are approximate; callers should prefer exact sources.
    return int(round(value * multiplier))


def parse_exact_count(text: Any) -> int | None:
    """Parse a count that is expected to be exact, not a compact 1.2K label."""
    if text is None:
        return None
    raw = str(text)
    if re.search(r"[0-9]\s*[kmb]\b", raw, re.I) and "," not in raw:
        return None
    return parse_count(raw)


def subscribers_text_for(count: int | None, previous: str | None = None) -> str | None:
    if count is None:
        return previous or "Subscriber count not shown publicly"
    if count == 1:
        return "1 subscriber"
    return f"{count} subscribers"


def extract_json_after(html: str, marker: str) -> Any | None:
    start = html.find(marker)
    if start < 0:
        return None
    start = html.find("{", start)
    if start < 0:
        return None
    depth = 0
    in_str = False
    escape = False
    for index in range(start, len(html)):
        char = html[index]
        if in_str:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_str = False
            continue
        if char == '"':
            in_str = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                try:
                    return json.loads(html[start : index + 1])
                except json.JSONDecodeError:
                    return None
    return None


def walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for value in obj.values():
            yield from walk(value)
    elif isinstance(obj, list):
        for value in obj:
            yield from walk(value)


def find_first(obj: Any, key: str) -> Any | None:
    for node in walk(obj):
        if key in node:
            return node[key]
    return None


def find_all_nodes(obj: Any, key: str) -> list[dict]:
    return [node for node in walk(obj) if key in node]


def http_request(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    retries: int = RETRY_COUNT,
) -> bytes:
    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "en-US,en;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }
    if headers:
        req_headers.update(headers)
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        request = urllib.request.Request(url, data=data, headers=req_headers)
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                final_url = response.geturl()
                body = response.read()
            if "consent.youtube.com" in final_url or b"consent.youtube.com" in body[:2000]:
                req_headers["Cookie"] = "CONSENT=YES+; SOCS=CAI"
                last_error = FetchError(f"consent wall for {url}")
                time.sleep(RETRY_SLEEP * attempt)
                continue
            return body
        except urllib.error.HTTPError as exc:
            last_error = exc
            # 403/404 are not transient; retrying them only slows the job down.
            if exc.code in {403, 404} or attempt >= retries:
                break
            time.sleep(RETRY_SLEEP * attempt)
        except (urllib.error.URLError, TimeoutError, FetchError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(RETRY_SLEEP * attempt)
    raise FetchError(f"{url}: {last_error}")


def fetch_text(url: str) -> str:
    return http_request(url).decode("utf-8", "replace")


def innertube(endpoint: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload).encode("utf-8")
    raw = http_request(
        f"https://www.youtube.com/youtubei/v1/{endpoint}?prettyPrint=false",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    return json.loads(raw.decode("utf-8"))


def parse_about_page(html: str) -> dict[str, Any]:
    result: dict[str, Any] = {
        "terminated": "This account has been terminated" in html,
        "no_content": "doesn't have any content" in html or "doesn’t have any content" in html,
    }
    data = extract_json_after(html, "ytInitialData")
    about = find_first(data, "aboutChannelViewModel") if data else None
    if isinstance(about, dict):
        sub_text = about.get("subscriberCountText")
        view_text = about.get("viewCountText")
        joined = about.get("joinedDateText")
        if isinstance(joined, dict):
            joined = joined.get("content")
        if isinstance(sub_text, str) and sub_text.strip():
            result["subscribers_text"] = sub_text.strip()
            result["subscribers"] = parse_count(sub_text)
        if isinstance(view_text, str) and view_text.strip():
            result["total_views"] = parse_exact_count(view_text) or parse_count(view_text)
        if isinstance(joined, str) and joined.startswith("Joined "):
            result["joined"] = joined.replace("Joined ", "", 1).strip()
        video_text = about.get("videoCountText")
        if isinstance(video_text, str):
            result["video_count"] = parse_count(video_text)
    labels = re.findall(r'accessibilityLabel":"([^"]*subscriber[^"]*)"', html)
    if labels:
        label = labels[0]
        sub_match = re.search(r"([0-9.,]+)\s+subscribers?", label, re.I)
        vid_match = re.search(r"([0-9.,]+)\s+videos?", label, re.I)
        if sub_match and "subscribers" not in result:
            result["subscribers"] = parse_count(sub_match.group(1))
            result["subscribers_text"] = subscribers_text_for(result["subscribers"])
        if vid_match and result.get("video_count") is None:
            result["video_count"] = parse_count(vid_match.group(1))
    if "viewCountText" not in (about or {}) and result.get("total_views") is None:
        view_match = re.search(r'"viewCountText":"([^"]+)"', html)
        if view_match:
            result["total_views"] = parse_exact_count(view_match.group(1)) or parse_count(
                view_match.group(1)
            )
    joined_match = re.search(r"Joined ([A-Z][a-z]{2} \d{1,2}, \d{4})", html)
    if joined_match and not result.get("joined"):
        result["joined"] = joined_match.group(1)
    if result.get("subscribers") is None and "subscriberCountText" not in (about or {}):
        # Hidden subscriber counts stay null rather than becoming zero.
        if "subscribers" not in result:
            result["subscribers_hidden"] = True
    return result


def parse_rss(xml_text: str) -> list[dict[str, Any]]:
    root = ET.fromstring(xml_text)
    videos = []
    for entry in root.findall("atom:entry", ATOM_NS):
        video_id = (entry.findtext("yt:videoId", default="", namespaces=ATOM_NS) or "").strip()
        if not video_id:
            continue
        title = (entry.findtext("atom:title", default="", namespaces=ATOM_NS) or "").strip()
        published = (entry.findtext("atom:published", default="", namespaces=ATOM_NS) or "").strip()
        link_el = entry.find("atom:link", ATOM_NS)
        href = link_el.get("href") if link_el is not None else ""
        stats = entry.find("media:group/media:community/media:statistics", ATOM_NS)
        stars = entry.find("media:group/media:community/media:starRating", ATOM_NS)
        views = parse_count(stats.get("views")) if stats is not None else None
        likes = parse_count(stars.get("count")) if stars is not None else None
        videos.append(
            {
                "id": video_id,
                "title": title,
                "published_utc": published,
                "url": href,
                "views": views,
                "likes": likes,
                "type": "Short" if "/shorts/" in (href or "") else "Video",
            }
        )
    return videos


def parse_duration_badge(text: str | None) -> int | None:
    if not text:
        return None
    parts = text.strip().split(":")
    if not all(part.isdigit() for part in parts):
        return None
    seconds = 0
    for part in parts:
        seconds = seconds * 60 + int(part)
    return seconds


def parse_channel_listings(html: str) -> dict[str, dict[str, Any]]:
    data = extract_json_after(html, "ytInitialData")
    found: dict[str, dict[str, Any]] = {}
    if not data:
        return found
    for node in find_all_nodes(data, "shortsLockupViewModel"):
        model = node.get("shortsLockupViewModel") or {}
        video_id = None
        reel = (
            ((model.get("onTap") or {}).get("innertubeCommand") or {}).get("reelWatchEndpoint")
            or {}
        )
        video_id = reel.get("videoId")
        entity = str(model.get("entityId") or "")
        if not video_id and entity.startswith("shorts-shelf-item-"):
            video_id = entity.replace("shorts-shelf-item-", "", 1)
        if not video_id:
            continue
        access = model.get("accessibilityText") or ""
        views = None
        view_match = re.search(r"([0-9,]+)\s+views", access, re.I)
        if view_match:
            views = parse_exact_count(view_match.group(1) + " views")
        title = None
        overlay = model.get("overlayMetadata") or {}
        primary = overlay.get("primaryText") or {}
        if isinstance(primary, dict):
            title = primary.get("content")
        found[video_id] = {
            "id": video_id,
            "title": title,
            "views": views,
            "type": "Short",
            "url": f"https://www.youtube.com/shorts/{video_id}",
        }
    for node in find_all_nodes(data, "lockupViewModel"):
        model = node.get("lockupViewModel") or {}
        video_id = None
        content_id = model.get("contentId")
        if isinstance(content_id, str) and len(content_id) == 11:
            video_id = content_id
        if not video_id:
            continue
        title = None
        metadata = ((model.get("metadata") or {}).get("lockupMetadataViewModel") or {})
        title_obj = metadata.get("title") or {}
        if isinstance(title_obj, dict):
            title = title_obj.get("content")
        duration = None
        overlays = ((model.get("contentImage") or {}).get("thumbnailViewModel") or {}).get(
            "overlays"
        ) or []
        for overlay in overlays:
            badges = ((overlay.get("thumbnailBottomOverlayViewModel") or {}).get("badges")) or []
            for badge in badges:
                text = ((badge.get("thumbnailBadgeViewModel") or {}).get("text"))
                duration = parse_duration_badge(text) or duration
        found[video_id] = {
            "id": video_id,
            "title": title,
            "duration": duration,
            "type": "Video",
            "url": f"https://www.youtube.com/watch?v={video_id}",
        }
    return found


def parse_watch_page(html: str) -> dict[str, Any]:
    result: dict[str, Any] = {}
    data = extract_json_after(html, "ytInitialData")
    if data:
        for node in find_all_nodes(data, "factoidRenderer"):
            fact = node.get("factoidRenderer") or {}
            label = ((fact.get("label") or {}).get("simpleText") or "").strip().lower()
            access = fact.get("accessibilityText") or ""
            value = ((fact.get("value") or {}).get("simpleText") or "")
            if label == "likes":
                count = parse_exact_count(access) or parse_exact_count(value)
                if count is not None:
                    result["likes"] = count
            elif label == "views":
                count = parse_exact_count(access) or parse_exact_count(str(value) + " views")
                if count is not None:
                    result["views"] = count
        date_text = find_first(data, "dateText")
        if isinstance(date_text, dict):
            date_text = date_text.get("simpleText")
        if isinstance(date_text, str):
            result["published_date_text"] = date_text
        title_runs = None
        video_primary = find_first(data, "videoPrimaryInfoRenderer")
        if isinstance(video_primary, dict):
            title_obj = video_primary.get("title") or {}
            runs = title_obj.get("runs") if isinstance(title_obj, dict) else None
            if runs:
                title_runs = "".join(run.get("text", "") for run in runs)
        if title_runs:
            result["title"] = title_runs
    view_match = re.search(r'"viewCount":"(\d+)"', html)
    if view_match and "views" not in result:
        result["views"] = int(view_match.group(1))
    return result


def fetch_comment_count(video_id: str) -> int | None:
    nxt = innertube("next", {"context": INNERTUBE_CONTEXT, "videoId": video_id})
    tokens: list[str] = []
    for node in find_all_nodes(nxt, "continuationItemRenderer"):
        renderer = node.get("continuationItemRenderer") or {}
        endpoint = renderer.get("continuationEndpoint") or {}
        api = ((endpoint.get("commandMetadata") or {}).get("webCommandMetadata") or {}).get("apiUrl")
        token = (endpoint.get("continuationCommand") or {}).get("token")
        if token and api and api.endswith("/next"):
            tokens.append(token)
    for token in tokens:
        try:
            resp = innertube("next", {"context": INNERTUBE_CONTEXT, "continuation": token})
        except FetchError:
            continue
        headers = find_all_nodes(resp, "commentsHeaderRenderer")
        for header_node in headers:
            header = header_node.get("commentsHeaderRenderer") or {}
            count_text = header.get("countText") or {}
            runs = count_text.get("runs") if isinstance(count_text, dict) else None
            if not runs:
                continue
            text = "".join(run.get("text", "") for run in runs)
            count = parse_count(text)
            if count is not None:
                return count
    return None


def to_et(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(ET_TZ)


def parse_published_utc(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def published_fields_from_utc(value: str | None) -> tuple[str | None, str | None, str | None]:
    parsed = parse_published_utc(value)
    if not parsed:
        return None, None, None
    local = to_et(parsed)
    iso = local.replace(microsecond=0).isoformat()
    return local.strftime("%Y-%m-%d"), local.strftime("%H:%M"), iso


def round1(value: float | None) -> float | None:
    if value is None:
        return None
    return round(float(value) + 1e-12, 1)


def pct(numerator: float, denominator: float, digits: int = 2) -> float | None:
    if not denominator:
        return None
    value = 100.0 * numerator / denominator
    return round(value + 1e-12, digits)


def median_or_none(values: list[float]) -> float | None:
    if not values:
        return None
    value = float(median(values))
    if value == int(value):
        return int(value) if value == int(value) else value
    return round1(value)


def performer_row(upload: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": upload["id"],
        "title": upload["title"],
        "views": upload.get("views"),
        "likes": upload.get("likes"),
        "published_at_et": upload.get("published_at_et"),
        "channel_slug": upload.get("channel_slug"),
    }


def summarize_uploads(uploads: list[dict[str, Any]], pulled_at: datetime) -> dict[str, Any] | None:
    if not uploads:
        return None
    ordered = sorted(uploads, key=lambda item: item.get("published_at_et") or "")
    views = [int(item.get("views") or 0) for item in ordered]
    likes_known = [item.get("likes") for item in ordered if item.get("likes") is not None]
    comments_known = [item.get("comments") for item in ordered if item.get("comments") is not None]
    durations = [item.get("duration_s") for item in ordered if item.get("duration_s") is not None]
    shorts = [item for item in ordered if item.get("format") == "Short"]
    long_form = [item for item in ordered if item.get("format") != "Short"]
    first = ordered[0].get("published_at_et")
    latest = ordered[-1].get("published_at_et")
    first_dt = datetime.fromisoformat(first) if first else None
    latest_dt = datetime.fromisoformat(latest) if latest else None
    span_days = None
    uploads_per_week = None
    days_since = None
    if first_dt and latest_dt:
        span_days = round1((latest_dt - first_dt).total_seconds() / 86400)
        if span_days and span_days > 0:
            uploads_per_week = round(len(ordered) / span_days * 7 + 1e-12, 2)
        elif len(ordered) == 1:
            uploads_per_week = None
    if latest_dt:
        days_since = round1((pulled_at - latest_dt).total_seconds() / 86400)
    gaps = []
    for prev, curr in zip(ordered, ordered[1:]):
        try:
            a = datetime.fromisoformat(prev["published_at_et"])
            b = datetime.fromisoformat(curr["published_at_et"])
            gaps.append((b - a).total_seconds() / 3600)
        except (KeyError, TypeError, ValueError):
            continue
    sum_views = sum(views)
    sum_likes = sum(int(v) for v in likes_known)
    sum_comments = sum(int(v) for v in comments_known)
    like_rate = pct(sum_likes, sum_views, 2) if sum_views else None
    engagement = pct(sum_likes + sum_comments, sum_views, 2) if sum_views else None
    by_views = sorted(ordered, key=lambda item: int(item.get("views") or 0), reverse=True)
    top_n = min(5, len(ordered))
    summary: dict[str, Any] = {
        "uploads": len(ordered),
        "shorts": len(shorts),
        "long_form": len(long_form),
        "sum_views": sum_views,
        "avg_views_per_upload": round1(sum_views / len(ordered)),
        "median_views": median_or_none(views),
        "sum_likes_known": sum_likes,
        "likes_unknown_uploads": len(ordered) - len(likes_known),
        "like_rate_pct": like_rate,
        "like_rate_basis_uploads": len(likes_known),
        "sum_comments_known": sum_comments,
        "comments_unknown_uploads": len(ordered) - len(comments_known),
        "engagement_rate_pct": engagement,
        "avg_duration_s": round1(sum(durations) / len(durations)) if durations else None,
        "shorts_views": sum(int(item.get("views") or 0) for item in shorts),
        "long_form_views": sum(int(item.get("views") or 0) for item in long_form),
        "first_upload_et": first,
        "latest_upload_et": latest,
        "active_span_days": span_days,
        "uploads_per_week": uploads_per_week,
        "median_gap_hours": round1(median(gaps)) if gaps else None,
        "days_since_latest_upload": days_since,
        "top_performers": [performer_row(item) for item in by_views[:top_n]],
        "bottom_performers": [performer_row(item) for item in list(reversed(by_views[-top_n:]))],
    }
    if len(ordered) >= 4:
        half = len(ordered) // 2
        earlier = ordered[:half]
        recent = ordered[-half:]
        earlier_avg = round1(sum(int(item.get("views") or 0) for item in earlier) / len(earlier))
        recent_avg = round1(sum(int(item.get("views") or 0) for item in recent) / len(recent))
        summary["earlier_half"] = {"uploads": len(earlier), "avg_views": earlier_avg}
        summary["recent_half"] = {"uploads": len(recent), "avg_views": recent_avg}
        if earlier_avg:
            summary["recent_vs_earlier_pct"] = round1(100.0 * (recent_avg - earlier_avg) / earlier_avg)
        else:
            summary["recent_vs_earlier_pct"] = None
    return summary


def video_sort_key(video: dict[str, Any]) -> tuple:
    return (video.get("published") or "", video.get("published_time") or "", video.get("id") or "")


def resolve_video_count(
    scraped_count: Any,
    previous_count: Any,
    tracked_videos: Any,
) -> int | None:
    """Never let a partial public scrape drop video_count below tracked uploads."""
    scraped = scraped_count if isinstance(scraped_count, int) else None
    previous = previous_count if isinstance(previous_count, int) else None
    tracked = tracked_videos if isinstance(tracked_videos, int) else None
    chosen = scraped if scraped is not None else previous
    floors = [value for value in (previous, tracked) if value is not None]
    if chosen is None:
        return max(floors) if floors else None
    if floors and chosen < max(floors):
        return max(floors)
    return chosen


def refresh_channel(channel: dict[str, Any]) -> dict[str, Any]:
    """Return scraped public metrics for one channel. Missing keys mean keep last known."""
    channel_id = channel.get("id")
    scraped: dict[str, Any] = {"ok": False, "videos": {}, "listing_ids": []}
    if not channel_id:
        return scraped

    about_ok = False
    try:
        about_html = fetch_text(f"https://www.youtube.com/channel/{channel_id}/about")
        about = parse_about_page(about_html)
        about_ok = True
        scraped.update({k: v for k, v in about.items() if v is not None or k in {"terminated", "no_content"}})
        if about.get("terminated"):
            scraped["ok"] = True
            scraped["terminated"] = True
            return scraped
    except (FetchError, ET.ParseError, json.JSONDecodeError) as exc:
        log(f"  about page failed for {channel.get('slug')}: {exc}")

    rss_videos: list[dict[str, Any]] = []
    try:
        rss_xml = fetch_text(f"https://www.youtube.com/feeds/videos.xml?channel_id={channel_id}")
        rss_videos = parse_rss(rss_xml)
        for item in rss_videos:
            scraped["videos"][item["id"]] = item
    except (FetchError, ET.ParseError) as exc:
        log(f"  RSS failed for {channel.get('slug')}: {exc}")

    listing_ids: list[str] = []
    listing_ok = False
    for path in ("/shorts", "/videos"):
        try:
            html = fetch_text(f"https://www.youtube.com/channel/{channel_id}{path}")
            listing = parse_channel_listings(html)
            listing_ok = True
            for video_id, item in listing.items():
                listing_ids.append(video_id)
                current = scraped["videos"].setdefault(video_id, {"id": video_id})
                for key, value in item.items():
                    if value is not None and current.get(key) in (None, ""):
                        current[key] = value
                    elif key in {"views", "duration", "title", "type", "url"} and value is not None:
                        if key == "views" and current.get("views") is None:
                            current["views"] = value
                        elif key != "views":
                            current[key] = current.get(key) or value
        except FetchError as exc:
            log(f"  listing {path} failed for {channel.get('slug')}: {exc}")

    scraped["listing_ids"] = list(dict.fromkeys(listing_ids))
    listing_count = len(scraped["listing_ids"]) if listing_ok and scraped["listing_ids"] else None
    about_count = scraped.get("video_count") if isinstance(scraped.get("video_count"), int) else None
    if listing_count is not None or about_count is not None:
        # Channel listing pages are paginated. A short first page is a partial
        # scrape, so keep the higher About-page or listing count.
        scraped["video_count"] = max(value for value in (listing_count, about_count) if value is not None)
    elif rss_videos and scraped.get("video_count") is None:
        scraped["video_count"] = max(len(rss_videos), channel.get("video_count") or 0)

    scraped["ok"] = about_ok or bool(rss_videos) or listing_ok
    if scraped.get("no_content") and not scraped["videos"] and not scraped["listing_ids"]:
        scraped["video_count"] = 0
        scraped.setdefault("total_views", 0)
    return scraped


def refresh_video(video_id: str, known: dict[str, Any]) -> dict[str, Any]:
    updated = dict(known)
    watch_urls = [
        f"https://www.youtube.com/watch?v={video_id}",
        known.get("url") or f"https://www.youtube.com/shorts/{video_id}",
    ]
    parsed: dict[str, Any] = {}
    last_error = None
    for url in dict.fromkeys(watch_urls):
        try:
            html = fetch_text(url)
            parsed = parse_watch_page(html)
            if parsed.get("views") is not None or parsed.get("likes") is not None:
                break
        except FetchError as exc:
            last_error = exc
    if not parsed and last_error:
        log(f"    watch page failed for {video_id}: {last_error}")
    for key in ("title", "views", "likes"):
        if parsed.get(key) is not None:
            updated[key] = parsed[key]
    try:
        comments = fetch_comment_count(video_id)
        if comments is not None:
            updated["comments"] = comments
    except (FetchError, json.JSONDecodeError, KeyError) as exc:
        log(f"    comments failed for {video_id}: {exc}")
    return updated


def merge_video_record(
    existing: dict[str, Any] | None,
    scraped: dict[str, Any],
    channel: dict[str, Any],
) -> dict[str, Any]:
    video = dict(existing or {})
    video_id = scraped.get("id") or video.get("id")
    video["id"] = video_id
    video["channel"] = channel.get("name")
    video["channel_slug"] = channel.get("slug")
    if scraped.get("title"):
        video["title"] = scraped["title"]
    video.setdefault("title", scraped.get("title") or video_id)
    video_type = scraped.get("type") or video.get("type") or "Short"
    if scraped.get("url") and "/watch?v=" in scraped.get("url", "") and "/shorts/" not in scraped.get("url", ""):
        video_type = "Video"
    if scraped.get("type") == "Short" or "/shorts/" in str(scraped.get("url") or video.get("url") or ""):
        if video_type != "Video" or scraped.get("type") == "Short":
            video_type = scraped.get("type") or video.get("type") or "Short"
    video["type"] = video_type
    if video_type == "Short":
        video["url"] = f"https://www.youtube.com/shorts/{video_id}"
    else:
        video["url"] = f"https://www.youtube.com/watch?v={video_id}"
    published, published_time, published_iso = published_fields_from_utc(scraped.get("published_utc"))
    if published:
        video["published"] = published
    if published_time:
        video["published_time"] = published_time
    if published_iso:
        video["published_at_et"] = published_iso
    for key in ("views", "likes", "comments"):
        if scraped.get(key) is not None:
            video[key] = scraped[key]
        elif existing and existing.get(key) is not None:
            video[key] = existing[key]
    # Keep a previously measured duration when we already have one. Thumbnail
    # badges are rounded to the nearest second and can drift by a second.
    if existing and existing.get("duration") is not None:
        video["duration"] = existing["duration"]
    elif scraped.get("duration") is not None:
        video["duration"] = scraped["duration"]
    video.setdefault("views", existing.get("views") if existing else None)
    video.setdefault("likes", existing.get("likes") if existing else None)
    video.setdefault("comments", existing.get("comments") if existing else None)
    video.setdefault("duration", existing.get("duration") if existing else None)
    for key in (
        "subscribers_gained",
        "subscribers_lost",
        "net_subscribers",
        "subscriber_metrics_status",
        "style_type",
        "style_type_source",
        "like_rate_pct",
    ):
        if existing and existing.get(key) is not None:
            video[key] = existing[key]
    return video


def rebuild_analytics_upload(video: dict[str, Any], previous: dict[str, Any] | None) -> dict[str, Any]:
    published_at = video.get("published_at_et") or (previous or {}).get("published_at_et")
    if not published_at and video.get("published"):
        time_part = video.get("published_time") or "00:00"
        published_at = f"{video['published']}T{time_part}:00-05:00"
        try:
            published_at = datetime.fromisoformat(
                f"{video['published']}T{time_part}:00"
            ).replace(tzinfo=ET_TZ).isoformat()
        except ValueError:
            pass
    return {
        "id": video["id"],
        "channel_slug": video.get("channel_slug"),
        "title": video.get("title"),
        "format": "Long-form" if video.get("type") == "Video" else "Short",
        "published_at_et": published_at,
        "views": video.get("views"),
        "likes": video.get("likes"),
        "comments": video.get("comments"),
        "duration_s": video.get("duration"),
        "url": video.get("url"),
        "style_type": video.get("style_type"),
        "style_type_source": video.get("style_type_source"),
        "like_rate_pct": video.get("like_rate_pct"),
        "subscribers_gained": video.get("subscribers_gained"),
        "subscribers_lost": video.get("subscribers_lost"),
        "net_subscribers": video.get("net_subscribers"),
        "subscriber_metrics_status": video.get("subscriber_metrics_status"),
    }


def update_production_competition(
    data: dict[str, Any],
    channels_by_slug: dict[str, dict[str, Any]],
    videos: list[dict[str, Any]],
    pulled_at: datetime,
) -> None:
    competition = data.get("production_competition")
    if not isinstance(competition, dict):
        return
    today = pulled_at.date()

    def side_stats(slugs: list[str]) -> dict[str, Any]:
        per_channel = {}
        subscribers = 0
        channel_views = 0
        sum_video_views = 0
        public_uploads = 0
        sum_likes = 0
        uploads_last_7 = 0
        uploads_today = 0
        for slug in slugs:
            channel = channels_by_slug.get(slug) or {}
            channel_videos = [video for video in videos if video.get("channel_slug") == slug]
            sub = channel.get("subscribers")
            views = channel.get("total_views")
            likes = sum(int(video.get("likes") or 0) for video in channel_videos)
            per_channel[slug] = {
                "subscribers": sub,
                "channel_views": views,
                "public_uploads": channel.get("video_count")
                if channel.get("video_count") is not None
                else len(channel_videos),
                "sum_likes": likes,
            }
            if isinstance(sub, int):
                subscribers += sub
            if isinstance(views, int):
                channel_views += views
            sum_video_views += sum(int(video.get("views") or 0) for video in channel_videos)
            public_uploads += int(per_channel[slug]["public_uploads"] or 0)
            sum_likes += likes
            for video in channel_videos:
                published = video.get("published")
                published_at = video.get("published_at_et")
                dt = None
                if published_at:
                    try:
                        dt = datetime.fromisoformat(published_at)
                    except ValueError:
                        dt = None
                if dt is None and published:
                    try:
                        dt = datetime.fromisoformat(published).replace(tzinfo=ET_TZ)
                    except ValueError:
                        dt = None
                if dt is None:
                    continue
                local = to_et(dt)
                if local.date() == today:
                    uploads_today += 1
                if local.date() >= (today - timedelta(days=6)):
                    uploads_last_7 += 1
        previous = {}
        return {
            "per_channel": per_channel,
            "subscribers": subscribers,
            "channel_views": channel_views,
            "sum_video_views": sum_video_views,
            "public_uploads": public_uploads,
            "uploads_last_7_days": uploads_last_7,
            "uploads_today": uploads_today,
            "sum_likes": sum_likes,
        }

    for side_key in ("four_station_production_line", "self_contained_bots"):
        side = competition.get(side_key)
        if not isinstance(side, dict):
            continue
        slugs = list(side.get("channels") or [])
        stats = side_stats(slugs)
        side["per_channel"] = stats["per_channel"]
        for field in (
            "subscribers",
            "channel_views",
            "sum_video_views",
            "public_uploads",
            "uploads_last_7_days",
            "uploads_today",
            "sum_likes",
        ):
            side[field] = stats[field]
        side.setdefault("first_pass_qa_pass_rate", None)
        side.setdefault("redo_count", None)
    competition["as_of_et"] = pulled_at.replace(microsecond=0).isoformat()


def parse_joined_date(value: Any) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    for fmt in JOINED_DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).replace(tzinfo=ET_TZ)
        except ValueError:
            continue
    return None


def parse_video_published(video: dict[str, Any]) -> datetime | None:
    raw = video.get("published_at_et")
    if raw:
        try:
            return to_et(datetime.fromisoformat(str(raw)))
        except ValueError:
            pass
    published = video.get("published")
    if not published:
        return None
    time_part = video.get("published_time") or "00:00"
    try:
        return datetime.fromisoformat(f"{published}T{time_part}:00").replace(tzinfo=ET_TZ)
    except ValueError:
        return None


def is_long_form_video(video: dict[str, Any]) -> bool:
    return video.get("format") == "Long-form" or video.get("type") == "Video"


def is_short_video(video: dict[str, Any]) -> bool:
    return not is_long_form_video(video)


def like_rate_pct(likes: Any, views: Any) -> float | None:
    if likes is None or views is None:
        return None
    try:
        likes_n = float(likes)
        views_n = float(views)
    except (TypeError, ValueError):
        return None
    if views_n <= 0:
        return None
    return pct(likes_n, views_n, 2)


def net_subscribers(gained: Any, lost: Any) -> int | None:
    if gained is None or lost is None:
        return None
    try:
        return int(gained) - int(lost)
    except (TypeError, ValueError):
        return None


def load_style_type_overrides(path: Path | None = None) -> dict[str, str]:
    override_path = path or STYLE_TYPE_OVERRIDES_PATH
    if not override_path.exists():
        return {}
    try:
        payload = json.loads(override_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        log(f"Style type overrides skipped: {override_path.name} is not valid JSON")
        return {}
    raw = payload.get("overrides") if isinstance(payload, dict) else None
    if not isinstance(raw, dict):
        return {}
    overrides: dict[str, str] = {}
    allowed = set(STYLE_TYPES)
    for video_id, style in raw.items():
        if isinstance(video_id, str) and isinstance(style, str) and style in allowed:
            overrides[video_id.strip()] = style
    return overrides


def _title_matches(title: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, title, re.I) for pattern in patterns)


COMEDY_TITLE_PATTERNS = (
    r"open house",
    r"elf on the shelf|vs the elf|vs el elfo|elfo en el estante",
    r"coffee shop",
    r"dating app",
    r"mall santa",
    r"\bdmv\b",
    r"self-checkout",
    r"hr rep",
    r"roommate",
    r"as his generator",
    r"brought doom a goat",
    r"stuck in doom",
    r"watches avengers|ve avengers",
    r"vive con thor",
    r"superman tested",
)
DEADPAN_TITLE_PATTERNS = (
    r"don'?t blink",
    r"\(night\s*\d+\)",
    r"i kneel to no god",
)
SLEEP_TITLE_PATTERNS = (
    r"fireplace",
    r"chalet",
    r"\bsleep\b",
    r"ambien(?:ce|t)",
    r"\d+\s*hours?",
    r"rainy",
    r"ocean villa",
)
VS_TITLE_PATTERNS = (
    r"\bvs\.?\b",
    r"\bversus\b",
    r"who wins",
    r"who rules",
)
COMIC_TITLE_PATTERNS = (
    r"secret wars",
    r"battleworld",
    r"issue\s*#?\d",
    r"\bexplained\b",
    r"sinister",
)
CLIP_COMIC_TITLE_PATTERNS = (
    r"what if",
    r"¿y si\b",
    r"\bmcu\b",
    r"avengers:\s*doomsday",
)


def classify_style_type(
    video: dict[str, Any],
    overrides: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Return (style_type, source) where source is override or auto."""
    video_id = str(video.get("id") or "")
    override_map = overrides if overrides is not None else load_style_type_overrides()
    if video_id and video_id in override_map:
        return override_map[video_id], "override"

    title = str(video.get("title") or "")
    slug = str(video.get("channel_slug") or "")
    if slug == "stillwater-after-dark" or _title_matches(title, SLEEP_TITLE_PATTERNS):
        return "Sleep Ambience", "auto"
    if _title_matches(title, COMEDY_TITLE_PATTERNS):
        return "Comedy Skit", "auto"
    if _title_matches(title, DEADPAN_TITLE_PATTERNS):
        return "Deadpan Loop", "auto"
    if slug == "crossover-clash" or _title_matches(title, VS_TITLE_PATTERNS):
        return "VS Battle", "auto"
    if slug == "comics-lane-truth" or (
        slug in {"multiverse-what-ifs", "multiverso-que-pasaria-si"}
        and _title_matches(title, COMIC_TITLE_PATTERNS)
        and not _title_matches(title, CLIP_COMIC_TITLE_PATTERNS)
    ):
        return "Comic Breakdown", "auto"
    if _title_matches(title, CLIP_COMIC_TITLE_PATTERNS) or slug in {
        "multiverse-what-ifs",
        "multiverso-que-pasaria-si",
    }:
        return "Clip + Comic", "auto"
    if slug == "comics-lane-truth":
        return "Comic Breakdown", "auto"
    return "Other", "auto"


def apply_style_and_like_rate(
    video: dict[str, Any],
    overrides: dict[str, str] | None = None,
) -> dict[str, Any]:
    style, source = classify_style_type(video, overrides)
    video["style_type"] = style
    video["style_type_source"] = source
    video["like_rate_pct"] = like_rate_pct(video.get("likes"), video.get("views"))
    return video


def summarize_style_types(videos: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {style: [] for style in STYLE_TYPES}
    for video in videos:
        style = video.get("style_type") if video.get("style_type") in STYLE_TYPES else "Other"
        grouped[str(style)].append(video)
    rows: list[dict[str, Any]] = []
    for style in STYLE_TYPES:
        items = grouped[style]
        if not items:
            continue
        views = [float(item["views"]) for item in items if isinstance(item.get("views"), (int, float))]
        like_rates = [
            float(item["like_rate_pct"])
            for item in items
            if isinstance(item.get("like_rate_pct"), (int, float))
        ]
        nets = [
            float(item["net_subscribers"])
            for item in items
            if isinstance(item.get("net_subscribers"), (int, float))
        ]
        pending = all(
            item.get("subscriber_metrics_status") != SUBSCRIBER_METRICS_ANALYTICS for item in items
        )
        rows.append(
            {
                "style_type": style,
                "video_count": len(items),
                "avg_views": round(sum(views) / len(views) + 1e-12, 1) if views else None,
                "avg_like_rate_pct": (
                    round(sum(like_rates) / len(like_rates) + 1e-12, 2) if like_rates else None
                ),
                "avg_net_subscribers": (
                    None if pending or not nets else round(sum(nets) / len(nets) + 1e-12, 2)
                ),
                "subscriber_metrics_status": (
                    SUBSCRIBER_METRICS_OAUTH_PENDING if pending else SUBSCRIBER_METRICS_ANALYTICS
                ),
            }
        )
    return rows


def first_upload_at(videos: list[dict[str, Any]]) -> datetime | None:
    dates = [parsed for parsed in (parse_video_published(video) for video in videos) if parsed]
    return min(dates) if dates else None


def channel_age_days(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> int | None:
    start = parse_joined_date(channel.get("joined")) or first_upload_at(videos)
    if not start:
        return None
    days = (to_et(as_of).date() - to_et(start).date()).days
    return max(days, 1)


def rolling_90d_shorts_views(
    videos: list[dict[str, Any]],
    as_of: datetime,
    age_days: int | None,
) -> tuple[int, str, str]:
    """Estimate rolling 90-day Shorts views from public lifetime video views.

    Channels that are 90 days old or younger have existed entirely inside the
    current window, so lifetime public Shorts views equal the rolling total.
    Older channels can only be approximated from Shorts published in the window,
    because public pages do not expose views accrued on older Shorts.
    """
    shorts = [video for video in videos if is_short_video(video)]
    if age_days is None or age_days <= ROLLING_WINDOW_DAYS:
        views = sum(int(video.get("views") or 0) for video in shorts)
        note = (
            "Channel age is not publicly available, so this uses public lifetime Shorts views."
            if age_days is None
            else "Channel is 90 days old or younger, so public lifetime Shorts views equal the rolling 90-day window."
        )
        return (
            views,
            "lifetime_public_shorts_views",
            note,
        )
    window_start = to_et(as_of) - timedelta(days=ROLLING_WINDOW_DAYS)
    in_window = []
    for video in shorts:
        published = parse_video_published(video)
        if published is None or published >= window_start:
            in_window.append(video)
    views = sum(int(video.get("views") or 0) for video in in_window)
    return (
        views,
        "shorts_published_in_last_90_days",
        "Public pages do not expose views accrued in the last 90 days on older Shorts, so this uses lifetime views of Shorts published in the window.",
    )


def goal_progress(current: int | float | None, target: int | float) -> dict[str, Any]:
    if current is None or not isinstance(current, (int, float)):
        return {"current": None, "target": target, "pct": None, "remaining": None}
    current_value = float(current)
    remaining = max(0.0, float(target) - current_value)
    pct_complete = 0.0 if not target else min(100.0, 100.0 * current_value / float(target))
    remaining_out: int | float = int(remaining) if remaining == int(remaining) else round(remaining, 1)
    return {
        "current": int(current_value) if current_value == int(current_value) else current_value,
        "target": target,
        "pct": round(pct_complete + 1e-12, 4),
        "remaining": remaining_out,
    }


def pace_status(avg_views_per_day: float | None, required: float = REQUIRED_DAILY_PACE) -> str:
    if avg_views_per_day is None:
        return "no_data"
    if avg_views_per_day >= required:
        return "ahead"
    return "behind"


_ANALYTICS_ACCESS_TOKENS: dict[str, str] = {}
_ANALYTICS_CONFIG_WARNING_LOGGED = False


def reset_analytics_state() -> None:
    """Clear cached Analytics tokens. Used by tests and a fresh refresh run."""
    global _ANALYTICS_CONFIG_WARNING_LOGGED
    _ANALYTICS_ACCESS_TOKENS.clear()
    _ANALYTICS_CONFIG_WARNING_LOGGED = False


def hours_from_minutes(minutes: float) -> float:
    return round(float(minutes) / 60.0 + 1e-12, 1)


def watch_hours_display(hours: int | float | None) -> str:
    if hours is None:
        return WATCH_HOURS_UNAVAILABLE
    value = float(hours)
    if value == 0:
        return "0h"
    return f"{value:.1f}h"


def analytics_http(
    url: str,
    *,
    data: bytes | None = None,
    headers: dict[str, str] | None = None,
    retries: int = RETRY_COUNT,
) -> tuple[int | None, bytes]:
    """POST/GET helper for OAuth and YouTube Analytics. Never logs request secrets."""
    req_headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/json",
    }
    if headers:
        req_headers.update(headers)
    last_status: int | None = None
    last_body = b""
    for attempt in range(1, retries + 1):
        request = urllib.request.Request(url, data=data, headers=req_headers)
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
                return int(response.status), response.read()
        except urllib.error.HTTPError as exc:
            last_status = int(exc.code)
            try:
                last_body = exc.read() or b""
            except Exception:  # noqa: BLE001 - error bodies are optional
                last_body = b""
            if last_status in {400, 401, 403, 404} or attempt >= retries:
                return last_status, last_body
            time.sleep(RETRY_SLEEP * attempt)
        except (urllib.error.URLError, TimeoutError, OSError):
            last_status = None
            last_body = b""
            if attempt < retries:
                time.sleep(RETRY_SLEEP * attempt)
    return last_status, last_body


def parse_json_bytes(raw: bytes) -> Any | None:
    if not raw:
        return None
    try:
        return json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None


def oauth_error_code(payload: Any) -> str | None:
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, str) and error:
            return error
        nested = payload.get("error")
        if isinstance(nested, dict):
            status = nested.get("status") or nested.get("message")
            if isinstance(status, str) and status:
                return status
    return None


def load_analytics_credentials() -> tuple[str, str, dict[str, str]] | None:
    """Return OAuth client credentials and per-slug refresh tokens, or None."""
    global _ANALYTICS_CONFIG_WARNING_LOGGED
    client_id = (os.environ.get(YT_OAUTH_CLIENT_ID_ENV) or "").strip()
    oauth_secret = (os.environ.get(YT_OAUTH_CLIENT_SECRET_ENV) or "").strip()
    raw_tokens = (os.environ.get(YT_ANALYTICS_REFRESH_TOKENS_ENV) or "").strip()
    if not client_id or not oauth_secret or not raw_tokens:
        return None
    try:
        parsed = json.loads(raw_tokens)
    except json.JSONDecodeError:
        if not _ANALYTICS_CONFIG_WARNING_LOGGED:
            log("YouTube Analytics skipped: refresh-token JSON is not valid")
            _ANALYTICS_CONFIG_WARNING_LOGGED = True
        return None
    if not isinstance(parsed, dict):
        if not _ANALYTICS_CONFIG_WARNING_LOGGED:
            log("YouTube Analytics skipped: refresh-token JSON must be an object")
            _ANALYTICS_CONFIG_WARNING_LOGGED = True
        return None
    tokens: dict[str, str] = {}
    for slug, token in parsed.items():
        if isinstance(slug, str) and isinstance(token, str) and slug.strip() and token.strip():
            tokens[slug.strip()] = token.strip()
    if not tokens:
        if not _ANALYTICS_CONFIG_WARNING_LOGGED:
            log("YouTube Analytics skipped: refresh-token JSON has no channel tokens")
            _ANALYTICS_CONFIG_WARNING_LOGGED = True
        return None
    return client_id, oauth_secret, tokens


def exchange_refresh_token(client_id: str, oauth_secret: str, refresh_token: str, slug: str) -> str | None:
    cached = _ANALYTICS_ACCESS_TOKENS.get(slug)
    if cached:
        return cached
    body = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": oauth_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    status, raw = analytics_http(
        YT_OAUTH_TOKEN_URL,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    payload = parse_json_bytes(raw)
    if status != 200 or not isinstance(payload, dict):
        reason = oauth_error_code(payload) or (f"HTTP {status}" if status else "network error")
        log(f"YouTube Analytics unavailable for {slug}: {reason}")
        return None
    bearer = payload.get("access_token")
    if not isinstance(bearer, str) or not bearer:
        log(f"YouTube Analytics unavailable for {slug}: token exchange returned no access token")
        return None
    _ANALYTICS_ACCESS_TOKENS[slug] = bearer
    return bearer


def analytics_report_url(params: dict[str, str]) -> str:
    return f"{YT_ANALYTICS_REPORTS_URL}?{urllib.parse.urlencode(params)}"


def query_analytics_report(bearer: str, params: dict[str, str]) -> tuple[int | None, Any]:
    status, raw = analytics_http(
        analytics_report_url(params),
        headers={"Authorization": f"Bearer {bearer}"},
    )
    return status, parse_json_bytes(raw)


def minutes_from_analytics_payload(payload: Any) -> float | None:
    if not isinstance(payload, dict):
        return None
    headers = payload.get("columnHeaders") or []
    metric_index = None
    if isinstance(headers, list):
        for index, header in enumerate(headers):
            if isinstance(header, dict) and header.get("name") == "estimatedMinutesWatched":
                metric_index = index
                break
    rows = payload.get("rows")
    if rows is None:
        return 0.0
    if not isinstance(rows, list):
        return None
    total = 0.0
    for row in rows:
        if not isinstance(row, list) or not row:
            continue
        value = row[metric_index] if metric_index is not None and metric_index < len(row) else row[-1]
        try:
            total += float(value)
        except (TypeError, ValueError):
            return None
    return total


def analytics_window(as_of: datetime) -> tuple[str, str]:
    end = to_et(as_of).date()
    start = end - timedelta(days=WATCH_HOURS_WINDOW_DAYS)
    return start.isoformat(), end.isoformat()


def long_form_video_ids(videos: list[dict[str, Any]]) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    for video in videos:
        if not is_long_form_video(video):
            continue
        video_id = video.get("id")
        if isinstance(video_id, str) and video_id and video_id not in seen:
            seen.add(video_id)
            ids.append(video_id)
    return ids


def query_long_form_minutes_by_content_type(
    bearer: str,
    start_date: str,
    end_date: str,
) -> tuple[float | None, bool]:
    """Return (minutes, rejected). rejected is True when every content-type filter failed."""
    rejected = False
    for content_filter in YT_ANALYTICS_CONTENT_TYPE_FILTERS:
        status, payload = query_analytics_report(
            bearer,
            {
                "ids": "channel==MINE",
                "startDate": start_date,
                "endDate": end_date,
                "metrics": "estimatedMinutesWatched",
                "filters": content_filter,
            },
        )
        if status == 200:
            minutes = minutes_from_analytics_payload(payload)
            if minutes is not None:
                return minutes, False
            return None, False
        if status == 400:
            rejected = True
            continue
        return None, False
    return None, rejected


def query_long_form_minutes_by_video(
    bearer: str,
    video_ids: list[str],
    start_date: str,
    end_date: str,
) -> float | None:
    if not video_ids:
        return 0.0
    total = 0.0
    for offset in range(0, len(video_ids), YT_ANALYTICS_VIDEO_FILTER_LIMIT):
        batch = video_ids[offset : offset + YT_ANALYTICS_VIDEO_FILTER_LIMIT]
        status, payload = query_analytics_report(
            bearer,
            {
                "ids": "channel==MINE",
                "startDate": start_date,
                "endDate": end_date,
                "metrics": "estimatedMinutesWatched",
                "dimensions": "video",
                "filters": "video==" + ",".join(batch),
            },
        )
        if status != 200:
            return None
        minutes = minutes_from_analytics_payload(payload)
        if minutes is None:
            return None
        total += minutes
    return total


def fetch_channel_analytics_watch_hours(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any] | None:
    slug = str(channel.get("slug") or "")
    credentials = load_analytics_credentials()
    if credentials is None:
        return None
    client_id, oauth_secret, tokens = credentials
    refresh_token = tokens.get(slug)
    if not refresh_token:
        log(f"YouTube Analytics skipped for {slug}: no refresh token configured")
        return None
    bearer = exchange_refresh_token(client_id, oauth_secret, refresh_token, slug)
    if not bearer:
        return None
    start_date, end_date = analytics_window(as_of)
    minutes, rejected = query_long_form_minutes_by_content_type(bearer, start_date, end_date)
    basis = WATCH_HOURS_ANALYTICS_BASIS
    if minutes is None and rejected:
        minutes = query_long_form_minutes_by_video(
            bearer,
            long_form_video_ids(videos),
            start_date,
            end_date,
        )
        basis = WATCH_HOURS_ANALYTICS_PER_VIDEO_BASIS
    if minutes is None:
        log(f"YouTube Analytics unavailable for {slug}: report query failed")
        return None
    hours = hours_from_minutes(minutes)
    return {
        "hours": hours,
        "basis": basis,
        "source": WATCH_HOURS_ANALYTICS_SOURCE,
        "start_date": start_date,
        "end_date": end_date,
    }


def watch_hours_slot(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    analytics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    long_form = [video for video in videos if is_long_form_video(video)]
    source = WATCH_HOURS_PUBLIC_SOURCE
    if analytics and isinstance(analytics.get("hours"), (int, float)):
        hours = analytics["hours"]
        display = watch_hours_display(hours)
        basis = str(analytics.get("basis") or WATCH_HOURS_ANALYTICS_BASIS)
        source = str(analytics.get("source") or WATCH_HOURS_ANALYTICS_SOURCE)
    elif channel.get("status") == "Terminated" and not videos:
        hours = None
        display = WATCH_HOURS_UNAVAILABLE
        basis = "terminated_no_public_metrics"
    elif long_form:
        hours = None
        display = WATCH_HOURS_UNAVAILABLE
        basis = "public_api_does_not_expose_watch_hours"
    else:
        hours = 0
        display = "0h"
        basis = "no_public_long_form_uploads"
    progress_4000 = goal_progress(hours, WATCH_HOURS_TARGET_CURRENT)
    progress_8000 = goal_progress(hours, WATCH_HOURS_TARGET_FEB_2027)
    slot = {
        "hours": hours,
        "display": display,
        "long_form_uploads": len(long_form),
        "basis": basis,
        "source": source,
        "target_4000": WATCH_HOURS_TARGET_CURRENT,
        "target_8000": WATCH_HOURS_TARGET_FEB_2027,
        "pct_4000": progress_4000["pct"],
        "pct_8000": progress_8000["pct"],
        "remaining_4000": progress_4000["remaining"],
        "remaining_8000": progress_8000["remaining"],
    }
    if analytics and analytics.get("start_date") and analytics.get("end_date"):
        slot["start_date"] = analytics["start_date"]
        slot["end_date"] = analytics["end_date"]
    return slot


def subscriber_metrics_from_analytics_payload(payload: Any) -> dict[str, dict[str, int]] | None:
    """Parse per-video subscriber rows. Per-video watch minutes are ignored."""
    if not isinstance(payload, dict):
        return None
    headers = payload.get("columnHeaders") or []
    indexes = {"video": None, "subscribersGained": None, "subscribersLost": None}
    if isinstance(headers, list):
        for index, header in enumerate(headers):
            if isinstance(header, dict) and header.get("name") in indexes:
                indexes[str(header.get("name"))] = index
    rows = payload.get("rows")
    if rows is None:
        return {}
    if not isinstance(rows, list):
        return None
    parsed: dict[str, dict[str, int]] = {}
    for row in rows:
        if not isinstance(row, list) or not row:
            continue
        video_index = indexes["video"] if indexes["video"] is not None else 0
        if video_index >= len(row):
            continue
        video_id = row[video_index]
        if not isinstance(video_id, str) or not video_id:
            continue
        gained_index = indexes["subscribersGained"]
        lost_index = indexes["subscribersLost"]
        try:
            gained = int(row[gained_index] if gained_index is not None else row[1])
            lost = int(row[lost_index] if lost_index is not None else row[2])
        except (TypeError, ValueError, IndexError):
            return None
        parsed[video_id] = {
            "subscribers_gained": gained,
            "subscribers_lost": lost,
        }
    return parsed


def query_video_subscriber_metrics(
    bearer: str,
    video_ids: list[str],
    start_date: str,
    end_date: str,
) -> dict[str, dict[str, int]] | None:
    if not video_ids:
        return {}
    collected: dict[str, dict[str, int]] = {}
    for offset in range(0, len(video_ids), YT_ANALYTICS_VIDEO_FILTER_LIMIT):
        batch = video_ids[offset : offset + YT_ANALYTICS_VIDEO_FILTER_LIMIT]
        start_index = 1
        while True:
            status, payload = query_analytics_report(
                bearer,
                {
                    "ids": "channel==MINE",
                    "startDate": start_date,
                    "endDate": end_date,
                    "metrics": YT_ANALYTICS_VIDEO_METRICS,
                    "dimensions": "video",
                    "filters": "video==" + ",".join(batch),
                    "maxResults": "200",
                    "startIndex": str(start_index),
                },
            )
            if status != 200:
                return None
            parsed = subscriber_metrics_from_analytics_payload(payload)
            if parsed is None:
                return None
            collected.update(parsed)
            if len(parsed) < 200:
                break
            start_index += 200
    return collected


def fetch_channel_video_subscriber_metrics(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any]:
    """Return per-video subscriber acquisitions when Analytics OAuth is active."""
    slug = str(channel.get("slug") or "")
    pending = {
        "status": SUBSCRIBER_METRICS_OAUTH_PENDING,
        "videos": {},
    }
    credentials = load_analytics_credentials()
    if credentials is None:
        return pending
    client_id, oauth_secret, tokens = credentials
    refresh_token = tokens.get(slug)
    if not refresh_token:
        log(f"YouTube Analytics subscriber metrics skipped for {slug}: no refresh token configured")
        return pending
    bearer = exchange_refresh_token(client_id, oauth_secret, refresh_token, slug)
    if not bearer:
        return {
            "status": SUBSCRIBER_METRICS_UNAVAILABLE,
            "videos": {},
        }
    video_ids = [
        str(video.get("id"))
        for video in videos
        if isinstance(video.get("id"), str) and video.get("id")
    ]
    end_date = to_et(as_of).date().isoformat()
    parsed = query_video_subscriber_metrics(
        bearer,
        video_ids,
        YT_ANALYTICS_LIFETIME_START,
        end_date,
    )
    if parsed is None:
        log(f"YouTube Analytics subscriber metrics unavailable for {slug}: report query failed")
        return {
            "status": SUBSCRIBER_METRICS_UNAVAILABLE,
            "videos": {},
        }
    filled: dict[str, dict[str, int]] = {}
    for video_id in video_ids:
        row = parsed.get(video_id) or {"subscribers_gained": 0, "subscribers_lost": 0}
        filled[video_id] = row
    return {
        "status": SUBSCRIBER_METRICS_ANALYTICS,
        "videos": filled,
        "start_date": YT_ANALYTICS_LIFETIME_START,
        "end_date": end_date,
    }


def apply_subscriber_metrics(
    video: dict[str, Any],
    fetched: dict[str, Any] | None,
    previous: dict[str, Any] | None = None,
) -> dict[str, Any]:
    previous = previous or {}
    status = (fetched or {}).get("status") or SUBSCRIBER_METRICS_OAUTH_PENDING
    video_id = str(video.get("id") or "")
    if status == SUBSCRIBER_METRICS_ANALYTICS:
        row = ((fetched or {}).get("videos") or {}).get(video_id) or {}
        gained = row.get("subscribers_gained")
        lost = row.get("subscribers_lost")
        video["subscribers_gained"] = gained
        video["subscribers_lost"] = lost
        video["net_subscribers"] = net_subscribers(gained, lost)
        video["subscriber_metrics_status"] = SUBSCRIBER_METRICS_ANALYTICS
        return video
    if previous.get("subscriber_metrics_status") == SUBSCRIBER_METRICS_ANALYTICS and previous.get(
        "subscribers_gained"
    ) is not None:
        video["subscribers_gained"] = previous.get("subscribers_gained")
        video["subscribers_lost"] = previous.get("subscribers_lost")
        video["net_subscribers"] = previous.get("net_subscribers")
        if video["net_subscribers"] is None:
            video["net_subscribers"] = net_subscribers(
                video.get("subscribers_gained"), video.get("subscribers_lost")
            )
        video["subscriber_metrics_status"] = SUBSCRIBER_METRICS_ANALYTICS
        return video
    video["subscribers_gained"] = None
    video["subscribers_lost"] = None
    video["net_subscribers"] = None
    video["subscriber_metrics_status"] = (
        SUBSCRIBER_METRICS_UNAVAILABLE
        if status == SUBSCRIBER_METRICS_UNAVAILABLE
        else SUBSCRIBER_METRICS_OAUTH_PENDING
    )
    return video


def countdown_to_threshold(as_of: datetime) -> dict[str, Any]:
    remaining = YPP_THRESHOLD_AT - to_et(as_of)
    total_seconds = max(0, int(remaining.total_seconds()))
    return {
        "target_date": "2027-02-01",
        "target_label": "Feb 1, 2027",
        "days": total_seconds // 86400,
        "hours": (total_seconds % 86400) // 3600,
        "seconds_remaining": total_seconds,
    }


def compute_channel_monetization(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any]:
    channel_videos = [video for video in videos if video.get("channel_slug") == channel.get("slug")]
    age_days = channel_age_days(channel, channel_videos, as_of)
    active_window_days = None if age_days is None else min(ROLLING_WINDOW_DAYS, age_days)
    rolling_views, method, method_note = rolling_90d_shorts_views(channel_videos, as_of, age_days)
    subscribers = channel.get("subscribers")
    subs_progress = goal_progress(subscribers if isinstance(subscribers, int) else None, SUBSCRIBERS_TARGET)
    views_progress = goal_progress(rolling_views, SHORTS_VIEWS_TARGET)
    avg_views_per_day = None
    if active_window_days:
        avg_views_per_day = round(rolling_views / active_window_days + 1e-12, 1)
    pace_ratio = None
    if avg_views_per_day is not None and REQUIRED_DAILY_PACE:
        pace_ratio = round(avg_views_per_day / REQUIRED_DAILY_PACE + 1e-12, 4)
    return {
        "slug": channel.get("slug"),
        "name": channel.get("name"),
        "handle": channel.get("handle"),
        "status": channel.get("status"),
        "url": channel.get("url"),
        "joined": channel.get("joined"),
        "channel_age_days": age_days,
        "active_window_days": active_window_days,
        "subscribers": subscribers if isinstance(subscribers, int) else None,
        "subscribers_hidden": subscribers is None,
        "subscribers_target": SUBSCRIBERS_TARGET,
        "subscribers_pct": subs_progress["pct"],
        "subscribers_remaining": subs_progress["remaining"],
        "rolling_90d_shorts_views": rolling_views,
        "rolling_90d_method": method,
        "rolling_90d_note": method_note,
        "shorts_views_target": SHORTS_VIEWS_TARGET,
        "shorts_views_pct": views_progress["pct"],
        "shorts_views_remaining": views_progress["remaining"],
        "avg_views_per_day": avg_views_per_day,
        "required_daily_pace": round(REQUIRED_DAILY_PACE + 1e-12, 2),
        "pace_ratio": pace_ratio,
        "pace_status": pace_status(avg_views_per_day),
        "watch_hours": watch_hours_slot(
            channel,
            channel_videos,
            fetch_channel_analytics_watch_hours(channel, channel_videos, as_of),
        ),
        "shorts_uploads": sum(1 for video in channel_videos if is_short_video(video)),
        "long_form_uploads": sum(1 for video in channel_videos if is_long_form_video(video)),
    }


def closest_channel(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    eligible = [row for row in rows if isinstance(row.get(key), (int, float))]
    if not eligible:
        return None
    best = max(eligible, key=lambda row: (row[key], row.get("name") or ""))
    return {
        "slug": best.get("slug"),
        "name": best.get("name"),
        "handle": best.get("handle"),
        key: best.get(key),
        "pct": best.get("subscribers_pct") if key == "subscribers" else best.get("shorts_views_pct"),
    }


def watch_hours_basis_note(rows: list[dict[str, Any]]) -> str:
    analytics_backed = any(
        (row.get("watch_hours") or {}).get("source") == WATCH_HOURS_ANALYTICS_SOURCE
        for row in rows
    )
    if analytics_backed:
        return (
            "Each YouTube channel is scored on its own. Rolling 90-day Shorts views "
            "are estimated from public lifetime views and channel age. Long-form watch "
            "hours use rolling 365-day YouTube Analytics when a channel is authorized; "
            "otherwise public pages cannot expose watch hours."
        )
    return (
        "Each YouTube channel is scored on its own. Rolling 90-day Shorts views "
        "are estimated from public lifetime views and channel age. Watch hours "
        "are not exposed on public YouTube pages."
    )


def compute_monetization(
    channels: list[dict[str, Any]],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any]:
    youtube_channels = [channel for channel in channels if channel.get("id")]
    rows = [compute_channel_monetization(channel, videos, as_of) for channel in youtube_channels]
    return {
        "as_of_et": to_et(as_of).replace(microsecond=0).isoformat(),
        "threshold_date": "2027-02-01",
        "threshold_note": (
            "Starting Feb 1, 2027, new YouTube Partner Program applicants need "
            "1,000 subscribers plus either 20 million qualified Shorts views in 90 days "
            "or 8,000 qualified watch hours in 365 days. Until then the public entry "
            "path remains 1,000 subscribers plus 10 million Shorts views or 4,000 watch hours."
        ),
        "subscribers_target": SUBSCRIBERS_TARGET,
        "shorts_views_target": SHORTS_VIEWS_TARGET,
        "window_days": ROLLING_WINDOW_DAYS,
        "required_daily_pace": round(REQUIRED_DAILY_PACE + 1e-12, 2),
        "watch_hours_target_current": WATCH_HOURS_TARGET_CURRENT,
        "watch_hours_target_feb_2027": WATCH_HOURS_TARGET_FEB_2027,
        "countdown": countdown_to_threshold(as_of),
        "closest_to_subscribers": closest_channel(rows, "subscribers"),
        "closest_to_shorts_views": closest_channel(rows, "rolling_90d_shorts_views"),
        "basis_note": watch_hours_basis_note(rows),
        "channels": rows,
    }


def money(value: float | None, digits: int = 4) -> float | None:
    if value is None:
        return None
    return round(float(value) + 1e-12, digits)


def implied_shorts_cpm(rpm_range: dict[str, float]) -> dict[str, float]:
    share = SHORTS_CREATOR_SHARE or 1.0
    return {
        "low": money(rpm_range["low"] / share, 2) or 0.0,
        "high": money(rpm_range["high"] / share, 2) or 0.0,
    }


def sector_by_id(sector_id: str) -> dict[str, Any]:
    for sector in SECTOR_BENCHMARKS:
        if sector["id"] == sector_id:
            return dict(sector)
    return dict(OTHER_SECTOR)


def channel_sector_id(channel: dict[str, Any]) -> str:
    return CHANNEL_SECTORS.get(channel.get("slug") or "", "other")


def revenue_range(views: int | float | None, rpm_range: dict[str, float]) -> dict[str, float | None]:
    if views is None:
        return {"low": None, "high": None}
    views_value = max(0.0, float(views))
    return {
        "low": money(views_value * float(rpm_range["low"]) / 1000.0),
        "high": money(views_value * float(rpm_range["high"]) / 1000.0),
    }


def add_revenue_ranges(
    left: dict[str, float | None],
    right: dict[str, float | None],
) -> dict[str, float | None]:
    if left.get("low") is None or right.get("low") is None:
        return {"low": None, "high": None}
    return {
        "low": money(float(left["low"]) + float(right["low"])),
        "high": money(float(left["high"] or 0) + float(right["high"] or 0)),
    }


def scale_revenue_range(
    band: dict[str, float | None],
    factor: float,
) -> dict[str, float | None]:
    if band.get("low") is None or band.get("high") is None:
        return {"low": None, "high": None}
    return {
        "low": money(float(band["low"]) * float(factor)),
        "high": money(float(band["high"]) * float(factor)),
    }


def days_since_first_upload(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> int | None:
    """Days since the first public upload, falling back to the joined date.

    Same-day catalogs count as 1 day so a brand-new channel is never divided
    by zero and never inflated by a longer trailing window.
    """
    start = first_upload_at(videos) or parse_joined_date(channel.get("joined"))
    if not start:
        return None
    days = (to_et(as_of).date() - to_et(start).date()).days
    return max(days, 1)


def videos_published_in_window(
    videos: list[dict[str, Any]],
    as_of: datetime,
    window_days: int,
) -> list[dict[str, Any]]:
    window_start = to_et(as_of) - timedelta(days=window_days)
    in_window: list[dict[str, Any]] = []
    for video in videos:
        published = parse_video_published(video)
        if published is None or published >= window_start:
            in_window.append(video)
    return in_window


def daily_views_per_day(views: int | float, window_days: int) -> float:
    if window_days <= 0:
        return 0.0
    return round(float(views) / float(window_days) + 1e-12, 1)


def compute_daily_view_velocity(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any]:
    """Public Shorts and long-form views per day over the active trailing window.

    Preferred window is 28 days. Channels younger than that use days since
    first upload (minimum 1). Public pages do not expose views gained in the
    last 28 days on older uploads, so older channels use lifetime views of
    uploads published inside the trailing window.
    """
    catalog_days = days_since_first_upload(channel, videos, as_of)
    if not videos:
        window_days = 1 if catalog_days is None else min(VELOCITY_WINDOW_DAYS, catalog_days)
        return {
            "window_days": window_days,
            "catalog_days": catalog_days,
            "daily_views_shorts": 0.0,
            "daily_views_long_form": 0.0,
            "window_shorts_views": 0,
            "window_long_form_views": 0,
            "method": "no_public_uploads",
            "note": (
                "No public uploads are tracked, so daily Shorts and long-form "
                "views are 0. The window is days since first upload when that "
                f"date is known, otherwise 1 day, capped at the {VELOCITY_WINDOW_DAYS}-day "
                "trailing window."
            ),
        }
    if catalog_days is None:
        return {
            "window_days": None,
            "catalog_days": None,
            "daily_views_shorts": None,
            "daily_views_long_form": None,
            "window_shorts_views": None,
            "window_long_form_views": None,
            "method": "catalog_age_unknown",
            "note": (
                "Public upload dates and the channel joined date are missing, "
                "so a daily view rate is not computed. Dividing lifetime views "
                "by an unknown age would inflate a brand-new channel."
            ),
        }

    window_days = min(VELOCITY_WINDOW_DAYS, catalog_days)
    if catalog_days <= VELOCITY_WINDOW_DAYS:
        window_videos = videos
        method = "lifetime_public_views_over_days_since_first_upload"
        note = (
            f"Days since first upload is {catalog_days}, within the "
            f"{VELOCITY_WINDOW_DAYS}-day trailing window, so daily views = "
            f"public lifetime views / {window_days} day"
            f"{'' if window_days == 1 else 's'} since first upload "
            "(minimum 1 day). This avoids inflating a brand-new channel by "
            "spreading its views over a longer unused window."
        )
    else:
        window_videos = videos_published_in_window(videos, as_of, window_days)
        method = "uploads_published_in_trailing_28_days"
        note = (
            f"Daily views use the trailing {VELOCITY_WINDOW_DAYS}-day window. "
            "Public pages do not expose views gained in that window on older "
            "uploads, so this uses public lifetime views of Shorts and "
            f"payable long-form uploads published in the last {VELOCITY_WINDOW_DAYS} days, "
            f"divided by {window_days}."
        )

    split = split_public_views(window_videos)
    return {
        "window_days": window_days,
        "catalog_days": catalog_days,
        "daily_views_shorts": daily_views_per_day(split["shorts_views"], window_days),
        "daily_views_long_form": daily_views_per_day(split["payable_long_form_views"], window_days),
        "window_shorts_views": split["shorts_views"],
        "window_long_form_views": split["payable_long_form_views"],
        "method": method,
        "note": note,
    }


def projected_daily_slot(
    velocity: dict[str, Any],
    sector: dict[str, Any],
) -> dict[str, Any]:
    shorts_views = velocity.get("daily_views_shorts")
    long_form_views = velocity.get("daily_views_long_form")
    shorts = revenue_range(shorts_views, sector["shorts_rpm_usd"])
    long_form = revenue_range(long_form_views, sector["long_form_rpm_usd"])
    total = add_revenue_ranges(shorts, long_form)
    window_days = velocity.get("window_days")
    return {
        "label": DAILY_PROJECTED_LABEL,
        "low": total["low"],
        "high": total["high"],
        "shorts": shorts,
        "long_form": long_form,
        "daily_views_shorts": shorts_views,
        "daily_views_long_form": long_form_views,
        "window_days": window_days,
        "method": velocity.get("method"),
        "note": (
            "Daily Shorts views times the sector Shorts RPM range, plus daily "
            "payable long-form views times the sector long-form RPM range. "
            + str(velocity.get("note") or "")
            + " This is not earned revenue. Pre-monetization channels earn $0 "
            "from YouTube ads until YPP is unlocked."
        ),
    }


def projected_monthly_slot(daily: dict[str, Any]) -> dict[str, Any]:
    total = scale_revenue_range({"low": daily.get("low"), "high": daily.get("high")}, MONTHLY_RUN_RATE_DAYS)
    return {
        "label": MONTHLY_PROJECTED_LABEL,
        "low": total["low"],
        "high": total["high"],
        "shorts": scale_revenue_range(daily.get("shorts") or {}, MONTHLY_RUN_RATE_DAYS),
        "long_form": scale_revenue_range(daily.get("long_form") or {}, MONTHLY_RUN_RATE_DAYS),
        "days": MONTHLY_RUN_RATE_DAYS,
        "note": (
            f"{MONTHLY_RUN_RATE_DAYS} × the per-day projected benchmark rate. "
            "This is a run-rate, not earned revenue."
        ),
    }


def split_public_views(videos: list[dict[str, Any]]) -> dict[str, Any]:
    shorts_views = 0
    long_form_views = 0
    long_form_8plus_views = 0
    long_form_under_8_views = 0
    long_form_unknown_duration_views = 0
    shorts_uploads = 0
    long_form_uploads = 0
    long_form_8plus_uploads = 0
    for video in videos:
        views = int(video.get("views") or 0)
        if is_long_form_video(video):
            long_form_uploads += 1
            long_form_views += views
            duration = video.get("duration")
            if duration is None:
                long_form_unknown_duration_views += views
            elif int(duration) >= LONG_FORM_8MIN_SECONDS:
                long_form_8plus_uploads += 1
                long_form_8plus_views += views
            else:
                long_form_under_8_views += views
        else:
            shorts_uploads += 1
            shorts_views += views
    payable_long_form_views = long_form_8plus_views + long_form_unknown_duration_views
    return {
        "shorts_views": shorts_views,
        "long_form_views": long_form_views,
        "long_form_8plus_views": long_form_8plus_views,
        "long_form_under_8_views": long_form_under_8_views,
        "long_form_unknown_duration_views": long_form_unknown_duration_views,
        "payable_long_form_views": payable_long_form_views,
        "shorts_uploads": shorts_uploads,
        "long_form_uploads": long_form_uploads,
        "long_form_8plus_uploads": long_form_8plus_uploads,
    }


def actual_studio_slot(channel: dict[str, Any]) -> dict[str, Any]:
    terminated = channel.get("status") == "Terminated"
    display = "Terminated — no Studio data" if terminated else ACTUAL_STUDIO_UNAVAILABLE
    return {
        "label": "Actual YouTube Studio",
        "revenue_usd": None,
        "shorts_rpm_usd": None,
        "shorts_cpm_usd": None,
        "long_form_rpm_usd": None,
        "long_form_cpm_usd": None,
        "display": display,
        "note": (
            "YouTube Studio revenue, RPM and CPM are not public and are not "
            "collected by this dashboard. Values stay null until a channel is "
            "in the YouTube Partner Program and Studio numbers are entered from "
            "a private source. Nothing here is estimated into the Actual column."
        ),
    }


def monetization_status_for(channel: dict[str, Any]) -> str:
    # Public metrics cannot prove YPP membership. Until Studio revenue exists,
    # every channel stays Pre-monetization rather than being inferred as paid.
    _ = channel
    return PRE_MONETIZATION


def benchmark_slot(sector: dict[str, Any]) -> dict[str, Any]:
    shorts_rpm = dict(sector["shorts_rpm_usd"])
    long_form_rpm = dict(sector["long_form_rpm_usd"])
    long_form_cpm = dict(sector["long_form_cpm_usd"])
    return {
        "label": "Industry benchmark / projected",
        "market": "US",
        "shorts_rpm_usd": shorts_rpm,
        "shorts_cpm_usd": implied_shorts_cpm(shorts_rpm),
        "shorts_cpm_basis": (
            "Implied from the Shorts RPM range and YouTube's 45% Shorts creator "
            "share. Shorts ads run in a pooled feed, so this is not a per-video "
            "Studio CPM."
        ),
        "long_form_rpm_usd": long_form_rpm,
        "long_form_cpm_usd": long_form_cpm,
        "long_form_studio_cpm_usd": sector.get("long_form_studio_cpm_usd"),
        "long_form_length_note": "Long-form ranges assume 8+ minute videos, where mid-roll ads can run.",
        "air_niche": sector.get("air_niche"),
        "source": (
            "AIR Media-Tech 2026 Studio RPM/CPM sample and Shorts RPM study; "
            "industry benchmarks, not this channel's Studio data."
        ),
    }


def compute_channel_revenue(
    channel: dict[str, Any],
    videos: list[dict[str, Any]],
    as_of: datetime | None = None,
) -> dict[str, Any]:
    as_of = as_of or now_et()
    channel_videos = [video for video in videos if video.get("channel_slug") == channel.get("slug")]
    sector_id = channel_sector_id(channel)
    sector = sector_by_id(sector_id)
    views = split_public_views(channel_videos)
    benchmark = benchmark_slot(sector)
    shorts_projected = revenue_range(views["shorts_views"], sector["shorts_rpm_usd"])
    long_form_projected = revenue_range(views["payable_long_form_views"], sector["long_form_rpm_usd"])
    total_projected = add_revenue_ranges(shorts_projected, long_form_projected)
    velocity = compute_daily_view_velocity(channel, channel_videos, as_of)
    daily_projected = projected_daily_slot(velocity, sector)
    monthly_projected = projected_monthly_slot(daily_projected)
    status = monetization_status_for(channel)
    return {
        "slug": channel.get("slug"),
        "name": channel.get("name"),
        "handle": channel.get("handle"),
        "status": channel.get("status"),
        "url": channel.get("url"),
        "sector": sector_id,
        "sector_name": sector["name"],
        "monetization_status": status,
        "shorts_views": views["shorts_views"],
        "long_form_views": views["long_form_views"],
        "long_form_8plus_views": views["long_form_8plus_views"],
        "long_form_under_8_views": views["long_form_under_8_views"],
        "payable_long_form_views": views["payable_long_form_views"],
        "shorts_uploads": views["shorts_uploads"],
        "long_form_uploads": views["long_form_uploads"],
        "long_form_8plus_uploads": views["long_form_8plus_uploads"],
        "daily_views_shorts": velocity["daily_views_shorts"],
        "daily_views_long_form": velocity["daily_views_long_form"],
        "velocity_window_days": velocity["window_days"],
        "velocity_method": velocity["method"],
        "velocity_note": velocity["note"],
        "benchmark": benchmark,
        "projected_revenue_usd": {
            "label": LIFETIME_PROJECTED_LABEL,
            "shorts": shorts_projected,
            "long_form": long_form_projected,
            "total": total_projected,
            "note": (
                "Public lifetime views times the sector benchmark RPM range. "
                "This is the lifetime cumulative benchmark total, not a daily "
                "rate and not earned revenue. Public view counts also overstate "
                "paid engaged views, and pre-monetization channels earn $0 from "
                "YouTube ads until YPP is unlocked."
            ),
        },
        "projected_daily_revenue_usd": daily_projected,
        "projected_monthly_revenue_usd": monthly_projected,
        "actual_youtube_studio": actual_studio_slot(channel),
        "audience_note": (
            "US benchmark ranges. Spanish-language or worldwide audiences often earn less."
            if channel.get("slug") == "multiverso-que-pasaria-si"
            else "US benchmark ranges for a typical audience in this sector."
        ),
    }


def compute_sector_benchmarks(channels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    youtube_channels = [channel for channel in channels if channel.get("id")]
    rows = []
    for sector in SECTOR_BENCHMARKS:
        mapped = [
            channel.get("name")
            for channel in youtube_channels
            if channel_sector_id(channel) == sector["id"]
        ]
        shorts_rpm = dict(sector["shorts_rpm_usd"])
        rows.append(
            {
                "id": sector["id"],
                "name": sector["name"],
                "air_niche": sector["air_niche"],
                "studio_channels": mapped,
                "shorts_rpm_usd": shorts_rpm,
                "shorts_cpm_usd": implied_shorts_cpm(shorts_rpm),
                "long_form_rpm_usd": dict(sector["long_form_rpm_usd"]),
                "long_form_cpm_usd": dict(sector["long_form_cpm_usd"]),
                "long_form_studio_cpm_usd": sector["long_form_studio_cpm_usd"],
                "notes": sector["notes"],
                "label": "Industry benchmark",
            }
        )
    return rows


def compute_revenue(
    channels: list[dict[str, Any]],
    videos: list[dict[str, Any]],
    as_of: datetime,
) -> dict[str, Any]:
    youtube_channels = [channel for channel in channels if channel.get("id")]
    rows = [compute_channel_revenue(channel, videos, as_of) for channel in youtube_channels]
    projected_low = 0.0
    projected_high = 0.0
    have_projection = False
    daily_low = 0.0
    daily_high = 0.0
    daily_shorts_low = 0.0
    daily_shorts_high = 0.0
    daily_long_low = 0.0
    daily_long_high = 0.0
    daily_views_shorts = 0.0
    daily_views_long_form = 0.0
    have_daily = False
    window_days_seen: set[int] = set()
    for row in rows:
        total = (row.get("projected_revenue_usd") or {}).get("total") or {}
        if total.get("low") is not None and total.get("high") is not None:
            projected_low += float(total["low"])
            projected_high += float(total["high"])
            have_projection = True
        daily = row.get("projected_daily_revenue_usd") or {}
        if daily.get("low") is None or daily.get("high") is None:
            continue
        daily_low += float(daily["low"])
        daily_high += float(daily["high"])
        shorts = daily.get("shorts") or {}
        long_form = daily.get("long_form") or {}
        daily_shorts_low += float(shorts.get("low") or 0)
        daily_shorts_high += float(shorts.get("high") or 0)
        daily_long_low += float(long_form.get("low") or 0)
        daily_long_high += float(long_form.get("high") or 0)
        daily_views_shorts += float(daily.get("daily_views_shorts") or 0)
        daily_views_long_form += float(daily.get("daily_views_long_form") or 0)
        if isinstance(daily.get("window_days"), int):
            window_days_seen.add(int(daily["window_days"]))
        have_daily = True
    summary_window_days = next(iter(window_days_seen)) if len(window_days_seen) == 1 else None
    daily_summary = {
        "label": DAILY_PROJECTED_LABEL,
        "low": money(daily_low) if have_daily else None,
        "high": money(daily_high) if have_daily else None,
        "shorts": {
            "low": money(daily_shorts_low) if have_daily else None,
            "high": money(daily_shorts_high) if have_daily else None,
        },
        "long_form": {
            "low": money(daily_long_low) if have_daily else None,
            "high": money(daily_long_high) if have_daily else None,
        },
        "daily_views_shorts": round(daily_views_shorts + 1e-12, 1) if have_daily else None,
        "daily_views_long_form": round(daily_views_long_form + 1e-12, 1) if have_daily else None,
        "window_days": summary_window_days,
        "preferred_window_days": VELOCITY_WINDOW_DAYS,
        "note": (
            "Sum of each channel's per-day projected benchmark rate. Each "
            f"channel uses its own active window: the trailing {VELOCITY_WINDOW_DAYS}-day "
            "window, or days since first upload when the catalog is younger "
            "than that window (minimum 1 day). Public pages do not expose "
            "views gained in the last 28 days on older uploads."
        ),
    }
    monthly_summary = projected_monthly_slot(daily_summary)
    return {
        "as_of_et": to_et(as_of).replace(microsecond=0).isoformat(),
        "currency": "USD",
        "market": "US",
        "velocity_window_days": VELOCITY_WINDOW_DAYS,
        "monthly_run_rate_days": MONTHLY_RUN_RATE_DAYS,
        "basis_note": (
            "Each YouTube channel is tracked separately. Benchmark RPM and CPM "
            "are industry ranges for a US audience. Lifetime cumulative "
            "projected revenue multiplies current public views by those ranges. "
            "Per-day projected revenue multiplies daily view velocity by the "
            f"same RPM ranges. Daily views use a trailing {VELOCITY_WINDOW_DAYS}-day "
            "window, or days since first upload when the channel is younger "
            "than that window, so brand-new channels are not inflated. The "
            f"30-day run-rate is {MONTHLY_RUN_RATE_DAYS} times the daily rate. "
            "Actual YouTube Studio revenue, RPM and CPM stay null / "
            "Pre-monetization until a channel unlocks YPP."
        ),
        "benchmark_note": (
            "Benchmark / projected figures are labeled industry estimates. They "
            "are not YouTube Studio payouts and they are not a forecast that "
            "these channels will earn that amount. Lifetime cumulative, per day, "
            "and 30-day run-rate are separate numbers."
        ),
        "actual_note": (
            "Actual YouTube Studio data is not available from public pages. "
            "Every Actual field is null, and every channel is marked "
            "Pre-monetization, so no Studio revenue is fabricated."
        ),
        "public_views_note": (
            "Public view counts include plays that never become paid engaged "
            "views. Judge real money in YouTube Studio after monetization."
        ),
        "shorts_creator_share": SHORTS_CREATOR_SHARE,
        "long_form_midroll_seconds": LONG_FORM_8MIN_SECONDS,
        "sources": [
            {
                "name": "AIR Media-Tech, How Much Does YouTube Really Pay in 2026?",
                "url": "https://air.io/en/air-data-findings/how-much-does-youtube-really-pay-in-2026-real-rpm-data-from-300-channels",
                "used_for": "Long-form RPM P25-P75, advertiser CPM, and Studio CPM by niche",
            },
            {
                "name": "AIR Media-Tech, YouTube Shorts RPM vs Long-Form (2026)",
                "url": "https://air.io/en/air-data-findings/youtube-shorts-rpm-vs-long-form-how-much-do-shorts-earn-in-2026",
                "used_for": "Shorts RPM cluster of $0.07-$0.20 and US Shorts RPM context",
            },
        ],
        "summary": {
            "youtube_channels": len(rows),
            "pre_monetization_channels": sum(
                1 for row in rows if row.get("monetization_status") == PRE_MONETIZATION
            ),
            "monetized_channels": sum(
                1 for row in rows if row.get("monetization_status") == MONETIZED
            ),
            "actual_studio_revenue_usd": None,
            "actual_studio_display": ACTUAL_STUDIO_UNAVAILABLE,
            "projected_revenue_usd": {
                "low": money(projected_low) if have_projection else None,
                "high": money(projected_high) if have_projection else None,
                "label": LIFETIME_PROJECTED_LABEL,
            },
            "projected_daily_revenue_usd": daily_summary,
            "projected_monthly_revenue_usd": monthly_summary,
        },
        "channels": rows,
        "sectors": compute_sector_benchmarks(channels),
    }


def load_data() -> dict[str, Any]:
    with DATA_PATH.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_data(data: dict[str, Any]) -> None:
    tmp_path = DATA_PATH.with_suffix(".json.tmp")
    with tmp_path.open("w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=1, ensure_ascii=False)
        handle.write("\n")
    tmp_path.replace(DATA_PATH)


def refresh(data: dict[str, Any]) -> tuple[dict[str, Any], int, int]:
    reset_analytics_state()
    pulled_at = now_et()
    existing_videos = {video["id"]: video for video in data.get("videos") or [] if video.get("id")}
    previous_uploads = {
        upload["id"]: upload
        for upload in ((data.get("analytics") or {}).get("uploads") or [])
        if upload.get("id")
    }
    channels_ok = 0
    videos_ok = 0
    refreshed_videos: dict[str, dict[str, Any]] = dict(existing_videos)

    for channel in data.get("channels") or []:
        slug = channel.get("slug")
        if not channel.get("id"):
            log(f"Skipping {slug}: no YouTube channel id")
            continue
        log(f"Refreshing {slug} ({channel.get('id')})")
        try:
            scraped = refresh_channel(channel)
        except Exception as exc:  # noqa: BLE001 - per-channel isolation is required
            log(f"  channel refresh crashed for {slug}: {exc}")
            continue
        if scraped.get("terminated"):
            log(f"  {slug} is terminated; keeping last known public metrics")
            channels_ok += 1
            continue
        if not scraped.get("ok"):
            log(f"  {slug}: all public fetches failed; keeping last known values")
            continue
        channels_ok += 1

        if scraped.get("subscribers") is not None:
            channel["subscribers"] = scraped["subscribers"]
            channel["subscribers_text"] = scraped.get("subscribers_text") or subscribers_text_for(
                scraped["subscribers"], channel.get("subscribers_text")
            )
        elif scraped.get("subscribers_hidden") and channel.get("subscribers") is None:
            channel["subscribers_text"] = (
                channel.get("subscribers_text") or "Subscriber count not shown publicly"
            )
        if scraped.get("total_views") is not None:
            previous_views = channel.get("total_views")
            scraped_views = scraped["total_views"]
            # About-page totals are cumulative. A sudden drop is treated as a bad
            # public fetch, so keep the last known total instead of writing it.
            if (
                isinstance(previous_views, int)
                and isinstance(scraped_views, int)
                and scraped_views < previous_views
            ):
                log(
                    f"  {slug}: ignoring lower About-page views "
                    f"{scraped_views} < last known {previous_views}"
                )
            else:
                channel["total_views"] = scraped_views
        previous_video_count = channel.get("video_count")
        if scraped.get("video_count") is not None:
            channel["video_count"] = resolve_video_count(
                scraped.get("video_count"),
                previous_video_count,
                channel.get("tracked_videos"),
            )
        if scraped.get("joined"):
            channel["joined"] = scraped["joined"]

        discovered_ids = list(
            dict.fromkeys(
                list(scraped.get("listing_ids") or [])
                + list((scraped.get("videos") or {}).keys())
                + [
                    video_id
                    for video_id, video in existing_videos.items()
                    if video.get("channel_slug") == slug
                ]
            )
        )
        for video_id in discovered_ids:
            scraped_video = dict((scraped.get("videos") or {}).get(video_id) or {"id": video_id})
            existing = refreshed_videos.get(video_id) or existing_videos.get(video_id)
            merged = merge_video_record(existing, scraped_video, channel)
            try:
                detailed = refresh_video(video_id, merged)
                videos_ok += 1
            except Exception as exc:  # noqa: BLE001
                log(f"    video refresh crashed for {video_id}: {exc}")
                detailed = merged
            # Restore last known numeric fields if the live fetch produced nothing.
            if existing:
                for key in ("views", "likes", "comments", "duration", "published", "published_time"):
                    if detailed.get(key) is None and existing.get(key) is not None:
                        detailed[key] = existing[key]
            if previous_uploads.get(video_id) and not detailed.get("published_at_et"):
                detailed["published_at_et"] = previous_uploads[video_id].get("published_at_et")
            refreshed_videos[video_id] = detailed

        channel_videos = [
            video for video in refreshed_videos.values() if video.get("channel_slug") == slug
        ]
        channel["tracked_videos"] = len(channel_videos)
        if channel_videos:
            channel["sum_video_views"] = sum(int(video.get("views") or 0) for video in channel_videos)
            channel["sum_likes"] = sum(int(video.get("likes") or 0) for video in channel_videos)
            channel["video_count"] = resolve_video_count(
                channel.get("video_count"),
                previous_video_count,
                channel.get("tracked_videos"),
            )
        elif scraped.get("no_content"):
            channel["tracked_videos"] = 0
            channel["sum_video_views"] = 0
            channel["sum_likes"] = 0
            channel["video_count"] = 0

    videos = sorted(refreshed_videos.values(), key=video_sort_key, reverse=True)
    overrides = load_style_type_overrides()
    subscriber_fetch_by_slug: dict[str, dict[str, Any]] = {}
    for channel in data.get("channels") or []:
        slug = channel.get("slug")
        if not slug or not channel.get("id"):
            continue
        channel_videos = [
            video for video in videos if video.get("channel_slug") == slug
        ]
        subscriber_fetch_by_slug[str(slug)] = fetch_channel_video_subscriber_metrics(
            channel, channel_videos, pulled_at
        )
    # Drop helper field used only while merging.
    public_videos = []
    for video in videos:
        previous = existing_videos.get(video["id"]) or {}
        apply_style_and_like_rate(video, overrides)
        apply_subscriber_metrics(
            video,
            subscriber_fetch_by_slug.get(str(video.get("channel_slug") or "")),
            previous,
        )
        public = {
            "id": video["id"],
            "title": video.get("title"),
            "channel": video.get("channel"),
            "channel_slug": video.get("channel_slug"),
            "type": video.get("type") or "Short",
            "published": video.get("published"),
            "published_time": video.get("published_time"),
            "views": video.get("views"),
            "likes": video.get("likes"),
            "comments": video.get("comments"),
            "duration": video.get("duration"),
            "url": video.get("url"),
            "style_type": video.get("style_type"),
            "style_type_source": video.get("style_type_source"),
            "like_rate_pct": video.get("like_rate_pct"),
            "subscribers_gained": video.get("subscribers_gained"),
            "subscribers_lost": video.get("subscribers_lost"),
            "net_subscribers": video.get("net_subscribers"),
            "subscriber_metrics_status": video.get("subscriber_metrics_status"),
        }
        public_videos.append(public)
        refreshed_videos[video["id"]] = video
    data["videos"] = public_videos

    analytics = data.setdefault("analytics", {})
    uploads = []
    for video in sorted(public_videos, key=lambda item: (item.get("published") or "", item.get("published_time") or "")):
        helper = refreshed_videos[video["id"]]
        uploads.append(rebuild_analytics_upload(helper, previous_uploads.get(video["id"])))
    analytics["uploads"] = uploads
    analytics["pulled_at_et"] = pulled_at.replace(microsecond=0).isoformat()
    analytics["source"] = (
        "Public YouTube video metadata (lifetime views, likes, comments per upload) "
        "and public channel About pages."
    )

    channels_by_slug = {channel["slug"]: channel for channel in data.get("channels") or []}
    analytics_channels = analytics.setdefault("channels", {})
    for channel in data.get("channels") or []:
        slug = channel["slug"]
        channel_uploads = [upload for upload in uploads if upload.get("channel_slug") == slug]
        previous_meta = analytics_channels.get(slug) or {}
        channel_public_videos = [
            video for video in public_videos if video.get("channel_slug") == slug
        ]
        fetch_status = (subscriber_fetch_by_slug.get(slug) or {}).get("status")
        if not fetch_status:
            fetch_status = (
                SUBSCRIBER_METRICS_OAUTH_PENDING
                if channel.get("id")
                else SUBSCRIBER_METRICS_UNAVAILABLE
            )
        if channel_uploads:
            analytics_channels[slug] = {
                "has_data": True,
                "platform": previous_meta.get("platform") or "YouTube",
                "summary": summarize_uploads(channel_uploads, pulled_at),
                "style_breakdown": summarize_style_types(channel_public_videos),
                "subscriber_metrics_status": fetch_status,
            }
        else:
            analytics_channels[slug] = {
                "has_data": False,
                "platform": previous_meta.get("platform") or channel.get("platform"),
                "summary": None,
                "style_breakdown": [],
                "subscriber_metrics_status": fetch_status,
            }
    analytics["all"] = {
        "summary": summarize_uploads(uploads, pulled_at),
        "style_breakdown": summarize_style_types(public_videos),
    }
    analytics["style_types"] = list(STYLE_TYPES)
    analytics["style_type_note"] = (
        "Style Type is classified from title, channel, and format. "
        "Explicit overrides in docs/style_type_overrides.json win over automatic classification."
    )
    analytics["subscriber_metrics_note"] = (
        "Per-video subscribers gained, lost, and net use YouTube Analytics when OAuth is configured. "
        "Until then the dashboard shows OAuth pending instead of zeros."
    )

    youtube_channels = [channel for channel in data.get("channels") or [] if channel.get("id")]
    data["kpis"] = {
        "active_channels": sum(
            1
            for channel in youtube_channels
            if channel.get("status") == "Active"
        ),
        "combined_subscribers": sum(
            int(channel["subscribers"])
            for channel in youtube_channels
            if isinstance(channel.get("subscribers"), int)
        ),
        "combined_views": sum(
            int(channel["total_views"])
            for channel in youtube_channels
            if isinstance(channel.get("total_views"), int)
        ),
        "live_videos": len(public_videos),
    }
    update_production_competition(data, channels_by_slug, refreshed_videos.values(), pulled_at)

    goals = data.get("goals")
    if isinstance(goals, dict) and "current_public_shorts_views_all_channels" in goals:
        goals["current_public_shorts_views_all_channels"] = sum(
            int(video.get("views") or 0)
            for video in public_videos
            if video.get("type") == "Short"
        )

    data["monetization"] = compute_monetization(
        data.get("channels") or [],
        public_videos,
        pulled_at,
    )
    data["revenue"] = compute_revenue(
        data.get("channels") or [],
        public_videos,
        pulled_at,
    )

    data["refreshed"] = format_refreshed(pulled_at)
    data["refreshed_iso"] = pulled_at.isoformat()
    data["source"] = SOURCE_TEXT
    return data, channels_ok, videos_ok


def validate(original: dict[str, Any], updated: dict[str, Any]) -> None:
    required = [
        "refreshed",
        "refreshed_iso",
        "source",
        "kpis",
        "approval_queue",
        "channels",
        "videos",
        "skills",
        "routines",
        "pipeline",
        "rules",
        "analytics",
        "production_competition",
        "monetization",
        "revenue",
    ]
    missing = [key for key in required if key not in updated]
    if missing:
        raise RuntimeError(f"refreshed data.json is missing keys: {missing}")
    if updated["skills"] != original["skills"]:
        raise RuntimeError("skills metadata was modified")
    if updated["routines"] != original["routines"]:
        raise RuntimeError("routines metadata was modified")
    if updated["pipeline"] != original["pipeline"]:
        raise RuntimeError("pipeline metadata was modified")
    if updated["approval_queue"] != original["approval_queue"]:
        raise RuntimeError("approval_queue was modified")
    if updated["rules"] != original["rules"]:
        raise RuntimeError("rules metadata was modified")
    if original.get("weekly_schedule") != updated.get("weekly_schedule"):
        raise RuntimeError("weekly_schedule metadata was modified")
    original_goals = original.get("goals")
    updated_goals = updated.get("goals")
    if isinstance(original_goals, dict):
        if not isinstance(updated_goals, dict):
            raise RuntimeError("goals metadata was dropped")
        for key, value in original_goals.items():
            if key == "current_public_shorts_views_all_channels":
                continue
            if updated_goals.get(key) != value:
                raise RuntimeError(f"goals metadata changed: {key}")
    for key in original:
        if key not in updated:
            raise RuntimeError(f"top-level key was dropped: {key}")
    original_slugs = [channel["slug"] for channel in original["channels"]]
    updated_slugs = [channel["slug"] for channel in updated["channels"]]
    if original_slugs != updated_slugs:
        raise RuntimeError("channel order or grouping changed")
    for before, after in zip(original["channels"], updated["channels"]):
        for key in ("slug", "name", "handle", "id", "status", "production_mode", "platform", "schedule", "approval", "style_guide", "runbook"):
            if before.get(key) != after.get(key):
                raise RuntimeError(f"channel metadata changed for {before.get('slug')}: {key}")
        if isinstance(after.get("video_count"), int) and isinstance(after.get("tracked_videos"), int):
            if after["video_count"] < after["tracked_videos"]:
                raise RuntimeError(
                    f"video_count for {after.get('slug')} fell below tracked_videos"
                )
    competition = updated["production_competition"]
    original_comp = original["production_competition"]
    for side in ("four_station_production_line", "self_contained_bots"):
        if competition[side]["channels"] != original_comp[side]["channels"]:
            raise RuntimeError(f"production competition grouping changed for {side}")
        if competition[side].get("first_pass_qa_pass_rate") != original_comp[side].get(
            "first_pass_qa_pass_rate"
        ):
            raise RuntimeError("QA pass rate should stay as stored")
        if competition[side].get("redo_count") != original_comp[side].get("redo_count"):
            raise RuntimeError("redo count should stay as stored")
    monetization = updated.get("monetization")
    if not isinstance(monetization, dict) or not isinstance(monetization.get("channels"), list):
        raise RuntimeError("monetization scoreboard was not recomputed")
    youtube_slugs = [channel["slug"] for channel in updated["channels"] if channel.get("id")]
    scored_slugs = [row.get("slug") for row in monetization["channels"]]
    if scored_slugs != youtube_slugs:
        raise RuntimeError("monetization scoreboard must track every YouTube channel separately")
    revenue = updated.get("revenue")
    if not isinstance(revenue, dict) or not isinstance(revenue.get("channels"), list):
        raise RuntimeError("revenue tracker was not recomputed")
    revenue_slugs = [row.get("slug") for row in revenue["channels"]]
    if revenue_slugs != youtube_slugs:
        raise RuntimeError("revenue tracker must track every YouTube channel separately")
    if not isinstance(revenue.get("sectors"), list) or len(revenue["sectors"]) != 7:
        raise RuntimeError("revenue tracker must include the 7 studio sector benchmarks")
    for row in revenue["channels"]:
        actual = row.get("actual_youtube_studio") or {}
        if actual.get("revenue_usd") is not None or actual.get("shorts_rpm_usd") is not None:
            raise RuntimeError("actual YouTube Studio revenue must stay null until Studio data exists")
        if row.get("monetization_status") != PRE_MONETIZATION:
            raise RuntimeError("channels without Studio revenue must stay Pre-monetization")
        lifetime = row.get("projected_revenue_usd") or {}
        if lifetime.get("label") != LIFETIME_PROJECTED_LABEL:
            raise RuntimeError("lifetime projected revenue must stay labeled as lifetime cumulative")
        daily = row.get("projected_daily_revenue_usd") or {}
        monthly = row.get("projected_monthly_revenue_usd") or {}
        if daily.get("label") != DAILY_PROJECTED_LABEL:
            raise RuntimeError("daily projected revenue must stay labeled as per day")
        if monthly.get("label") != MONTHLY_PROJECTED_LABEL:
            raise RuntimeError("monthly projected revenue must stay labeled as a 30-day run-rate")
    summary = revenue.get("summary") or {}
    if summary.get("actual_studio_revenue_usd") is not None:
        raise RuntimeError("summary actual Studio revenue must stay null until Studio data exists")
    if (summary.get("projected_revenue_usd") or {}).get("label") != LIFETIME_PROJECTED_LABEL:
        raise RuntimeError("summary lifetime projected revenue must stay labeled as lifetime cumulative")
    if (summary.get("projected_daily_revenue_usd") or {}).get("label") != DAILY_PROJECTED_LABEL:
        raise RuntimeError("summary daily projected revenue must stay labeled as per day")
    if (summary.get("projected_monthly_revenue_usd") or {}).get("label") != MONTHLY_PROJECTED_LABEL:
        raise RuntimeError("summary monthly projected revenue must stay labeled as a 30-day run-rate")


def main() -> int:
    if not DATA_PATH.exists():
        log(f"Missing {DATA_PATH}")
        return 1
    original = load_data()
    snapshot = json.loads(json.dumps(original))
    try:
        updated, channels_ok, videos_ok = refresh(original)
        validate(snapshot, updated)
    except Exception as exc:  # noqa: BLE001
        log(f"Refresh failed: {exc}")
        return 1
    if channels_ok == 0 and videos_ok == 0:
        log("No public YouTube fetches succeeded; leaving docs/data.json unchanged")
        return 1
    write_data(updated)
    log(
        f"Wrote {DATA_PATH} "
        f"(channels refreshed: {channels_ok}, videos refreshed: {videos_ok}, "
        f"subscribers: {updated['kpis']['combined_subscribers']}, "
        f"views: {updated['kpis']['combined_views']}, "
        f"videos: {updated['kpis']['live_videos']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
