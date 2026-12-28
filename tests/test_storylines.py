#!/usr/bin/env python3
"""Tests for the storyline bank: schema, validator, build, search and ideas."""
from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import storylines  # noqa: E402


SCRIPT = REPO_ROOT / "scripts" / "storylines.py"
SCHEMA_PATH = REPO_ROOT / "schemas" / "storyline.schema.json"
BEATS_SCHEMA_PATH = REPO_ROOT / "schemas" / "beats.schema.json"
GUIDE_PATH = REPO_ROOT / "docs" / "STORYLINE_BANK.md"
FIXTURES = REPO_ROOT / "tests" / "fixtures" / "storylines"
VALID = FIXTURES / "valid" / "fixture-secret-wars-2015.json"
CTX = storylines.load_repo_context()

# Each invalid fixture is the valid fixture with one defect.
INVALID_EXPECTED = {
    "invalid-bad-beat-reference": "beat fxsw15-04-b09 does not exist",
    "invalid-title-too-long": "title_en: 49 characters, limit 40",
    "invalid-what-if-no-doom-ending": "need doom_ending",
    "invalid-paired-no-source": "need source_clt_episode",
    "invalid-verification-level": '"confirmed" is not one of',
    "invalid-studio-metric": "YouTube Studio-only metric",
    "invalid-duplicate-beat-ids": "beat id fxsw15-04-b03 is used twice",
    "invalid-old-beats-field": "unknown field beats",
}


def load_valid() -> dict:
    return json.loads(VALID.read_text(encoding="utf-8"))


def run_cli(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def idea(rec: dict, idea_id: str) -> dict:
    return next(i for i in rec["ideas"] if i["idea_id"] == idea_id)


def beat(rec: dict, beat_id: str) -> dict:
    return next(b for b in rec["story_beats"] if b["id"] == beat_id)


class TempBank:
    """A temporary repo root with a storylines/ folder."""

    def __init__(self, records: list[dict] | None = None):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        (self.root / "storylines").mkdir()
        for rec in records or []:
            self.add(rec)

    def add(self, rec: dict) -> Path:
        path = self.root / "storylines" / f"{rec['id']}.json"
        path.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return path

    def close(self) -> None:
        self.dir.cleanup()


def errors_for(rec: dict) -> tuple[list[str], list[str]]:
    bank = TempBank()
    try:
        path = bank.add(rec)
        report = storylines.validate([path], bank.root, CTX)
        return report.errors, report.warnings
    finally:
        bank.close()


class SchemaTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))

    def test_schema_uses_only_supported_keywords(self):
        unsupported = storylines.schema_keywords(self.schema) - storylines.SUPPORTED_SCHEMA_KEYWORDS
        self.assertEqual(unsupported, set())

    def test_every_property_has_a_description(self):
        missing = []

        def walk(node, path):
            if isinstance(node, dict):
                for name, sub in node.get("properties", {}).items():
                    if "description" not in sub:
                        missing.append(f"{path}.{name}")
                    walk(sub, f"{path}.{name}")
                for name, sub in node.get("$defs", {}).items():
                    walk(sub, f"$defs.{name}")
                if isinstance(node.get("items"), dict):
                    walk(node["items"], f"{path}[]")

        walk(self.schema, "$")
        self.assertEqual(missing, [])

    def test_every_field_is_in_the_field_guide(self):
        guide = GUIDE_PATH.read_text(encoding="utf-8")
        names = set()

        def walk(node):
            if isinstance(node, dict):
                for name, sub in node.get("properties", {}).items():
                    names.add(name)
                    walk(sub)
                for sub in node.get("$defs", {}).values():
                    walk(sub)
                if isinstance(node.get("items"), dict):
                    walk(node["items"])

        walk(self.schema)
        undocumented = sorted(n for n in names if f"`{n}`" not in guide)
        self.assertEqual(undocumented, [])

    def test_panel_kinds_match_beats_schema(self):
        beats_schema = json.loads(BEATS_SCHEMA_PATH.read_text(encoding="utf-8"))
        allowed = set(beats_schema["$defs"]["visual"]["properties"]["kind"]["enum"])
        ours = set(self.schema["$defs"]["panel"]["properties"]["kind"]["enum"])
        self.assertTrue(ours <= allowed, ours - allowed)

    def test_schema_enums_match_script_constants(self):
        defs = self.schema["$defs"]
        idea_props = defs["idea"]["properties"]
        self.assertEqual(defs["verification"]["enum"], list(storylines.VERIFICATION_LEVELS))
        self.assertEqual(defs["story_beat"]["properties"]["kinds"]["items"]["enum"], list(storylines.BEAT_KINDS))
        self.assertEqual(idea_props["channel"]["enum"], list(storylines.CHANNELS))
        self.assertEqual(idea_props["frame"]["enum"], list(storylines.FRAMES))
        self.assertEqual(idea_props["closer"]["properties"]["type"]["enum"], list(storylines.CLOSER_TYPES))
        self.assertEqual(self.schema["properties"]["schema_version"]["const"], storylines.SCHEMA_VERSION)
        self.assertEqual(idea_props["title_en"]["maxLength"], storylines.MAX_TITLE_CHARS)
        self.assertEqual(idea_props["title_es"]["maxLength"], storylines.MAX_TITLE_CHARS)


