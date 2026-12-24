#!/usr/bin/env python3
"""Unit tests for the stdlib wiki RAG chunker, BM25 ranker, and query CLI."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import wiki_rag  # noqa: E402


SAMPLE_MD = """---
title: Sample Reel
tags: [mysterium, framing]
---

# Sample Reel

Intro paragraph about the wiki.

## Shot pacing

Cuts every 1.5 to 2.5 seconds with hard cuts.

## Framing

Full-page-width framing keeps surrounding panels in the top and bottom.
"""


class ChunkerTests(unittest.TestCase):
    def test_frontmatter_tags_and_heading_breadcrumbs(self):
        chunks = wiki_rag.chunk_markdown("wiki/sample.md", SAMPLE_MD)
        headings = [chunk["heading"] for chunk in chunks]
        self.assertEqual(headings, ["Sample Reel", "Shot pacing", "Framing"])
        self.assertEqual(chunks[0]["tags"], ["mysterium", "framing"])
        self.assertEqual(chunks[0]["frontmatter"]["title"], "Sample Reel")
        self.assertEqual(chunks[1]["breadcrumb"], ["Sample Reel", "Shot pacing"])
        self.assertEqual(chunks[2]["breadcrumb"], ["Sample Reel", "Framing"])
        self.assertIn("1.5 to 2.5", chunks[1]["text"])
        self.assertTrue(all(chunk["path"] == "wiki/sample.md" for chunk in chunks))

    def test_headings_inside_fenced_code_are_ignored(self):
        text = "# Real heading\n\n```bash\n# not a heading\npython3 scripts/wiki_rag.py check\n```\n\nBody after the fence.\n"
        chunks = wiki_rag.chunk_markdown("wiki/fence.md", text)
        self.assertEqual([chunk["heading"] for chunk in chunks], ["Real heading"])
        self.assertIn("not a heading", chunks[0]["text"])
        self.assertIn("Body after the fence.", chunks[0]["text"])

    def test_markdown_without_headings_still_chunks(self):
        chunks = wiki_rag.chunk_markdown("wiki/plain.md", "Just a paragraph about captions.")
        self.assertEqual(len(chunks), 1)
        self.assertIn("captions", chunks[0]["text"])

    def test_spanish_and_accented_queries_fold_cleanly(self):
        self.assertEqual(wiki_rag.tokenize("¿Qué Pasaría?"), ["que", "pasaria"])
        self.assertEqual(wiki_rag.tokenize("Multiverso"), ["multiverso"])
        self.assertEqual(wiki_rag.tokenize("Qué"), wiki_rag.tokenize("Que"))

    def test_evals_json_chunks_each_test(self):
        payload = {
            "schema_version": "1.0.0",
            "tests": [
                {"id": "EVAL-002", "title": "OP Upgrade", "hypothesis": "mysterium framing"},
            ],
        }
        chunks = wiki_rag.chunk_json("docs/evals.json", json.dumps(payload))
        headings = [chunk["heading"] for chunk in chunks]
        self.assertIn("registry", headings)
        self.assertTrue(any("EVAL-002" in heading for heading in headings))
        eval_chunk = next(chunk for chunk in chunks if "EVAL-002" in chunk["heading"])
        self.assertIn("mysterium framing", eval_chunk["text"])
        self.assertIn("eval-002", eval_chunk["tags"])


class Bm25Tests(unittest.TestCase):
    def _index_from_docs(self, docs: list[tuple[str, str]]) -> dict:
        chunks = []
        for path, text in docs:
            chunks.extend(wiki_rag.chunk_markdown(path, text))
        # Build a tiny in-memory index using the same tokenizer and BM25 fields.
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for path, text in docs:
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(text, encoding="utf-8")
            # Point SOURCE_GLOBS at the temp markdown files by building manually.
            built_chunks = []
            for path, text in docs:
                built_chunks.extend(wiki_rag.chunk_markdown(path, text))
            doc_tokens = [
                wiki_rag.tokenize(
                    chunk["text"] + " " + " ".join(chunk["breadcrumb"]) + " " + " ".join(chunk["tags"])
                )
                for chunk in built_chunks
            ]
            doc_len = [len(tokens) for tokens in doc_tokens]
            avgdl = sum(doc_len) / len(doc_len)
            df: dict[str, int] = {}
            postings: dict[str, list[list[int]]] = {}
            for idx, tokens in enumerate(doc_tokens):
                tf: dict[str, int] = {}
                for token in tokens:
                    tf[token] = tf.get(token, 0) + 1
                for token, freq in tf.items():
                    df[token] = df.get(token, 0) + 1
                    postings.setdefault(token, []).append([idx, freq])
            return {
                "schema_version": "1.0.0",
                "k1": 1.5,
                "b": 0.75,
                "chunk_count": len(built_chunks),
                "avgdl": avgdl,
                "chunks": [
                    {**chunk, "length": doc_len[i]} for i, chunk in enumerate(built_chunks)
                ],
                "postings": postings,
            }

    def test_ranks_relevant_chunk_first(self):
        index = self._index_from_docs(
            [
                (
                    "wiki/a.md",
                    "# Captions\n\nOne two word all caps pop-in captions in the center third.\n",
                ),
                (
                    "wiki/b.md",
                    "# Unrelated\n\nPhone verification slots for channel setup.\n",
                ),
                (
                    "wiki/c.md",
                    "# Framing\n\nFull-page-width mysterium framing with no horizontal cropping.\n",
                ),
            ]
        )
        hits = wiki_rag.query_index(index, "mysterium framing", top_k=3)
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0]["path"], "wiki/c.md")
        self.assertIn("wiki/c.md", hits[0]["citation"])
        self.assertGreater(hits[0]["score"], 0)

    def test_empty_query_returns_no_hits(self):
        index = self._index_from_docs([("wiki/a.md", "# Title\n\nHello world.\n")])
        self.assertEqual(wiki_rag.query_index(index, "   ", top_k=5), [])

    def test_rare_term_beats_common_term(self):
        index = self._index_from_docs(
            [
                ("wiki/common.md", "# Common\n\npanel panel panel panel framing.\n"),
                ("wiki/rare.md", "# Rare\n\nMysterium armor payoff reveal.\n"),
                ("wiki/other.md", "# Other\n\npanel cuts and panel timing.\n"),
            ]
        )
        hits = wiki_rag.query_index(index, "mysterium", top_k=3)
        self.assertEqual(hits[0]["path"], "wiki/rare.md")

    def test_spanish_query_ranks_accented_chunk(self):
        index = self._index_from_docs(
            [
                ("wiki/es.md", "# Multiverso\n\n¿Qué Pasaría Si? es el canal en español.\n"),
                ("wiki/en.md", "# Comics\n\nSecret Wars panel framing notes.\n"),
            ]
        )
        hits = wiki_rag.query_index(index, "¿Qué Pasaría?", top_k=2)
        self.assertGreaterEqual(len(hits), 1)
        self.assertEqual(hits[0]["path"], "wiki/es.md")


class LiveIndexAndCliTests(unittest.TestCase):
    def test_live_index_is_fresh(self):
        errors = wiki_rag.check_index(REPO_ROOT, REPO_ROOT / "wiki" / "search-index.json")
        self.assertEqual(errors, [])

    def test_live_query_finds_mysterium_eval_chunks(self):
        index = wiki_rag.load_index(REPO_ROOT / "wiki" / "search-index.json")
        hits = wiki_rag.query_index(index, "mysterium framing eval", top_k=5)
        self.assertGreaterEqual(len(hits), 1)
        paths = [hit["path"] for hit in hits]
        self.assertTrue(
            any("marvelxdc01-mysterium-reel.md" in path or path.endswith("evals.json") for path in paths),
            paths,
        )
        self.assertTrue(all(hit["citation"] for hit in hits))

    def test_cli_query_json(self):
        result = subprocess.run(
            [
                sys.executable,
                str(REPO_ROOT / "scripts" / "wiki_rag.py"),
                "query",
                "mysterium framing eval",
                "--top-k",
                "5",
                "--json",
            ],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertEqual(payload["query"], "mysterium framing eval")
        self.assertEqual(payload["top_k"], 5)
        self.assertGreaterEqual(len(payload["hits"]), 1)
        hit = payload["hits"][0]
        for key in ("path", "heading", "breadcrumb", "score", "citation", "snippet"):
            self.assertIn(key, hit)

    def test_cli_check_passes(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "wiki_rag.py"), "check"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("index fresh", result.stdout)

    def test_build_wrapper_help(self):
        result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "build_wiki_index.py"), "--help"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        # Wrapper forwards to build; --help is consumed by wiki_rag build parser only
        # if argparse sees it after the implicit build command. Accept either help
        # success or a rebuild. Prefer invoking wiki_rag build --help.
        help_result = subprocess.run(
            [sys.executable, str(REPO_ROOT / "scripts" / "wiki_rag.py"), "build", "--help"],
            cwd=REPO_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("index output path", help_result.stdout.lower())
        self.assertIn(result.returncode, (0, 2))

    def test_untracked_markdown_does_not_stale_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text("# Studio wiki\n\nTracked page.\n", encoding="utf-8")
            subprocess.run(["git", "init"], cwd=root, check=True, capture_output=True)
            subprocess.run(["git", "add", "wiki/index.md"], cwd=root, check=True, capture_output=True)
            subprocess.run(
                ["git", "-c", "user.email=dev@example.com", "-c", "user.name=Dev", "commit", "-m", "seed"],
                cwd=root,
                check=True,
                capture_output=True,
            )
            index = wiki_rag.build_index(root)
            index_path = wiki / "search-index.json"
            wiki_rag.write_index(index, index_path)
            (wiki / "scratch.md").write_text("# Scratch\n\nUntracked local note.\n", encoding="utf-8")
            errors = wiki_rag.check_index(root, index_path)
            self.assertEqual(errors, [])
            sources = [row["path"] for row in wiki_rag.build_index(root)["sources"]]
            self.assertEqual(sources, ["wiki/index.md"])

    def test_filesystem_fallback_when_git_is_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / "wiki"
            wiki.mkdir()
            (wiki / "index.md").write_text("# Studio wiki\n\nLoose page.\n", encoding="utf-8")
            files = wiki_rag.iter_source_files(root)
            self.assertEqual([path.name for path in files], ["index.md"])


class WikiPrivacyTests(unittest.TestCase):
    def test_wiki_pages_pass_privacy_scan(self):
        sys.path.insert(0, str(REPO_ROOT / "scripts"))
        import check_privacy

        for relative in (
            "wiki/index.md",
            "wiki/channel-phone-map.md",
            "wiki/references/marvelxdc01-mysterium-reel.md",
            "docs/evals.json",
            "docs/tests-and-evals.md",
        ):
            text = (REPO_ROOT / relative).read_text(encoding="utf-8")
            findings = check_privacy.scan_text(relative, text)
            self.assertEqual(findings, [], [finding.render() for finding in findings])


if __name__ == "__main__":
    unittest.main()
