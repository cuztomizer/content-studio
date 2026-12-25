#!/usr/bin/env python3
"""Unit tests for RULES.md, scripts/pre_publish_check.py, and the privacy guardrail."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "pre_publish_check.py"
RULES = REPO_ROOT / "RULES.md"
README = REPO_ROOT / "README.md"
PIPELINES = REPO_ROOT / "pipelines" / "README.md"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_privacy  # noqa: E402
import pre_publish_check  # noqa: E402


def dub_ok(**overrides):
    payload = {
        "is_dub": True,
        "source_audio_stripped": True,
        "tts_no_overlap_verified": True,
        "asr_cold_open_verified": True,
    }
    payload.update(overrides)
    return payload


def valid_short(**overrides):
    manifest = {
        "channel": "multiverse-what-ifs",
        "format": "short",
        "title": "Doom Wins the Rematch",
        "description": "Doom stays standing.\n\n#DoctorDoom #MarvelWhatIf #MCU",
        "is_short": True,
        "is_multipart": False,
        "voice": "en-US-BrianMultilingualNeural",
        "audio_qa_passed": True,
        "preview_includes_opening_20s": True,
        "visual_sync_verified": True,
        "owner_approved": True,
        "last_short_hours_ago": 10,
        "shorts_posted_today": 0,
        "phone_verified": True,
        "custom_thumbnail": True,
        "thumbnail_top_margin_pct": 20,
        "thumbnail_bottom_margin_pct": 20,
        "background_music_audible": True,
        "post_hoc_lip_sync": False,
    }
    manifest.update(overrides)
    return manifest


def valid_long_form(**overrides):
    manifest = valid_short(
        format="long_form",
        title="Doctor Doom Origin Part 1",
        is_short=False,
        is_multipart=True,
        part_number=1,
        thumbnail_text="DOOM ORIGIN PART 1",
        preview_includes_opening_20s=True,
    )
    # Long-form titles still need PART N when multipart; keep <= 40 chars.
    manifest["title"] = "Doom Origin PART 1"
    manifest.update(overrides)
    return manifest


def run_cli(manifest_path: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--manifest", str(manifest_path), *extra],
        capture_output=True,
        text=True,
        check=False,
    )


def write_manifest(directory: Path, name: str, payload: dict, *, yaml: bool = False) -> Path:
    path = directory / name
    if yaml:
        lines = []
        for key, value in payload.items():
            if isinstance(value, bool):
                rendered = "true" if value else "false"
            elif isinstance(value, str) and ("\n" in value or ":" in value or value.startswith("#")):
                rendered = json.dumps(value)
            else:
                rendered = str(value)
            lines.append(f"{key}: {rendered}")
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    else:
        path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


class CanonicalDocsTests(unittest.TestCase):
    def test_rules_md_exists_and_is_linked_from_readme(self):
        self.assertTrue(RULES.is_file(), "RULES.md must exist at the repo root")
        readme = README.read_text(encoding="utf-8")
        self.assertIn("RULES.md", readme)
        self.assertIn("scripts/pre_publish_check.py", readme)
        pipelines = PIPELINES.read_text(encoding="utf-8")
        self.assertIn("RULES.md", pipelines)
        self.assertIn("pre_publish_check.py", pipelines)
        self.assertIn("--stage pre-approval", readme)
        self.assertIn("--stage pre-publish", readme)
        self.assertIn("--stage pre-approval", pipelines)
        self.assertIn("--stage pre-publish", pipelines)
        self.assertNotIn("squash-merge automatically", RULES.read_text(encoding="utf-8"))
        self.assertNotIn("this file wins", RULES.read_text(encoding="utf-8"))

    def test_rules_md_codifies_standing_gates(self):
        text = RULES.read_text(encoding="utf-8")
        for phrase in (
            "Explicit owner OK",
            "Never auto-publish",
            "Paid generation credits",
            "Locked [`personas/`](personas/README.md) invariants remain authoritative",
            "Checks-and-balances matrix",
            "scripts/audio_qa.py",
            "beat[i].end <= beat[i+1].start",
            "0:00–0:20",
            "0.15s",
            "1-to-1 visual-to-narration sync",
            "No post-hoc lip sync",
            "Max **2 Shorts/day**",
            "7:00 AM ET",
            "5:00 PM ET",
            "<= 40",
            "DOOMSDAY SPOILER ALERT",
            "Related Video",
            "Comedy Skit",
            "Deadpan Loop",
            "VS Battle",
            "Comic Breakdown",
            "Clip + Comic",
            "Sleep Ambience",
            "@MultiverseWhatIfs",
            "es-CU-ManuelNeural",
            "@comicslanetruth",
            "0 full pages",
            "One cropped panel at a time",
            "@StillWaterAfterDark",
            "4–5 Mbps",
            "private / studio-only storage",
            "--stage pre-approval",
            "--stage pre-publish",
            "House of M",
            "Triumph and Torment",
        ):
            self.assertIn(phrase, text)


class PrivacyGuardrailTests(unittest.TestCase):
    def test_tracked_repo_files_contain_no_private_material(self):
        findings = check_privacy.scan_paths(REPO_ROOT, check_privacy.git_tracked_files(REPO_ROOT))
        self.assertEqual(
            findings,
            [],
            "privacy guardrail failed:\n"
            + "\n".join(finding.render() for finding in findings),
        )

    def test_rules_and_gate_files_are_clean(self):
        findings = check_privacy.scan_paths(
            REPO_ROOT,
            [
                "RULES.md",
                "scripts/pre_publish_check.py",
                "tests/test_studio_rules.py",
            ],
        )
        self.assertEqual(findings, [])


class PrePublishCheckTests(unittest.TestCase):
    def assert_fails_with(self, manifest: dict, needle: str, stage: str = "pre-publish"):
        errors = pre_publish_check.run_checks(manifest, stage=stage)
        self.assertTrue(errors, f"expected a failure containing {needle!r}")
        joined = "\n".join(errors)
        self.assertIn(needle, joined)

    def test_valid_short_passes(self):
        self.assertEqual(pre_publish_check.run_checks(valid_short()), [])

    def test_valid_long_form_multipart_passes(self):
        self.assertEqual(pre_publish_check.run_checks(valid_long_form()), [])

    def test_cli_pass_and_fail_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            good = write_manifest(tmp_path, "good.json", valid_short())
            bad = write_manifest(tmp_path, "bad.json", valid_short(owner_approved=False))
            good_yaml = write_manifest(tmp_path, "good.yaml", valid_short(), yaml=True)
            passed = run_cli(good)
            failed = run_cli(bad)
            yaml_passed = run_cli(good_yaml)
            self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
            self.assertIn("PRE-PUBLISH PASS", passed.stdout)
            self.assertEqual(failed.returncode, 1, failed.stdout + failed.stderr)
            self.assertIn("owner_approved", failed.stdout)
            self.assertEqual(yaml_passed.returncode, 0, yaml_passed.stdout + yaml_passed.stderr)

    def test_title_over_40_chars_fails(self):
        self.assert_fails_with(
            valid_short(title="This title is definitely longer than forty chars"),
            "title is too long",
        )

    def test_hashtag_in_title_fails(self):
        self.assert_fails_with(valid_short(title="Doom Wins #Shorts"), "hashtags")

    def test_too_few_description_hashtags_fails(self):
        self.assert_fails_with(
            valid_short(description="Doom stays standing.\n\n#DoctorDoom #MCU"),
            "3 to 5",
        )

    def test_too_many_description_hashtags_fails(self):
        self.assert_fails_with(
            valid_short(
                description="Doom stays standing.\n\n#A1 #B2 #C3 #D4 #E5 #F6"
            ),
            "3 to 5",
        )

    def test_hashtags_must_sit_at_bottom(self):
        self.assert_fails_with(
            valid_short(
                description="#DoctorDoom #MarvelWhatIf #MCU\n\nDoom stays standing."
            ),
            "bottom of the description",
        )

    def test_banned_voice_fails(self):
        self.assert_fails_with(
            valid_short(
                channel="multiverso-que-pasaria-si",
                voice="es-CU-ManuelNeural",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(),
            ),
            "es-CU-ManuelNeural",
        )

    def test_spain_voice_fails_on_multiverso(self):
        self.assert_fails_with(
            valid_short(
                channel="multiverso-que-pasaria-si",
                voice="es-ES-AlvaroNeural",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(),
            ),
            "Latin American Spanish",
        )

    def test_latam_voice_passes_on_multiverso(self):
        errors = pre_publish_check.run_checks(
            valid_short(
                channel="multiverso-que-pasaria-si",
                voice="es-MX-JorgeNeural",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(),
            )
        )
        self.assertEqual(errors, [])

    def test_subscribe_cta_fails_on_mwi(self):
        self.assert_fails_with(
            valid_short(closer="Subscribe for the next What If."),
            "Subscribe CTA",
        )

    def test_subscribe_cta_fails_on_multiverso_and_clt(self):
        self.assert_fails_with(
            valid_short(
                channel="@MultiversoQuePasariaSi",
                voice="es-US-AlonsoNeural",
                closer="Suscríbete ahora.",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(),
            ),
            "Subscribe CTA",
        )
        self.assert_fails_with(
            valid_short(
                channel="comicslanetruth",
                voice="en-US-BrianMultilingualNeural",
                closer="Like and subscribe.",
            ),
            "Subscribe CTA",
        )

    def test_audio_qa_false_fails(self):
        self.assert_fails_with(valid_short(audio_qa_passed=False), "audio_qa_passed")

    def test_long_form_missing_opening_preview_fails(self):
        self.assert_fails_with(
            valid_long_form(preview_includes_opening_20s=False),
            "0:00-0:20",
        )

    def test_multipart_missing_part_n_fails(self):
        self.assert_fails_with(
            valid_short(
                is_multipart=True,
                part_number=2,
                title="Doom Origin Continues",
                thumbnail_text="DOOM ORIGIN",
            ),
            "PART 2",
        )

    def test_short_gap_under_8_hours_fails(self):
        self.assert_fails_with(valid_short(last_short_hours_ago=7.5), "8 hours")

    def test_owner_approved_false_fails(self):
        self.assert_fails_with(valid_short(owner_approved=False), "owner_approved")

    def test_visual_sync_false_fails(self):
        self.assert_fails_with(valid_short(visual_sync_verified=False), "visual_sync_verified")

    def test_max_two_shorts_per_day_fails(self):
        self.assert_fails_with(valid_short(shorts_posted_today=2), "max 2 Shorts/day")

    def test_custom_thumbnail_required_when_phone_verified(self):
        self.assert_fails_with(valid_short(custom_thumbnail=False), "custom thumbnails")

    def test_desktop_safe_margin_fails(self):
        self.assert_fails_with(
            valid_short(thumbnail_top_margin_pct=10, thumbnail_bottom_margin_pct=20),
            "18%",
        )

    def test_doomsday_spoiler_badge_required(self):
        self.assert_fails_with(
            valid_short(is_doomsday_spoiler=True, thumbnail_text="DOOM RETURNS"),
            "DOOMSDAY SPOILER ALERT",
        )

    def test_doomsday_spoiler_badge_passes(self):
        errors = pre_publish_check.run_checks(
            valid_short(
                is_doomsday_spoiler=True,
                thumbnail_text="DOOMSDAY SPOILER ALERT",
            )
        )
        self.assertEqual(errors, [])

    def test_paired_short_related_video_required_when_verified(self):
        self.assert_fails_with(
            valid_short(paired_short=True, related_video_linked=False),
            "Related Video",
        )

    def test_paid_credits_require_approval(self):
        self.assert_fails_with(
            valid_short(paid_generation=True, paid_credits_approved=False),
            "paid generation credits",
        )

    def test_delete_live_video_requires_explicit_order(self):
        self.assert_fails_with(
            valid_short(delete_live_video=True, explicit_delete_order=False),
            "explicit owner order",
        )

    def test_post_hoc_lip_sync_fails(self):
        self.assert_fails_with(valid_short(post_hoc_lip_sync=True), "post-hoc lip sync")

    def test_dub_source_audio_must_be_stripped(self):
        self.assert_fails_with(
            valid_short(
                channel="multiverso-que-pasaria-si",
                voice="es-MX-JorgeNeural",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(source_audio_stripped=False),
            ),
            "source_audio_stripped",
        )

    def test_overlapping_tts_fails(self):
        self.assert_fails_with(
            valid_short(**dub_ok(overlapping_tts=True, tts_no_overlap_verified=False)),
            "tts_no_overlap_verified",
        )

    def test_duration_mismatch_fails(self):
        self.assert_fails_with(
            valid_short(**dub_ok(duration_delta_seconds=0.2)),
            "0.15s",
        )

    def test_music_too_low_fails(self):
        self.assert_fails_with(
            valid_short(background_music_audible=False),
            "audibly under voices",
        )

    def test_comics_lane_generated_art_fails(self):
        self.assert_fails_with(
            valid_short(
                channel="comic-panel-recaps",
                voice="en-US-BrianMultilingualNeural",
                ai_generated_comic_art=True,
            ),
            "real Marvel Comics panels",
        )

    def test_comics_lane_speedup_fails(self):
        self.assert_fails_with(
            valid_short(
                channel="comic-panel-recaps",
                voice="en-US-BrianMultilingualNeural",
                speedup_pct=45,
            ),
            "+45%",
        )

    def test_comics_lane_requires_brian(self):
        self.assert_fails_with(
            valid_short(channel="comic-panel-recaps", voice="en-US-GuyNeural"),
            "Brian",
        )

    def test_clip_comic_rejects_separate_doom_voice(self):
        self.assert_fails_with(
            valid_short(
                format="Clip + Comic",
                voices=[
                    "en-US-BrianMultilingualNeural",
                    "en-US-ChristopherNeural",
                ],
                separate_doom_voice=True,
            ),
            "single clean narrator",
        )

    def test_stillwater_encode_spec(self):
        errors = pre_publish_check.run_checks(
            valid_long_form(
                channel="stillwater-after-dark",
                title="Rain on Cedar Lake",
                description="Night rain and cedar.\n\n#SleepAmbience #RainSounds #Nature",
                is_multipart=False,
                voice="",
                duration_hours=3,
                resolution="1920x1080",
                fps=30,
                video_bitrate_mbps=4.5,
                paired_short=True,
                thumbnail_text="",
            )
        )
        self.assertEqual(errors, [])
        self.assert_fails_with(
            valid_long_form(
                channel="stillwater-after-dark",
                title="Rain on Cedar Lake",
                description="Night rain and cedar.\n\n#SleepAmbience #RainSounds #Nature",
                is_multipart=False,
                duration_hours=9,
                resolution="1920x1080",
                fps=30,
                video_bitrate_mbps=4.5,
                paired_short=True,
            ),
            "3-8 hour",
        )

    def test_missing_manifest_exits_2(self):
        result = run_cli(Path("/tmp/does-not-exist-studio-rules.json"))
        self.assertEqual(result.returncode, 2)

    def test_directory_manifest_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_cli(Path(tmp))
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
            self.assertIn("directory", result.stderr.lower())
            self.assertNotIn("Traceback", result.stderr)

    def test_pre_approval_does_not_require_owner_ok(self):
        manifest = valid_short(owner_approved=False)
        self.assertEqual(pre_publish_check.run_checks(manifest, stage="pre-approval"), [])
        self.assert_fails_with(manifest, "owner_approved", stage="pre-publish")

    def test_cli_pre_approval_and_pre_publish_stages(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_manifest(Path(tmp), "pending.json", valid_short(owner_approved=False))
            pre_approval = run_cli(path, "--stage", "pre-approval")
            pre_publish = run_cli(path, "--stage", "pre-publish")
            self.assertEqual(pre_approval.returncode, 0, pre_approval.stdout + pre_approval.stderr)
            self.assertEqual(pre_publish.returncode, 1, pre_publish.stdout + pre_publish.stderr)

    def test_omitted_format_and_is_short_fails_closed(self):
        manifest = valid_short()
        manifest.pop("is_short")
        manifest.pop("format")
        self.assert_fails_with(manifest, "format")

    def test_omitted_shorts_posted_today_fails_closed(self):
        manifest = valid_short()
        manifest.pop("shorts_posted_today")
        self.assert_fails_with(manifest, "shorts_posted_today")

    def test_null_hours_allowed_only_for_first_short(self):
        self.assertEqual(
            pre_publish_check.run_checks(
                valid_short(shorts_posted_today=0, last_short_hours_ago=None)
            ),
            [],
        )
        self.assert_fails_with(
            valid_short(shorts_posted_today=1, last_short_hours_ago=None),
            "last_short_hours_ago",
        )

    def test_multiverso_english_voice_fails(self):
        self.assert_fails_with(
            valid_short(
                channel="multiverso-que-pasaria-si",
                voice="en-US-BrianMultilingualNeural",
                title="Doom gana otra vez",
                description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
                **dub_ok(),
            ),
            "Latin American Spanish",
        )

    def test_multiverso_omitted_voice_fails(self):
        manifest = valid_short(
            channel="multiverso-que-pasaria-si",
            title="Doom gana otra vez",
            description="Doom sigue en pie.\n\n#DoctorDoom #QuePasariaSi #Marvel",
            **dub_ok(),
        )
        manifest.pop("voice")
        self.assert_fails_with(manifest, "Latin American Spanish free voice")

    def test_dub_omitted_verification_fields_fail_closed(self):
        self.assert_fails_with(
            valid_short(is_dub=True, source_audio_stripped=True),
            "tts_no_overlap_verified",
        )
        self.assert_fails_with(
            valid_short(**dub_ok(asr_cold_open_verified=False)),
            "asr_cold_open_verified",
        )

    def test_two_line_doomsday_badge_passes(self):
        for badge in ("DOOMSDAY / SPOILER ALERT", "DOOMSDAY\nSPOILER ALERT", "doomsday spoiler alert"):
            errors = pre_publish_check.run_checks(
                valid_short(is_doomsday_spoiler=True, thumbnail_text=badge)
            )
            self.assertEqual(errors, [], badge)

    def test_spoiler_badge_true_without_text_fails(self):
        self.assert_fails_with(
            valid_short(spoiler_badge=True, thumbnail_text=""),
            "non-empty",
        )

    def test_subscribe_cta_fails_studio_wide(self):
        self.assert_fails_with(
            valid_short(
                channel="crossover-clash",
                closer="Subscribe to Crossover Clash.",
            ),
            "Subscribe CTA",
        )
        self.assert_fails_with(
            valid_short(
                channel="stillwater-after-dark",
                title="Rain on Cedar Lake",
                description="Night rain and cedar.\n\n#SleepAmbience #RainSounds #Subscribe",
            ),
            "Subscribe CTA",
        )

    def test_comics_lane_doom_closer_text_scan(self):
        self.assert_fails_with(
            valid_short(
                channel="comic-panel-recaps",
                voice="en-US-BrianMultilingualNeural",
                closer="Kneel before Doom.",
            ),
            "Doom closer",
        )
        self.assert_fails_with(
            valid_short(
                channel="comic-panel-recaps",
                voice="en-US-BrianMultilingualNeural",
                outro="Doctor Doom approves.",
            ),
            "Doom closer",
        )


if __name__ == "__main__":
    unittest.main()
