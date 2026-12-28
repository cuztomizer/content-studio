#!/usr/bin/env python3
"""Unit tests for scripts/preflight_check.py."""
from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "preflight_check.py"
CHANNELS_DIR = REPO_ROOT / "channels"
VALID_DIR = REPO_ROOT / "tests" / "fixtures" / "valid"
INVALID_DIR = REPO_ROOT / "tests" / "fixtures" / "invalid"

sys.path.insert(0, str(REPO_ROOT / "scripts"))
import preflight_check  # noqa: E402


def run_cli(channel: str, manifest: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--channel", channel, "--manifest", str(manifest)],
        capture_output=True,
        text=True,
        check=False,
    )


def load_manifest(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class ChannelConfigTests(unittest.TestCase):
    def test_required_channel_configs_exist_and_lock_core_fields(self):
        expected = {
            "multiverse-what-ifs": {
                "language": "en",
                "status": "active",
                "closer_type": "story_specific",
                "speaker_only": "Doctor Doom",
            },
            "multiverso-que-pasaria-si": {
                "language": "es",
                "status": "active",
                "closer_type": "story_specific",
                "speaker_only": "Doctor Doom",
            },
            "crossover-clash": {
                "language": "en",
                "status": "active",
                "closer_type": "story_specific",
            },
            "comic-panel-recaps": {
                "language": "en",
                "status": "active",
                "closer_type": "story_specific",
            },
            "nuvo-cuts": {
                "language": "en",
                "status": "active",
                "closer_type": "story_specific",
                "fan_animation_lane": True,
            },
        }
        for slug, want in expected.items():
            path = CHANNELS_DIR / slug / "channel.json"
            self.assertTrue(path.exists(), f"missing {path}")
            data = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(data["channel_slug"], slug)
            self.assertEqual(data["language"], want["language"])
            self.assertEqual(data["status"], want["status"])
            self.assertIn(data["language"], {"en", "es"})
            self.assertIn(data["status"], {"active", "on_hold"})
            self.assertEqual(data["video"]["resolution"], "1080x1920")
            self.assertEqual(data["video"]["fps"], 30)
            self.assertEqual(data["video"]["widescreen_framing"], "full_bleed_9x16_subject_centered")
            self.assertEqual(data["video"]["caption_margins"], {"left": 90, "right": 90})
            self.assertEqual(data["audio"]["target_lufs"], -14.0)
            self.assertEqual(data["audio"]["max_true_peak_dbtp"], -1.0)
            self.assertEqual(data["audio"]["music_source"], "youtube_audio_library_only")
            self.assertTrue(data["audio"]["require_audio_qa_pass"])
            self.assertTrue(data["voices"]["require_distinct_character_voices"])
            self.assertTrue(data["voices"]["narrator_cannot_read_character_dialogue"])
            self.assertTrue(data["approval"]["require_owner_prepublish_approval"])
            if want.get("fan_animation_lane"):
                # Fan-animation lane (Dec 27, 2026): story-specific closer and zero CTA like the
                # four active channels, but not under their daily long-form cadence lock.
                self.assertEqual(data["closer"]["type"], want["closer_type"])
                self.assertTrue(data["closer"]["required"])
                self.assertFalse(data["closer"]["subscribe_cta"])
                self.assertFalse(data["allow_cta"])
                self.assertNotIn("cadence", data)
                self.assertNotIn("long_form", data)
                self.assertNotIn("target_longform_per_day", data["approval"])
                self.assertEqual(data["approval"]["max_shorts_per_day"], 2)
                self.assertEqual(data["approval"]["min_hours_between_shorts"], 8)
                self.assertEqual(data["lane"]["type"], "fan_animation_2d")
                self.assertEqual(data["lane"]["playbook"], "docs/FAN_ANIMATION_SHORTS.md")
                self.assertTrue((REPO_ROOT / data["lane"]["playbook"]).exists())
                self.assertEqual(data["packaging"]["max_title_chars"], 40)
            else:
                self.assertEqual(data["closer"]["type"], want["closer_type"])
                self.assertTrue(data["closer"]["required"])
                self.assertFalse(data["closer"]["subscribe_cta"])
                self.assertFalse(data["allow_cta"])
                self.assertEqual(data["cadence"]["shorts_per_day"], 2)
                self.assertEqual(data["cadence"]["short_slots_et"], ["07:00", "17:00"])
                self.assertEqual(data["cadence"]["min_hours_between_shorts"], 8)
                self.assertEqual(data["cadence"]["long_form_per_day_min"], 1)
                self.assertEqual(data["approval"]["max_shorts_per_day"], 2)
                self.assertEqual(data["approval"]["min_hours_between_shorts"], 8)
                self.assertEqual(data["approval"]["target_longform_per_day"], 1)
                self.assertNotIn("max_posts_per_day", data["approval"])
                self.assertNotIn("min_hours_between_posts", data["approval"])
                self.assertEqual(data["long_form"]["resolution"], "1920x1080")
                self.assertEqual(data["long_form"]["fps"], 30)
                self.assertFalse(data["long_form"]["burned_in_captions"])
                self.assertTrue(data["long_form"]["require_srt"])
                self.assertTrue(data["face_safe_comic_panels"])
                self.assertEqual(data["packaging"]["max_title_chars"], 40)
                self.assertEqual(data["packaging"]["shorts_thumbnail_desktop_safe_margin_pct"], 18)
                self.assertTrue(data["packaging"]["paired_shorts_pump_same_episode"])
                self.assertEqual(data["packaging"]["description_hashtags_min"], 3)
                self.assertEqual(data["packaging"]["description_hashtags_max"], 5)
                self.assertTrue(data["packaging"]["forbid_title_hashtags"])
            if "speaker_only" in want:
                self.assertEqual(data["closer"]["speaker_only"], want["speaker_only"])

        clash = json.loads((CHANNELS_DIR / "crossover-clash" / "channel.json").read_text(encoding="utf-8"))
        self.assertTrue(clash["closer"]["require_explicit_winner"])
        self.assertEqual(clash["production"]["mode"], "self_contained")
        comics = json.loads((CHANNELS_DIR / "comic-panel-recaps" / "channel.json").read_text(encoding="utf-8"))
        self.assertEqual(comics["production"]["mode"], "four_station_production_line")
        self.assertIn("final_qc", comics["production"]["channel_bot_owns"])
        self.assertIn("publishing", comics["production"]["channel_bot_owns"])
        self.assertFalse(comics["allow_cta"])
        self.assertIn("Subscribe... or face my displeasure", comics["forbidden_phrases"])
        self.assertEqual(comics["comic_source"]["required_host"], "marvelcomicsapp.com")
        self.assertFalse(comics["comic_source"]["allow_ai_generated_comic_art"])
        self.assertFalse((CHANNELS_DIR / "comics-lane-truth").exists())
        doom = json.loads((CHANNELS_DIR / "multiverse-what-ifs" / "channel.json").read_text(encoding="utf-8"))
        self.assertNotIn("required_when_speaker_present", doom["closer"])
        self.assertTrue(doom["closer"]["required"])
        self.assertTrue(doom["closer"]["require_doom_last_word"])
        self.assertTrue(doom["hook"]["first_2_seconds_household_mcu_name"])
        self.assertTrue(doom["clip_sources"]["allow_xmen_tas_92"])
        self.assertTrue(doom["clip_sources"]["allow_xmen_97"])
        self.assertFalse(comics["clip_sources"]["allow_xmen_tas_92"])
        self.assertFalse(comics["clip_sources"]["allow_xmen_97"])
        self.assertFalse(comics["clip_sources"]["allow_mcu_clips"])
        self.assertFalse(comics["clip_sources"]["allow_marvel_cartoon_clips"])
        self.assertFalse(comics["clip_sources"]["allow_animated_clips"])
        self.assertTrue(comics["canon_workflow"]["issue_by_issue_sequential"])
        self.assertTrue(comics["canon_workflow"]["forbid_skipping_ahead"])
        self.assertTrue(doom["what_if_rules"]["require_what_if_divergence"])
        self.assertTrue(doom["what_if_rules"]["forbid_straight_canon_recaps"])
        self.assertTrue(doom["clip_sources"]["allow_marvel_cartoon_clips"])
        self.assertTrue(doom["clip_sources"]["allow_movie_clips"])
        self.assertTrue(doom["clip_sources"]["search_and_blend_cartoon_clips"])
        self.assertNotIn("Subscribe... or face my displeasure.", json.dumps(doom["closer"]))
        dub = json.loads(
            (CHANNELS_DIR / "multiverso-que-pasaria-si" / "channel.json").read_text(encoding="utf-8")
        )
        self.assertTrue(dub["dub_rules"]["require_pinned_source_video"])
        self.assertTrue(dub["what_if_rules"]["require_what_if_divergence"])
        self.assertTrue(dub["what_if_rules"]["forbid_straight_canon_recaps"])
        self.assertTrue(dub["clip_sources"]["allow_marvel_cartoon_clips"])
        self.assertFalse(dub["clip_sources"]["search_and_blend_cartoon_clips"])
        self.assertEqual(dub["voices"]["narrator"]["voice_id"], "es-DO-EmilioNeural")
        en = json.loads((CHANNELS_DIR / "multiverse-what-ifs" / "channel.json").read_text(encoding="utf-8"))
        self.assertEqual(en["voices"]["narrator"]["voice_id"], "en-US-BrianMultilingualNeural")
        self.assertNotEqual(
            en["voices"]["speakers"]["Doctor Doom"],
            en["voices"]["narrator"]["voice_id"],
        )
        nuvo = json.loads((CHANNELS_DIR / "nuvo-cuts" / "channel.json").read_text(encoding="utf-8"))
        self.assertEqual(nuvo["packaging"]["description_hashtags_min"], 3)
        self.assertEqual(nuvo["packaging"]["description_hashtags_max"], 5)
        self.assertTrue(nuvo["packaging"]["forbid_title_hashtags"])

    def test_stillwater_after_dark_config_locks_ambient_rules(self):
        path = CHANNELS_DIR / "stillwater-after-dark" / "channel.json"
        self.assertTrue(path.exists(), f"missing {path}")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(data["channel_slug"], "stillwater-after-dark")
        self.assertEqual(data["handle"], "@StillWaterAfterDark")
        self.assertEqual(data["channel_id"], "UCfhaFhBVjcTti-7Pk5tx9VQ")
        self.assertEqual(data["language"], "en")
        self.assertEqual(data["status"], "active")
        self.assertEqual(
            data["account_group"],
            "Studio Account B (Isolated — History & Experimental)",
        )
        self.assertEqual(data["production"]["mode"], "self_contained")
        self.assertIn("publishing", data["production"]["channel_bot_owns"])
        self.assertFalse(data["allow_cta"])
        self.assertFalse(data["closer"]["subscribe_cta"])
        self.assertFalse(data["closer"]["required"])
        self.assertEqual(data["video"]["resolution"], "1080x1920")
        self.assertEqual(data["video"]["fps"], 30)
        self.assertTrue(data["video"]["captions_optional"])
        self.assertEqual(data["audio"]["target_lufs"], -14.0)
        self.assertEqual(data["audio"]["max_true_peak_dbtp"], -1.0)
        self.assertEqual(
            data["audio"]["music_source"],
            "original_royalty_free_or_youtube_audio_library",
        )
        self.assertTrue(data["audio"]["require_audio_qa_pass"])
        self.assertFalse(data["voices"]["require_spoken_voices"])
        self.assertTrue(data["approval"]["require_owner_prepublish_approval"])
        self.assertEqual(data["long_form"]["resolution"], "1920x1080")
        self.assertIn("3840x2160", data["long_form"]["allowed_resolutions"])
        self.assertEqual(data["long_form"]["fps"], 30)
        self.assertFalse(data["long_form"]["burned_in_captions"])
        self.assertFalse(data["long_form"]["require_srt"])
        self.assertTrue(data["long_form"]["living_scene"])
        self.assertEqual(data["packaging"]["max_title_chars"], 40)
        self.assertEqual(data["packaging"]["shorts_thumbnail_desktop_safe_margin_pct"], 18)
        self.assertTrue(data["packaging"]["dark_screen_tv_thumbnails"])
        self.assertEqual(data["packaging"]["description_hashtags_min"], 3)
        self.assertEqual(data["packaging"]["description_hashtags_max"], 5)
        self.assertTrue(data["packaging"]["forbid_title_hashtags"])


class PreflightPassTests(unittest.TestCase):
    def test_valid_manifests_pass_for_every_configured_channel(self):
        for slug in (
            "multiverse-what-ifs",
            "multiverso-que-pasaria-si",
            "crossover-clash",
            "comic-panel-recaps",
            "nuvo-cuts",
            "stillwater-after-dark",
        ):
            manifest_path = VALID_DIR / f"{slug}.json"
            result = run_cli(slug, manifest_path)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("PREFLIGHT PASS", result.stdout)
            errors = preflight_check.run_checks(
                slug,
                load_manifest(manifest_path),
                channels_dir=CHANNELS_DIR,
                manifest_path=manifest_path,
            )
            self.assertEqual(errors, [])

        long_form_path = VALID_DIR / "multiverse-what-ifs-long-form.json"
        long_form = run_cli("multiverse-what-ifs", long_form_path)
        self.assertEqual(long_form.returncode, 0, long_form.stdout + long_form.stderr)

        paired_path = VALID_DIR / "multiverse-what-ifs-paired-short.json"
        paired = run_cli("multiverse-what-ifs", paired_path)
        self.assertEqual(paired.returncode, 0, paired.stdout + paired.stderr)

        stillwater_long_form = VALID_DIR / "stillwater-after-dark-long-form.json"
        stillwater = run_cli("stillwater-after-dark", stillwater_long_form)
        self.assertEqual(stillwater.returncode, 0, stillwater.stdout + stillwater.stderr)

    def test_comics_lane_truth_alias_loads_canonical_config(self):
        manifest_path = VALID_DIR / "comic-panel-recaps.json"
        result = run_cli("comics-lane-truth", manifest_path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)



class PreflightFailTests(unittest.TestCase):
    def assert_fails(self, channel: str, filename: str, needle: str) -> str:
        manifest_path = INVALID_DIR / filename
        result = run_cli(channel, manifest_path)
        output = result.stdout + result.stderr
        self.assertNotEqual(result.returncode, 0, output)
        self.assertIn("PREFLIGHT FAIL", output)
        self.assertIn(needle, output)
        return output

    def test_non_narrator_cannot_share_narrator_voice(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "shared-narrator-voice.json",
            "shares the narrator voice_id",
        )

    def test_comics_lane_truth_rejects_doom_closer_phrase(self):
        output = self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-doom-closer.json",
            "face my displeasure",
        )
        self.assertIn("forbidden phrase", output)

    def test_subscribe_cta_is_rejected_studio_wide(self):
        output = self.assert_fails(
            "multiverse-what-ifs",
            "subscribe-cta.json",
            "Subscribe CTA",
        )
        self.assertIn("face my displeasure", output)

    def test_doom_closer_must_be_spoken_by_doctor_doom(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "doom-closer-wrong-speaker.json",
            "must be spoken",
        )

    def test_narrator_spoken_closer_fails_even_if_declared_speaker_is_doom(self):
        output = self.assert_fails(
            "multiverse-what-ifs",
            "narrator-closer-claimed-doom.json",
            "must be spoken",
        )
        self.assertIn("Narrator", output)

    def test_shorts_daily_cap_does_not_block_long_form(self):
        long_form_path = VALID_DIR / "multiverse-what-ifs-long-form.json"
        manifest = load_manifest(long_form_path)
        manifest["shorts_posted_today"] = 2
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=long_form_path,
        )
        self.assertEqual(errors, [])

    def test_shorts_daily_cap_blocks_a_third_short(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "shorts-daily-cap.json",
            "Shorts daily cap",
        )

    def test_crossover_clash_battle_requires_declared_winner(self):
        self.assert_fails(
            "crossover-clash",
            "crossover-missing-winner.json",
            "explicit declared winner",
        )

    def test_caption_margins_below_90_fail(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "tight-caption-margins.json",
            "caption margins are too tight",
        )

    def test_widescreen_blurred_or_letterbox_bars_fail(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "widescreen-blurred-bars.json",
            "full-bleed 9:16 subject-centered",
        )

    def test_narration_only_master_still_requires_story_closer(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "narration-only-missing-doom-closer.json",
            "missing the required story-specific closer",
        )

    def test_missing_story_closer_fails(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "missing-story-closer.json",
            "missing the required story-specific closer",
        )

    def test_narration_only_master_rejects_narrator_speaking_doom_last_word(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "narration-only-doom-closer.json",
            "must be spoken",
        )

    def test_long_form_rejects_burned_in_captions(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "long-form-burned-in-captions.json",
            "NO burned-in captions",
        )

    def test_long_form_requires_srt_track(self):
        self.assert_fails(
            "comic-panel-recaps",
            "long-form-missing-srt.json",
            "matching .srt",
        )

    def test_overzoom_face_crop_fails(self):
        self.assert_fails(
            "comic-panel-recaps",
            "overzoom-face-crop.json",
            "faces stay clearly visible",
        )

    def test_multiverse_shorts_require_household_hook(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "obscure-hook.json",
            "MCU household name",
        )

    def test_titles_must_stay_short_and_punchy(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "title-too-long.json",
            "title is too long",
        )

    def test_shorts_thumbnails_must_be_desktop_safe(self):
        self.assert_fails(
            "crossover-clash",
            "thumbnail-unsafe-margins.json",
            "desktop-safe center zone",
        )

    def test_paired_shorts_cannot_tease_unreleased_part_2(self):
        self.assert_fails(
            "comic-panel-recaps",
            "paired-short-teases-part-2.json",
            "future part that is not live yet",
        )

    def test_comics_lane_truth_rejects_xmen_animated_clips(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-xmen-clips.json",
            "X-Men '92 / X-Men '97",
        )

    def test_comics_lane_truth_rejects_curly_apostrophe_xmen_clips(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-xmen-curly-apostrophe.json",
            "X-Men '92 / X-Men '97",
        )

    def test_comics_lane_truth_rejects_mcu_clips(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-mcu-clips.json",
            "Cartoon/animated clips and MCU clips are not allowed",
        )

    def test_comics_lane_truth_rejects_marvel_cartoon_clips(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-cartoon-clips.json",
            "Cartoon/animated clips and MCU clips are not allowed",
        )

    def test_comics_lane_truth_rejects_issue_skip_ahead(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-lane-skip-ahead.json",
            "issue-by-issue",
        )

    def test_paired_short_dialogue_cannot_tease_unposted_next_part(self):
        self.assert_fails(
            "comic-panel-recaps",
            "paired-short-dialogue-teases-part-2.json",
            "future part that is not live yet",
        )

    def test_what_if_long_form_requires_canon_vs_twist(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "what-if-missing-canon-vs-twist.json",
            "Canon vs. Twist",
        )

    def test_multiverse_rejects_straight_canon_recap(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "what-if-straight-canon-recap.json",
            "straight canon comic recaps",
        )

    def test_multiverso_rejects_straight_canon_recap(self):
        self.assert_fails(
            "multiverso-que-pasaria-si",
            "multiverso-straight-canon-recap.json",
            "straight canon comic recaps",
        )

    def test_multiverse_short_requires_canon_vs_twist(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs.json"
        manifest = load_manifest(manifest_path)
        manifest.pop("canon_vs_twist", None)
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertTrue(any("Canon vs. Twist" in error for error in errors), errors)

    def test_comics_closer_only_manifest_fails(self):
        self.assert_fails(
            "comic-panel-recaps",
            "comics-closer-only.json",
            "spoken dialogue",
        )

    def test_household_hook_field_alone_is_not_proof(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "hook-field-only.json",
            "MCU household name",
        )

    def test_long_form_is_exempt_from_shorts_doom_last_word(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs-long-form-narrator-end.json"
        result = run_cli("multiverse-what-ifs", manifest_path)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_title_hashtags_are_rejected(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "title-hashtag.json",
            "must not contain hashtags",
        )

    def test_description_with_too_few_hashtags_fails(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "description-too-few-hashtags.json",
            "3 to 5 targeted, niche-relevant hashtags",
        )

    def test_description_with_too_many_hashtags_fails(self):
        self.assert_fails(
            "multiverse-what-ifs",
            "description-too-many-hashtags.json",
            "3 to 5 targeted, niche-relevant hashtags",
        )

    def test_description_with_three_to_five_hashtags_passes(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs.json"
        for tags in (
            "#DoctorDoom #WhatIf #Marvel",
            "#DoctorDoom #WhatIf #Marvel #SecretWars",
            "#DoctorDoom #WhatIf #Marvel #SecretWars #Multiverse",
        ):
            manifest = load_manifest(manifest_path)
            manifest["description"] = f"Doom takes the counter.\n\n{tags}"
            errors = preflight_check.run_checks(
                "multiverse-what-ifs",
                manifest,
                channels_dir=CHANNELS_DIR,
                manifest_path=manifest_path,
            )
            self.assertEqual(errors, [], tags)

    def test_missing_description_skips_hashtag_count(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs.json"
        manifest = load_manifest(manifest_path)
        self.assertNotIn("description", manifest)
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertEqual(errors, [])

    def test_issue_number_in_title_is_not_treated_as_a_hashtag(self):
        manifest_path = VALID_DIR / "comic-panel-recaps.json"
        manifest = load_manifest(manifest_path)
        manifest["title"] = "Secret Wars #1 Begins"
        errors = preflight_check.run_checks(
            "comic-panel-recaps",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertEqual(errors, [])

    def test_duplicate_description_hashtags_do_not_pad_the_count(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs.json"
        manifest = load_manifest(manifest_path)
        manifest["description"] = "Doom takes the counter.\n\n#Doom #Doom #Doom"
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertTrue(any("3 to 5 targeted, niche-relevant hashtags" in error for error in errors))

    def test_long_form_description_hashtags_are_checked(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs-long-form.json"
        manifest = load_manifest(manifest_path)
        manifest["description"] = "A paired What-If episode.\n\n#DoctorDoom #SecretWars"
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertTrue(any("DESCRIPTION CHECK FAILED" in error for error in errors))

        manifest["description"] = (
            "A paired What-If episode.\n\n#DoctorDoom #SecretWars #WhatIf #Marvel"
        )
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertEqual(errors, [])

    def test_extract_hashtags_keeps_unicode_and_skips_issue_numbers(self):
        self.assertEqual(
            preflight_check.extract_hashtags("Mira #QuéPasaríaSi y #1 ahora #Shorts"),
            ["QuéPasaríaSi", "Shorts"],
        )

    def test_forty_character_title_is_allowed(self):
        manifest_path = VALID_DIR / "multiverse-what-ifs.json"
        manifest = load_manifest(manifest_path)
        manifest["title"] = "1234567890123456789012345678901234567890"
        self.assertEqual(len(manifest["title"]), 40)
        errors = preflight_check.run_checks(
            "multiverse-what-ifs",
            manifest,
            channels_dir=CHANNELS_DIR,
            manifest_path=manifest_path,
        )
        self.assertEqual(errors, [])

    def test_dub_episode_requires_pinned_source_video(self):
        self.assert_fails(
            "multiverso-que-pasaria-si",
            "dub-missing-source.json",
            "pinned source video path",
        )

    def test_missing_audio_qa_report_fails(self):
        self.assert_fails("nuvo-cuts", "audio-qa-missing.json", "audio QA report is missing")

    def test_failed_audio_qa_report_fails(self):
        self.assert_fails("nuvo-cuts", "audio-qa-failed.json", "AUDIO QA CHECK FAILED")


class PreflightCliTests(unittest.TestCase):
    def test_script_is_executable_and_stdlib_only(self):
        self.assertTrue(SCRIPT.exists())
        source = SCRIPT.read_text(encoding="utf-8")
        self.assertTrue(source.startswith("#!/usr/bin/env python3"))
        self.assertNotIn("import requests", source)
        self.assertNotIn("import yaml", source)

    def test_missing_manifest_exits_nonzero(self):
        result = run_cli("multiverse-what-ifs", REPO_ROOT / "tests" / "fixtures" / "missing.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("File not found", result.stderr)


if __name__ == "__main__":
    unittest.main()
