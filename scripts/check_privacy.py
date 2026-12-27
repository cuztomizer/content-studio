#!/usr/bin/env python3
"""Fail CI when tracked files or a PR diff leak private material.

The scanner looks for:
- private mailbox addresses (gmail, hotmail, and similar), except synthetic
  example.com fixtures and GitHub noreply addresses
- raw US / E.164 phone numbers
- vault IDs
- API keys and tokens
- bot UUIDs
- actual YouTube Studio revenue or earnings
- per-video watch time, per-video subscribers and other Studio-only metrics
  in docs/data.json
- Studio subscriber numbers (gained, lost, net, and averages of them) anywhere
  in docs/data.json
- a private Studio snapshot written by scripts/studio_analytics.py (its
  marker key set to true), in any file

With --diff or --paths it also prints review warnings, which never fail the
run, for Studio-style percentages written as prose (Stayed-to-Watch, average
percentage viewed, retention, click-through rate).

Channel-level YouTube Analytics watch-hour totals in docs/data.json are
explicitly allowed. Secrets, tokens, emails, PII, revenue, and earnings stay
blocked.

Usage:
  python3 scripts/check_privacy.py
  python3 scripts/check_privacy.py --diff origin/main
  python3 scripts/check_privacy.py --paths personas/pr-reviewer.md
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


EXIT_OK = 0
EXIT_FINDINGS = 1
EXIT_USAGE = 2

PRIVATE_EMAIL_DOMAINS = (
    "gmail.com",
    "googlemail.com",
    "hotmail.com",
    "outlook.com",
    "live.com",
    "msn.com",
    "yahoo.com",
    "ymail.com",
    "icloud.com",
    "me.com",
    "mac.com",
    "aol.com",
    "protonmail.com",
    "proton.me",
    "gmx.com",
    "mail.com",
    "yandex.com",
    "zoho.com",
)

ALLOWED_EMAIL_DOMAINS = (
    "example.com",
    "example.org",
    "example.net",
    "users.noreply.github.com",
)

EMAIL_RE = re.compile(
    r"\b[A-Z0-9._%+-]+@([A-Z0-9.-]+\.[A-Z]{2,})\b",
    re.IGNORECASE,
)
UUID_RE = re.compile(
    r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
    re.IGNORECASE,
)
# E.164 (+ and 8-15 digits) plus formatted or bare US/NANP numbers.
# Separators are required for most US matches so channel IDs, SHAs, epochs,
# and ordinary numeric IDs do not trip the scanner.
E164_PHONE_RE = re.compile(r"(?<!\w)\+[1-9]\d{7,14}(?!\w)")
US_FORMATTED_PHONE_RE = re.compile(
    r"""(?x)
    (?<![0-9A-Za-z])
    (?:\+?1[\s.-]?)?
    (?:
        \(\s*[2-9]\d{2}\s*\)
        |
        [2-9]\d{2}
    )
    [\s.-]
    [2-9]\d{2}
    [\s.-]
    \d{4}
    (?![0-9A-Za-z])
    """
)
US_BARE_PHONE_RE = re.compile(
    r"(?<![0-9A-Za-z+])(?:1)?([2-9]\d{2}[2-9]\d{6})(?![0-9A-Za-z])"
)
# Reserved NANP fiction range (555-0100 through 555-0199) and INT_MAX, which
# appears in vendored API docs as a seed bound rather than a phone number.
ALLOWED_PHONE_DIGIT_VALUES = {
    "2147483647",
}
VAULT_ASSIGN_RE = re.compile(
    r"(?i)\b(?:vault[_-]?id|1password[_-]?vault(?:[_-]?id)?)\b\s*[:=]\s*['\"]?([A-Za-z0-9._-]{8,})"
)
VAULT_TOKEN_RE = re.compile(r"\bhvs\.[A-Za-z0-9_-]{20,}\b")
PRIVATE_KEY_RE = re.compile(
    r"-----BEGIN (?:RSA |OPENSSH |EC |DSA )?PRIVATE KEY-----"
)
TOKEN_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "github_token"),
    (re.compile(r"\bgho_[A-Za-z0-9]{20,}\b"), "github_oauth_token"),
    (re.compile(r"\bghu_[A-Za-z0-9]{20,}\b"), "github_user_token"),
    (re.compile(r"\bghs_[A-Za-z0-9]{20,}\b"), "github_server_token"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "github_pat"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "aws_access_key"),
    (re.compile(r"\bsk-(?:live|proj|ant)-[A-Za-z0-9_-]{16,}\b"), "api_key"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"), "api_key"),
    (re.compile(r"\bsk_[A-Za-z0-9]{16,}\b"), "stripe_or_runway_secret"),
    (re.compile(r"\bkey_[A-Za-z0-9]{16,}\b"), "runway_key"),
    (re.compile(r"\bops_[A-Za-z0-9_-]{16,}\b"), "onepassword_service_account"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"), "slack_token"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"), "google_api_key"),
)
ASSIGNED_SECRET_RE = re.compile(
    r"""(?ix)
    \b(?:password|passwd|api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret)
    \b\s*[:=]\s*
    (?:
        ['"]([^'"]+)['"]
        |
        ([^\s#'"&,)}\]]+)
    )
    """
)
QUERY_SECRET_RE = re.compile(
    r"(?i)(?:api[_-]?key|access[_-]?token)=([A-Za-z0-9_-]{16,})"
)
BEARER_RE = re.compile(r"(?i)\bBearer\s+([A-Za-z0-9._\-+/=]{20,})")
ACTUAL_REVENUE_RE = re.compile(
    r'(?i)"(?:revenue_usd|estimatedRevenue|estimated_revenue|earnings_usd|earnings)"\s*:\s*'
    r'(?!null\b)(-?\d+(?:\.\d+)?)'
)
DATA_JSON_PATH = "docs/data.json"
PER_VIDEO_STUDIO_KEYS = (
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "watch_time",
    "watchTime",
    "watch_hours",
    "impressions",
    "click_through_rate",
    "ctr",
    "subscribersGained",
    "subscribersLost",
    "subscribers_gained",
    "subscribers_lost",
    "net_subscribers",
    "stayed_to_watch_pct",
    "avg_pct_viewed",
)
# Studio-only subscriber numbers: gained, lost, net, and averages of them, under
# any key in docs/data.json. Public counts (subscribers, combined_subscribers,
# subscribers_target) don't match.
SUBSCRIBER_FLOW_KEY_RE = re.compile(r"(?i)subscri\w*?(?:gained|lost|net)|net_?subscri")
# Review warnings only: a Studio-style percentage written as prose, number before
# or after the term ("<n>% Stayed-to-Watch", "CTR of <n>%").
_STUDIO_FIGURE_TERM = (
    r"(?:stayed[- ]to[- ]watch|swiped?[- ]away|average (?:percentage )?viewed|average view percentage"
    r"|avg\.? ?%? ?viewed|retention|click[- ]through(?: rate)?|CTR)"
)
PROSE_STUDIO_FIGURE_RE = re.compile(
    rf"(?i)\b(?P<term>{_STUDIO_FIGURE_TERM})\b[^\d\n]{{0,20}}\d+(?:[.,]\d+)?\s?%"
    rf"|\d+(?:[.,]\d+)?\s?%[^\d%\n]{{0,15}}?\b(?P<term2>{_STUDIO_FIGURE_TERM})\b"
)
# scripts/studio_analytics.py marks every private snapshot with this key.
PRIVATE_SNAPSHOT_RE = re.compile(r'"content_studio_private_snapshot"\s*:\s*true\b')
ACTUAL_STUDIO_MONEY_KEYS = (
    "revenue_usd",
    "shorts_rpm_usd",
    "shorts_cpm_usd",
    "long_form_rpm_usd",
    "long_form_cpm_usd",
    "estimatedRevenue",
    "earnings_usd",
)

PLACEHOLDER_VALUES = {
    "your-api-key",
    "your_api_key",
    "your_api_key_here",
    "<your_api_key_here>",
    "<value>",
    "changeme",
    "placeholder",
    "example",
    "dummy",
    "redacted",
    "xxx",
    "xxxx",
    "...",
    "…",
}

# Upstream public documentation artifacts already present on main.
ALLOWLISTED_PUBLIC_VALUES = {
    # Remotion docs public Algolia search-only key.
    "3e42dbd4f895fe93ff5cf40d860c4a85",
}

SYNTHETIC_UUID_MARKERS = (
    "0123456789ab",
    "00000000-0000-",
    "ffffffff-ffff-",
)

STUDIO_OWNED_PREFIXES = (
    "personas/",
    "channels/",
    "docs/",
    "handoffs/",
    "wiki/",
    "scripts/",
    "tests/",
    "brainstorms/",
    ".github/",
)
STUDIO_OWNED_FILES = {
    "README.md",
}

SKIP_SUFFIXES = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".mp3",
    ".mp4",
    ".wav",
    ".zip",
    ".gz",
    ".pdf",
    ".woff",
    ".woff2",
    ".ttf",
    ".ico",
}


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    kind: str
    detail: str

    def render(self) -> str:
        return f"{self.path}:{self.line}: {self.kind}: {self.detail}"


def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def is_studio_owned(path: str) -> bool:
    normalized = path.replace("\\", "/")
    if normalized in STUDIO_OWNED_FILES:
        return True
    return any(normalized.startswith(prefix) for prefix in STUDIO_OWNED_PREFIXES)


def is_env_or_placeholder_name(value: str) -> bool:
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{2,}", value):
        return False
    if value.startswith("YOUR_"):
        return True
    if value.endswith(("_KEY", "_TOKEN", "_SECRET", "_PASSWORD")):
        return True
    return value in {"REDACTED", "PLACEHOLDER", "CHANGEME", "DUMMY", "EXAMPLE"}


def is_placeholder(value: str) -> bool:
    raw = value.strip().rstrip(",;")
    if raw.startswith("<") and raw.endswith(">"):
        return True
    stripped = raw.strip("<>")
    lowered = stripped.lower()
    if lowered in PLACEHOLDER_VALUES or raw.lower() in PLACEHOLDER_VALUES:
        return True
    if stripped.startswith("$") or stripped.startswith("process.env") or stripped.startswith("os.getenv"):
        return True
    if stripped.startswith("os.environ") or "getenv(" in stripped:
        return True
    if is_env_or_placeholder_name(stripped):
        return True
    if "your" in lowered and ("key" in lowered or "password" in lowered or "token" in lowered):
        return True
    return False


def is_allowed_email_domain(domain: str) -> bool:
    lowered = domain.lower().rstrip(".")
    return any(lowered == allowed or lowered.endswith("." + allowed) for allowed in ALLOWED_EMAIL_DOMAINS)


def is_private_email_domain(domain: str) -> bool:
    lowered = domain.lower().rstrip(".")
    return any(lowered == private or lowered.endswith("." + private) for private in PRIVATE_EMAIL_DOMAINS)


def is_synthetic_uuid(value: str) -> bool:
    lowered = value.lower()
    return any(marker in lowered for marker in SYNTHETIC_UUID_MARKERS)


def phone_digits(value: str) -> str:
    return re.sub(r"\D", "", value)


def is_allowed_phone_number(value: str) -> bool:
    digits = phone_digits(value)
    if digits in ALLOWED_PHONE_DIGIT_VALUES:
        return True
    national = digits[1:] if len(digits) == 11 and digits.startswith("1") else digits
    # NANP reserves 555-0100 through 555-0199 for fiction and documentation.
    return len(national) == 10 and national[3:6] == "555" and national[6:8] == "01"


def iter_phone_matches(line: str) -> Iterable[str]:
    seen: set[tuple[int, int]] = set()
    for pattern in (E164_PHONE_RE, US_FORMATTED_PHONE_RE, US_BARE_PHONE_RE):
        for match in pattern.finditer(line):
            span = match.span()
            if span in seen:
                continue
            seen.add(span)
            yield match.group(0)


def redact(value: str) -> str:
    if len(value) <= 8:
        return "***"
    return value[:3] + "…" + value[-2:]


def scan_text(path: str, text: str) -> list[Finding]:
    findings: list[Finding] = []
    studio_owned = is_studio_owned(path)

    for line_no, line in enumerate(text.splitlines(), start=1):
        for match in EMAIL_RE.finditer(line):
            email = match.group(0)
            domain = match.group(1)
            if is_allowed_email_domain(domain):
                continue
            if is_private_email_domain(domain) or studio_owned:
                findings.append(
                    Finding(path, line_no, "private_email", f"mailbox address {redact(email)}")
                )

        for phone in iter_phone_matches(line):
            if is_allowed_phone_number(phone):
                continue
            findings.append(
                Finding(path, line_no, "phone_number", f"phone number {redact(phone)}")
            )

        vault_match = VAULT_ASSIGN_RE.search(line)
        if vault_match and not is_placeholder(vault_match.group(1)):
            findings.append(
                Finding(path, line_no, "vault_id", f"vault identifier {redact(vault_match.group(1))}")
            )
        if VAULT_TOKEN_RE.search(line):
            findings.append(Finding(path, line_no, "vault_id", "vault service token"))

        if PRIVATE_KEY_RE.search(line):
            findings.append(Finding(path, line_no, "api_key_or_token", "private key block"))

        for pattern, kind in TOKEN_PATTERNS:
            token_match = pattern.search(line)
            if token_match:
                findings.append(
                    Finding(path, line_no, "api_key_or_token", f"{kind} {redact(token_match.group(0))}")
                )

        assigned = ASSIGNED_SECRET_RE.search(line)
        if assigned:
            quoted = assigned.group(1)
            value = (quoted or assigned.group(2) or "").rstrip(",;")
            key_name = assigned.group(0).split("=", 1)[0].split(":", 1)[0].strip().lower()
            min_length = 4 if "pass" in key_name else 8
            identifier_reference = (
                quoted is None
                and "pass" not in key_name
                and bool(re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value or ""))
                and bool(re.search(r"[a-z]", value or ""))
                and bool(re.search(r"[A-Z]", value or ""))
                and not re.search(r"\d", value or "")
            )
            if (
                value
                and not identifier_reference
                and not is_placeholder(value)
                and value not in ALLOWLISTED_PUBLIC_VALUES
                and len(value) >= min_length
            ):
                kind = "password" if "pass" in key_name else "api_key_or_token"
                findings.append(
                    Finding(path, line_no, kind, f"assigned secret {redact(value)}")
                )

        query_secret = QUERY_SECRET_RE.search(line)
        if query_secret:
            value = query_secret.group(1)
            if not is_placeholder(value) and value not in ALLOWLISTED_PUBLIC_VALUES:
                findings.append(
                    Finding(path, line_no, "api_key_or_token", f"query secret {redact(value)}")
                )

        bearer = BEARER_RE.search(line)
        if bearer and not is_placeholder(bearer.group(1)):
            findings.append(
                Finding(path, line_no, "api_key_or_token", f"bearer token {redact(bearer.group(1))}")
            )

        for uuid_match in UUID_RE.finditer(line):
            value = uuid_match.group(0)
            if is_synthetic_uuid(value):
                continue
            context = line.lower()
            bot_context = any(token in context for token in ("bot", "agent", "persona"))
            if studio_owned or bot_context:
                findings.append(
                    Finding(path, line_no, "bot_uuid", f"uuid-like identifier {redact(value)}")
                )

        if PRIVATE_SNAPSHOT_RE.search(line):
            findings.append(
                Finding(
                    path,
                    line_no,
                    "studio_metric",
                    "private YouTube Studio snapshot; it belongs in the private folder, never in this repo",
                )
            )

        revenue_match = ACTUAL_REVENUE_RE.search(line)
        if revenue_match:
            findings.append(
                Finding(
                    path,
                    line_no,
                    "revenue_or_earnings",
                    f"actual revenue or earnings {redact(revenue_match.group(1))}",
                )
            )

    findings.extend(scan_data_json(path, text))
    return findings


def scan_data_json(path: str, text: str) -> list[Finding]:
    """Allow channel-level watch-hour totals; block other Studio-only metrics."""
    normalized = path.replace("\\", "/")
    if normalized != DATA_JSON_PATH:
        return []
    stripped = text.lstrip()
    if not stripped.startswith("{"):
        return []
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, dict):
        return []

    findings: list[Finding] = []
    analytics = data.get("analytics") if isinstance(data.get("analytics"), dict) else {}
    uploads = analytics.get("uploads") or []
    video_rows = [
        video
        for video in [*(data.get("videos") or []), *(uploads if isinstance(uploads, list) else [])]
        if isinstance(video, dict)
    ]
    for video in video_rows:
        video_id = video.get("id") or "unknown"
        for key in PER_VIDEO_STUDIO_KEYS:
            if key in video and video.get(key) not in (None, ""):
                findings.append(
                    Finding(
                        DATA_JSON_PATH,
                        1,
                        "studio_metric",
                        f"per-video {key} is not allowed for {video_id}",
                    )
                )

    # Subscriber numbers under any other key (per-channel or per-style averages, too).
    covered = {id(video) for video in video_rows}
    for where, parent, key, value in iter_json_keys(data):
        if id(parent) in covered and key in PER_VIDEO_STUDIO_KEYS:
            continue  # already reported above
        if value in (None, "", [], {}) or not SUBSCRIBER_FLOW_KEY_RE.search(key):
            continue
        findings.append(
            Finding(
                DATA_JSON_PATH,
                1,
                "studio_metric",
                f"Studio subscriber number {where} must stay null",
            )
        )

    monetization = data.get("monetization") or {}
    for row in monetization.get("channels") or []:
        if not isinstance(row, dict):
            continue
        watch_hours = row.get("watch_hours")
        if watch_hours is None:
            continue
        if not isinstance(watch_hours, dict):
            findings.append(
                Finding(
                    DATA_JSON_PATH,
                    1,
                    "studio_metric",
                    f"watch_hours for {row.get('slug') or 'unknown'} must be a channel-level object",
                )
            )

    revenue = data.get("revenue") or {}
    for row in revenue.get("channels") or []:
        if not isinstance(row, dict):
            continue
        actual = row.get("actual_youtube_studio") or {}
        if not isinstance(actual, dict):
            continue
        slug = row.get("slug") or "unknown"
        for key in ACTUAL_STUDIO_MONEY_KEYS:
            if actual.get(key) is not None:
                findings.append(
                    Finding(
                        DATA_JSON_PATH,
                        1,
                        "revenue_or_earnings",
                        f"actual YouTube Studio {key} must stay null for {slug}",
                    )
                )
    return findings


def iter_json_keys(node: object, where: str = "") -> Iterable[tuple[str, dict, str, object]]:
    """Yield (path, parent, key, value) for every object key in a JSON document."""
    if isinstance(node, dict):
        for key, value in node.items():
            child = f"{where}.{key}" if where else str(key)
            yield child, node, str(key), value
            yield from iter_json_keys(value, child)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            yield from iter_json_keys(value, f"{where}[{index}]")


def prose_warnings(path: str, lines: Iterable[tuple[int, str]]) -> list[Finding]:
    """Review warnings for Studio-style percentages in prose. They never fail the scan.

    The detail names the term, never the number, because CI logs are public.
    """
    warnings: list[Finding] = []
    for line_no, line in lines:
        for match in PROSE_STUDIO_FIGURE_RE.finditer(line):
            term = match.group("term") or match.group("term2") or "Studio metric"
            warnings.append(
                Finding(
                    path,
                    line_no,
                    "studio_figure_in_prose",
                    f"a percentage next to '{term}': if it came from YouTube Studio, take it out "
                    "(Studio numbers stay out of this public repo)",
                )
            )
    return warnings


def read_text(path: Path) -> str | None:
    if path.suffix.lower() in SKIP_SUFFIXES:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return None


def git_tracked_files(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "ls-files", "-z"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    files = [item.decode("utf-8") for item in result.stdout.split(b"\0") if item]
    return files


def scan_paths(root: Path, paths: Iterable[str]) -> list[Finding]:
    findings: list[Finding] = []
    for relative in paths:
        path = root / relative
        if not path.is_file():
            continue
        text = read_text(path)
        if text is None:
            continue
        findings.extend(scan_text(relative.replace("\\", "/"), text))
    return findings


def diff_added_lines(root: Path, base_ref: str) -> dict[str, list[tuple[int, str]]]:
    """The lines added since base_ref, per path, with their line numbers."""
    result = subprocess.run(
        ["git", "diff", "--unified=0", f"{base_ref}...HEAD"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or f"git diff failed against {base_ref}")

    current_path = "diff"
    current_line = 0
    added: dict[str, list[tuple[int, str]]] = {}

    for raw in result.stdout.splitlines():
        if raw.startswith("+++ b/"):
            current_path = raw[6:]
            continue
        if raw.startswith("@@"):
            match = re.search(r"\+(\d+)", raw)
            current_line = int(match.group(1)) if match else 0
            continue
        if raw.startswith("+") and not raw.startswith("+++"):
            added.setdefault(current_path, []).append((current_line, raw[1:]))
            current_line += 1
    return added


def scan_diff(root: Path, base_ref: str) -> list[Finding]:
    findings: list[Finding] = []
    for path, numbered in diff_added_lines(root, base_ref).items():
        scanned = scan_text(path, "\n".join(content for _, content in numbered))
        mapping = [line_no for line_no, _ in numbered]
        for finding in scanned:
            original_line = mapping[finding.line - 1] if 0 < finding.line <= len(mapping) else finding.line
            findings.append(Finding(path, original_line, finding.kind, finding.detail))
    return findings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Scan tracked files and optional PR diffs for private emails, phone "
            "numbers, vault IDs, tokens, bot UUIDs, revenue, and earnings. "
            "Channel-level watch-hour totals in docs/data.json are allowed."
        )
    )
    parser.add_argument(
        "--diff",
        metavar="BASE_REF",
        help="also scan added lines in the diff against BASE_REF (for example origin/main)",
    )
    parser.add_argument(
        "--paths",
        nargs="+",
        help="scan these paths instead of every git-tracked file",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=None,
        help=argparse.SUPPRESS,
    )
    return parser


def print_warnings(warnings: list[Finding]) -> None:
    """Review warnings: printed (as GitHub annotations in Actions), never a failure."""
    unique = list(dict.fromkeys(warnings))
    if not unique:
        return
    in_actions = os.environ.get("GITHUB_ACTIONS") == "true"
    print(f"review: {len(unique)} possible YouTube Studio figure(s) in prose (not blocking)")
    for warning in unique:
        if in_actions:
            print(f"::warning file={warning.path},line={warning.line}::{warning.detail}")
        else:
            print(warning.render())


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else repo_root()

    warnings: list[Finding] = []
    try:
        if args.paths:
            findings = scan_paths(root, args.paths)
            for relative in args.paths:
                text = read_text(root / relative) if (root / relative).is_file() else None
                if text is not None:
                    warnings.extend(prose_warnings(relative.replace("\\", "/"), enumerate(text.splitlines(), start=1)))
        else:
            findings = scan_paths(root, git_tracked_files(root))
        if args.diff:
            findings.extend(scan_diff(root, args.diff))
            for path, numbered in diff_added_lines(root, args.diff).items():
                warnings.extend(prose_warnings(path, numbered))
    except (subprocess.CalledProcessError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return EXIT_USAGE

    print_warnings(warnings)

    # Deduplicate identical findings from the tree scan plus the diff scan.
    unique: list[Finding] = []
    seen: set[tuple[str, int, str, str]] = set()
    for finding in findings:
        key = (finding.path, finding.line, finding.kind, finding.detail)
        if key in seen:
            continue
        seen.add(key)
        unique.append(finding)

    if unique:
        print(f"privacy scan failed: {len(unique)} finding(s)")
        for finding in unique:
            print(finding.render())
        return EXIT_FINDINGS

    print("privacy scan passed")
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
