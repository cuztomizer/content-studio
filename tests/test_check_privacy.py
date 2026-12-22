import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "check_privacy.py"
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import check_privacy


def run_cli(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        check=False,
        capture_output=True,
        text=True,
        cwd=cwd or REPO_ROOT,
    )


def private_mailbox() -> str:
    return "fixture.user@" + "gmail.com"


def sample_github_token() -> str:
    return "ghp_" + ("A" * 36)


def sample_bot_uuid() -> str:
    parts = ("123e4567", "e89b", "12d3", "a456", "426614174000")
    return "-".join(parts)


def sample_vault_id() -> str:
    return "vaultid" + "fixture01"


class CheckPrivacyTests(unittest.TestCase):
    def test_example_com_fixture_is_allowed(self):
        findings = check_privacy.scan_text("tests/fixture.md", "Contact user@example.com for fixtures.\n")
        self.assertEqual(findings, [])

    def test_github_noreply_is_allowed(self):
        findings = check_privacy.scan_text(
            ".github/workflows/refresh-observability.yml",
            'git config user.email "41898282+github-actions[bot]@users.noreply.github.com"\n',
        )
        self.assertEqual(findings, [])

    def test_private_mailbox_is_rejected(self):
        findings = check_privacy.scan_text("docs/leak.md", f"owner {private_mailbox()}\n")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "private_email")
        self.assertNotIn(private_mailbox(), findings[0].render())

    def test_vault_id_assignment_is_rejected(self):
        findings = check_privacy.scan_text(
            "docs/leak.md",
            "vault_id: " + sample_vault_id() + "\n",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "vault_id")

    def test_vault_policy_language_is_allowed(self):
        findings = check_privacy.scan_text(
            "docs/ACCOUNT_GROUPINGS.md",
            "This file intentionally contains no email addresses, vault IDs, tokens or internal bot IDs.\n",
        )
        self.assertEqual(findings, [])

    def test_github_token_is_rejected(self):
        findings = check_privacy.scan_text("scripts/leak.py", sample_github_token() + "\n")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "api_key_or_token")

    def test_placeholder_api_key_docs_are_allowed(self):
        findings = check_privacy.scan_text(
            "skills/audio-and-lip-sync/text-to-speech/references/installation.md",
            'export ELEVENLABS_API_KEY="your-api-key"\n',
        )
        self.assertEqual(findings, [])

    def test_assigned_secret_is_rejected(self):
        findings = check_privacy.scan_text(
            "scripts/leak.py",
            'api_key = "' + ("s" * 24) + '"\n',
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "api_key_or_token")

    def test_bot_uuid_in_studio_file_is_rejected(self):
        findings = check_privacy.scan_text(
            "personas/pr-reviewer.md",
            "bot id " + sample_bot_uuid() + "\n",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "bot_uuid")

    def test_synthetic_upstream_uuid_is_allowed(self):
        findings = check_privacy.scan_text(
            "skills/audio-and-lip-sync/dubbing/references/api-reference.md",
            '"id": "0199a3f0-1c2d-7abc-8def-0123456789ab"\n',
        )
        self.assertEqual(findings, [])

    def test_cli_passes_on_current_repo(self):
        result = run_cli()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("privacy scan passed", result.stdout)

    def test_cli_fails_on_private_fixture_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            leak = Path(tmp) / "leak.md"
            leak.write_text(f"contact {private_mailbox()}\n", encoding="utf-8")
            result = run_cli("--root", tmp, "--paths", "leak.md")
            self.assertEqual(result.returncode, check_privacy.EXIT_FINDINGS)
            self.assertIn("private_email", result.stdout)
            self.assertNotIn(private_mailbox(), result.stdout)


if __name__ == "__main__":
    unittest.main()
