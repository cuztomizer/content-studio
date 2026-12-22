import json
import subprocess
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]


def tracked_json_files() -> list[Path]:
    result = subprocess.run(
        ["git", "ls-files", "-z", "--", "*.json"],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
    )
    files = []
    for item in result.stdout.split(b"\0"):
        if not item:
            continue
        files.append(REPO_ROOT / item.decode("utf-8"))
    return files


class JsonFileTests(unittest.TestCase):
    def test_tracked_json_files_parse(self):
        files = tracked_json_files()
        self.assertTrue(files, "expected at least one tracked JSON file")
        for path in files:
            with self.subTest(path=str(path.relative_to(REPO_ROOT))):
                json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
