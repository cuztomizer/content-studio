#!/usr/bin/env python3
"""Sign in YouTube channels for YouTube Analytics (kept for the old command name).

This is `scripts/studio_analytics.py sign-in`. One Google consent per channel:
it opens the account chooser, uses PKCE and a free loopback port, checks that
both permissions were granted and which channel was picked, and saves the
refresh token in the macOS Keychain (or the private 0600 token file). It never
prints a token. The runbook is docs/YT_ANALYTICS_SETUP.md.

Examples:
  python3 scripts/yt_analytics_oauth_setup.py --slug multiverse-what-ifs
  python3 scripts/yt_analytics_oauth_setup.py --slug nuvo-cuts --slug crossover-clash
  python3 scripts/yt_analytics_oauth_setup.py --account <letter from the private registry>
  python3 scripts/yt_analytics_oauth_setup.py --missing
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import studio_analytics  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    return studio_analytics.main(["sign-in", *args])


if __name__ == "__main__":
    sys.exit(main())
