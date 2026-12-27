#!/usr/bin/env python3
"""Tests for scripts/genvideo.py and scripts/genvideo_core/.

Everything runs against FakeService: no network, no keys, no cost.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "genvideo"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import genvideo  # noqa: E402
from genvideo_core import catalog as catalog_mod  # noqa: E402
from genvideo_core.fakes import FakeService, png_size  # noqa: E402
from genvideo_core.http import HttpError  # noqa: E402
from genvideo_core.keychain import (GEMINI, KLING_ACCESS, KLING_SECRET, KeychainStore, KeyMissing,  # noqa: E402
                                    StaticKeyStore)
from genvideo_core.kling import ClipApiError, Kling, make_jwt  # noqa: E402
from genvideo_core.nano_banana import NanoBanana, StillApiError, StillRefused, parse_response  # noqa: E402
from genvideo_core.plan import MAKE, RESUME, SAVED, SUPPLIED, build_plan  # noqa: E402
from genvideo_core.redact import MASK, Redactor  # noqa: E402
from genvideo_core.shotlist import ShotListError, load_shotlist, parse_shotlist  # noqa: E402
from genvideo_core.store import MODE_FAKE, MODE_LIVE, VideoFolder  # noqa: E402

TEST_CATALOG = catalog_mod.load_catalog(FIXTURES / "catalog.test.json")
SHOTLIST = FIXTURES / "test.shotlist.json"
# Test-only key values. They are registered with the redactor like real keys.
TEST_GEMINI = "test-gemini-value-0123456789"
TEST_ACCESS = "test-kling-access-0123456789"
TEST_SECRET = "test-kling-secret-0123456789"
TEST_KEYS = {GEMINI.service: TEST_GEMINI, KLING_ACCESS.service: TEST_ACCESS, KLING_SECRET.service: TEST_SECRET}


class FakeClock:
    def __init__(self, start: float = 1_800_000_000.0):
        self.now = start
        self.sleeps: list = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += max(seconds, 1.0)


def raw_shotlist() -> dict:
    return json.loads(SHOTLIST.read_text(encoding="utf-8"))


def write_shotlist(tmp: Path, raw: dict) -> Path:
    shutil.copy(FIXTURES / "supplied.png", tmp / "supplied.png")
    path = tmp / "shots.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def errors_for(raw: dict, tmp: Path) -> list:
    try:
        load_shotlist(write_shotlist(tmp, raw), TEST_CATALOG)
    except ShotListError as exc:
        return exc.errors
    return []


class ShotListTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_fixture_loads_in_build_order(self):
        sl = load_shotlist(SHOTLIST, TEST_CATALOG)
        order = list(sl.nodes)
        self.assertLess(order.index("hero"), order.index("s01"))
        self.assertLess(order.index("s01"), order.index("s02"))
        self.assertEqual(sl.shot_order, ["s01", "s02", "s03"])
        s02 = sl.node("s02")
        self.assertEqual(s02.still.kind, "edit")
        self.assertEqual(s02.inputs(), ["s01", "hero"])
        self.assertTrue(s02.still.prompt.startswith("Test look. "))
        self.assertEqual(s02.clip.end_frame, "s03")
        self.assertEqual(s02.clip.negative_prompt, "blur")  # from defaults
        self.assertIsNone(sl.node("s03").clip)

    def test_unknown_reference_and_cycle_are_reported(self):
        raw = raw_shotlist()
        raw["shots"][0]["still"]["refs"] = ["nobody"]
        raw["shots"].append({"id": "s04", "still": {"edit": "s05", "prompt": "a"}})
        raw["shots"].append({"id": "s05", "still": {"edit": "s04", "prompt": "b"}})
        errs = errors_for(raw, self.tmp)
        self.assertTrue(any("'nobody'" in e for e in errs), errs)
        self.assertTrue(any("loop" in e for e in errs), errs)

    def test_model_limits_are_enforced(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["duration"] = 7
        raw["shots"][1]["clip"]["mode"] = "std"  # end frame needs pro on kling-test
        raw["shots"][2]["still"]["size"] = "8K"
        raw["shots"][1]["still"]["refs"] = ["hero", "s03", "logo"]  # 1 edit + 3 refs > 3 inputs
        errs = errors_for(raw, self.tmp)
        joined = "\n".join(errs)
        self.assertIn("7 seconds is not offered", joined)
        self.assertIn("takes an end frame only in pro", joined)
        self.assertIn("'8K' is not offered", joined)
        self.assertIn("takes at most 3", joined)

    def test_file_paths_must_stay_inside_the_folder(self):
        raw = raw_shotlist()
        raw["references"]["logo"] = {"file": "../outside.png"}
        raw["references"]["abs"] = {"file": "/etc/hosts.png"}
        errs = errors_for(raw, self.tmp)
        self.assertEqual(sum("inside the shot list's folder" in e for e in errs), 2, errs)

    def test_missing_fields_unknown_fields_and_duplicates(self):
        raw = raw_shotlist()
        raw["schema_version"] = "1"
        raw["extra"] = True
        raw["shots"][0]["clip"]["prompt"] = ""
        raw["shots"][2]["id"] = "hero"
        raw["aspect_ratio"] = "4:3"
        errs = "\n".join(errors_for(raw, self.tmp))
        self.assertIn("schema_version", errs)
        self.assertIn("extra: unknown field", errs)
        self.assertIn("describe the motion", errs)
        self.assertIn("already used", errs)
        self.assertIn("'4:3' is not offered", errs)

    def test_references_cannot_be_edits_and_cfg_scale_range(self):
        raw = raw_shotlist()
        raw["references"]["bad"] = {"edit": "hero", "prompt": "x"}
        raw["shots"][0]["clip"]["cfg_scale"] = 2
        errs = "\n".join(errors_for(raw, self.tmp))
        self.assertIn("references cannot be edits", errs)
        self.assertIn("cfg_scale: must be a number from 0 to 1", errs)

    def test_look_can_be_turned_off_per_still(self):
        raw = raw_shotlist()
        raw["shots"][2]["still"]["use_look"] = False
        sl = parse_shotlist(raw, FIXTURES / "x.json", TEST_CATALOG)
        self.assertEqual(sl.node("s03").still.prompt, "Wide shot of the courtyard at night.")

    def test_real_catalog_is_complete(self):
        cat = catalog_mod.load_catalog()
        self.assertRegex(cat.checked, r"^\d{4}-\d{2}-\d{2}$")
        self.assertIn(cat.default_still_model, cat.still_models)
        self.assertIn(cat.default_clip_model, cat.clip_models)
        for m in cat.still_models.values():
            self.assertTrue(m.source.startswith("https://"), m.name)
            self.assertIn(m.default_size, m.size_usd)
            self.assertTrue(all(v > 0 for v in m.size_usd.values()), m.name)
        for m in cat.clip_models.values():
            self.assertTrue(m.source.startswith("https://"), m.name)
            self.assertTrue(all(p > 0 for per in m.prices.values() for p in per.values()), m.name)
        self.assertTrue(cat.kling_base_url.startswith("https://"))
        self.assertTrue(cat.gemini_base_url.startswith("https://generativelanguage.googleapis.com/"))


class KeychainTests(unittest.TestCase):
    def test_reads_with_security_and_registers_the_value(self):
        calls = []

        def runner(cmd):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 0, stdout="abc-secret-value\n", stderr="")

        red = Redactor()
        store = KeychainStore(red, runner=runner, platform="darwin")
        self.assertEqual(store.get(GEMINI), "abc-secret-value")
        self.assertEqual(store.get(GEMINI), "abc-secret-value")
        self.assertEqual(calls, [["/usr/bin/security", "find-generic-password", "-s", GEMINI.service, "-w"]])
        self.assertEqual(red("x abc-secret-value y"), f"x {MASK} y")

    def test_has_never_asks_for_the_value(self):
        calls = []

        def runner(cmd):
            calls.append(cmd)
            return subprocess.CompletedProcess(cmd, 44, stdout="", stderr="not found")

        store = KeychainStore(Redactor(), runner=runner, platform="darwin")
        self.assertFalse(store.has(KLING_SECRET))
        self.assertNotIn("-w", calls[0])

    def test_missing_item_and_other_platforms(self):
        def runner(cmd):
            return subprocess.CompletedProcess(cmd, 44, stdout="", stderr="could not be found")

        with self.assertRaises(KeyMissing) as ctx:
            KeychainStore(Redactor(), runner=runner, platform="darwin").get(KLING_ACCESS)
        self.assertIn("docs/GENVIDEO.md", str(ctx.exception))
        with self.assertRaises(KeyMissing):
            KeychainStore(Redactor(), runner=runner, platform="linux").get(GEMINI)


class RedactorTests(unittest.TestCase):
    def test_masks_secrets_tokens_and_auth_headers(self):
        red = Redactor()
        red.add("plain-secret-123")
        token = make_jwt("acc", "sec", 1_800_000_000)
        text = red(f"a plain-secret-123 b {token} c Authorization: Bearer abcdefghijkl0123")
        self.assertNotIn("plain-secret-123", text)
        self.assertNotIn(token, text)
        self.assertNotIn("abcdefghijkl0123", text)
        self.assertEqual(red("AIza" + "B" * 35), MASK)


class KlingClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.svc = FakeService(TEST_GEMINI, TEST_ACCESS, TEST_SECRET, clock=self.clock)
        self.tokens = []
        self.kling = Kling(self.svc, "https://api-test.klingai.com", lambda: TEST_ACCESS, lambda: TEST_SECRET,
                           clock=self.clock, on_token=self.tokens.append)

    def test_jwt_claims_and_signature(self):
        token = make_jwt(TEST_ACCESS, TEST_SECRET, 1_800_000_000)
        head, payload, sig = token.split(".")
        pad = lambda s: s + "=" * (-len(s) % 4)  # noqa: E731
        self.assertEqual(json.loads(base64.urlsafe_b64decode(pad(head))), {"alg": "HS256", "typ": "JWT"})
        claims = json.loads(base64.urlsafe_b64decode(pad(payload)))
        self.assertEqual(claims, {"iss": TEST_ACCESS, "exp": 1_800_001_800, "nbf": 1_799_999_995})
        expect = hmac.new(TEST_SECRET.encode(), f"{head}.{payload}".encode(), hashlib.sha256).digest()
        self.assertEqual(base64.urlsafe_b64decode(pad(sig)), expect)

    def test_create_poll_download(self):
        body = Kling.build_request("kling-test-model", "std", 5, "QUJD", "push in", "blur", None, None, "v-s01")
        self.assertEqual(body["duration"], "5")
        self.assertNotIn("image_tail", body)
        task = self.kling.create(body)
        self.assertEqual(self.kling.get(task).status, "processing")
        done = self.kling.get(task)
        self.assertEqual(done.status, "succeed")
        self.assertTrue(done.video_url.startswith("https://"))
        self.kling.download(done.video_url)
        fetch = [c for c in self.svc.calls if c[0] == "FETCH"][0]
        self.assertEqual(fetch[2], {}, "the clip download must carry no auth header")
        self.assertTrue(all(t.count(".") == 2 for t in self.tokens))

    def test_errors_raise(self):
        body = Kling.build_request("kling-test-model", "std", 5, "QUJD", "[[fake-reject]]")
        with self.assertRaises(ClipApiError) as ctx:
            self.kling.create(body)
        self.assertEqual(ctx.exception.status, 400)
        bad = Kling(self.svc, "https://api-test.klingai.com", lambda: TEST_ACCESS, lambda: "wrong-secret",
                    clock=self.clock, on_token=lambda t: None)
        with self.assertRaises(ClipApiError) as ctx:
            bad.create(Kling.build_request("m", "std", 5, "QUJD", "x"))
        self.assertEqual(ctx.exception.status, 401)


class NanoBananaTests(unittest.TestCase):
    def test_takes_the_last_image_that_is_not_a_thought(self):
        a = base64.b64encode(b"thought").decode()
        b = base64.b64encode(b"final").decode()
        resp = {"candidates": [{"content": {"parts": [
            {"inlineData": {"mimeType": "image/png", "data": a}, "thought": True},
            {"text": "here you go"},
            {"inlineData": {"mimeType": "image/jpeg", "data": b}},
        ]}, "finishReason": "STOP"}], "usageMetadata": {"candidatesTokenCount": 1120}}
        result = parse_response(resp)
        self.assertEqual(result.data, b"final")
        self.assertEqual(result.mime, "image/jpeg")

    def test_blocks_raise_still_refused(self):
        with self.assertRaises(StillRefused) as ctx:
            parse_response({"promptFeedback": {"blockReason": "PROHIBITED_CONTENT"}})
        self.assertEqual(ctx.exception.reason, "PROHIBITED_CONTENT")
        with self.assertRaises(StillRefused) as ctx:
            parse_response({"candidates": [{"finishReason": "IMAGE_SAFETY", "finishMessage": "no"}]})
        self.assertEqual(ctx.exception.reason, "IMAGE_SAFETY")

    def test_request_shape_and_retry_on_429(self):
        clock = FakeClock()

        class Flaky:
            def __init__(self):
                self.calls = 0
                self.inner = FakeService(TEST_GEMINI, TEST_ACCESS, TEST_SECRET, clock=clock)

            def request(self, method, url, headers=None, body=None, timeout=0):
                self.calls += 1
                if self.calls == 1:
                    raise HttpError(429, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "slow down"}})
                return self.inner.request(method, url, headers, body, timeout)

        t = Flaky()
        nb = NanoBanana(t, "https://generativelanguage.googleapis.com/v1beta", lambda: TEST_GEMINI, sleep=clock.sleep)
        result = nb.make("gemini-test-image", "a still", [(b"img", "image/png")], "9:16", "2K")
        self.assertEqual(t.calls, 2)
        self.assertEqual(clock.sleeps, [20])
        w, h = png_size(result.data)
        self.assertGreater(h, w)
        method, url, headers, body = t.inner.calls[-1]
        self.assertTrue(url.endswith("/models/gemini-test-image:generateContent"))
        self.assertNotIn("key=", url)
        self.assertEqual(headers["x-goog-api-key"], TEST_GEMINI)
        self.assertEqual(body["generationConfig"]["responseModalities"], ["IMAGE"])
        self.assertEqual(body["generationConfig"]["imageConfig"], {"aspectRatio": "9:16", "imageSize": "2K"})
        self.assertEqual(body["contents"][0]["parts"][0], {"text": "a still"})
        self.assertIn("inline_data", body["contents"][0]["parts"][1])

    def test_402_is_not_retried(self):
        clock = FakeClock()

        class Broke:
            calls = 0

            def request(self, *a, **k):
                Broke.calls += 1
                raise HttpError(402, {"error": {"status": "RESOURCE_EXHAUSTED", "message": "prepay depleted"}})

        nb = NanoBanana(Broke(), "https://generativelanguage.googleapis.com/v1beta", lambda: TEST_GEMINI,
                        sleep=clock.sleep)
        with self.assertRaises(StillApiError):
            nb.make("m", "p", [], "16:9")
        self.assertEqual(Broke.calls, 1)


class RunTests(unittest.TestCase):
    """End-to-end runs through the CLI against FakeService."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "out"
        self.clock = FakeClock()
        self.svc = FakeService(TEST_GEMINI, TEST_ACCESS, TEST_SECRET, clock=self.clock)
        self.shotlist = write_shotlist(self.tmp, raw_shotlist())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def cli(self, *args, stdin_text=None, keys=TEST_KEYS, shotlist=None):
        buf = io.StringIO()
        stdin = _TtyInput(stdin_text) if stdin_text is not None else io.StringIO("")
        code = genvideo.main(
            [args[0], str(shotlist or self.shotlist), "--out", str(self.out), *args[1:]],
            keystore=StaticKeyStore(Redactor(), keys), transport=self.svc, clock=self.clock,
            sleep=self.clock.sleep, stdin=stdin, stdout=buf, catalog=TEST_CATALOG,
        )
        return code, buf.getvalue()

    def posts(self, fragment: str) -> int:
        return sum(1 for c in self.svc.calls if c[0] == "POST" and fragment in c[1])

    def test_estimate_shows_every_item_and_the_total(self):
        code, text = self.cli("estimate")
        self.assertEqual(code, 0)
        self.assertIn("= $4.43", text)  # 0.10 + 0.11 + 0.12 + 0.10 stills, 1.00 + 3.00 clips
        self.assertIn("supplied", text)
        self.assertEqual(self.svc.calls, [], "an estimate makes no calls")

    def test_live_run_needs_approval_first(self):
        code, text = self.cli("run", "--live")
        self.assertEqual(code, 3)
        self.assertIn("needs --approve-usd", text)
        code, text = self.cli("run", "--live", "--approve-usd", "4.00")
        self.assertEqual(code, 3)
        self.assertIn("less than the estimate", text)
        code, text = self.cli("run", "--live", stdin_text="1\n")
        self.assertEqual(code, 3)
        self.assertEqual(self.svc.calls, [], "nothing is called before approval")

    def test_live_run_without_keys_stops_before_any_call(self):
        code, text = self.cli("run", "--live", "--approve-usd", "5", keys={})
        self.assertEqual(code, 3)
        self.assertIn("missing", text)
        self.assertEqual(self.svc.calls, [])

    def test_full_live_run_saves_everything_and_reruns_for_free(self):
        code, text = self.cli("run", "--live", stdin_text="4.43\n")
        self.assertEqual(code, 0, text)
        vdir = self.out / "test-video"
        for rel in ("refs/hero.png", "refs/logo.png", "stills/s01.png", "stills/s02.png", "stills/s03.png",
                    "clips/s01.mp4", "clips/s02.mp4", "manifest.json", "ledger.jsonl", "shotlist.json"):
            self.assertTrue((vdir / rel).is_file(), rel)
        self.assertFalse((vdir / "clips" / "s03.mp4").exists())
        self.assertEqual(list((vdir / "clips").glob("*.task.json")), [])
        manifest = json.loads((vdir / "manifest.json").read_text())
        self.assertEqual([s["id"] for s in manifest["shots"]], ["s01", "s02", "s03"])
        self.assertEqual(manifest["shots"][0]["beat_ids"], ["b01"])
        self.assertAlmostEqual(manifest["last_run"]["estimated_usd"], 4.43)
        self.assertEqual(self.posts(":generateContent"), 4)
        self.assertEqual(self.posts("image2video"), 2)
        s02 = [c for c in self.svc.calls if c[0] == "POST" and "image2video" in c[1]][1][3]
        self.assertEqual((s02["mode"], s02["duration"]), ("pro", "10"))
        self.assertIn("image_tail", s02)
        edit = [c for c in self.svc.calls if c[0] == "POST" and ":generateContent" in c[1]][2][3]
        self.assertEqual(len(edit["contents"][0]["parts"]), 3, "edit sends text + source still + hero ref")

        calls_before = len(self.svc.calls)
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.svc.calls), calls_before, "a second run reuses everything")
        self.assertIn("= $0.00", text)

    def test_editing_one_prompt_remakes_only_what_depends_on_it(self):
        self.cli("run", "--live", "--approve-usd", "4.43")
        raw = raw_shotlist()
        raw["shots"][0]["still"]["prompt"] = "The hero in a snowy courtyard, at dusk."
        changed = write_shotlist(self.tmp, raw)
        sl = load_shotlist(changed, TEST_CATALOG)
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        plan = build_plan(sl, TEST_CATALOG, folder)
        status = {(i.node_id, i.step): i.status for i in plan.items}
        self.assertEqual(status[("hero", "still")], SAVED)
        self.assertEqual(status[("logo", "still")], SUPPLIED)
        self.assertEqual(status[("s01", "still")], MAKE)
        self.assertEqual(status[("s02", "still")], MAKE)  # it edits s01
        self.assertEqual(status[("s03", "still")], SAVED)
        self.assertEqual(status[("s01", "clip")], MAKE)
        self.assertEqual(status[("s02", "clip")], MAKE)
        self.assertAlmostEqual(plan.total_usd(), 0.11 + 0.12 + 1.00 + 3.00)
        code, _ = self.cli("run", "--live", "--approve-usd", "4.23")
        self.assertEqual(code, 0)
        old = self.out / "test-video" / "old"
        self.assertTrue((old / "stills" / "s01.v1.png").is_file(), "the old paid still is kept, not overwritten")
        self.assertTrue((old / "clips" / "s01.v1.mp4").is_file())

    def test_fake_outputs_never_count_for_a_live_run(self):
        code, text = self.cli("run", "--fake")
        self.assertEqual(code, 0, text)
        self.assertTrue((self.out / "test-video-fake" / "clips" / "s01.mp4").is_file())
        self.assertFalse((self.out / "test-video").exists())
        code, text = self.cli("estimate")
        self.assertIn("= $4.43", text)

    def test_budget_stops_before_going_over(self):
        raw = raw_shotlist()
        raw["shots"][1]["clip"]["duration"] = 5
        path = write_shotlist(self.tmp, raw)
        from genvideo_core.runner import Runner
        sl = load_shotlist(path, TEST_CATALOG)
        folder = VideoFolder(self.out, sl.video_id, MODE_LIVE, Redactor())
        plan = build_plan(sl, TEST_CATALOG, folder)
        nb = NanoBanana(self.svc, TEST_CATALOG.gemini_base_url, lambda: TEST_GEMINI, sleep=self.clock.sleep)
        kl = Kling(self.svc, TEST_CATALOG.kling_base_url, lambda: TEST_ACCESS, lambda: TEST_SECRET,
                   clock=self.clock, on_token=lambda t: None)
        lines = []
        runner = Runner(sl, TEST_CATALOG, folder, plan, nb, kl, approved_usd=1.50, say=lines.append,
                        clock=self.clock, sleep=self.clock.sleep, poll_seconds=1)
        outcome = runner.run()
        self.assertTrue(outcome.stopped_for_budget)
        self.assertLessEqual(outcome.spent_usd, 1.50)
        self.assertEqual(self.posts("image2video"), 1, "the second clip would pass the approval")
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), outcome.spent_usd)

    def test_refused_still_skips_what_builds_on_it(self):
        raw = raw_shotlist()
        raw["shots"][0]["still"]["prompt"] = "[[fake-block]] the hero"
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("run", "--live", "--approve-usd", "5", shotlist=path)
        self.assertEqual(code, 1)
        self.assertIn("IMAGE_SAFETY", text)
        self.assertIn("s02 still: skipped", text)
        self.assertTrue((self.out / "test-video" / "stills" / "s03.png").is_file())
        self.assertEqual(self.posts("image2video"), 0, "no clip from a missing still")

    def test_failed_kling_task_is_reported_and_not_retried(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["prompt"] = "[[fake-fail]] push in"
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("run", "--live", "--approve-usd", "5", shotlist=path)
        self.assertEqual(code, 1)
        self.assertIn("Kling task failed", text)
        self.assertEqual(self.posts("image2video"), 2)
        self.assertFalse((self.out / "test-video" / "clips" / "s01.task.json").exists())

    def test_interrupted_kling_task_is_collected_not_paid_again(self):
        self.svc.polls_until_done = 10_000  # Kling "never" finishes during the first run
        code, text = self.cli("run", "--live", "--approve-usd", "5", "--wait-minutes", "1")
        self.assertEqual(code, 1)
        task = self.out / "test-video" / "clips" / "s01.task.json"
        self.assertTrue(task.is_file())
        self.assertIn("still running at Kling", text)
        self.assertEqual(self.posts("image2video"), 2)

        self.svc.polls_until_done = 0
        code, text = self.cli("estimate")
        self.assertIn("already paid, to collect: 2", text)
        self.assertIn("= $0.00", text)
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts("image2video"), 2, "no new Kling task was created")
        self.assertTrue((self.out / "test-video" / "clips" / "s01.mp4").is_file())
        self.assertFalse(task.exists())

    def test_keys_never_reach_the_screen_or_any_file(self):
        raw = raw_shotlist()
        raw["shots"][2]["still"]["prompt"] = "[[fake-echo-key]] night"
        raw["shots"][0]["clip"]["prompt"] = "[[fake-echo-key]] push in"
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("run", "--live", "--approve-usd", "5", shotlist=path)
        self.assertEqual(code, 1)
        self.assertIn("echo", text, "the echoing error was printed (masked)")
        blobs = [text]
        for f in self.out.rglob("*"):
            if f.is_file() and f.suffix in (".json", ".jsonl", ".log"):
                blobs.append(f.read_text(encoding="utf-8"))
        for blob in blobs:
            for secret in (TEST_GEMINI, TEST_ACCESS, TEST_SECRET):
                self.assertNotIn(secret, blob)
            self.assertNotRegex(blob, r"eyJ[A-Za-z0-9_-]{5,}\.eyJ")

    def test_only_pulls_in_needed_stills(self):
        code, text = self.cli("estimate", "--only", "s02")
        self.assertEqual(code, 0)
        ids = {line.split()[0] for line in text.splitlines() if line.startswith("  ") and len(line.split()) > 2}
        self.assertTrue({"hero", "s01", "s02", "s03"} <= ids, ids)  # s03 is s02's end frame
        self.assertNotIn("logo", ids)
        self.assertIn("= $3.43", text)  # 4 stills (0.43) + the s02 clip (3.00), no s01 clip
        code, text = self.cli("estimate", "--stills-only")
        self.assertIn("= $0.43", text)
        code, text = self.cli("estimate", "--only", "nope")
        self.assertEqual(code, 2)

    def test_check_and_keys_commands(self):
        code, text = self.cli("check")
        self.assertEqual(code, 0)
        self.assertIn("2 references, 3 shots, 2 clips", text)
        buf = io.StringIO()
        code = genvideo.main(["keys"], keystore=StaticKeyStore(Redactor(), {GEMINI.service: TEST_GEMINI}),
                             stdout=buf)
        self.assertEqual(code, 1)
        out = buf.getvalue()
        self.assertIn("stored", out)
        self.assertIn("MISSING", out)
        self.assertNotIn(TEST_GEMINI, out)

    def test_fake_cli_run_without_injected_fakes(self):
        buf = io.StringIO()
        code = genvideo.main(["run", str(self.shotlist), "--fake", "--out", str(self.out)], stdout=buf,
                             catalog=TEST_CATALOG)
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("This fake run costs $0", buf.getvalue())
        manifest = json.loads((self.out / "test-video-fake" / "manifest.json").read_text())
        self.assertTrue(manifest["fake"])


class _TtyInput(io.StringIO):
    def isatty(self):
        return True


class ScriptTests(unittest.TestCase):
    def test_help_runs(self):
        proc = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "genvideo.py"), "--help"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("estimate", proc.stdout)


if __name__ == "__main__":
    unittest.main()
