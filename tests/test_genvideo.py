#!/usr/bin/env python3
"""Tests for scripts/genvideo.py and scripts/genvideo_core/.

Everything runs against FakeService: no network, no keys, no cost.
"""
from __future__ import annotations

import base64
import email.message
import http.client
import io
import json
import math
import shutil
import subprocess
import sys
import tempfile
import unittest
import urllib.request
import urllib.response
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "genvideo"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import genvideo  # noqa: E402
from genvideo_core import catalog as catalog_mod  # noqa: E402
from genvideo_core.fakes import FakeService, png_size  # noqa: E402
from genvideo_core.http import HttpError, NetworkError, UrllibTransport  # noqa: E402
from genvideo_core.keychain import GEMINI, KLING, KeychainStore, KeyMissing, StaticKeyStore  # noqa: E402
from genvideo_core.kling import ClipApiError, Kling  # noqa: E402
from genvideo_core.nano_banana import NanoBanana, StillApiError, StillRefused, parse_response  # noqa: E402
from genvideo_core.plan import COPY, MAKE, SAVED, SUPPLIED, WAIT_APPROVAL, WAIT_FILE, build_plan  # noqa: E402
from genvideo_core.redact import MASK, Redactor  # noqa: E402
from genvideo_core import runner as genvideo_runner  # noqa: E402
from genvideo_core.runner import Runner, external_task_id  # noqa: E402
from genvideo_core.shotlist import VOICE_RULE, ShotListError, load_shotlist, parse_shotlist  # noqa: E402
from genvideo_core.store import MODE_LIVE, VideoFolder  # noqa: E402

TEST_CATALOG = catalog_mod.load_catalog(FIXTURES / "catalog.test.json")
SHOTLIST = FIXTURES / "test.shotlist.json"
# Test-only key values. They are registered with the redactor like real keys.
TEST_GEMINI = "test-gemini-value-0123456789"
TEST_KLING = "test-kling-value-0123456789"
TEST_KEYS = {GEMINI.service: TEST_GEMINI, KLING.service: TEST_KLING}
# Stills: hero 0.10, s01 0.11 (1 input), s02 0.12 (2 inputs), s03 0.10 = 0.43.
# Clips: s01 720p 5 s = 1.00; s02 1080p 10 s = 3.00. Whole video 4.43.
STILLS_USD, CLIPS_USD = 0.43, 4.00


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


