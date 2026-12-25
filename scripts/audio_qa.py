#!/usr/bin/env python3
"""Repo-root entry point for the audible-audio QA gate.

Stations and runbooks call `python3 scripts/audio_qa.py`. The implementation
lives with the studio-audible-audio-qa skill.
"""
from pathlib import Path
import runpy
import sys

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "audio-and-lip-sync"
    / "studio-audible-audio-qa"
    / "scripts"
    / "audio_qa.py"
)

if not SCRIPT.is_file():
    sys.stderr.write(f"audio QA script missing: {SCRIPT}\n")
    sys.exit(2)

sys.argv[0] = str(SCRIPT)
runpy.run_path(str(SCRIPT), run_name="__main__")
