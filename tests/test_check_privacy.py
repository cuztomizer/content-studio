import json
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


def sample_us_phone() -> str:
    return "-".join(("305", "201", "2345"))


def sample_e164_phone() -> str:
    return "+" + "1" + "305" + "201" + "2345"


def sample_bare_us_phone() -> str:
    return "305" + "201" + "2345"


def sample_password() -> str:
    return "fixture" + "Pass99"


def sample_unquoted_secret() -> str:
    return "unquoted" + "SecretValue24"


def sample_classic_sk_token() -> str:
    return "sk-" + ("C" * 24)


def sample_sk_underscore_token() -> str:
    return "sk_" + ("D" * 24)


def sample_runway_key() -> str:
    return "key_" + ("E" * 24)


def sample_ops_token() -> str:
    return "ops_" + ("F" * 24)


def sample_all_caps_password() -> str:
    return "SUPER" + "SECRETPASS123"


def sample_all_caps_secret() -> str:
    return "MYALL" + "CAPSSECRET99"


def init_temp_repo(root: Path) -> None:
    subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "reviewer@example.com"], cwd=root, check=True)
    subprocess.run(["git", "config", "user.name", "Privacy Fixture"], cwd=root, check=True)
    (root / "README.md").write_text("clean fixture repo\n", encoding="utf-8")
    subprocess.run(["git", "add", "README.md"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", "init"], cwd=root, check=True, capture_output=True)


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

    def test_formatted_us_phone_is_rejected(self):
        findings = check_privacy.scan_text(
            "wiki/channel-phone-map.md",
            "owner phone " + sample_us_phone() + "\n",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "phone_number")
        self.assertNotIn(sample_us_phone(), findings[0].render())

    def test_e164_phone_is_rejected(self):
        findings = check_privacy.scan_text(
            "wiki/index.md",
            "call " + sample_e164_phone() + "\n",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "phone_number")
        self.assertNotIn(sample_e164_phone(), findings[0].render())
        plus_one = check_privacy.scan_text(
            "wiki/index.md",
            "call +1 " + sample_us_phone() + "\n",
        )
        self.assertEqual(len(plus_one), 1)
        self.assertEqual(plus_one[0].kind, "phone_number")

    def test_bare_us_phone_is_rejected(self):
        findings = check_privacy.scan_text(
            "docs/leak.md",
            "number " + sample_bare_us_phone() + "\n",
        )
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "phone_number")

    def test_phone_false_positives_are_allowed(self):
        samples = (
            "Channel ID `UC0sx8Nhw-RDfvFj2TK7yDmg`",
            "commit b1393a4fba8f45cf6d769021510ba047d10c14eb",
            "uploaded_epoch: 1796163678",
            "refreshed Dec 23, 2026 6:48 PM ET",
            "seed maximum 2147483647",
            "video id dQw4w9WgXcQ",
            'text="Call 1-800-555-0123 on 01/15/2026"',
        )
        for line in samples:
            findings = check_privacy.scan_text("docs/ACCOUNT_GROUPINGS.md", line + "\n")
            self.assertEqual(findings, [], line)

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

    def test_wiki_pages_are_studio_owned(self):
        self.assertTrue(check_privacy.is_studio_owned("wiki/index.md"))
        self.assertTrue(check_privacy.is_studio_owned("wiki/channel-phone-map.md"))
        findings = check_privacy.scan_text(
            "wiki/channel-phone-map.md",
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

    def test_assigned_password_is_rejected(self):
        line = "password" + ' = "' + sample_password() + '"'
        findings = check_privacy.scan_text("scripts/leak.py", line + "\n")
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "password")
        self.assertNotIn(sample_password(), findings[0].render())

        yaml_line = "PASSWORD" + ": " + sample_password()
        yaml_findings = check_privacy.scan_text("config.yml", yaml_line + "\n")
        self.assertEqual(len(yaml_findings), 1)
        self.assertEqual(yaml_findings[0].kind, "password")

    def test_unquoted_yaml_and_env_secrets_are_rejected(self):
        yaml_findings = check_privacy.scan_text(
            "config.yml",
            "api_key" + ": " + sample_unquoted_secret() + "\n",
        )
        self.assertEqual(len(yaml_findings), 1)
        self.assertEqual(yaml_findings[0].kind, "api_key_or_token")

        env_findings = check_privacy.scan_text(
            ".env",
            "SECRET_KEY" + "=" + sample_unquoted_secret() + "\n",
        )
        self.assertEqual(len(env_findings), 1)
        self.assertEqual(env_findings[0].kind, "api_key_or_token")

    def test_all_caps_assigned_password_and_secret_are_rejected(self):
        password_findings = check_privacy.scan_text(
            ".env",
            "PASSWORD" + "=" + sample_all_caps_password() + "\n",
        )
        self.assertEqual(len(password_findings), 1)
        self.assertEqual(password_findings[0].kind, "password")
        self.assertNotIn(sample_all_caps_password(), password_findings[0].render())

        quoted_secret = "SECRET_KEY" + '="' + sample_all_caps_secret() + '"'
        secret_findings = check_privacy.scan_text(".env", quoted_secret + "\n")
        self.assertEqual(len(secret_findings), 1)
        self.assertEqual(secret_findings[0].kind, "api_key_or_token")
        self.assertNotIn(sample_all_caps_secret(), secret_findings[0].render())

        env_ref = check_privacy.scan_text(
            "config.yml",
            "api_key" + ": " + "ELEVENLABS_API_KEY\n",
        )
        self.assertEqual(env_ref, [])

    def test_unquoted_secret_placeholders_are_allowed(self):
        for line in (
            "api_key: <value>",
            "SECRET_KEY=REDACTED",
            "api_key: example",
            "SECRET_KEY=changeme",
            "api_key: dummy",
        ):
            findings = check_privacy.scan_text("config.yml", line + "\n")
            self.assertEqual(findings, [], line)

    def test_expanded_secret_prefixes_are_rejected(self):
        samples = (
            sample_classic_sk_token(),
            sample_sk_underscore_token(),
            sample_runway_key(),
            sample_ops_token(),
        )
        for token in samples:
            findings = check_privacy.scan_text("scripts/leak.py", token + "\n")
            self.assertTrue(findings, token)
            self.assertEqual(findings[0].kind, "api_key_or_token")
            self.assertNotIn(token, findings[0].render())

    def test_channel_level_watch_hours_in_data_json_are_allowed(self):
        payload = {
            "videos": [{"id": "vid1", "views": 80}],
            "monetization": {
                "channels": [
                    {
                        "slug": "multiverse-what-ifs",
                        "watch_hours": {
                            "hours": 14.2,
                            "display": "14.2h",
                            "basis": "youtube_analytics_365d_long_form",
                            "source": "YouTube Analytics API",
                        },
                    }
                ]
            },
            "revenue": {
                "channels": [
                    {
                        "slug": "multiverse-what-ifs",
                        "actual_youtube_studio": {"revenue_usd": None, "shorts_rpm_usd": None},
                    }
                ]
            },
        }
        findings = check_privacy.scan_text("docs/data.json", json.dumps(payload))
        self.assertEqual(findings, [])

    def test_per_video_watch_time_in_data_json_is_rejected(self):
        payload = {
            "videos": [{"id": "vid1", "estimatedMinutesWatched": 852}],
            "monetization": {"channels": []},
            "revenue": {"channels": []},
        }
        findings = check_privacy.scan_text("docs/data.json", json.dumps(payload))
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0].kind, "studio_metric")

    def test_per_video_subscribers_in_data_json_are_rejected(self):
        payload = {
            "videos": [{"id": "vid1", "subscribers_gained": 4, "subscribers_lost": None}],
            "analytics": {"uploads": [{"id": "vid2", "subscribersGained": 3}]},
            "monetization": {"channels": []},
            "revenue": {"channels": []},
        }
        findings = check_privacy.scan_text("docs/data.json", json.dumps(payload))
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(finding.kind == "studio_metric" for finding in findings))

    def test_null_per_video_subscribers_in_data_json_are_allowed(self):
        payload = {
            "videos": [{"id": "vid1", "subscribers_gained": None, "net_subscribers": None}],
            "monetization": {"channels": []},
            "revenue": {"channels": []},
        }
        self.assertEqual(check_privacy.scan_text("docs/data.json", json.dumps(payload)), [])

    def test_subscriber_numbers_under_any_key_in_data_json_are_rejected(self):
        style_row = {"style_type": "Ranking", "avg_views": 120, "avg_net_subscribers": 1.5}
        payload = {
            "channels": [{"slug": "alpha", "subscribers": 443, "subscribers_text": "443 subscribers"}],
            "kpis": {"combined_subscribers": 450},
            "videos": [{"id": "vid1", "stayed_to_watch_pct": 71.0, "avg_pct_viewed": None}],
            "analytics": {
                "channels": {"alpha": {"style_breakdown": [style_row], "subscriber_metrics_status": "youtube_analytics"}},
                "all": {"style_breakdown": [{"avg_net_subscribers": 0.2}]},
                "uploads": [{"id": "vid2", "subscribers_gained": 2}],
            },
            "monetization": {"channels": [], "subscribers_target": 1000},
            "revenue": {"channels": []},
        }
        findings = check_privacy.scan_text("docs/data.json", json.dumps(payload))
        details = sorted(finding.detail for finding in findings)
        self.assertEqual(
            details,
            [
                "Studio subscriber number analytics.all.style_breakdown[0].avg_net_subscribers must stay null",
                "Studio subscriber number analytics.channels.alpha.style_breakdown[0].avg_net_subscribers must stay null",
                "per-video stayed_to_watch_pct is not allowed for vid1",
                "per-video subscribers_gained is not allowed for vid2",
            ],
        )
        self.assertTrue(all(finding.kind == "studio_metric" for finding in findings))

        style_row["avg_net_subscribers"] = None
        payload["analytics"]["all"]["style_breakdown"][0]["avg_net_subscribers"] = None
        payload["analytics"]["uploads"][0]["subscribers_gained"] = None
        payload["videos"][0]["stayed_to_watch_pct"] = None
        self.assertEqual(check_privacy.scan_text("docs/data.json", json.dumps(payload)), [])

    def test_studio_percentages_in_prose_are_review_warnings(self):
        lines = [
            # Split so this file's own source doesn't trip the warning in a PR diff.
            (1, "Analytics: **70–71% Stayed-to-" "Watch** for household names."),
            (2, "Our C" "TR of 6.1% beat the channel average."),
            (3, "Average percentage " "viewed: 58 %"),
            (4, "Retention matters more than views."),
            (5, "We posted 3 Shorts at 7:00 and 100% of them were Rankings."),
        ]
        warnings = check_privacy.prose_warnings("handoffs/note.md", lines)
        self.assertEqual([warning.line for warning in warnings], [1, 2, 3])
        for warning in warnings:
            self.assertNotRegex(warning.detail, r"\d")  # CI logs are public: never echo the figure

        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / "note.md"
            note.write_text(lines[0][1] + "\n", encoding="utf-8")
            result = run_cli("--root", tmp, "--paths", "note.md")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("possible YouTube Studio figure(s) in prose (not blocking)", result.stdout)
        self.assertIn("note.md:1: studio_figure_in_prose", result.stdout)

    def test_private_studio_snapshot_is_rejected_anywhere(self):
        marker = "content_studio" + "_private_snapshot"
        snapshot = json.dumps({marker: True, "channels": {}}, indent=1)
        for path in ("docs/studio.json", "handoffs/notes.json", "notes/anything.txt"):
            findings = check_privacy.scan_text(path, snapshot)
            self.assertEqual([finding.kind for finding in findings], ["studio_metric"], path)
        self.assertEqual(check_privacy.scan_text("docs/x.json", json.dumps({marker: False})), [])

    def test_actual_studio_revenue_in_data_json_is_rejected(self):
        payload = {
            "videos": [],
            "monetization": {"channels": []},
            "revenue": {
                "channels": [
                    {
                        "slug": "multiverse-what-ifs",
                        "actual_youtube_studio": {"revenue_usd": float("12" + ".34")},
                    }
                ]
            },
        }
        findings = check_privacy.scan_text("docs/data.json", json.dumps(payload))
        kinds = {finding.kind for finding in findings}
        self.assertIn("revenue_or_earnings", kinds)

    def test_diff_scan_catches_leak_and_rejects_invalid_base(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_temp_repo(root)
            subprocess.run(["git", "checkout", "-b", "feature"], cwd=root, check=True, capture_output=True)
            leak = root / "docs"
            leak.mkdir()
            (leak / "leak.md").write_text("owner " + private_mailbox() + "\n", encoding="utf-8")
            subprocess.run(["git", "add", "docs/leak.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-m", "leak"], cwd=root, check=True, capture_output=True)

            findings = check_privacy.scan_diff(root, "master")
            if not findings:
                findings = check_privacy.scan_diff(root, "main")
            self.assertTrue(findings)
            self.assertEqual(findings[0].kind, "private_email")

            result = run_cli("--root", str(root), "--diff", "not-a-real-base-ref")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("error:", result.stderr)

            with self.assertRaises(RuntimeError):
                check_privacy.scan_diff(root, "not-a-real-base-ref")


if __name__ == "__main__":
    unittest.main()