class ValidateTests(unittest.TestCase):
    def test_valid_fixture_passes_without_warnings(self):
        errors, warnings = errors_for(load_valid())
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_valid_fixture_cli(self):
        result = run_cli("validate", str(VALID))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("validated 1 storyline record(s)", result.stdout)

    def test_live_bank_validates(self):
        result = run_cli("validate")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_every_invalid_fixture_has_an_expectation(self):
        names = sorted(p.stem for p in (FIXTURES / "invalid").glob("*.json"))
        self.assertEqual(names, sorted(INVALID_EXPECTED))

    def test_invalid_fixtures_fail_with_their_message(self):
        for name, expected in INVALID_EXPECTED.items():
            with self.subTest(name=name):
                path = FIXTURES / "invalid" / f"{name}.json"
                report = storylines.validate([path], REPO_ROOT, CTX)
                joined = "\n".join(report.errors)
                self.assertIn(expected, joined)

    def test_invalid_fixture_cli_exits_nonzero(self):
        result = run_cli("validate", str(FIXTURES / "invalid" / "invalid-what-if-no-doom-ending.json"))
        self.assertEqual(result.returncode, 1)
        self.assertIn("need doom_ending", result.stderr)

    def assert_error(self, rec: dict, expected: str) -> None:
        errors, _ = errors_for(rec)
        self.assertTrue(any(expected in e for e in errors), f"{expected!r} not in {errors}")

    def test_file_name_must_match_id(self):
        rec = load_valid()
        bank = TempBank()
        try:
            path = bank.root / "storylines" / "other-name.json"
            path.write_text(json.dumps(rec), encoding="utf-8")
            report = storylines.validate([path], bank.root, CTX)
        finally:
            bank.close()
        self.assertTrue(any("file name must be fixture-secret-wars-2015.json" in e for e in report.errors))

    def test_beat_id_must_name_its_issue(self):
        rec = load_valid()
        beat(rec, "fxsw15-05-b04")["issue"] = "04"
        self.assert_error(rec, "id names issue 05 but the beat's issue is 04")

    def test_verified_needs_two_sources(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b03")["sources"] = beat(rec, "fxsw15-04-b03")["sources"][:1]
        self.assert_error(rec, "verified needs sources on two different sites")

    def test_wikis_count_as_one_source(self):
        cases = {
            "wikipedia and fandom": ["https://en.wikipedia.org/wiki/Secret_Wars_(2015_comic_book)", "https://marvel.fandom.com/wiki/Secret_Wars_Vol_1_4"],
            "archived wiki": ["https://web.archive.org/web/2026/https://en.wikipedia.org/wiki/Secret_Wars", "https://comicvine.gamespot.com/secret-wars-4/4000-1/"],
            "same site twice": ["https://mightyavengers.net/comics/issue/secret-wars-4", "https://mightyavengers.net/comics/issue/secret-wars-5"],
        }
        for name, sources in cases.items():
            with self.subTest(name=name):
                rec = load_valid()
                beat(rec, "fxsw15-04-b04")["sources"] = sources
                self.assert_error(rec, "fxsw15-04-b04: verified needs sources on two different sites")
        rec = load_valid()
        beat(rec, "fxsw15-04-b04")["sources"] = ["https://marvel.fandom.com/wiki/Secret_Wars_Vol_1_4", "https://www.cbr.com/secret-wars-4-review/"]
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_issue_credits_verified_by_publisher_page(self):
        rec = load_valid()
        rec["issues"][0]["sources"] = ["https://www.marvel.com/comics/issue/52452/secret_wars_2015_4"]
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])
        beat(rec, "fxsw15-04-b04")["sources"] = ["https://www.marvel.com/comics/issue/52452/secret_wars_2015_4"]
        self.assert_error(rec, "fxsw15-04-b04: verified needs sources on two different sites")

    def test_studio_docs_are_never_sources(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b04")["sources"].append("https://github.com/cuztomizer/content-studio/blob/main/docs/SECRET_WARS_2015_BIBLE.md")
        self.assert_error(rec, "is a studio doc")

    def test_set_piece_needs_picture(self):
        rec = load_valid()
        del beat(rec, "fxsw15-04-b02")["picture"]
        self.assert_error(rec, "set_piece beats need a picture")

    def test_sets_up_must_point_later(self):
        rec = load_valid()
        beat(rec, "fxsw15-05-b01")["sets_up"] = ["fxsw15-04-b01"]
        self.assert_error(rec, "must come later in the story")

    def test_panel_checked_needs_page_and_panel(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b02")["verification"] = "panel_checked"
        self.assert_error(rec, "panel_checked needs a panel with page")
        rec["page_basis"] = "app_screen"
        beat(rec, "fxsw15-04-b02")["panels"][0].update({"page": 12, "panel": 3})
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_page_needs_page_basis(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b02")["panels"][0].update({"page": 12, "panel": 3})
        self.assert_error(rec, "needs page_basis")

    def test_marvel_record_needs_doom_in_canon(self):
        rec = load_valid()
        del rec["doom_in_canon"]
        self.assert_error(rec, "doom_in_canon is required on Marvel records")

    def test_doom_in_canon_beats_follow_the_outcome(self):
        rec = load_valid()
        rec["doom_in_canon"]["beats"] = []
        self.assert_error(rec, "name the beats that show Doom's outcome")
        rec = load_valid()
        rec["doom_in_canon"]["outcome"] = "absent"
        self.assert_error(rec, "outcome absent lists no beats")
        del rec["doom_in_canon"]["beats"]
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_already_made_needs_video_id(self):
        rec = load_valid()
        del rec["ruled_out"]["items"][0]["video_id"]
        self.assert_error(rec, "already_made needs the public video_id")

    def test_clt_part_never_skips_ahead(self):
        rec = load_valid()
        rec["clt_parts"][0]["short_beats"].append("fxsw15-05-b01")
        self.assert_error(rec, "is from a later issue")

    def test_clt_part_needs_cliffhanger_or_final(self):
        rec = load_valid()
        del rec["clt_parts"][0]["cliffhanger"]
        self.assert_error(rec, "needs a cliffhanger, or final: true")

    def test_clt_title_character_must_be_a_character(self):
        rec = load_valid()
        rec["clt_parts"][0]["checklist"]["title_character"] = "battleworld"
        self.assert_error(rec, "not one named character")

    def test_unknown_ledger_id_fails(self):
        rec = load_valid()
        rec["clt_parts"][0]["ledger_id"] = "clt-sw2015-part-99"
        self.assert_error(rec, "is not in docs/marvel_paired_pipeline.json")

    def test_frame_must_suit_channel(self):
        rec = load_valid()
        idea(rec, "fxsw15-clash-01")["frame"] = "what_if"
        self.assert_error(rec, "frame what_if is not allowed on crossover-clash")

    def test_closer_type_must_suit_channel(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["closer"]["type"] = "asks_viewer"
        self.assert_error(rec, "type asks_viewer is not allowed on multiverse-what-ifs")

    def test_doom_ending_only_on_doom_channels(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["doom_ending"] = {"kind": "win", "how": "Doom wins."}
        self.assert_error(rec, "Doom endings are for Multiverse What Ifs and Multiverso only")

    def test_mwi_needs_spanish_title(self):
        rec = load_valid()
        del idea(rec, "fxsw15-mwi-04")["title_es"]
        self.assert_error(rec, "title_es is required on multiverse-what-ifs")

    def test_mwi_opening_needs_household_name(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["opening_line"] = "The sorcerer kneels, and the tyrant's last friend lives."
        self.assert_error(rec, "name a household name")

    def test_no_subscribe_closer(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["closer"]["line"] = "Subscribe... or face my displeasure."
        errors, _ = errors_for(rec)
        self.assertTrue(any("no Subscribe CTA" in e for e in errors), errors)
        self.assertTrue(any("forbidden phrase" in e for e in errors), errors)

    def test_canon_part_cannot_invent_a_twist(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["twist"] = {"invented": True, "flip": "Strange survives."}
        self.assert_error(rec, "an invented twist is only for what_if and film_gap_story")

    def test_canon_part_cannot_invent_a_set_piece(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["set_pieces"].append({"picture": "Doom on a throne of skulls", "invented": True})
        self.assert_error(rec, "invented set pieces are only for what_if and film_gap_story")

    def test_canon_part_opening_is_not_a_question(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["opening_line"] = "Could Cyclops really hurt a god?"
        self.assert_error(rec, "asks no questions")

    def test_canon_part_cannot_spoil_a_later_issue(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["facts_used"].append("fxsw15-05-b03")
        self.assert_error(rec, "from a later issue than part 4")

    def test_set_piece_refs_must_be_set_piece_beats(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["set_pieces"] = ["fxsw15-04-b04"]
        self.assert_error(rec, "is not a set_piece beat")

    def test_what_if_needs_verified_canon_beat(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["canon_beat_id"] = "fxsw15-05-b04"
        self.assert_error(rec, "the Canon half needs a verified or panel_checked beat")

    def test_paired_canon_beat_must_come_from_paired_issue(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["canon_beat_id"] = "fxsw15-05-b03"
        self.assert_error(rec, "must come from the paired part's issue 04")

    def test_paired_source_must_exist(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["source_clt_episode"] = "clt-sw2015-part-99"
        self.assert_error(rec, "is not in clt_parts or the ledger")

    def test_paired_source_can_come_from_the_ledger(self):
        rec = load_valid()
        rec["clt_parts"][0]["ledger_id"] = None
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_what_if_only_fields_stay_on_what_ifs(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["source_clt_episode"] = "clt-sw2015-part-5"
        self.assert_error(rec, "only what_if ideas carry this field")

    def test_paired_field_is_gone(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["paired"] = True
        self.assert_error(rec, "unknown field paired")

    def test_canon_vs_twist_cites_the_canon_issue(self):
        rec = load_valid()
        card = idea(rec, "fxsw15-mwi-04")
        card["canon_vs_twist"] = card["canon_vs_twist"].replace("#4", "#5")
        self.assert_error(rec, "the Canon half must cite the canon beat's issue, Secret Wars (2015) #4")

    def test_planned_ledger_ids_warn_outside_the_ledger_series(self):
        rec = load_valid()
        for issue in rec["issues"]:
            issue["series"] = "Battleworld"
        rec["clt_parts"][0]["ledger_id"] = "clt-battleworld-part-4"
        idea(rec, "fxsw15-mwi-04")["source_clt_episode"] = "clt-battleworld-part-4"
        errors, warnings = errors_for(rec)
        self.assertEqual(errors, [])
        self.assertTrue(any("clt-battleworld-part-4 is a planned id" in w for w in warnings), warnings)
        idea(rec, "fxsw15-mwi-04")["source_clt_episode"] = "clt-battleworld-part-9"
        errors, warnings = errors_for(rec)
        self.assertEqual(errors, [])
        self.assertTrue(any("stays unpublishable" in w for w in warnings), warnings)

    def test_set_piece_and_twist_beats_must_be_verified(self):
        rec = load_valid()
        b = beat(rec, "fxsw15-04-b02")
        b["verification"] = "single-source"
        b["sources"] = b["sources"][:1]
        errors, _ = errors_for(rec)
        self.assertTrue(any("fxsw15-clt-04.set_pieces: fxsw15-04-b02 is single-source" in e for e in errors), errors)
        self.assertTrue(any("fxsw15-clash-01.twist: fxsw15-04-b02 is single-source" in e for e in errors), errors)

    def test_nuvo_cards_need_two_set_pieces(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["set_pieces"] = ["fxsw15-05-b02"]
        self.assert_error(rec, "Nuvo Cuts cards need 2 to 3 set pieces")

    def test_doom_only_hook_warns(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["opening_line"] = "Doom's last friend kneels, and lives."
        errors, warnings = errors_for(rec)
        self.assertEqual(errors, [])
        self.assertTrue(any("Doom is the only household name" in w for w in warnings), warnings)

    def test_success_needs_only_the_72h_line(self):
        rec = load_valid()
        success = idea(rec, "fxsw15-clt-04")["success"]
        success["pass_views"] = {"72h": 5000}
        del success["baseline"]["views_24h"]
        success["result"] = {"video_id": None, "outcome": None}
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])
        del success["pass_views"]["72h"]
        self.assert_error(rec, "pass_views: missing required field 72h")

    def test_scripts_state_only_verified_facts(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["facts_used"].append("fxsw15-05-b04")
        self.assert_error(rec, "scripts state only verified or panel_checked facts")

    def test_facts_used_must_exist(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["facts_used"].append("fxsw15-rule-nothing")
        self.assert_error(rec, "fxsw15-rule-nothing does not exist in the bank")

    def test_film_question_cites_a_film_fact(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["facts_used"].remove("fxsw15-film-god-emperor")
        self.assert_error(rec, "cites the film fact it starts from")

    def test_doomsday_spoiler_flag_follows_the_film_fact(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["doomsday_spoiler"] = False
        self.assert_error(rec, "doomsday_spoiler must be true")

    def test_film_question_opens_on_a_question(self):
        rec = load_valid()
        idea(rec, "fxsw15-nuvo-01")["opening_line"] = "Doctor Doom's god power is borrowed."
        self.assert_error(rec, "a film_question opens on the question")

    def test_versus_winner_is_a_fighter(self):
        rec = load_valid()
        idea(rec, "fxsw15-clash-01")["versus"]["winner"] = "Superman"
        self.assert_error(rec, "must be one of the fighters")

    def test_thanos_with_stones_wins(self):
        rec = load_valid()
        card = idea(rec, "fxsw15-clash-01")
        card["title_en"] = "Infinity Thanos vs Darkseid"
        card["opening_line"] = "Thanos with all six Stones, or Darkseid?"
        card["versus"] = {"fighters": ["Thanos", "Darkseid"], "condition": "stones", "winner": "Darkseid", "basis": "cited_feats"}
        card["closer"]["line"] = "Darkseid wins."
        self.assert_error(rec, "Thanos with the Infinity Stones must win")

    def test_clash_opening_names_both_fighters(self):
        rec = load_valid()
        idea(rec, "fxsw15-clash-01")["opening_line"] = "Who rules the last world?"
        self.assert_error(rec, "name both fighters")

    def test_names_winner_closer_says_the_winner(self):
        rec = load_valid()
        idea(rec, "fxsw15-clash-01")["closer"]["line"] = "The last world keeps its god."
        self.assert_error(rec, "a names_winner closer says the winner")

    def test_title_matching_a_published_video_warns(self):
        # A warning, so CI stays green after the card's own video is published.
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["title_en"] = "Maestro vs God Emperor Doom!"
        errors, warnings = errors_for(rec)
        self.assertEqual(errors, [])
        self.assertTrue(any("matches published video Yru_FGKSw0I" in w for w in warnings), warnings)

    def test_titles_over_40_characters_fail(self):
        for key, title in (("title_en", "What If Doctor Strange Bent the Knee to Doom?"), ("title_es", "¿Y Si Strange Se Arrodillaba Ante el Rey Doom?")):
            with self.subTest(key=key):
                rec = load_valid()
                idea(rec, "fxsw15-mwi-04")[key] = title
                self.assert_error(rec, f"{key}: {len(title)} characters, limit 40")
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["title_en"] = "W" * 40
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_broken_references_fail(self):
        def part(rec):
            return rec["clt_parts"][0]

        cases = [
            ("beat issue", lambda r: beat(r, "fxsw15-04-b04").update(issue="09"), "issue 09 is not in issues"),
            ("beat cast", lambda r: beat(r, "fxsw15-04-b04")["cast"].append("galactus"), "cast id galactus is not in cast"),
            ("sets_up", lambda r: beat(r, "fxsw15-04-b04")["sets_up"].append("fxsw15-05-b09"), "sets_up: beat fxsw15-05-b09 does not exist"),
            ("pays_off", lambda r: beat(r, "fxsw15-05-b03").update(pays_off=["fxsw15-04-b09"]), "pays_off: beat fxsw15-04-b09 does not exist"),
            ("rule issue", lambda r: r["world_rules"][0].update(issue="09"), "issue 09 is not in issues"),
            ("caution issue", lambda r: r["canon_cautions"]["items"][0]["issues"].append("09"), "issue 09 is not in issues"),
            ("doom beats", lambda r: r["doom_in_canon"]["beats"].append("fxsw15-04-b09"), "doom_in_canon.beats: beat fxsw15-04-b09 does not exist"),
            ("film beats", lambda r: r["screen_links"][0]["beats"].append("fxsw15-05-b09"), "beats: beat fxsw15-05-b09 does not exist"),
            ("title character", lambda r: part(r)["checklist"].update(title_character="galactus"), "title_character: galactus is not in cast"),
            ("peak event", lambda r: part(r)["checklist"].update(peak_event="fxsw15-04-b09"), "peak_event: beat fxsw15-04-b09 does not exist"),
            ("rule break", lambda r: part(r)["checklist"].update(rule_break="fxsw15-rule-nothing"), "rule_break: fxsw15-rule-nothing is not in world_rules"),
            ("cold open", lambda r: part(r)["cold_open"].update(beat="fxsw15-04-b09"), "cold_open: beat fxsw15-04-b09 does not exist"),
            ("cliffhanger", lambda r: part(r)["cliffhanger"].update(beat="fxsw15-05-b09"), "cliffhanger: beat fxsw15-05-b09 does not exist"),
            ("chapter", lambda r: part(r)["long_form_chapters"][0]["beats"].append("fxsw15-04-b09"), "long_form_chapters[0]: beat fxsw15-04-b09 does not exist"),
            ("part issue", lambda r: part(r).update(issue="09"), "issue 09 is not in issues"),
            ("card part", lambda r: idea(r, "fxsw15-clt-04").update(clt_part=7), "part 7 is not in clt_parts"),
            ("set piece", lambda r: idea(r, "fxsw15-clt-04")["set_pieces"].append("fxsw15-04-b09"), "set_pieces: beat fxsw15-04-b09 does not exist"),
            ("twist", lambda r: idea(r, "fxsw15-clt-04")["twist"].update(beat="fxsw15-04-b09"), "twist: beat fxsw15-04-b09 does not exist"),
            ("facts used", lambda r: idea(r, "fxsw15-clt-04")["facts_used"].append("fxsw15-04-b09"), "fxsw15-04-b09 does not exist in the bank"),
            ("canon beat", lambda r: idea(r, "fxsw15-mwi-04").update(canon_beat_id="fxsw15-04-b09"), "canon_beat_id: beat fxsw15-04-b09 does not exist"),
            ("source episode", lambda r: idea(r, "fxsw15-mwi-04").update(source_clt_episode="clt-sw2015-part-99"), "clt-sw2015-part-99 is not in clt_parts or the ledger"),
            ("ledger id", lambda r: part(r).update(ledger_id="clt-sw2015-part-99"), "clt-sw2015-part-99 is not in docs/marvel_paired_pipeline.json"),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name=name):
                rec = load_valid()
                mutate(rec)
                self.assert_error(rec, expected)

    def test_titles_have_no_hashtags(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["title_en"] = "Doom Kills His Friend #Shorts"
        self.assert_error(rec, "no hashtags in titles")

    def test_pass_lines_do_not_fall(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["success"]["pass_views"]["7d"] = 100
        self.assert_error(rec, "must not fall from 24h to 72h to 7d")

    def test_studio_numbers_in_text_fail(self):
        rec = load_valid()
        idea(rec, "fxsw15-clt-04")["notes"] = "Part 3 had stayed to watch at 71% in Studio."
        self.assert_error(rec, "quotes a YouTube Studio-only number")

    def test_watch_time_in_story_text_is_not_a_metric(self):
        rec = load_valid()
        beat(rec, "fxsw15-05-b01")["text"] += " The survivors watch time run out as 8 months pass."
        errors, _ = errors_for(rec)
        self.assertEqual(errors, [])

    def test_quoted_dialogue_fails(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b05")["text"] = 'Strange tells Doom "you are still afraid of him and always were" before he dies.'
        self.assert_error(rec, "looks like dialogue or a copied caption")

    def test_embedded_images_fail(self):
        rec = load_valid()
        beat(rec, "fxsw15-04-b02")["panels"][0]["scene_cue"] = "![panel](cyclops.png)"
        self.assert_error(rec, "never embedded")

    def test_duplicate_prefix_across_records_fails(self):
        rec = load_valid()
        other = copy.deepcopy(rec)
        other["id"] = "fixture-copy"
        for card in other["ideas"]:
            card["idea_id"] = card["idea_id"].replace("fxsw15-", "fxsw15-copy-")
        bank = TempBank([rec, other])
        try:
            report = storylines.validate(None, bank.root, CTX)
        finally:
            bank.close()
        self.assertTrue(any("prefix fxsw15 is used by more than one record" in e for e in report.errors), report.errors)

    def test_facts_resolve_across_records(self):
        rec = load_valid()
        other = {
            "schema_version": "1.0.0",
            "id": "fixture-other",
            "prefix": "fxother",
            "title": "Other (test fixture)",
            "publisher": "DC",
            "continuity": "Main DC continuity",
            "logline": "A second record that borrows a Secret Wars fact.",
            "researched_on": "2026-12-26",
            "issues": copy.deepcopy(rec["issues"][:1]),
            "story_beats": [dict(copy.deepcopy(rec["story_beats"][0]), id="fxother-04-b01", cast=["doom"])],
            "cast": [copy.deepcopy(rec["cast"][0])],
            "canon_cautions": {"checked_on": "2026-12-26", "items": []},
            "ruled_out": {"checked_on": "2026-12-26", "items": []},
            "ideas": [],
        }
        card = copy.deepcopy(idea(rec, "fxsw15-clash-01"))
        card["idea_id"] = "fxother-clash-01"
        card["set_pieces"] = ["fxsw15-04-b03"]
        other["ideas"].append(card)
        bank = TempBank([rec, other])
        try:
            report = storylines.validate(None, bank.root, CTX)
        finally:
            bank.close()
        # The set piece must be in the record itself, but facts_used may cite other records.
        self.assertTrue(any("fxother-clash-01.set_pieces: beat fxsw15-04-b03 does not exist in this record" in e for e in report.errors), report.errors)
        self.assertFalse(any("facts_used" in e for e in report.errors), report.errors)

    def test_arrival_divergence_warns_and_strict_fails(self):
        rec = load_valid()
        idea(rec, "fxsw15-mwi-04")["divergence_type"] = "arrival"
        errors, warnings = errors_for(rec)
        self.assertEqual(errors, [])
        self.assertTrue(any("goes to review" in w for w in warnings), warnings)
        bank = TempBank([rec])
        try:
            plain = subprocess.run([sys.executable, str(SCRIPT), "--root", str(bank.root), "validate"], capture_output=True, text=True, check=False)
            strict = subprocess.run([sys.executable, str(SCRIPT), "--root", str(bank.root), "validate", "--strict"], capture_output=True, text=True, check=False)
        finally:
            bank.close()
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertIn("warning:", plain.stderr)
        self.assertEqual(strict.returncode, 1)

    def test_unreadable_json_fails_cleanly(self):
        bank = TempBank()
        try:
            path = bank.root / "storylines" / "broken.json"
            path.write_text("{not json", encoding="utf-8")
            report = storylines.validate(None, bank.root, CTX)
        finally:
            bank.close()
        self.assertTrue(any("cannot read JSON" in e for e in report.errors), report.errors)

    def test_empty_bank_passes(self):
        bank = TempBank()
        try:
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(bank.root), "validate"], capture_output=True, text=True, check=False)
        finally:
            bank.close()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("no storyline records", result.stdout)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.bank = TempBank([load_valid()])
        self.root = self.bank.root

    def tearDown(self):
        self.bank.close()

    def cli(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, str(SCRIPT), "--root", str(self.root), *args], capture_output=True, text=True, check=False)

    def snapshot(self) -> dict[str, bytes]:
        files = [self.root / "docs" / "storylines.json", *sorted((self.root / "wiki" / "storylines").glob("*.md"))]
        return {p.relative_to(self.root).as_posix(): p.read_bytes() for p in files}

    def test_build_is_deterministic_and_check_passes(self):
        first = self.cli("build")
        self.assertEqual(first.returncode, 0, first.stderr)
        before = self.snapshot()
        self.assertEqual(
            sorted(before),
            ["docs/storylines.json", "wiki/storylines/fixture-secret-wars-2015.md", "wiki/storylines/index.md"],
        )
        second = self.cli("build")
        self.assertIn("changed: none", second.stdout)
        self.assertEqual(self.snapshot(), before)
        check = self.cli("build", "--check")
        self.assertEqual(check.returncode, 0, check.stderr)

    def test_check_fails_when_stale_missing_or_extra(self):
        self.cli("build")
        page = self.root / "wiki" / "storylines" / "fixture-secret-wars-2015.md"
        page.write_text(page.read_text(encoding="utf-8") + "\nhand edit\n", encoding="utf-8")
        stale = self.cli("build", "--check")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("fixture-secret-wars-2015.md is stale", stale.stderr)

        self.cli("build")
        (self.root / "docs" / "storylines.json").unlink()
        missing = self.cli("build", "--check")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("docs/storylines.json is missing", missing.stderr)

        self.cli("build")
        extra = self.root / "wiki" / "storylines" / "old-story.md"
        extra.write_text("left over\n", encoding="utf-8")
        orphan = self.cli("build", "--check")
        self.assertEqual(orphan.returncode, 1)
        self.assertIn("old-story.md has no record", orphan.stderr)
        self.cli("build")
        self.assertFalse(extra.exists())

    def test_check_fails_when_a_record_changes(self):
        self.cli("build")
        rec = load_valid()
        rec["logline"] = "A changed logline for the stale check."
        self.bank.add(rec)
        result = self.cli("build", "--check")
        self.assertEqual(result.returncode, 1)
        self.assertIn("is stale", result.stderr)

    def test_build_refuses_invalid_records(self):
        rec = load_valid()
        del idea(rec, "fxsw15-mwi-04")["doom_ending"]
        self.bank.add(rec)
        result = self.cli("build")
        self.assertEqual(result.returncode, 1)
        self.assertIn("nothing built", result.stderr)
        self.assertFalse((self.root / "docs" / "storylines.json").exists())

    def test_feed_shape(self):
        self.cli("build")
        feed = json.loads((self.root / "docs" / "storylines.json").read_text(encoding="utf-8"))
        self.assertEqual(feed["counts"], {"storylines": 1, "story_beats": 9, "ideas": 4})
        self.assertNotIn("generated_at", json.dumps(feed))
        record = feed["storylines"][0]
        self.assertEqual(record["issues"][0]["label"], "Secret Wars (2015) #4")
        b05 = next(b for b in record["story_beats"] if b["id"] == "fxsw15-05-b04")
        self.assertEqual(b05["pays_off"], ["fxsw15-04-b04"])
        doom = next(c for c in record["cast"] if c["id"] == "doom")
        self.assertNotIn("on_hook_list", doom)  # the feed never copies channel.json, so its edits can't stale it
        self.assertEqual(doom["first_seen"], "Secret Wars (2015) #4")
        self.assertIn("multiverso-que-pasaria-si", record["channels"])
        mwi = next(i for i in feed["ideas"] if i["idea_id"] == "fxsw15-mwi-04")
        self.assertEqual(mwi["storyline_id"], "fixture-secret-wars-2015")
        self.assertEqual(mwi["mirrors_to"], ["multiverso-que-pasaria-si"])
        self.assertEqual([i["channel"] for i in feed["ideas"]], ["comics-lane-truth", "multiverse-what-ifs", "crossover-clash", "nuvo-cuts"])

    def test_wiki_page_reads_well_for_search(self):
        self.cli("build")
        text = (self.root / "wiki" / "storylines" / "fixture-secret-wars-2015.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\ntitle: Secret Wars (2015), issues 4-5 (test fixture)\ntype: storyline\n"))
        self.assertRegex(text, r"(?m)^tags: \[storyline-bank, marvel, fixture-secret-wars-2015, ")
        for heading in (
            "## At a glance",
            "## Reading order",
            "## Cast",
            "## Story beats",
            "### Secret Wars (2015) #4 (core)",
            "## Doom in canon",
            "## Canon cautions",
            "## Ruled out",
            "## Comics Lane Truth parts",
            "### Part 4: Secret Wars (2015) #4",
            "## Idea cards",
            "### fxsw15-mwi-04: What If Strange Bent the Knee?",
            "## Sources",
        ):
            self.assertIn(f"\n{heading}\n", text)
        self.assertNotIn("![", text)
        index = (self.root / "wiki" / "storylines" / "index.md").read_text(encoding="utf-8")
        self.assertIn("[Secret Wars (2015), issues 4-5 (test fixture)](fixture-secret-wars-2015.md)", index)
        self.assertIn("fxsw15-mwi-04 (mirror)", index)

    def test_part_lists_its_cards_and_issue_cautions_without_repeating_beats(self):
        rec = load_valid()
        spin = {"clt-sw2015-part-4": [idea(rec, "fxsw15-mwi-04")]}
        page = storylines.render_page(rec, frozenset(), spin)
        part = page.split("### Part 4: Secret Wars (2015) #4", 1)[1].split("\n### ", 1)[0]
        self.assertIn("**Idea cards for this part:** fxsw15-clt-04 (", part)
        self.assertIn("fxsw15-mwi-04 (What If Strange Bent the Knee?)", part)
        self.assertIn("**Canon cautions for this issue**", part)
        self.assertIn("**2. Peak event:** fxsw15-04-b05 (short beat 5 below)", part)
        text = beat(rec, "fxsw15-04-b05")["text"]
        self.assertEqual(part.count(text), 1, "a short beat's text is printed once per part")
        index = storylines.render_index([rec])
        self.assertIn("| Idea | Title | Frame | Pairs with | Storyline |", index)
        self.assertIn("| fxsw15-mwi-04 | What If Strange Bent the Knee? | what_if | clt-sw2015-part-4 |", index)

    def test_issue_notes_do_not_double_the_full_stop(self):
        rec = load_valid()
        rec["issues"][0]["note"] = "Check the printed title in the app."
        page = storylines.render_page(rec)
        self.assertNotIn("..", page.split("Credits and notes:", 1)[1].split("\n\n", 2)[1])

    def test_frontmatter_quotes_values_yaml_would_misread(self):
        rec = load_valid()
        rec["title"] = "Avengers: Doomsday comic roots"
        page = storylines.render_page(rec)
        self.assertIn('\ntitle: "Avengers: Doomsday comic roots"\n', page)
        self.assertIn("\ntitle: Secret Wars (2015), issues 4-5 (test fixture)\n", storylines.render_page(load_valid()))

    def test_empty_bank_builds_an_index(self):
        empty = TempBank()
        try:
            result = subprocess.run([sys.executable, str(SCRIPT), "--root", str(empty.root), "build"], capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            index = (empty.root / "wiki" / "storylines" / "index.md").read_text(encoding="utf-8")
            feed = json.loads((empty.root / "docs" / "storylines.json").read_text(encoding="utf-8"))
        finally:
            empty.close()
        self.assertIn("No storyline records yet.", index)
        self.assertEqual(feed["storylines"], [])

    def test_live_generated_files_are_fresh(self):
        result = run_cli("build", "--check")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class SearchAndIdeasTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = [load_valid()]
        cls.bank = TempBank(cls.records)

    @classmethod
    def tearDownClass(cls):
        cls.bank.close()

    def ids(self, query: str, **filters) -> list[str]:
        return [hit["id"] for hit in storylines.search(self.records, query, **filters)]

    def test_ranked_search_finds_the_beat(self):
        hits = self.ids("doom kills strange")
        self.assertIn("fxsw15-04-b05", hits[:3])

    def test_search_folds_accents_and_case(self):
        self.assertEqual(self.ids("SE ARRODILLÁBA"), ["fxsw15-mwi-04"])

    def test_verified_only_drops_single_source(self):
        self.assertIn("fxsw15-05-b04", self.ids("foundation scientists"))
        self.assertNotIn("fxsw15-05-b04", self.ids("foundation scientists", verified_only=True))

    def test_channel_filter_includes_multiverso_mirrors(self):
        self.assertEqual(self.ids("strange", channel="multiverso-que-pasaria-si"), ["fxsw15-mwi-04"])
        self.assertEqual(self.ids("doom", channel="crossover-clash"), ["fxsw15-clash-01"])

    def test_frame_filter(self):
        self.assertEqual(self.ids("doom", frame="film_question"), ["fxsw15-nuvo-01"])

    def test_character_filter(self):
        hits = self.ids("", character="cyclops", kind="beat")
        self.assertEqual(hits, ["fxsw15-04-b02", "fxsw15-04-b03"])
        self.assertEqual(self.ids("", character="Victor von Doom", kind="beat")[:1], ["fxsw15-04-b01"])

    def test_publisher_filter(self):
        self.assertEqual(self.ids("doom", publisher="DC"), [])
        self.assertTrue(self.ids("doom", publisher="marvel"))

    def test_search_cli_json(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.bank.root), "search", "phoenix", "--verified-only", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertTrue(payload["filters"]["verified_only"])
        self.assertTrue(all(h["verification"] in (None, "verified", "panel_checked") for h in payload["hits"]))
        self.assertTrue(payload["hits"])

    def test_search_cli_text(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.bank.root), "search", "owen reece", "--character", "molecule man"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fxsw15-05-b02", result.stdout)

    def test_search_skips_broken_records_with_a_warning(self):
        broken = load_valid()
        broken["id"] = "fixture-broken"
        broken["prefix"] = "fxbroken"
        broken["ideas"] = []
        broken["clt_parts"] = []
        del broken["doom_in_canon"]
        bank = TempBank([load_valid(), broken])
        try:
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--root", str(bank.root), "search", "phoenix", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
        finally:
            bank.close()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("skipped 1 record(s) with errors", result.stderr)
        hits = json.loads(result.stdout)["hits"]
        self.assertTrue(hits)
        self.assertEqual({h["storyline_id"] for h in hits}, {"fixture-secret-wars-2015"})

    def test_ideas_listing(self):
        cards = storylines.list_ideas(self.records)
        self.assertEqual([c["idea_id"] for c in cards], ["fxsw15-clt-04", "fxsw15-mwi-04", "fxsw15-clash-01", "fxsw15-nuvo-01"])
        mirror = storylines.list_ideas(self.records, channel="multiverso-que-pasaria-si")
        self.assertEqual([(c["idea_id"], c["mirror"]) for c in mirror], [("fxsw15-mwi-04", True)])
        self.assertEqual(storylines.list_ideas(self.records, frame="versus")[0]["idea_id"], "fxsw15-clash-01")

    def test_ideas_cli(self):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.bank.root), "ideas", "--channel", "crossover-clash"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("fxsw15-clash-01", result.stdout)
        self.assertIn("Closer (names_winner)", result.stdout)
        self.assertIn("1 idea card(s)", result.stdout)
        mirror = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.bank.root), "ideas", "--channel", "multiverso-que-pasaria-si"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertIn("Spins off: clt-sw2015-part-4", mirror.stdout)
        self.assertIn("Set pieces: ", mirror.stdout)
        self.assertIn("Mirror: a separate upload", mirror.stdout)
        as_json = subprocess.run(
            [sys.executable, str(SCRIPT), "--root", str(self.bank.root), "ideas", "--json"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(len(json.loads(as_json.stdout)["ideas"]), 4)


class OwnWordsTests(unittest.TestCase):
    def test_fixture_has_no_long_quotes_or_images(self):
        text = VALID.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"(?i)\.(png|jpe?g|webp)\b")
        for _, value in storylines.walk_strings(load_valid()):
            for pattern in storylines.QUOTE_RES:
                for match in pattern.finditer(value):
                    self.assertLess(len(match.group(1).split()), 5, value)


if __name__ == "__main__":
    unittest.main()
