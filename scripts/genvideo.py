#!/usr/bin/env python3
"""genvideo: build a video's stills and clips from one shot list.

Each shot's still is made or edited with Nano Banana (Gemini API), then turned into a
clip with Kling (image-to-video). Everything is saved per video. The estimated cost
is shown before every run, and a live run needs the amount approved first.

Usage:
  python3 scripts/genvideo.py check    <shotlist.json>
  python3 scripts/genvideo.py estimate <shotlist.json> [--fake] [--only s01,s02] [--stills-only]
  python3 scripts/genvideo.py run      <shotlist.json> --fake
  python3 scripts/genvideo.py run      <shotlist.json> --live [--approve-usd 4.50]
  python3 scripts/genvideo.py keys

Options for estimate and run:
  --out DIR          where video folders go (default ~/Movies/content-studio)
  --only IDS         only these shots or references, plus the stills they need
  --stills-only      make stills, no clips
Options for run:
  --approve-usd N    the most this run may spend, in USD (a live run asks when missing)
  --kling-parallel N Kling tasks at a time (default 3)
  --wait-minutes N   how long to wait for Kling before leaving tasks to collect later

A live run reads keys from the macOS Keychain only. Store them by hand first:
docs/GENVIDEO.md, "Store the keys". Paid runs, uploads and posts wait for Gabriel's yes.
Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from genvideo_core.catalog import load_catalog  # noqa: E402
from genvideo_core.fakes import FakeService, ffmpeg_clip_maker  # noqa: E402
from genvideo_core.http import UrllibTransport  # noqa: E402
from genvideo_core.keychain import (ALL_KEYS, FAKE_KEY_VALUES, GEMINI, KLING_ACCESS, KLING_SECRET,  # noqa: E402
                                    KeychainStore, KeyMissing, StaticKeyStore)
from genvideo_core.kling import Kling  # noqa: E402
from genvideo_core.nano_banana import NanoBanana  # noqa: E402
from genvideo_core.plan import build_plan, render_estimate  # noqa: E402
from genvideo_core.redact import Redactor  # noqa: E402
from genvideo_core.runner import Runner, write_manifest  # noqa: E402
from genvideo_core.shotlist import ShotListError, load_shotlist  # noqa: E402
from genvideo_core.store import DEFAULT_ROOT, MODE_FAKE, MODE_LIVE, VideoFolder  # noqa: E402

EXIT_OK = 0
EXIT_PROBLEMS = 1
EXIT_USAGE = 2
EXIT_REFUSED = 3


class Console:
    """Prints with keys masked, and copies every line into the run log once one is open."""

    def __init__(self, redactor: Redactor, stream=None):
        self.redact = redactor
        self.stream = stream or sys.stdout
        self.log_path: Path | None = None

    def __call__(self, msg: str = "") -> None:
        text = self.redact(msg)
        print(text, file=self.stream, flush=True)
        if self.log_path is not None:
            with open(self.log_path, "a", encoding="utf-8") as fh:
                fh.write(text + "\n")


def _parse_only(value: str | None) -> list | None:
    if not value:
        return None
    return [x.strip() for x in value.split(",") if x.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="genvideo.py", description=__doc__.split("\n\n")[0],
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    c = sub.add_parser("check", help="check a shot list; no network, no cost")
    c.add_argument("shotlist", type=Path)

    for name, help_text in (("estimate", "show what a run would make and cost; no network"),
                            ("run", "make the stills and clips")):
        s = sub.add_parser(name, help=help_text)
        s.add_argument("shotlist", type=Path)
        s.add_argument("--out", type=Path, default=DEFAULT_ROOT)
        s.add_argument("--only")
        s.add_argument("--stills-only", action="store_true")
        if name == "estimate":
            s.add_argument("--fake", action="store_true", help="look at the fake run's folder")
        else:
            mode = s.add_mutually_exclusive_group(required=True)
            mode.add_argument("--fake", action="store_true", help="fake servers, no keys, $0")
            mode.add_argument("--live", action="store_true", help="real, paid calls")
            s.add_argument("--approve-usd", type=float)
            s.add_argument("--kling-parallel", type=int, default=3)
            s.add_argument("--wait-minutes", type=float, default=30.0)
            s.add_argument("--poll-seconds", type=float, default=15.0, help=argparse.SUPPRESS)

    sub.add_parser("keys", help="check which keys are stored in the Keychain (never shows them)")
    return p


def main(argv: list | None = None, *, keystore=None, transport=None, clock=time.time, sleep=time.sleep,
         stdin=None, stdout=None, catalog=None) -> int:
    """Tests pass fakes for the key store, transport, clock and catalog."""
    args = build_parser().parse_args(argv)
    redactor = Redactor()
    say = Console(redactor, stdout)
    stdin = stdin or sys.stdin

    if args.command == "keys":
        store = keystore or KeychainStore(redactor)
        missing = 0
        for item in ALL_KEYS:
            try:
                found = store.has(item)
            except KeyMissing as exc:
                say(str(exc))
                return EXIT_REFUSED
            missing += 0 if found else 1
            say(f"{item.label:<30} {'stored' if found else 'MISSING'}  (Keychain service {item.service})")
        if missing:
            say("Store the missing keys by hand: docs/GENVIDEO.md, section 'Store the keys'.")
        return EXIT_OK if not missing else EXIT_PROBLEMS

    catalog = catalog or load_catalog()
    try:
        sl = load_shotlist(args.shotlist, catalog)
    except ShotListError as exc:
        say(f"{args.shotlist}: {len(exc.errors)} problem{'s' if len(exc.errors) != 1 else ''}")
        for e in exc.errors:
            say(f"  - {e}")
        return EXIT_PROBLEMS

    if args.command == "check":
        refs = sum(1 for n in sl.nodes.values() if n.role == "reference")
        clips = sum(1 for i in sl.shot_order if sl.nodes[i].clip)
        say(f"OK: {sl.video_id}, {refs} reference{'s' if refs != 1 else ''}, {len(sl.shot_order)} shots, "
            f"{clips} clip{'s' if clips != 1 else ''}, {sl.aspect_ratio}")
        return EXIT_OK

    live = args.command == "run" and args.live
    mode = MODE_LIVE if (args.command == "estimate" and not args.fake) or live else MODE_FAKE
    folder = VideoFolder(args.out, sl.video_id, mode, redactor)
    try:
        plan = build_plan(sl, catalog, folder, _parse_only(args.only), args.stills_only)
    except ValueError as exc:
        say(str(exc))
        return EXIT_USAGE
    say(render_estimate(sl, catalog, plan, folder, live=(mode == MODE_LIVE)))

    if args.command == "estimate":
        return EXIT_OK

    total = plan.total_usd()
    nothing_to_do = not plan.to_make() and not plan.resumes()
    if live:
        if nothing_to_do:
            approved = 0.0
        elif args.approve_usd is not None:
            approved = args.approve_usd
        elif stdin.isatty():
            say(f"Type the most this run may spend in USD (at least {total:.2f}), or press Enter to stop:")
            answer = stdin.readline().strip().lstrip("$")
            try:
                approved = float(answer) if answer else -1.0
            except ValueError:
                approved = -1.0
        else:
            say(f"Not started: a live run needs --approve-usd (the estimate is ${total:.2f}).")
            return EXIT_REFUSED
        if approved < total - 1e-9:
            say(f"Not started: approved ${max(approved, 0):.2f} is less than the estimate ${total:.2f}.")
            return EXIT_REFUSED
    else:
        approved = total  # a fake run "spends" exactly the estimate, at $0

    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(clock()))
    folder.ensure()
    say.log_path = folder.dir / "runs" / f"{run_id}.log"
    folder.write_json(folder.dir / "shotlist.json", _raw_shotlist(args.shotlist))

    if live:
        store = keystore or KeychainStore(redactor)
        t = transport or UrllibTransport()
        need_still = bool(plan.to_make("still"))
        need_clip = bool(plan.to_make("clip") or plan.resumes())
        try:
            if need_still:
                store.get(GEMINI)
            if need_clip:
                store.get(KLING_ACCESS)
                store.get(KLING_SECRET)
        except KeyMissing as exc:
            say(f"Not started: {exc}")
            return EXIT_REFUSED
        poll = args.poll_seconds
    else:
        store = StaticKeyStore(redactor, FAKE_KEY_VALUES)
        t = transport or FakeService(
            FAKE_KEY_VALUES[GEMINI.service], FAKE_KEY_VALUES[KLING_ACCESS.service],
            FAKE_KEY_VALUES[KLING_SECRET.service], clock=clock, clip_maker=ffmpeg_clip_maker(),
        )
        sleep = (lambda s: None) if transport is None else sleep
        poll = 0.0 if transport is None else args.poll_seconds

    nano = NanoBanana(t, catalog.gemini_base_url, lambda: store.get(GEMINI), sleep=sleep, log=say)
    kling = Kling(t, catalog.kling_base_url, lambda: store.get(KLING_ACCESS), lambda: store.get(KLING_SECRET),
                  clock=clock, on_token=redactor.add)
    runner = Runner(sl, catalog, folder, plan, nano, kling, approved, say, clock=clock, sleep=sleep,
                    run_id=run_id, kling_parallel=args.kling_parallel, poll_seconds=poll,
                    wait_minutes=args.wait_minutes)
    say("")
    say(f"Run {run_id} started ({'LIVE, approved up to $%.2f' % approved if live else 'fake'}).")
    outcome = runner.run()
    manifest = write_manifest(sl, catalog, folder, outcome, clock, run_id)
    say("")
    say(f"Made {len(outcome.made_stills)} stills and {len(outcome.made_clips)} clips; "
        f"{'estimated spend' if live else 'simulated spend ($0 real)'} ${outcome.spent_usd:.2f}.")
    for node_id, step, message in outcome.problems:
        say(f"  problem: {node_id} {step}: {message}")
    for node_id, task_id in outcome.pending:
        say(f"  still at Kling: {node_id} (task {task_id}); run again to collect it")
    say(f"Saved in {folder.dir} (manifest: {folder.rel(manifest)}).")
    return EXIT_OK if outcome.ok else EXIT_PROBLEMS


def _raw_shotlist(path: Path):
    import json
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(main())
