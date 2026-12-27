#!/usr/bin/env python3
"""genvideo: build a video's stills and clips from one shot list.

Each shot's still is made or edited with Nano Banana (Gemini API), then turned into a
clip with Kling (image-to-video). Everything is saved per video. The estimated cost
is shown before every run, a live run needs the amount approved first, and live clips
are made only from stills that have been approved.

Usage:
  python3 scripts/genvideo.py check    <shotlist.json> [--inputs DIR]
  python3 scripts/genvideo.py estimate <shotlist.json> [--inputs DIR] [--only IDS] [--stills-only] [--fake]
  python3 scripts/genvideo.py run      <shotlist.json> --fake
  python3 scripts/genvideo.py run      <shotlist.json> --live --stills-only [--approve-usd N]
  python3 scripts/genvideo.py approve  <shotlist.json> --stills a,b --by "Gabriel, in chat"
  python3 scripts/genvideo.py run      <shotlist.json> --live [--approve-usd N]
  python3 scripts/genvideo.py keys

Options:
  --inputs DIR       folder with the images the shot list supplies ("file" stills);
                     default: the shot list's own folder
  --out DIR          where video folders go (default ~/Movies/content-studio)
  --only IDS         only these shots or references, plus the stills they need
  --stills-only      make stills, no clips
  --approve-usd N    the most this run may spend, in USD (a live run asks when missing)
  --kling-parallel N Kling tasks at a time (default 3)
  --wait-minutes N   how long to wait for Kling before leaving tasks to collect later

A live run reads keys from the macOS Keychain only. Store them by hand first:
docs/GENVIDEO.md, "Store the keys". Paid runs, uploads and posts wait for Gabriel's yes.
Python 3 standard library only.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from genvideo_core.catalog import load_catalog  # noqa: E402
from genvideo_core.fakes import FakeService, ffmpeg_clip_maker  # noqa: E402
from genvideo_core.http import UrllibTransport  # noqa: E402
from genvideo_core.keychain import (ALL_KEYS, FAKE_KEY_VALUES, GEMINI, KLING, KeychainStore,  # noqa: E402
                                    KeyMissing, StaticKeyStore)
from genvideo_core.kling import Kling  # noqa: E402
from genvideo_core.nano_banana import NanoBanana  # noqa: E402
from genvideo_core.plan import WAIT_APPROVAL, build_plan, cents_up, render_estimate  # noqa: E402
from genvideo_core.redact import Redactor  # noqa: E402
from genvideo_core.runner import Runner, write_manifest  # noqa: E402
from genvideo_core.shotlist import ShotListError, load_shotlist  # noqa: E402
from genvideo_core.store import DEFAULT_ROOT, MODE_FAKE, MODE_LIVE, VideoFolder, sha256_file  # noqa: E402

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


def _ids(value: str | None) -> list | None:
    if not value:
        return None
    return [x.strip() for x in value.split(",") if x.strip()]


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="genvideo.py", description=__doc__.split("\n\n")[0],
                                epilog="Guide: docs/GENVIDEO.md",
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    def common(s):
        s.add_argument("shotlist", type=Path)
        s.add_argument("--inputs", type=Path, help="folder with the supplied images")
        s.add_argument("--out", type=Path, default=DEFAULT_ROOT, help="where video folders go")

    c = sub.add_parser("check", help="check a shot list; no network, no cost")
    common(c)

    e = sub.add_parser("estimate", help="show what a run would make and cost; no network")
    common(e)
    e.add_argument("--only")
    e.add_argument("--stills-only", action="store_true")
    e.add_argument("--fake", action="store_true", help="look at the fake run's folder")

    r = sub.add_parser("run", help="make the stills and clips")
    common(r)
    r.add_argument("--only")
    r.add_argument("--stills-only", action="store_true")
    mode = r.add_mutually_exclusive_group(required=True)
    mode.add_argument("--fake", action="store_true", help="fake servers, no keys, $0")
    mode.add_argument("--live", action="store_true", help="real, paid calls")
    r.add_argument("--approve-usd", type=float)
    r.add_argument("--kling-parallel", type=int, default=3)
    r.add_argument("--wait-minutes", type=float, default=30.0)
    r.add_argument("--poll-seconds", type=float, default=30.0, help=argparse.SUPPRESS)

    a = sub.add_parser("approve", help="record that Gabriel approved these stills (live folder)")
    common(a)
    a.add_argument("--stills", required=True, help="comma-separated shot or reference ids")
    a.add_argument("--by", required=True, help='who approved and where, e.g. "Gabriel, in chat"')
    a.add_argument("--note", default="")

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
        return _keys(keystore or KeychainStore(redactor), say)

    catalog = catalog or load_catalog()
    try:
        sl = load_shotlist(args.shotlist, catalog, args.inputs)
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
        for node_id, name in sl.missing_files:
            say(f"  waiting for file: {name} (for {node_id}) in {sl.inputs_dir}")
        return EXIT_OK

    if args.command == "approve":
        return _approve(args, sl, catalog, redactor, say, clock)

    live = args.command == "run" and args.live
    mode = MODE_LIVE if (args.command == "estimate" and not args.fake) or live else MODE_FAKE
    folder = VideoFolder(args.out, sl.video_id, mode, redactor)
    try:
        plan = build_plan(sl, catalog, folder, _ids(args.only), args.stills_only)
    except ValueError as exc:
        say(str(exc))
        return EXIT_USAGE
    say(render_estimate(sl, catalog, plan, folder))

    if args.command == "estimate":
        return EXIT_OK

    total = cents_up(plan.total_usd())  # what the estimate shows; covers the exact cost
    if live:
        if not plan.to_make() and not plan.resumes():
            approved = 0.0
        elif args.approve_usd is not None:
            approved = args.approve_usd
        elif stdin.isatty():
            say(f"Type the most this run may spend in USD (at least {total:.2f}), or press Enter to stop:")
            answer = stdin.readline().strip().lstrip("$")
            if not answer:
                say("Not started: no amount was approved.")
                return EXIT_REFUSED
            try:
                approved = float(answer)
            except ValueError:
                approved = math.nan
        else:
            say(f"Not started: a live run needs --approve-usd (this run's estimate is ${total:.2f}).")
            return EXIT_REFUSED
        if not math.isfinite(approved) or approved < 0:
            say("Not started: the approved amount must be a number of USD, 0 or more.")
            return EXIT_REFUSED
        # No rounding: an approval below the shown estimate, even by a fraction of a cent, is refused.
        if approved + 1e-9 < total:
            say(f"Not started: approved ${approved:.4f} is less than this run's estimate ${total:.2f}.")
            return EXIT_REFUSED
    else:
        approved = total + plan.after_approval_usd()  # a fake run "spends" the estimate, at $0

    run_id = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(clock()))
    folder.ensure()
    say.log_path = folder.dir / "runs" / f"{run_id}.log"
    folder.write_json(folder.dir / "shotlist.json", json.loads(args.shotlist.read_text(encoding="utf-8")))

    if live:
        store = keystore or KeychainStore(redactor)
        t = transport or UrllibTransport()
        poll = args.poll_seconds
    else:
        # Fake runs never read the Keychain. Tests may inject their own store and fake server.
        store = keystore or StaticKeyStore(redactor, FAKE_KEY_VALUES)
        if transport is None:
            t = FakeService(FAKE_KEY_VALUES[GEMINI.service], FAKE_KEY_VALUES[KLING.service], clock=clock,
                            clip_maker=ffmpeg_clip_maker())
            sleep = lambda seconds: None  # noqa: E731 - nothing to wait for
            poll = 0.0
        else:
            t = transport
            poll = args.poll_seconds

    def key(item):
        """Every key read is registered with this run's redactor, whatever store it came from."""
        value = store.get(item)
        redactor.add(value)
        return value

    if live:
        try:
            if plan.to_make("still"):
                key(GEMINI)
            if plan.to_make("clip") or plan.resumes():
                key(KLING)
        except KeyMissing as exc:
            say(f"Not started: {exc}")
            return EXIT_REFUSED

    nano = NanoBanana(t, catalog.gemini_base_url, lambda: key(GEMINI), sleep=sleep, log=say, redact=redactor)
    kling = Kling(t, catalog.kling_base_url, lambda: key(KLING), redact=redactor)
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
    for node_id, task_id, record in outcome.old_pending:
        say(f"  an earlier version of {node_id} (task {task_id}, already paid) was still at Kling; "
            f"its record is kept in {record}")
    if outcome.held:
        say(f"  clips waiting for still approval: {', '.join(outcome.held)}. Show Gabriel the stills, then "
            f"record the approval with: genvideo.py approve {args.shotlist} --stills "
            f"{','.join(outcome.held)} --by \"Gabriel, in chat\"")
    say(f"Saved in {folder.dir} (manifest: {folder.rel(manifest)}).")
    return EXIT_OK if outcome.ok else EXIT_PROBLEMS


