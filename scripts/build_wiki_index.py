#!/usr/bin/env python3
"""Rebuild the studio wiki BM25 index. Wrapper around scripts/wiki_rag.py."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import wiki_rag  # noqa: E402


if __name__ == "__main__":
    sys.exit(wiki_rag.main(["build", *sys.argv[1:]]))