def write_shotlist(tmp: Path, raw: dict, name: str = "shots.json") -> Path:
    shutil.copy(FIXTURES / "supplied.png", tmp / "supplied.png")
    path = tmp / name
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
        self.assertTrue(s02.clip.prompt.endswith("Avoid: blur."))  # from defaults
        self.assertIsNone(sl.node("s03").clip)
        self.assertEqual(sl.missing_files, [])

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
        raw["shots"][1]["clip"]["resolution"] = "720p"  # end frame needs 1080p on kling-test
        raw["shots"][2]["still"]["size"] = "8K"
        raw["shots"][1]["still"]["refs"] = ["hero", "s03", "logo"]  # 1 edit + 3 refs > 3 inputs
        joined = "\n".join(errors_for(raw, self.tmp))
        self.assertIn("7 seconds is not offered", joined)
        self.assertIn("takes an end frame only at 1080p", joined)
        self.assertIn("'8K' is not offered", joined)
        self.assertIn("takes at most 3", joined)

    def test_audio_needs_an_invented_voice_and_a_model_that_has_audio(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"].update({"audio": True})  # no voice, and 720p has no audio
        raw["shots"][1]["clip"].update({"audio": True, "voice": "deep and slow"})  # end frame + audio
        joined = "\n".join(errors_for(raw, self.tmp))
        self.assertIn("voice: required when audio is on", joined)
        self.assertIn("makes audio only at 1080p", joined)
        self.assertIn("cannot use an end frame with audio on", joined)

        raw = raw_shotlist()
        raw["shots"][0]["clip"].update({"audio": True, "resolution": "1080p", "voice": "sounds like a famous star"})
        self.assertTrue(any("never ask for a real person's voice" in e for e in errors_for(raw, self.tmp)))

        raw = raw_shotlist()
        raw["shots"][0]["clip"].update({"audio": True, "resolution": "1080p", "voice": "deep, slow, cold",
                                        "prompt": 'He says: "Hello."'})
        sl = parse_shotlist(raw, write_shotlist(self.tmp, raw), TEST_CATALOG)
        prompt = sl.node("s01").clip.prompt
        self.assertTrue(prompt.endswith(f"Voice: deep, slow, cold. {VOICE_RULE}"), prompt)
        self.assertIn("Avoid: blur.", prompt)

    def test_use_copies_another_still_and_needs_no_prompt(self):
        raw = raw_shotlist()
        raw["shots"].append({"id": "s04", "still": {"use": "s02"}, "clip": {"prompt": "Another take."}})
        sl = parse_shotlist(raw, write_shotlist(self.tmp, raw), TEST_CATALOG)
        self.assertEqual(sl.node("s04").inputs(), ["s02"])
        raw["shots"][3]["still"] = {"use": "s02", "prompt": "no"}
        self.assertTrue(any("takes no prompt" in e for e in errors_for(raw, self.tmp)))
        raw["references"]["bad"] = {"use": "hero"}
        self.assertTrue(any("references cannot be edits or copies" in e for e in errors_for(raw, self.tmp)))

    def test_supplied_files_come_from_the_inputs_folder_and_may_be_missing(self):
        raw = raw_shotlist()
        raw["references"]["frame"] = {"file": "frame-1.png"}
        path = write_shotlist(self.tmp, raw)
        sl = load_shotlist(path, TEST_CATALOG)
        self.assertEqual(sl.missing_files, [("frame", "frame-1.png")])
        frames = self.tmp / "frames"
        frames.mkdir()
        shutil.copy(FIXTURES / "supplied.png", frames / "frame-1.png")
        shutil.copy(FIXTURES / "supplied.png", frames / "supplied.png")
        sl = load_shotlist(path, TEST_CATALOG, inputs_dir=frames)
        self.assertEqual(sl.missing_files, [])
        self.assertEqual(sl.node("frame").still.file, frames / "frame-1.png")

    def test_file_paths_must_stay_inside_the_folder(self):
        raw = raw_shotlist()
        raw["references"]["logo"] = {"file": "../outside.png"}
        raw["references"]["abs"] = {"file": "/etc/hosts.png"}
        errs = errors_for(raw, self.tmp)
        self.assertEqual(sum("inside the inputs folder" in e for e in errs), 2, errs)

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
            self.assertTrue(all(v > 0 for v in m.per_second_usd.values()), m.name)
            self.assertTrue(set(m.last_frame_resolutions) <= set(m.per_second_usd), m.name)
            self.assertTrue(set(m.audio_per_second_usd) <= set(m.per_second_usd), m.name)
            self.assertTrue(m.durations, m.name)
        self.assertTrue(cat.kling_base_url.startswith("https://"))
        self.assertTrue(cat.gemini_base_url.startswith("https://generativelanguage.googleapis.com/"))
        # Kling 3.0 must ask for a single shot; its API default is multi-shot.
        self.assertIs(cat.clip_models["kling-3.0"].settings.get("multi_shot"), False)

    def test_santa_doom_shotlist_checks_out(self):
        path = REPO_ROOT / "productions" / "santa-doom" / "shotlist.json"
        sl = load_shotlist(path, catalog_mod.load_catalog(), inputs_dir=self.tmp)
        self.assertEqual(len(sl.shot_order), 4)
        self.assertEqual({n for n, _ in sl.missing_files}, {"frame-reed", "frame-thor-doom", "frame-doom-sentinels"})
        for shot_id in sl.shot_order:
            clip = sl.node(shot_id).clip
            self.assertEqual((clip.model, clip.resolution), ("kling-3.0", "1080p"))
            if clip.audio:
                self.assertIn(VOICE_RULE, clip.prompt)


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
        self.assertFalse(store.has(KLING))
        self.assertNotIn("-w", calls[0])

    def test_missing_item_and_other_platforms(self):
        def runner(cmd):
            return subprocess.CompletedProcess(cmd, 44, stdout="", stderr="could not be found")

        with self.assertRaises(KeyMissing) as ctx:
            KeychainStore(Redactor(), runner=runner, platform="darwin").get(KLING)
        self.assertIn("docs/GENVIDEO.md", str(ctx.exception))
        with self.assertRaises(KeyMissing):
            KeychainStore(Redactor(), runner=runner, platform="linux").get(GEMINI)


class RedactorTests(unittest.TestCase):
    def test_masks_secrets_tokens_and_auth_headers(self):
        red = Redactor()
        red.add("plain-secret-123")
        jwt_like = "eyJhbGciOiJIUzI1NiJ9.eyJpc3MiOiJ4In0.c2lnbmF0dXJlLXZhbHVl"
        text = red(f"a plain-secret-123 b {jwt_like} c Authorization: Bearer abcdefghijkl0123")
        self.assertNotIn("plain-secret-123", text)
        self.assertNotIn(jwt_like, text)
        self.assertNotIn("abcdefghijkl0123", text)
        self.assertEqual(red("AIza" + "B" * 35), MASK)


def _answer(code: int, body: bytes = b"", headers: dict | None = None, fp=None):
    """A canned urllib response for _FakeHttps."""

    def make(req):
        hdrs = email.message.Message()
        for name, value in (headers or {}).items():
            hdrs[name] = value
        resp = urllib.response.addinfourl(fp or io.BytesIO(body), hdrs, req.full_url, code)
        resp.msg = "test"
        return resp

    return make


class _FakeHttps(urllib.request.HTTPSHandler):
    """Plays the HTTPS servers for UrllibTransport: no network. Records every request it gets."""

    def __init__(self, answers: list):
        super().__init__()
        self.answers = list(answers)
        self.seen: list = []  # (url, headers)

    def https_open(self, req):
        self.seen.append((req.full_url, {k.lower(): v for k, v in req.header_items()}))
        return self.answers.pop(0)(req)


class _CutOff(io.BytesIO):
    def read(self, *args):
        raise http.client.IncompleteRead(b"partial", 50)


class TransportTests(unittest.TestCase):
    """UrllibTransport against a fake HTTPS handler: no network."""

    def test_api_calls_never_follow_a_redirect(self):
        for target in ("http://other-host.invalid/x", "https://other-host.invalid/x"):
            fake = _FakeHttps([_answer(302, headers={"Location": target}), _answer(200, b"{}")])
            t = UrllibTransport(handlers=(fake,))
            with self.assertRaises(HttpError) as ctx:
                t.request("GET", "https://api-test.klingai.com/tasks?task_ids=1",
                          headers={"Authorization": "Bearer " + TEST_KLING})
            self.assertEqual(ctx.exception.status, 302)
            self.assertEqual(len(fake.seen), 1, "the key must not be sent on to the redirect's host")
            fake = _FakeHttps([_answer(301, headers={"Location": target}), _answer(200, b"{}")])
            with self.assertRaises(HttpError):
                UrllibTransport(handlers=(fake,)).request(
                    "POST", "https://generativelanguage.googleapis.com/v1beta/models/m:generateContent",
                    headers={"x-goog-api-key": TEST_GEMINI}, body={"a": 1})
            self.assertEqual([url for url, _ in fake.seen],
                             ["https://generativelanguage.googleapis.com/v1beta/models/m:generateContent"])

    def test_downloads_follow_https_redirects_only(self):
        fake = _FakeHttps([_answer(302, headers={"Location": "https://cdn-2.invalid/clip.mp4"}),
                           _answer(200, b"VIDEO")])
        self.assertEqual(UrllibTransport(handlers=(fake,)).fetch("https://cdn.invalid/clip.mp4"), b"VIDEO")
        self.assertEqual(fake.seen[1][0], "https://cdn-2.invalid/clip.mp4")
        self.assertNotIn("authorization", fake.seen[1][1])
        fake = _FakeHttps([_answer(302, headers={"Location": "http://cdn-2.invalid/clip.mp4"}),
                           _answer(200, b"VIDEO")])
        with self.assertRaises(HttpError):
            UrllibTransport(handlers=(fake,)).fetch("https://cdn.invalid/clip.mp4")
        self.assertEqual(len(fake.seen), 1)

    def test_a_cut_off_answer_is_a_network_error(self):
        for method in ("request", "fetch"):
            fake = _FakeHttps([_answer(200, fp=_CutOff())])
            t = UrllibTransport(handlers=(fake,))
            with self.assertRaises(NetworkError):
                if method == "request":
                    t.request("POST", "https://api-test.klingai.com/image-to-video/m", body={"x": 1})
                else:
                    t.fetch("https://cdn.invalid/clip.mp4")

    def test_error_bodies_are_parsed(self):
        fake = _FakeHttps([_answer(400, json.dumps({"code": 1201, "message": "bad"}).encode())])
        with self.assertRaises(HttpError) as ctx:
            UrllibTransport(handlers=(fake,)).request("GET", "https://api-test.klingai.com/tasks?task_ids=1")
        self.assertEqual(ctx.exception.body, {"code": 1201, "message": "bad"})


class VideoFolderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_archived_versions_are_numbered_per_id_across_file_types(self):
        folder = VideoFolder(self.tmp, "v", MODE_LIVE, Redactor())
        folder.ensure()
        for run, mime in enumerate(("image/png", "image/jpeg", "image/png"), start=1):
            folder.save_still("shot", "s01", f"bytes-{run}".encode(), mime)
            folder.write_json(folder.still_note("shot", "s01"), {"run": run})
        old = self.tmp / "v" / "old" / "stills"
        self.assertEqual(sorted(p.name for p in old.iterdir()),
                         ["s01.v1.json", "s01.v1.png", "s01.v2.jpg", "s01.v2.json"])
        self.assertEqual(json.loads((old / "s01.v1.json").read_text())["run"], 1)
        self.assertEqual(json.loads((old / "s01.v2.json").read_text())["run"], 2)
        self.assertEqual((old / "s01.v1.png").read_bytes(), b"bytes-1")
        self.assertEqual(folder.still_file("shot", "s01").read_bytes(), b"bytes-3")


class KlingClientTests(unittest.TestCase):
    def setUp(self):
        self.clock = FakeClock()
        self.svc = FakeService(TEST_GEMINI, TEST_KLING, clock=self.clock)
        self.kling = Kling(self.svc, "https://api-test.klingai.com", lambda: TEST_KLING)

    def test_request_shape(self):
        body = Kling.build_request("push in", "QUJD", "1080p", 6, {"multi_shot": False, "audio": "native"},
                                   "REVG", "v-a-run1")
        self.assertEqual(body["contents"], [
            {"type": "prompt", "text": "push in"},
            {"type": "first_frame", "url": "QUJD"},
            {"type": "last_frame", "url": "REVG"},
        ])
        self.assertEqual(body["settings"], {"multi_shot": False, "audio": "native", "resolution": "1080p",
                                            "duration": 6})
        self.assertEqual(body["options"], {"external_task_id": "v-a-run1"})

    def test_create_poll_download(self):
        body = Kling.build_request("push in", "QUJD", "720p", 5, external_task_id="v-s01")
        task = self.kling.create("kling-3.0", body)
        method, url, headers, _ = self.svc.calls[-1]
        self.assertTrue(url.endswith("/image-to-video/kling-3.0"))
        self.assertEqual(headers["Authorization"].split(" ")[0], "Bearer")
        self.assertEqual(self.kling.get_many([task])[task].status, "processing")
        done = self.kling.get_many([task])[task]
        self.assertEqual(done.status, "succeeded")
        self.assertTrue(done.video_url.startswith("https://"))
        self.assertEqual(self.kling.find_by_external_id("v-s01").task_id, task)
        self.kling.download(done.video_url)
        fetch = [c for c in self.svc.calls if c[0] == "FETCH"][0]
        self.assertEqual(fetch[2], {}, "the clip download must carry no auth header")

    def test_errors_raise_with_codes(self):
        with self.assertRaises(ClipApiError) as ctx:
            self.kling.create("m", Kling.build_request("[[fake-reject]]", "QUJD", "720p", 5))
        self.assertEqual((ctx.exception.status, ctx.exception.code), (400, 1301))
        self.svc.busy_creates = 1
        with self.assertRaises(ClipApiError) as ctx:
            self.kling.create("m", Kling.build_request("x", "QUJD", "720p", 5))
        self.assertTrue(ctx.exception.busy)
        bad = Kling(self.svc, "https://api-test.klingai.com", lambda: "wrong-key")
        with self.assertRaises(ClipApiError) as ctx:
            bad.create("m", Kling.build_request("x", "QUJD", "720p", 5))
        self.assertEqual(ctx.exception.status, 401)


    def test_external_ids_are_fixed_length_and_never_collide(self):
        video = "multiverse-what-ifs-christmas-santa-doom"  # 40 characters, the longest allowed
        a = external_task_id(video, "thor-and-doom-close-up-a", "20270115T080010Z", "f" * 64)
        b = external_task_id(video, "thor-and-doom-close-up-b", "20270115T080010Z", "f" * 64)
        later = external_task_id(video, "thor-and-doom-close-up-a", "20270215T080010Z", "f" * 64)
        remade = external_task_id(video, "thor-and-doom-close-up-a", "20270115T080010Z", "e" * 64)
        self.assertEqual(len({a, b, later, remade}), 4)
        for value in (a, b, later, remade):
            self.assertRegex(value, r"^gv-[0-9a-f]{40}$")

    def test_lookup_by_external_id_takes_only_an_exact_match(self):
        class Rows:
            def __init__(self, rows):
                self.rows = rows

            def request(self, *a, **k):
                return {"code": 0, "data": self.rows}

        def kling(rows):
            return Kling(Rows(rows), "https://api-test.klingai.com", lambda: TEST_KLING)

        self.assertIsNone(kling([{"id": "1", "external_id": "gv-abc-other"}]).find_by_external_id("gv-abc"))
        self.assertEqual(kling([{"id": "1", "external_id": "gv-abc-other"},
                                {"id": "2", "external_task_id": "gv-abc"}]).find_by_external_id("gv-abc").task_id,
                         "2")
        self.assertIsNone(kling([]).find_by_external_id("gv-abc"))
        with self.assertRaises(ClipApiError):
            kling([{"id": "3", "status": "processing"}]).find_by_external_id("gv-abc")

    def test_an_echoed_key_in_a_non_json_error_is_masked_before_it_is_shortened(self):
        red = Redactor()
        red.add(TEST_KLING)

        class Echo:
            def request(self, *a, **k):
                raise HttpError(502, "<html>" + "z" * 270 + " token " + TEST_KLING + "</html>")

        kling = Kling(Echo(), "https://api-test.klingai.com", lambda: TEST_KLING, redact=red)
        with self.assertRaises(ClipApiError) as ctx:
            kling.create("m", Kling.build_request("x", "QUJD", "720p", 5))
        self.assertNotIn(TEST_KLING[:10], red(str(ctx.exception)))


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
        self.assertFalse(ctx.exception.billed)
        with self.assertRaises(StillRefused) as ctx:
            parse_response({"candidates": [{"finishReason": "IMAGE_SAFETY", "finishMessage": "no"}]})
        self.assertEqual(ctx.exception.reason, "IMAGE_SAFETY")
        self.assertTrue(ctx.exception.billed)

    def test_request_shape_and_retry_on_429(self):
        clock = FakeClock()

        class Flaky:
            def __init__(self):
                self.calls = 0
                self.inner = FakeService(TEST_GEMINI, TEST_KLING, clock=clock)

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

    def test_an_echoed_key_is_masked_before_the_message_is_shortened(self):
        clock = FakeClock()
        red = Redactor()
        red.add(TEST_GEMINI)
        logged: list = []
        # The 120-character log cut falls inside the echoed key.
        message = "y" * 87 + " echo " + TEST_GEMINI

        class Echo:
            def request(self, *a, **k):
                raise HttpError(503, {"error": {"status": "UNAVAILABLE", "message": message}})

        nb = NanoBanana(Echo(), "https://generativelanguage.googleapis.com/v1beta", lambda: TEST_GEMINI,
                        sleep=clock.sleep, log=lambda m: logged.append(red(m)), redact=red)
        with self.assertRaises(StillApiError) as ctx:
            nb.make("m", "p", [], "16:9")
        self.assertEqual(len(logged), 2)
        for text in logged + [red(str(ctx.exception))]:
            self.assertNotIn(TEST_GEMINI[:10], text)
        self.assertIn(MASK, logged[0])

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


class _TtyInput(io.StringIO):
    def isatty(self):
        return True


class RunTests(unittest.TestCase):
    """End-to-end runs through the CLI against FakeService."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.out = self.tmp / "out"
        self.clock = FakeClock()
        self.svc = FakeService(TEST_GEMINI, TEST_KLING, clock=self.clock)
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

    def lookups(self) -> int:
        return sum(1 for c in self.svc.calls if c[0] == "GET" and "external_task_ids" in c[1])

    def ledger(self) -> list:
        path = self.out / "test-video" / "ledger.jsonl"
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def task_record(self, shot: str = "s01") -> dict | None:
        path = self.out / "test-video" / "clips" / f"{shot}.task.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def make_and_approve_stills(self, approve=("s01", "s02", "s03")):
        code, text = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}")
        self.assertEqual(code, 0, text)
        code, text = self.cli("approve", "--stills", ",".join(approve), "--by", "Gabriel, in a test")
        self.assertEqual(code, 0, text)

    def test_estimate_shows_every_item_and_both_totals(self):
        code, text = self.cli("estimate")
        self.assertEqual(code, 0)
        self.assertIn(f"= ${STILLS_USD:.2f}", text)
        self.assertIn(f"Held until the stills are approved: 2 clips (${CLIPS_USD:.2f})", text)
        self.assertIn(f"Whole video: ${STILLS_USD + CLIPS_USD:.2f}", text)
        self.assertIn("supplied", text)
        self.assertEqual(self.svc.calls, [], "an estimate makes no calls")

    def test_live_run_needs_the_amount_approved_first(self):
        code, text = self.cli("run", "--live")
        self.assertEqual(code, 3)
        self.assertIn("needs --approve-usd", text)
        code, text = self.cli("run", "--live", "--approve-usd", "0.40")
        self.assertEqual(code, 3)
        self.assertIn("less than this run's estimate", text)
        code, text = self.cli("run", "--live", stdin_text="0.1\n")
        self.assertEqual(code, 3)
        self.assertEqual(self.svc.calls, [], "nothing is called before approval")

    def test_odd_approval_amounts_are_refused(self):
        for value in ("nan", "inf", "-1", "0.426"):  # the estimate is $0.43
            with self.subTest(value):
                code, text = self.cli("run", "--live", "--approve-usd", value)
                self.assertEqual(code, 3, text)
                self.assertIn("Not started", text)
        for typed in ("nan\n", "inf\n", "\n"):
            code, text = self.cli("run", "--live", stdin_text=typed)
            self.assertEqual(code, 3, text)
        self.assertEqual(self.svc.calls, [])
        code, text = self.cli("run", "--live", "--approve-usd", "0.43")
        self.assertEqual(code, 0, text)

    def test_the_runner_refuses_a_budget_that_is_not_a_finite_amount(self):
        sl = load_shotlist(self.shotlist, TEST_CATALOG)
        folder = VideoFolder(self.out, sl.video_id, MODE_LIVE, Redactor())
        plan = build_plan(sl, TEST_CATALOG, folder)
        for bad in (math.nan, math.inf, -1.0):
            with self.assertRaises(ValueError):
                Runner(sl, TEST_CATALOG, folder, plan, None, None, approved_usd=bad, say=lambda m: None)

    def test_live_run_without_keys_stops_before_any_call(self):
        code, text = self.cli("run", "--live", "--approve-usd", "5", keys={})
        self.assertEqual(code, 3)
        self.assertIn("missing", text)
        self.assertEqual(self.svc.calls, [])

    def test_clips_wait_for_still_approval(self):
        code, text = self.cli("run", "--live", stdin_text=f"{STILLS_USD}\n")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts(":generateContent"), 4)
        self.assertEqual(self.posts("image-to-video"), 0, "no clip before the stills are approved")
        self.assertIn("clips waiting for still approval: s01, s02", text)

        code, text = self.cli("approve", "--stills", "s01", "--by", "Gabriel, in a test")
        self.assertEqual(code, 0)
        self.assertIn("still waiting for approval: s02", text)  # s02 and its end frame s03 are not approved
        code, text = self.cli("estimate")
        self.assertIn("= $1.00", text)
        code, text = self.cli("run", "--live", "--approve-usd", "1")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts("image-to-video"), 1)

    def test_approval_is_void_when_the_still_changes(self):
        self.make_and_approve_stills()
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
        self.assertEqual(status[("s01", "clip")], WAIT_APPROVAL)
        self.assertEqual(status[("s02", "clip")], WAIT_APPROVAL)
        self.assertAlmostEqual(plan.total_usd(), 0.23)
        code, _ = self.cli("run", "--live", "--approve-usd", "0.23", shotlist=changed)
        self.assertEqual(code, 0)
        self.assertTrue((self.out / "test-video" / "old" / "stills" / "s01.v1.png").is_file(),
                        "the old paid still is kept, not overwritten")

    def test_full_run_saves_everything_and_reruns_for_free(self):
        self.make_and_approve_stills()
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 0, text)
        vdir = self.out / "test-video"
        for rel in ("refs/hero.png", "refs/logo.png", "stills/s01.png", "stills/s02.png", "stills/s03.png",
                    "clips/s01.mp4", "clips/s02.mp4", "clips/s01.json", "manifest.json", "ledger.jsonl",
                    "shotlist.json", "approvals.json"):
            self.assertTrue((vdir / rel).is_file(), rel)
        self.assertFalse((vdir / "clips" / "s03.mp4").exists())
        self.assertEqual(list((vdir / "clips").glob("*.task.json")), [])
        manifest = json.loads((vdir / "manifest.json").read_text())
        self.assertEqual([s["id"] for s in manifest["shots"]], ["s01", "s02", "s03"])
        self.assertEqual(manifest["shots"][0]["beat_ids"], ["b01"])
        self.assertTrue(manifest["shots"][0]["still_approved"])
        self.assertAlmostEqual(manifest["last_run"]["estimated_usd"], CLIPS_USD)
        self.assertAlmostEqual(manifest["estimated_usd_all_runs"], STILLS_USD + CLIPS_USD)
        creates = [c for c in self.svc.calls if c[0] == "POST" and "image-to-video" in c[1]]
        self.assertEqual(len(creates), 2)
        s02 = creates[1][3]
        self.assertEqual(s02["settings"], {"multi_shot": False, "audio": "off", "resolution": "1080p",
                                           "duration": 10})
        self.assertEqual([c["type"] for c in s02["contents"]], ["prompt", "first_frame", "last_frame"])
        self.assertRegex(s02["options"]["external_task_id"], r"^gv-[0-9a-f]{40}$")
        edit = [c for c in self.svc.calls if c[0] == "POST" and ":generateContent" in c[1]][2][3]
        self.assertEqual(len(edit["contents"][0]["parts"]), 3, "edit sends text + source still + hero ref")

        calls_before = len(self.svc.calls)
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertEqual(code, 0, text)
        self.assertEqual(len(self.svc.calls), calls_before, "a second run reuses everything")
        self.assertIn("= $0.00", text)

    def test_use_shares_a_still_and_its_approval(self):
        raw = raw_shotlist()
        raw["shots"].append({"id": "s04", "still": {"use": "s02"},
                             "clip": {"prompt": "He blocks it.", "resolution": "1080p", "audio": True,
                                      "voice": "cold and deep"}})
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}", shotlist=path)
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts(":generateContent"), 4, "the shared still costs nothing")
        s04 = self.out / "test-video" / "stills" / "s04.png"
        self.assertEqual(s04.read_bytes(), (self.out / "test-video" / "stills" / "s02.png").read_bytes())
        code, text = self.cli("approve", "--stills", "s02,s03", "--by", "Gabriel, in a test", shotlist=path)
        code, text = self.cli("estimate", "--only", "s04", shotlist=path)
        self.assertIn("= $2.50", text)  # 1080p with audio, 0.5 x 5 s; s02's approval covers s04
        code, text = self.cli("run", "--live", "--only", "s04", "--approve-usd", "2.5", shotlist=path)
        self.assertEqual(code, 0, text)
        create = [c for c in self.svc.calls if c[0] == "POST" and "image-to-video" in c[1]][-1][3]
        self.assertEqual(create["settings"]["audio"], "native")
        self.assertIn(VOICE_RULE, create["contents"][0]["text"])

    def test_fake_outputs_never_count_for_a_live_run(self):
        code, text = self.cli("run", "--fake")
        self.assertEqual(code, 0, text)
        self.assertTrue((self.out / "test-video-fake" / "clips" / "s01.mp4").is_file(),
                        "fake runs need no still approval")
        self.assertFalse((self.out / "test-video").exists())
        code, text = self.cli("estimate")
        self.assertIn(f"Whole video: ${STILLS_USD + CLIPS_USD:.2f}", text)

    def test_budget_stops_before_going_over(self):
        self.make_and_approve_stills()
        sl = load_shotlist(self.shotlist, TEST_CATALOG)
        folder = VideoFolder(self.out, sl.video_id, MODE_LIVE, Redactor())
        plan = build_plan(sl, TEST_CATALOG, folder)
        nb = NanoBanana(self.svc, TEST_CATALOG.gemini_base_url, lambda: TEST_GEMINI, sleep=self.clock.sleep)
        kl = Kling(self.svc, TEST_CATALOG.kling_base_url, lambda: TEST_KLING)
        runner = Runner(sl, TEST_CATALOG, folder, plan, nb, kl, approved_usd=1.50, say=lambda m: None,
                        clock=self.clock, sleep=self.clock.sleep, poll_seconds=1)
        outcome = runner.run()
        self.assertTrue(outcome.stopped_for_budget)
        self.assertLessEqual(outcome.spent_usd, 1.50)
        self.assertEqual(self.posts("image-to-video"), 1, "the second clip would pass the approval")

    def test_missing_frame_blocks_only_what_needs_it(self):
        raw = raw_shotlist()
        raw["references"]["frame"] = {"file": "frame-1.png"}
        raw["shots"][2]["still"] = {"edit": "frame", "prompt": "Add snow."}
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("estimate", shotlist=path)
        self.assertIn("Waiting for file: frame-1.png", text)
        self.assertIn(WAIT_FILE, text)
        self.assertIn("= $0.44", text, "the edit of the missing frame is still priced")
        code, text = self.cli("run", "--live", "--approve-usd", "0.44", shotlist=path)
        self.assertEqual(code, 1)
        self.assertIn("frame-1.png is not in", text)
        self.assertIn("s03 still: skipped", text)
        self.assertTrue((self.out / "test-video" / "stills" / "s02.png").is_file())

    def test_refused_still_skips_what_builds_on_it(self):
        raw = raw_shotlist()
        raw["shots"][0]["still"]["prompt"] = "[[fake-block]] the hero"
        path = write_shotlist(self.tmp, raw)
        code, text = self.cli("run", "--live", "--approve-usd", "5", shotlist=path)
        self.assertEqual(code, 1)
        self.assertIn("IMAGE_SAFETY", text)
        self.assertIn("s02 still: skipped", text)
        self.assertTrue((self.out / "test-video" / "stills" / "s03.png").is_file())

    def test_unbilled_still_failures_are_booked_back(self):
        self.svc.gemini_errors = [HttpError(503, {"error": {"status": "UNAVAILABLE", "message": "busy"}})] * 3
        code, text = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}")
        self.assertEqual(code, 1, text)
        self.assertIn("hero failed: HTTP 503", text)
        rows = [(r["id"], r["step"], r["usd"]) for r in self.ledger()]
        self.assertIn(("hero", "still refund", -0.1), rows)
        self.assertIn("estimated spend $0.10", text, "only s03 was billed (s01 and s02 build on the hero)")

        raw = raw_shotlist()
        raw["shots"][2]["still"]["prompt"] = "[[fake-prompt-block]] night"
        code, text = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}",
                              shotlist=write_shotlist(self.tmp, raw))
        self.assertIn("PROHIBITED_CONTENT", text)
        self.assertIn(("s03", "still refund", -0.1), [(r["id"], r["step"], r["usd"]) for r in self.ledger()])

    def test_a_still_blocked_after_generation_stays_booked(self):
        raw = raw_shotlist()
        raw["shots"][2]["still"]["prompt"] = "[[fake-block]] night"
        code, text = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}",
                              shotlist=write_shotlist(self.tmp, raw))
        self.assertIn("IMAGE_SAFETY", text)
        self.assertFalse([r for r in self.ledger() if r["usd"] < 0], "the input is billed, so nothing is booked back")

    def test_failed_kling_task_is_reported_and_booked_back(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["prompt"] = "[[fake-fail]] push in"
        path = write_shotlist(self.tmp, raw)
        self.shotlist = path
        self.make_and_approve_stills()
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 1)
        self.assertIn("Kling task failed", text)
        self.assertFalse((self.out / "test-video" / "clips" / "s01.task.json").exists())
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + 3.00, msg="the failed clip is booked back")

    def test_booking_back_a_task_an_earlier_run_paid_keeps_this_runs_spend_at_zero(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["prompt"] = "[[fake-fail]] push in"
        self.shotlist = write_shotlist(self.tmp, raw)
        self.make_and_approve_stills()
        self.svc.polls_until_done = 10_000
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}", "--wait-minutes", "1")
        self.assertIn("still running at Kling", text)
        self.svc.polls_until_done = 0
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertIn("Kling task failed", text)
        self.assertIn("estimated spend $0.00", text)
        manifest = json.loads((self.out / "test-video" / "manifest.json").read_text())
        self.assertEqual(manifest["last_run"]["estimated_usd"], 0.0)
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + 3.00, msg="the ledger still books it back")

    def test_busy_kling_is_retried_without_charge(self):
        self.make_and_approve_stills()
        self.svc.busy_creates = 2
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 0, text)
        self.assertIn("Kling is busy", text)
        self.assertEqual(text.count("Kling is busy"), 2)
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + CLIPS_USD)

    def test_kling_running_fewer_tasks_than_asked_makes_clips_wait_not_fail(self):
        self.make_and_approve_stills()
        self.svc.max_running = 1  # the account runs one task at a time; --kling-parallel is 3
        self.svc.polls_until_done = 20  # a clip takes 20 polls of 30 s, longer than all busy waits
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 0, text)
        self.assertNotIn("refused", text)
        self.assertIn("s02 starts when a running clip finishes", text)
        self.assertEqual(len(self.svc.tasks), 2)
        for shot in ("s01", "s02"):
            self.assertTrue((self.out / "test-video" / "clips" / f"{shot}.mp4").is_file(), shot)
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + CLIPS_USD)

    def test_lost_create_answer_is_recovered_not_paid_twice(self):
        self.make_and_approve_stills()
        self.svc.lose_create_answers = 1
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 0, text)
        self.assertIn("the answer was lost", text)
        self.assertEqual(self.posts("image-to-video"), 2)
        self.assertEqual(len(self.svc.tasks), 2)

    def test_unknown_create_outcome_keeps_the_charge_and_the_next_run_looks_it_up(self):
        self.make_and_approve_stills()
        self.svc.lose_create_answers = 1  # Kling makes s01, the answer is lost...
        self.svc.fail_lookups = 2  # ...and both lookups after it fail too
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 1, text)
        self.assertIn("could not tell whether Kling made s01", text)
        record = self.task_record("s01")
        self.assertEqual((record["status"], record["task_id"]), ("creating", ""))
        self.assertRegex(record["external_task_id"], r"^gv-[0-9a-f]{40}$")
        self.assertFalse([r for r in self.ledger() if r["id"] == "s01" and r["usd"] < 0], "the charge is kept")

        code, text = self.cli("estimate")
        self.assertIn("already paid for, to collect: 1", text)
        self.assertIn("no clear answer when these were created: s01", text)
        self.assertIn("= $0.00", text)
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts("image-to-video"), 2, "s01 is looked up, not created again")
        self.assertEqual(len(self.svc.tasks), 2)
        self.assertTrue((self.out / "test-video" / "clips" / "s01.mp4").is_file())
        self.assertIsNone(self.task_record("s01"))
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + CLIPS_USD)

    def test_a_run_stopped_mid_create_leaves_a_record_and_is_not_paid_twice(self):
        self.make_and_approve_stills()
        self.svc.after_create = [KeyboardInterrupt()]  # Ctrl-C after Kling made s01's task
        with self.assertRaises(KeyboardInterrupt):
            self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(self.task_record("s01")["status"], "creating")
        code, text = self.cli("run", "--live", "--approve-usd", "3")  # only s02 is still to make
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts("image-to-video"), 2)
        self.assertEqual(len(self.svc.tasks), 2, "one Kling task per clip")
        self.assertTrue((self.out / "test-video" / "clips" / "s01.mp4").is_file())

    def test_a_create_kling_confirms_it_never_made_is_booked_back(self):
        self.make_and_approve_stills()
        self.svc.before_create = [NetworkError("fake: connection refused")]
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 1, text)
        self.assertIn("Kling did not make s01", text)
        self.assertEqual(self.lookups(), len(genvideo_runner.LOOKUP_WAITS))
        self.assertIsNone(self.task_record("s01"))
        self.assertEqual([r["usd"] for r in self.ledger() if r["id"] == "s01" and r["step"].startswith("clip")],
                         [1.0, -1.0])
        code, text = self.cli("estimate")
        self.assertIn("= $1.00", text, "s01 is to be made again")

    def test_unclear_create_answers_are_looked_up_not_taken_as_refusals(self):
        unclear = {
            "gateway 504 page": HttpError(504, "<html><body>504 Gateway Time-out</body></html>"),
            "200 with no task id": {"code": 0, "message": "SUCCEED", "data": {}},
            "Kling 5000": HttpError(500, {"code": 5000, "message": "server internal error"}),
            "Kling 5002 (busy)": HttpError(504, {"code": 5002, "message": "server timeout"}),
        }
        for n, (name, answer) in enumerate(unclear.items()):
            with self.subTest(name):
                self.out = self.tmp / f"out-{n}"
                self.svc = FakeService(TEST_GEMINI, TEST_KLING, clock=self.clock)
                self.make_and_approve_stills()
                self.svc.after_create = [answer]  # Kling made s01's task, then answered this
                code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
                self.assertEqual(code, 0, text)
                self.assertIn("the answer was lost or unclear", text)
                self.assertEqual(self.posts("image-to-video"), 2, "no second create for s01")
                self.assertEqual(len(self.svc.tasks), 2)
                self.assertGreaterEqual(self.lookups(), 1)
                self.assertFalse([r for r in self.ledger() if r["usd"] < 0], "nothing booked back")

    def test_busy_5001_is_looked_up_then_retried_when_no_task_exists(self):
        self.make_and_approve_stills()
        self.svc.before_create = [HttpError(503, {"code": 5001, "message": "server busy"})]
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 0, text)
        self.assertIn("Kling is busy", text)
        self.assertEqual(self.lookups(), len(genvideo_runner.LOOKUP_WAITS), "looked up before trying again")
        self.assertEqual(self.posts("image-to-video"), 3)
        self.assertEqual(len(self.svc.tasks), 2)
        folder = VideoFolder(self.out, "test-video", MODE_LIVE, Redactor())
        self.assertAlmostEqual(folder.spent_usd(MODE_LIVE), STILLS_USD + CLIPS_USD)

    def test_an_explicit_refusal_is_booked_back_without_a_lookup(self):
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["prompt"] = "[[fake-reject]] push in"
        self.shotlist = write_shotlist(self.tmp, raw)
        self.make_and_approve_stills()
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}")
        self.assertEqual(code, 1, text)
        self.assertIn("Kling refused s01", text)
        self.assertEqual(self.lookups(), 0)
        self.assertIsNone(self.task_record("s01"))
        self.assertEqual([r["usd"] for r in self.ledger() if r["id"] == "s01" and r["step"].startswith("clip")],
                         [1.0, -1.0])

    def test_interrupted_kling_task_is_collected_not_paid_again(self):
        self.make_and_approve_stills()
        self.svc.polls_until_done = 10_000  # Kling "never" finishes during this run
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}", "--wait-minutes", "1")
        self.assertEqual(code, 1)
        task = self.out / "test-video" / "clips" / "s01.task.json"
        self.assertTrue(task.is_file())
        self.assertIn("still running at Kling", text)
        self.assertEqual(self.posts("image-to-video"), 2)

        self.svc.polls_until_done = 0
        code, text = self.cli("estimate")
        self.assertIn("already paid for, to collect: 2", text)
        self.assertIn("= $0.00", text)
        code, text = self.cli("run", "--live", "--approve-usd", "0")
        self.assertEqual(code, 0, text)
        self.assertEqual(self.posts("image-to-video"), 2, "no new Kling task was created")
        self.assertTrue((self.out / "test-video" / "clips" / "s01.mp4").is_file())
        self.assertFalse(task.exists())

    def _leave_both_clips_running_then_change_s01(self) -> Path:
        self.make_and_approve_stills()
        self.svc.polls_until_done = 10_000
        code, text = self.cli("run", "--live", "--approve-usd", f"{CLIPS_USD}", "--wait-minutes", "1")
        self.assertIn("still running at Kling", text)
        self.old_task = self.task_record("s01")["task_id"]
        raw = raw_shotlist()
        raw["shots"][0]["clip"]["prompt"] = "Slow push-in, heavier snow."
        return write_shotlist(self.tmp, raw, name="changed.json")

    def test_a_paid_task_for_an_earlier_version_is_kept_and_collected_into_old(self):
        changed = self._leave_both_clips_running_then_change_s01()
        code, text = self.cli("estimate", shotlist=changed)
        self.assertIn(f"Paid for, not collected, made from an earlier version of the clip: s01 (Kling task "
                      f"{self.old_task})", text)
        self.assertIn("= $1.00", text)
        self.svc.polls_until_done = 2
        code, text = self.cli("run", "--live", "--approve-usd", "1", shotlist=changed)
        self.assertEqual(code, 0, text)
        old = self.out / "test-video" / "old" / "clips"
        record = json.loads((old / "s01.v1.task.json").read_text())
        self.assertEqual((record["task_id"], record["status"]), (self.old_task, "collected"))
        self.assertTrue((old / "s01.v1.mp4").is_file(), "the earlier paid clip is saved in old/")
        self.assertEqual(json.loads((old / "s01.v1.json").read_text())["task_id"], self.old_task)
        note = json.loads((self.out / "test-video" / "clips" / "s01.json").read_text())
        self.assertNotEqual(note["task_id"], self.old_task, "the shot's clip comes from the new task")
        self.assertEqual(note["prompt"], "Slow push-in, heavier snow. Avoid: blur.")
        self.assertEqual(self.posts("image-to-video"), 3)

    def test_an_earlier_version_still_running_keeps_its_record(self):
        changed = self._leave_both_clips_running_then_change_s01()
        code, text = self.cli("run", "--live", "--approve-usd", "1", "--wait-minutes", "1", shotlist=changed)
        self.assertIn(f"an earlier version of s01 (task {self.old_task}, already paid) was still at Kling", text)
        record = json.loads((self.out / "test-video" / "old" / "clips" / "s01.v1.task.json").read_text())
        self.assertEqual((record["task_id"], record["status"]), (self.old_task, "created"))
        self.assertNotEqual(self.task_record("s01")["task_id"], self.old_task, "the new task has its own record")
        code, text = self.cli("estimate", shotlist=changed)
        self.assertIn(f"Earlier paid Kling tasks kept in old/clips/, never collected: s01 (task {self.old_task})",
                      text)

    def test_keys_never_reach_the_screen_or_any_file(self):
        raw = raw_shotlist()
        raw["shots"][2]["still"]["prompt"] = "[[fake-echo-key]] night"
        raw["shots"][0]["clip"]["prompt"] = "[[fake-echo-key]] push in"
        self.shotlist = write_shotlist(self.tmp, raw)
        code, text1 = self.cli("run", "--live", "--approve-usd", f"{STILLS_USD}")
        self.cli("approve", "--stills", "s01,s02", "--by", "test")
        code, text2 = self.cli("run", "--live", "--approve-usd", "5")
        self.assertEqual(code, 1)
        self.assertIn("echo", text1 + text2, "the echoing errors were printed (masked)")
        blobs = [text1, text2]
        for f in self.out.rglob("*"):
            if f.is_file() and f.suffix in (".json", ".jsonl", ".log"):
                blobs.append(f.read_text(encoding="utf-8"))
        for blob in blobs:
            self.assertNotIn(TEST_GEMINI, blob)
            self.assertNotIn(TEST_KLING, blob)

    def test_only_pulls_in_needed_stills(self):
        code, text = self.cli("estimate", "--only", "s02", "--fake")
        self.assertEqual(code, 0)
        ids = {line.split()[0] for line in text.splitlines() if line.startswith("  ") and len(line.split()) > 2}
        self.assertTrue({"hero", "s01", "s02", "s03"} <= ids, ids)  # s03 is s02's end frame
        self.assertNotIn("logo", ids)
        self.assertIn("= $3.43", text)  # 4 stills (0.43) + the s02 clip (3.00), no s01 clip
        code, text = self.cli("estimate", "--stills-only")
        self.assertIn(f"= ${STILLS_USD:.2f}", text)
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

    def test_approve_refuses_fake_or_missing_stills(self):
        self.cli("run", "--fake")
        code, text = self.cli("approve", "--stills", "s01", "--by", "test")
        self.assertEqual(code, 1)
        self.assertIn("no live still to approve", text)

    def test_fake_cli_run_without_injected_fakes(self):
        buf = io.StringIO()
        code = genvideo.main(["run", str(self.shotlist), "--fake", "--out", str(self.out)], stdout=buf,
                             catalog=TEST_CATALOG)
        self.assertEqual(code, 0, buf.getvalue())
        self.assertIn("This fake run costs $0", buf.getvalue())
        manifest = json.loads((self.out / "test-video-fake" / "manifest.json").read_text())
        self.assertTrue(manifest["fake"])
        self.assertIsNone(manifest["shots"][0]["still_approved"])


class ScriptTests(unittest.TestCase):
    def test_help_runs(self):
        proc = subprocess.run([sys.executable, str(REPO_ROOT / "scripts" / "genvideo.py"), "--help"],
                              capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("estimate", proc.stdout)


if __name__ == "__main__":
    unittest.main()
