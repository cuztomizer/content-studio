import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "load_persona.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import load_persona


EXPECTED_SLUGS = [
    "assembly-and-qa",
    "audio-and-lipsync",
    "comics-lane-truth",
    "crossover-clash",
    "multiverse-what-ifs",
    "multiverso-que-pasaria-si",
    "pr-reviewer",
    "script-and-story",
    "visuals-and-animation",
]

REQUIRED_PHRASES = {
    "script-and-story": [
        "Upstream Comic Lore & Story Architect",
        "Never fabricate comic facts",
        "Comics Lane Truth",
        "Multiverse What Ifs",
        "Multiverso",
        "Canon vs. Twist",
        "straight-canon full-issue walkthroughs",
        "genuine-twist What-If scripts",
        "issue-by-issue",
        "Never jump ahead to a later issue",
        "straight canon comic recap",
        "3 to 5 targeted, niche-relevant hashtags",
        "beats.json",
        "Paragraph-weight splitting is banned",
        "sync_qa_sheet.png",
        "frames_verified: true",
    ],
    "visuals-and-animation": [
        "100% full-bleed 9:16",
        "Zero blurred bars",
        "official 1080p HD MCU clips",
        "short transformative Marvel movie clips",
        "real scanned Marvel comic panels",
        "Avengers: Earth's Mightiest Heroes",
        "Comics Lane Truth stays 100% real Marvel Comics / WEBTOON panels",
        "voice-driven eye glow",
        "Post-hoc lip sync is permanently banned",
        "Zero new paid Runway spend",
        "**once** for the whole flywheel",
        "Zero duplicate video generation",
        "beats.json",
        "Blind MCU trailer timestamp slicing is banned",
        "frames_verified: true",
        "sync_qa_verified: true",
    ],
    "audio-and-lipsync": [
        "en-US-BrianMultilingualNeural",
        "en-US-ChristopherNeural",
        "es-US-AlonsoNeural",
        "Never use ElevenLabs",
        "es-CU-ManuelNeural",
        "YouTube Audio Library",
        "-14 LUFS",
        "Zero SFX clutter",
        "per-beat TTS audio",
        "Paragraph-weight splitting is banned",
        "beats.json",
    ],
    "assembly-and-qa": [
        "1080x1920, 30 fps",
        "MarginL=90",
        "MarginR=90",
        "audio_qa.py",
        "DOOMSDAY",
        "SPOILER ALERT",
        "NO burned-in captions",
        ".srt",
        "story-specific closer",
        "Never** put a Doom Subscribe closer on Comics Lane Truth",
        "3 to 5 targeted, niche-relevant hashtags",
        "beats.json",
        "sync_qa_sheet.png",
        "sync_qa_verified: true",
        "shippable_gate.py",
        "Paragraph-weight splitting is banned",
        "Audio-only closer tack-ons",
    ],
    "multiverse-what-ifs": [
        "What If [variant/twist] vs Doctor Doom",
        "Red Hulk",
        "Superior Iron Man",
        "Secret Wars",
        "7:00 AM ET",
        "5:00 PM ET",
        "Pre-publish owner approval is mandatory",
        "MCU household name",
        "Zero Subscribe CTA",
        "<= 40 characters",
        "18%",
        "X-Men '97",
        "Avengers: Earth's Mightiest Heroes",
        "straight canon comic recap",
        "unmistakable What-If twist",
        "3 to 5 targeted, niche-relevant hashtags",
        "4-station production line",
        "beats.json",
        "sync_qa_sheet.png",
        "frames_verified: true",
        "Paragraph-weight splitting is banned",
    ],
    "comics-lane-truth": [
        "@theissue_one",
        "Cold-open climax hook",
        "2.5D parallax",
        "Single-word pop captions",
        "zero SFX",
        "Zero CTA",
        "Zero Doom closer",
        "Secret Wars (2015) #1",
        "issue-by-issue sequential order",
        "100% real Marvel Comics / WEBTOON panels",
        "Battleworld domains",
        "1990s Age of Apocalypse",
        "Legion Quest",
        "marvelcomicsapp.com",
        "Face-safe framing",
        "<= 40 characters",
        "18%",
        "3 to 5 targeted, niche-relevant hashtags",
        "4-station production line",
        "channel strategy, final QC, metadata, and publishing",
        "beats.json",
        "sync_qa_sheet.png",
        "memorial pages",
        "shippable_gate.py",
    ],
    "multiverso-que-pasaria-si": [
        "Strict Spanish mirror of Multiverse What Ifs",
        "unmistakable What-If divergence",
        "straight canon comic recap",
        "Zero duplicate video generation",
        "Never post a later part before Part 1",
        "Zero Subscribe CTA",
        "Spanish VO, captions, and thumbnail only",
        "3 to 5 targeted, niche-relevant hashtags",
        "4-station production line",
        "beats.json",
        "sync_qa_verified: true",
        "Paragraph-weight splitting is banned",
    ],
    "crossover-clash": [
        "clear spoken winner declaration",
        "Thanos with the Infinity Stones must win",
        "Base Thanos without the Stones",
        "Zero Subscribe CTA",
        "self-contained",
        "not on the shared 4-station production line",
        "3 to 5 targeted, niche-relevant hashtags",
        "beats.json",
        "frames_verified: true",
        "shippable_gate.py",
    ],
    "pr-reviewer": [
        "never author feature PRs",
        "APPROVE",
        "REQUEST CHANGES",
        "100% full-bleed 9:16 subject-centered",
        "7:00 AM ET",
        "5:00 PM ET",
        "8+ hour gap",
        "max 2 Shorts/day",
        "Multiverse What Ifs, Multiverso, Comics Lane Truth, and Crossover Clash",
        "Subscribe CTA dropped studio-wide",
        "pure canon",
        "@theissue_one",
        "marvelcomicsapp.com",
        "YouTube Audio Library",
        "8,000",
        "NO burned-in captions",
        "hybrid MCU-clip + real comic-panel",
        "Doomsday What-If vs Doom",
        "DOOMSDAY / SPOILER ALERT",
        "Secret Wars",
        "Zero new Runway spend",
        "flock /workspace/clipper/RENDER.lock nice -n 10 ffmpeg -threads 2",
        "check_privacy.py",
        "<= 40 characters",
        "18% margin",
        "3 to 5 targeted, niche-relevant hashtags",
        "Never stuff hashtags into the video title",
        "paired long-form episode",
        "X-Men '97",
        "Avengers: Earth's Mightiest Heroes",
        "issue-by-issue",
        "straight canon comic recap",
        "4-station production line",
        "self-contained",
        "1-to-1 beat-to-visual sync",
        "sync_qa_sheet.png",
        "sync_qa_verified: true",
        "Content Creation Lead",
    ],
}


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        check=False,
        capture_output=True,
        text=True,
        cwd=REPO_ROOT,
    )