def _keys(store, say) -> int:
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


def _approve(args, sl, catalog, redactor, say, clock) -> int:
    """Approval is bound to the still's exact bytes: remaking the still voids it."""
    folder = VideoFolder(args.out, sl.video_id, MODE_LIVE, redactor)
    wanted = _ids(args.stills) or []
    unknown = [i for i in wanted if i not in sl.nodes]
    if unknown:
        say(f"Unknown ids: {', '.join(unknown)}")
        return EXIT_USAGE
    when = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(clock()))
    code = EXIT_OK
    for still_id in wanted:
        path = folder.still_file(sl.nodes[still_id].role, still_id)
        note = folder.read_json(folder.still_note(sl.nodes[still_id].role, still_id)) or {}
        if path is None or note.get("mode") != MODE_LIVE:
            say(f"{still_id}: there is no live still to approve yet (make it with run --live --stills-only)")
            code = EXIT_PROBLEMS
            continue
        folder.record_approval(still_id, sha256_file(path), when, args.by, args.note)
        say(f"{still_id}: approved ({folder.rel(path)}), by {args.by}")
    plan = build_plan(sl, catalog, folder)
    held = plan.waiting(WAIT_APPROVAL)
    if held:
        say(f"Clips still waiting for approval: {', '.join(i.node_id for i in held)}")
    return code


if __name__ == "__main__":
    sys.exit(main())
