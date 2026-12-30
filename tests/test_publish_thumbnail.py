#!/usr/bin/env python3
from __future__ import annotations

import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = REPO_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import publish_thumbnail as pt  # noqa: E402


def write_png(path: Path, width: int = 1080, height: int = 1920) -> None:
    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(
            ">I", zlib.crc32(kind + data) & 0xFFFFFFFF
        )

    header = struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0)
    pixels = zlib.compress((b"\x00" * (width + 1)) * height)
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", pixels)
        + chunk(b"IEND", b"")
    )


class PublishThumbnailTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.build = Path(self.tmp.name)

    def cli(self, *args: str, channel: str = "multiverse-what-ifs", fmt: str | None = "short"):
        cmd = [
            sys.executable, str(SCRIPTS / "preflight_check.py"),
            "--channel", channel, "--publish-dir", str(self.build),
        ]
        if fmt:
            cmd += ["--format", fmt]
        cmd += list(args)
        return subprocess.run(cmd, capture_output=True, text=True, cwd=REPO_ROOT)

    def brief(self, text: str) -> Path:
        path = self.build / "upload_brief.md"
        path.write_text(text, encoding="utf-8")
        return path

    def result(self, channel: str = "multiverse-what-ifs", fmt: str = "short"):
        return pt.check_publish(channel, self.build, fmt)

    def report(self, **changes) -> Path:
        data = {
            "channel": "multiverse-what-ifs",
            "format": "short",
            "video_url": "https://youtube.com/shorts/example",
            "thumbnail": str(self.build / "thumbnail.png"),
            "thumbnail_status": "verified",
            "studio_details_verified": True,
            "thumbnail_evidence": "Studio Details shows the custom thumbnail.",
            "thumbnail_checked_at": "2026-12-30T16:00:00-05:00",
        }
        data.update(changes)
        path = self.build / "publish_report.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    def test_missing_thumbnail_fails_for_every_capability(self):
        (self.build / "sync_qa_sheet.png").write_bytes(b"not a thumbnail")
        for channel in ("multiverse-what-ifs", "comic-panel-recaps", "mythic-sanctums"):
            with self.subTest(channel=channel):
                run = self.cli(channel=channel)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn("No thumbnail file", run.stdout)

    def test_valid_short_prints_upload_instructions(self):
        write_png(self.build / "thumbnail.png")
        run = self.cli()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn(str((self.build / "thumbnail.png").resolve()), run.stdout)
        self.assertIn("Upload thumbnail:", run.stdout)

    def test_long_form_dimensions(self):
        write_png(self.build / "thumbnail.png", 1280, 720)
        self.assertEqual(self.cli(fmt="long-form").returncode, 0)
        self.assertEqual(self.cli(fmt="short").returncode, 1)
        self.assertTrue(pt.dimensions_ok((1920, 1080), "long-form"))
        self.assertFalse(pt.dimensions_ok((640, 360), "long-form"))
        self.assertFalse(pt.dimensions_ok((1920, 1200), "long-form"))
        write_png(self.build / "thumbnail.png", 540, 960)
        self.assertEqual(self.cli(fmt="short").returncode, 1)

    def test_invalid_and_empty_images_fail(self):
        path = self.build / "thumbnail.png"
        for content in (b"", b"not an image"):
            path.write_bytes(content)
            self.assertEqual(self.cli().returncode, 1)
        write_png(path)
        path.write_bytes(path.read_bytes()[:-12])
        self.assertEqual(self.cli().returncode, 1)

    def test_jpeg_thumbnail(self):
        import shutil
        if not shutil.which("ffmpeg"):
            self.skipTest("ffmpeg is required to create a JPEG fixture")
        subprocess.run(
            ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "lavfi",
             "-i", "color=c=red:s=1280x720", "-frames:v", "1",
             str(self.build / "thumbnail.jpg")],
            check=True,
        )
        run = self.cli(fmt="long-form")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_multiple_thumbnails_require_selection(self):
        write_png(self.build / "thumbnail_1080x1920.png")
        write_png(self.build / "thumbnail_1280x720.png", 1280, 720)
        self.assertEqual(self.cli().returncode, 0)
        write_png(self.build / "other_thumb.png")
        self.assertEqual(self.cli().returncode, 1)
        self.assertEqual(self.cli("--thumbnail", "other_thumb.png").returncode, 0)

    def test_thumbnail_outside_build_fails(self):
        build = self.build / "build"
        build.mkdir()
        write_png(self.build / "outside.png")
        (build / "thumbnail.png").symlink_to(self.build / "outside.png")
        with self.assertRaises(pt.ThumbnailError):
            pt.check_thumbnail(build, "short")
        with self.assertRaises(pt.ThumbnailError):
            pt.check_thumbnail(build, "short", "../outside.png")

    def test_upload_brief(self):
        write_png(self.build / "thumbnail.png")
        good = self.brief("\n".join(pt.brief_lines(self.result())))
        run = self.cli("--upload-brief", str(good))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        for text in (
            "Upload the video.",
            "Thumbnail: thumbnail.png",
            "Thumbnail: thumbnail.png\nUpload thumbnail, but no custom thumbnail.",
            "Do not upload thumbnail.png thumbnail.",
        ):
            with self.subTest(text=text):
                path = self.brief(text)
                self.assertEqual(self.cli("--upload-brief", str(path)).returncode, 1)

        unknown = self.brief("No thumbnail.")
        self.assertEqual(
            self.cli("--upload-brief", str(unknown), channel="mythic-sanctums").returncode, 1
        )
        unsupported = pt.check_publish("comics-lane-truth", self.build, "short")
        path = self.brief("\n".join(pt.brief_lines(unsupported)))
        run = self.cli("--upload-brief", str(path), channel="comics-lane-truth")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_publish_report_requires_studio_verification(self):
        write_png(self.build / "thumbnail.png")
        run = self.cli("--publish-report", str(self.report()))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        for changes in (
            {"studio_details_verified": False},
            {"thumbnail_status": "pending"},
            {"thumbnail_evidence": ""},
            {"channel": "nuvo-cuts"},
        ):
            with self.subTest(changes=changes):
                run = self.cli("--publish-report", str(self.report(**changes)))
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        path = self.report(
            channel="nuvo-cuts", thumbnail_status="unsupported",
            studio_details_verified=False, thumbnail_evidence="Channel is not phone-verified.",
        )
        run = self.cli("--publish-report", str(path), channel="nuvo-cuts")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_manifest_infers_format_and_declared_thumbnail(self):
        data = json.loads((REPO_ROOT / "tests/fixtures/valid/multiverse-what-ifs.json").read_text())
        manifest = self.build / "episode_manifest.json"
        manifest.write_text(json.dumps(data))
        write_png(self.build / "thumbnail.png")
        run = self.cli("--manifest", str(manifest), fmt=None)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertEqual(self.cli("--manifest", str(manifest), fmt="long-form").returncode, 1)
        data["thumbnail"]["path"] = "approved.png"
        manifest.write_text(json.dumps(data))
        run = self.cli("--manifest", str(manifest), fmt=None)
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        write_png(self.build / "approved.png")
        run = self.cli("--manifest", str(manifest), fmt=None)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_every_channel_has_capability_and_checklist_link(self):
        capabilities = pt.load_capabilities()
        for folder in sorted((REPO_ROOT / "channels").iterdir()):
            if not folder.is_dir() or folder.name.startswith("_"):
                continue
            with self.subTest(channel=folder.name):
                self.assertIn(folder.name, capabilities)
                runbook = folder / "RUNBOOK.md"
                if runbook.exists():
                    self.assertIn("PUBLISH_CHECKLIST.md", runbook.read_text())
        self.assertIn("docs/PUBLISH_CHECKLIST.md", (REPO_ROOT / "README.md").read_text())
        startup = REPO_ROOT / "START_HERE.md"
        if startup.exists():
            self.assertIn("docs/PUBLISH_CHECKLIST.md", startup.read_text())

    def test_shippable_gate_blocks_missing_thumbnail_and_removes_stale_status(self):
        status = self.build / "shippable.json"
        status.write_text('{"shippable": true}')
        run = subprocess.run(
            [sys.executable, str(SCRIPTS / "shippable_gate.py"),
             "--build-dir", str(self.build), "--format", "short", "--write-status"],
            capture_output=True, text=True, cwd=REPO_ROOT,
        )
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn("THUMBNAIL CHECK FAILED", run.stdout)
        self.assertFalse(status.exists())


    def test_relative_build_dirs_find_thumbnails(self):
        import contextlib
        import io
        import os
        from unittest import mock

        import shippable_gate

        previous = os.getcwd()
        self.addCleanup(os.chdir, previous)
        os.chdir(self.build)
        build = Path("whatif_spider")
        build.mkdir()
        write_png(build / "thumbnail.png")

        for folder in ("whatif_spider", "./whatif_spider"):
            with self.subTest(folder=folder):
                run = subprocess.run(
                    [sys.executable, str(SCRIPTS / "preflight_check.py"),
                     "--channel", "multiverse-what-ifs", "--publish-dir", folder,
                     "--format", "short"],
                    cwd=os.getcwd(), capture_output=True, text=True,
                )
                self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
                self.assertIn(str((build / "thumbnail.png").resolve()), run.stdout)

                with mock.patch.object(shippable_gate.beat_sync, "validate_build", return_value=[]):
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        code = shippable_gate.main([
                            "--build-dir", folder, "--format", "short", "--write-status"
                        ])
                self.assertEqual(code, 0, out.getvalue())
                self.assertIn("SHIPPABLE PASS", out.getvalue())

                gate = subprocess.run(
                    [sys.executable, str(SCRIPTS / "shippable_gate.py"),
                     "--build-dir", folder, "--format", "short"],
                    cwd=os.getcwd(), capture_output=True, text=True,
                )
                self.assertNotIn("THUMBNAIL CHECK FAILED", gate.stdout + gate.stderr)

        write_png(self.build / "outside.png")
        (build / "thumbnail.png").unlink()
        (build / "thumbnail.png").symlink_to(self.build / "outside.png")
        with self.assertRaises(pt.ThumbnailError):
            pt.check_thumbnail(Path("whatif_spider"), "short")

    def test_thumbnail_file_size_limit(self):
        path = self.build / "thumbnail.png"
        write_png(path)
        self.assertEqual(pt.MAX_THUMBNAIL_BYTES, 50 * 1024 * 1024)
        with path.open("r+b") as stream:
            stream.truncate(pt.MAX_THUMBNAIL_BYTES)
        self.assertEqual(pt.check_thumbnail(self.build, "short")["path"], str(path.resolve()))
        with path.open("r+b") as stream:
            stream.truncate(pt.MAX_THUMBNAIL_BYTES + 1)
        for args in ((), ("--thumbnail", "thumbnail.png")):
            with self.subTest(args=args):
                run = self.cli(*args)
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
                self.assertIn("50 MB", run.stdout)

    def test_upload_brief_rejects_optional_thumbnail(self):
        write_png(self.build / "thumbnail.png")
        phrases = (
            "The thumbnail is optional.",
            "Optional thumbnail.",
            "Thumbnail: optional.",
            "Thumbnail (optional).",
            "Uploading the thumbnail is not required.",
            "Optionally upload the thumbnail.",
            "Upload the thumbnail if you want.",
            "The thumbnail can be skipped.",
        )
        for phrase in phrases:
            for include_instruction in (False, True):
                with self.subTest(phrase=phrase, include_instruction=include_instruction):
                    text = "Thumbnail: thumbnail.png" + chr(10) + phrase
                    if include_instruction:
                        text += chr(10) + "Upload thumbnail: Upload the file above."
                    run = self.cli("--upload-brief", str(self.brief(text)))
                    self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        good = "Upload the thumbnail: thumbnail.png" + chr(10) + "The thumbnail is not optional."
        run = self.cli("--upload-brief", str(self.brief(good)))
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_publish_report_validates_url_and_timestamp(self):
        write_png(self.build / "thumbnail.png")
        for changes in (
            {"video_url": "not a url"},
            {"video_url": "youtube.com/shorts/example"},
            {"video_url": "ftp://youtube.com/shorts/example"},
            {"video_url": "https://"},
            {"video_url": "https://[invalid"},
            {"thumbnail_checked_at": "yesterday"},
            {"thumbnail_checked_at": "2026-12-30"},
            {"thumbnail_checked_at": "2026-02-30T16:00:00-05:00"},
            {"thumbnail_checked_at": "2026-12-30T25:00:00Z"},
        ):
            with self.subTest(changes=changes):
                run = self.cli("--publish-report", str(self.report(**changes)))
                self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        for timestamp in ("2026-12-30T16:00:00-05:00", "2026-12-30T21:00:00Z"):
            run = self.cli("--publish-report", str(self.report(thumbnail_checked_at=timestamp)))
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_documented_verification_for_stillwater_and_crossover(self):
        self.assertEqual(pt.capability("stillwater-after-dark", "long-form"), "Yes")
        self.assertEqual(pt.capability("stillwater-after-dark", "short"), "check in Studio")
        self.assertEqual(pt.capability("crossover-clash", "long-form"), "No")
        self.assertEqual(pt.capability("crossover-clash", "short"), "No")


if __name__ == "__main__":
    unittest.main()