class LoadPersonaTests(unittest.TestCase):
    def test_list_personas_returns_all_locked_slugs(self):
        catalog = load_persona.list_personas(REPO_ROOT)
        slugs = [item["slug"] for item in catalog]
        self.assertEqual(slugs, EXPECTED_SLUGS)
        expected_versions = {
            "assembly-and-qa": "1.7.0",
            "audio-and-lipsync": "1.6.0",
            "comics-lane-truth": "1.7.0",
            "crossover-clash": "1.6.0",
            "multiverse-what-ifs": "1.7.0",
            "multiverso-que-pasaria-si": "1.7.0",
            "pr-reviewer": "1.7.0",
            "script-and-story": "1.7.0",
            "visuals-and-animation": "1.7.0",
        }
        for item in catalog:
            self.assertEqual(item["version"], expected_versions[item["slug"]])
            self.assertIn(item["lane"], {"production", "channel", "review"})

    def test_load_each_persona_includes_locked_rules(self):
        for slug, phrases in REQUIRED_PHRASES.items():
            persona = load_persona.load_persona(slug, REPO_ROOT)
            self.assertEqual(persona["slug"], slug)
            self.assertTrue(persona["body"].strip())
            haystack = persona["text"]
            for phrase in phrases:
                self.assertIn(phrase, haystack, f"{slug} missing {phrase!r}")

    def test_cli_list_and_slug(self):
        listed = run_cli("--list")
        self.assertEqual(listed.returncode, 0, listed.stderr)
        for slug in EXPECTED_SLUGS:
            self.assertIn(slug, listed.stdout)

        loaded = run_cli("--slug", "script-and-story")
        self.assertEqual(loaded.returncode, 0, loaded.stderr)
        self.assertIn("Upstream Comic Lore & Story Architect", loaded.stdout)
        self.assertIn("version: 1.7.0", loaded.stdout)

        payload = run_cli("--slug", "comics-lane-truth", "--json")
        self.assertEqual(payload.returncode, 0, payload.stderr)
        data = json.loads(payload.stdout)
        self.assertEqual(data["slug"], "comics-lane-truth")
        self.assertEqual(data["lane"], "channel")
        self.assertIn("Zero Doom closer", data["body"])

    def test_unknown_slug_and_path_traversal_are_rejected(self):
        missing = run_cli("--slug", "not-a-real-bot")
        self.assertEqual(missing.returncode, load_persona.EXIT_NOT_FOUND)

        traversal = run_cli("--slug", "../README")
        self.assertEqual(traversal.returncode, load_persona.EXIT_INVALID)

        with self.assertRaises(load_persona.PersonaInvalidError):
            load_persona.load_persona("audio_and_lipsync", REPO_ROOT)

    def test_invalid_frontmatter_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            personas = root / "personas"
            personas.mkdir()
            (personas / "broken-bot.md").write_text("# no frontmatter\n", encoding="utf-8")
            with self.assertRaises(load_persona.PersonaInvalidError):
                load_persona.list_personas(root)

    def test_persona_files_stay_public_safe(self):
        email_re = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)
        uuid_re = re.compile(
            r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b",
            re.IGNORECASE,
        )
        secret_re = re.compile(
            r"(api[_-]?key|secret[_-]?key|password\s*[:=]|bearer\s+[a-z0-9]|BEGIN (RSA |OPENSSH )?PRIVATE)",
            re.IGNORECASE,
        )
        for path in list((REPO_ROOT / "personas").glob("*.md")) + [
            REPO_ROOT / "scripts" / "load_persona.py"
        ]:
            text = path.read_text(encoding="utf-8")
            self.assertIsNone(email_re.search(text), f"{path.name} contains an email address")
            self.assertIsNone(uuid_re.search(text), f"{path.name} contains a UUID-like identifier")
            self.assertIsNone(secret_re.search(text), f"{path.name} contains a secret-like token")


if __name__ == "__main__":
    unittest.main()
