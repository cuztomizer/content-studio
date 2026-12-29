"""The workflow that rebuilds docs/calendar.json after each refresh of docs/data.json.

It pushes to main with no review and its pushes skip CI, so what it may touch is pinned here. The checks read the
file as text: the standard library has no YAML reader, and these rules are about exact lines.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = REPO_ROOT / ".github" / "workflows"
REBUILD = WORKFLOWS / "rebuild-calendar.yml"
REFRESH = WORKFLOWS / "refresh-observability.yml"


def code_lines(path: Path) -> list[str]:
    """The file's lines without blank lines and whole-line comments."""
    return [line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.strip().startswith("#")]


def top_level_block(lines: list[str], key: str) -> list[str]:
    """The indented lines under a top-level `key:`."""
    start = lines.index(f"{key}:")
    block = []
    for line in lines[start + 1:]:
        if not line.startswith(" "):
            break
        block.append(line)
    return block


class RebuildCalendarWorkflowTests(unittest.TestCase):
    def setUp(self):
        self.lines = code_lines(REBUILD)
        self.text = "\n".join(self.lines)

    def position(self, needle: str) -> int:
        found = [index for index, line in enumerate(self.lines) if needle in line]
        self.assertEqual(len(found), 1, f"{needle!r} should be on exactly one line, found {len(found)}")
        return found[0]

    def test_it_listens_for_the_refresh_workflow_by_its_real_name(self):
        # workflow_run matches the other workflow's `name:`. A rename there would silently stop the rebuilds.
        refresh_name = next(line for line in code_lines(REFRESH) if line.startswith("name:"))
        refresh_name = refresh_name.removeprefix("name:").strip().strip('"')
        self.assertEqual(top_level_block(self.lines, "on"), [
            "  workflow_run:",
            f'    workflows: ["{refresh_name}"]',
            "    types: [completed]",
            "  workflow_dispatch:",
        ])

    def test_it_rebuilds_after_every_refresh_whatever_its_result(self):
        # The refresh pushes docs/data.json and only then feeds the console. If that later step fails, the run
        # counts as failed although the data is new, so a rule that waits for success would skip the rebuild.
        # A refresh that changed nothing costs nothing: the same inputs give the same bytes and no commit.
        self.assertFalse([line for line in self.lines if line.strip().startswith("if:")])
        self.assertNotIn("conclusion", self.text)

    def test_its_only_permission_is_writing_repository_contents(self):
        self.assertEqual(top_level_block(self.lines, "permissions"), ["  contents: write"])
        self.assertEqual(self.text.count("permissions:"), 1)

    def test_it_uses_no_secret_and_no_network_tool(self):
        self.assertNotIn("secrets.", self.text)
        self.assertNotIn("env:", self.text)
        for tool in ("curl", "wget", "pip install", "apt-get", "npm "):
            self.assertNotIn(tool, self.text)

    def test_it_builds_main_and_runs_only_scripts_from_this_repo(self):
        self.assertIn("          ref: main", self.lines)
        uses = [line.strip() for line in self.lines if "uses:" in line]
        self.assertEqual(uses, ["uses: actions/checkout@v4", "uses: actions/setup-python@v5"])
        python_calls = [line.strip().removeprefix("run: ") for line in self.lines if "python3 " in line]
        self.assertEqual(python_calls, [
            "python3 scripts/release_calendar.py build",
            "python3 scripts/release_calendar.py validate",
            "python3 -I scripts/check_privacy.py --paths docs/calendar.json",
        ])

    def test_the_file_is_checked_before_it_is_committed(self):
        build = self.position("release_calendar.py build")
        validate = self.position("release_calendar.py validate")
        privacy = self.position("check_privacy.py --paths docs/calendar.json")
        commit = self.position("git commit")
        self.assertLess(build, validate)
        self.assertLess(validate, privacy)
        self.assertLess(privacy, commit)

    def test_it_commits_one_file_and_skips_ci(self):
        adds = [line.strip() for line in self.lines if re.search(r"\bgit add\b", line)]
        self.assertEqual(adds, ["git add -- docs/calendar.json"])
        commits = [line.strip() for line in self.lines if re.search(r"\bgit commit\b", line)]
        self.assertEqual(commits, ['git commit -m "Rebuild release calendar [skip ci]" -- docs/calendar.json'])
        self.assertIn("if git diff --quiet -- docs/calendar.json; then", self.text)

    def test_it_pushes_to_main_without_force(self):
        pushes = [line.strip() for line in self.lines if re.search(r"\bgit push\b", line)]
        self.assertEqual(pushes, ["if git push origin HEAD:main; then"])
        self.assertNotIn("--force", self.text)
        self.assertNotIn("push -f", self.text)

    def test_runs_queue_instead_of_overlapping_and_cannot_hang(self):
        self.assertEqual(top_level_block(self.lines, "concurrency"),
                         ["  group: rebuild-calendar", "  cancel-in-progress: false"])
        self.assertIn("    timeout-minutes: 5", self.lines)


if __name__ == "__main__":
    unittest.main()
