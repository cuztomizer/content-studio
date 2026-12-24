#!/usr/bin/env python3
"""Zero-cost Markdown/JSON retrieval for the studio wiki.

Python 3 standard library only. Chunks Markdown by heading, indexes selected
JSON knowledge files, and ranks chunks with Okapi BM25.

Usage:
  python3 scripts/wiki_rag.py build
  python3 scripts/wiki_rag.py query "mysterium framing eval" --top-k 5 --json
  python3 scripts/wiki_rag.py check
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable


REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INDEX = REPO_ROOT / "wiki" / "search-index.json"
SCHEMA_VERSION = "1.0.0"
BM25_K1 = 1.5
BM25_B = 0.75
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
TOKEN_RE = re.compile(r"[a-z0-9]+(?:'[a-z0-9]+)?")
FRONTMATTER_RE = re.compile(r"\A---\s*\n(.*?)\n---\s*\n?", re.DOTALL)

SOURCE_GLOBS = (
    "wiki/**/*.md",
    "docs/*.md",
    "docs/evals.json",
    "channels/**/*.md",
    "channels/**/channel.json",
    "pipelines/**/*.md",
    "personas/**/*.md",
)
SKIP_NAMES = {"search-index.json"}


def repo_root() -> Path:
    return REPO_ROOT


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def fold_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(fold_accents(text).lower())


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw = match.group(1)
    body = text[match.end() :]
    data: dict[str, Any] = {}
    current_list_key: str | None = None
    for line in raw.splitlines():
        if not line.strip():
            continue
        if current_list_key and re.match(r"^\s*-\s+", line):
            data.setdefault(current_list_key, [])
            if isinstance(data[current_list_key], list):
                data[current_list_key].append(line.split("-", 1)[1].strip().strip("'\""))
            continue
        current_list_key = None
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        key = key.strip()
        value = value.strip()
        if not value:
            data[key] = []
            current_list_key = key
            continue
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            data[key] = [item.strip().strip("'\"") for item in inner.split(",") if item.strip()]
            continue
        data[key] = value.strip("'\"")
    return data, body


def _tags_from_frontmatter(frontmatter: dict[str, Any]) -> list[str]:
    tags = frontmatter.get("tags") or []
    if isinstance(tags, str):
        return [part.strip() for part in tags.split(",") if part.strip()]
    if isinstance(tags, list):
        return [str(tag).strip() for tag in tags if str(tag).strip()]
    return []


def chunk_markdown(path: str, text: str) -> list[dict[str, Any]]:
    frontmatter, body = parse_frontmatter(text)
    tags = _tags_from_frontmatter(frontmatter)
    title = str(frontmatter.get("title") or Path(path).stem)
    lines = body.splitlines()
    chunks: list[dict[str, Any]] = []
    breadcrumb: list[str] = []
    current_heading = title
    current_level = 0
    buf: list[str] = []

    def flush() -> None:
        content = "\n".join(buf).strip()
        if not content:
            return
        heading_path = breadcrumb[:] or [current_heading]
        chunk_id = f"{path}#{slugify(heading_path[-1])}-{len(chunks)+1}"
        chunks.append(
            {
                "id": chunk_id,
                "path": path,
                "heading": heading_path[-1],
                "breadcrumb": heading_path,
                "level": current_level,
                "tags": tags,
                "frontmatter": {k: v for k, v in frontmatter.items() if k != "tags"},
                "text": content,
            }
        )

    in_fence = False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            buf.append(line)
            continue
        match = None if in_fence else HEADING_RE.match(line)
        if match:
            flush()
            buf = [line]
            level = len(match.group(1))
            heading = match.group(2).strip()
            breadcrumb = breadcrumb[: level - 1]
            breadcrumb.append(heading)
            current_heading = heading
            current_level = level
            continue
        buf.append(line)
    flush()
    if not chunks:
        chunks.append(
            {
                "id": f"{path}#document-1",
                "path": path,
                "heading": title,
                "breadcrumb": [title],
                "level": 0,
                "tags": tags,
                "frontmatter": {k: v for k, v in frontmatter.items() if k != "tags"},
                "text": body.strip() or title,
            }
        )
    return chunks


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or "section"


def chunk_json(path: str, text: str) -> list[dict[str, Any]]:
    data = json.loads(text)
    tags = ["json", Path(path).stem]
    chunks: list[dict[str, Any]] = []

    def add(heading: str, payload: Any, extra_tags: Iterable[str] = ()) -> None:
        rendered = json.dumps(payload, indent=2, ensure_ascii=False)
        chunks.append(
            {
                "id": f"{path}#{slugify(heading)}-{len(chunks)+1}",
                "path": path,
                "heading": heading,
                "breadcrumb": [Path(path).name, heading],
                "level": 1,
                "tags": tags + [tag for tag in extra_tags if tag],
                "frontmatter": {},
                "text": rendered,
            }
        )

    if path.endswith("evals.json") and isinstance(data, dict):
        meta = {k: v for k, v in data.items() if k != "tests"}
        add("registry", meta, ["evals"])
        for test in data.get("tests") or []:
            if not isinstance(test, dict):
                continue
            eval_id = str(test.get("id") or "eval")
            title = str(test.get("title") or eval_id)
            add(f"{eval_id} {title}", test, ["evals", eval_id.lower()])
        return chunks

    if isinstance(data, dict):
        add(Path(path).name, data, [Path(path).parent.name])
        return chunks

    add(Path(path).name, data)
    return chunks


def matches_source_path(relative: str) -> bool:
    path = Path(relative)
    if path.name in SKIP_NAMES:
        return False
    posix = path.as_posix()
    if posix == "docs/evals.json":
        return True
    if posix.startswith("wiki/") and posix.endswith(".md"):
        return True
    if posix.startswith("docs/") and posix.count("/") == 1 and posix.endswith(".md"):
        return True
    if posix.startswith("channels/") and (posix.endswith(".md") or posix.endswith("/channel.json")):
        return True
    if posix.startswith("pipelines/") and posix.endswith(".md"):
        return True
    if posix.startswith("personas/") and posix.endswith(".md"):
        return True
    return False


def git_tracked_files(root: Path) -> list[str] | None:
    try:
        result = subprocess.run(
            ["git", "ls-files", "-z"],
            cwd=root,
            check=True,
            capture_output=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError, OSError):
        return None
    return [item.decode("utf-8") for item in result.stdout.split(b"\0") if item]


def iter_source_files(root: Path) -> list[Path]:
    found: dict[str, Path] = {}
    tracked = git_tracked_files(root)
    if tracked is not None:
        candidates = tracked
    else:
        candidates = []
        for pattern in SOURCE_GLOBS:
            for path in root.glob(pattern):
                if path.is_file():
                    candidates.append(path.relative_to(root).as_posix())
    for relative in candidates:
        if not matches_source_path(relative):
            continue
        path = root / relative
        if path.is_file():
            found[relative] = path
    return [found[key] for key in sorted(found)]


def chunk_file(root: Path, path: Path) -> list[dict[str, Any]]:
    relative = path.relative_to(root).as_posix()
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".json":
        return chunk_json(relative, text)
    return chunk_markdown(relative, text)


def build_index(root: Path | None = None) -> dict[str, Any]:
    root = root or REPO_ROOT
    sources = []
    chunks: list[dict[str, Any]] = []
    for path in iter_source_files(root):
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        sources.append({"path": relative, "sha256": sha256_text(text)})
        chunks.extend(chunk_file(root, path))

    doc_tokens = [tokenize(chunk["text"] + " " + " ".join(chunk["breadcrumb"]) + " " + " ".join(chunk["tags"])) for chunk in chunks]
    doc_len = [len(tokens) for tokens in doc_tokens]
    avgdl = (sum(doc_len) / len(doc_len)) if doc_len else 0.0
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
        "schema_version": SCHEMA_VERSION,
        "k1": BM25_K1,
        "b": BM25_B,
        "chunk_count": len(chunks),
        "avgdl": round(avgdl, 6),
        "sources": sources,
        "chunks": [
            {
                "id": chunk["id"],
                "path": chunk["path"],
                "heading": chunk["heading"],
                "breadcrumb": chunk["breadcrumb"],
                "level": chunk["level"],
                "tags": chunk["tags"],
                "frontmatter": chunk["frontmatter"],
                "text": chunk["text"],
                "length": doc_len[i],
            }
            for i, chunk in enumerate(chunks)
        ],
        "postings": postings,
    }


def write_index(index: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(index, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def load_index(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def bm25_idf(n_docs: int, df: int) -> float:
    return math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)


def score_query(index: dict[str, Any], query: str) -> list[tuple[int, float]]:
    tokens = tokenize(query)
    if not tokens:
        return []
    chunks = index.get("chunks") or []
    n_docs = len(chunks)
    if n_docs == 0:
        return []
    avgdl = float(index.get("avgdl") or 0.0) or 1.0
    k1 = float(index.get("k1") or BM25_K1)
    b = float(index.get("b") or BM25_B)
    postings = index.get("postings") or {}
    scores = [0.0] * n_docs
    for token in tokens:
        postings_for_token = postings.get(token) or []
        df = len(postings_for_token)
        if df <= 0:
            continue
        idf = bm25_idf(n_docs, df)
        for idx, freq in postings_for_token:
            length = float(chunks[idx].get("length") or 0) or 1.0
            denom = freq + k1 * (1.0 - b + b * (length / avgdl))
            scores[idx] += idf * (freq * (k1 + 1.0) / denom)
    ranked = [(idx, score) for idx, score in enumerate(scores) if score > 0]
    ranked.sort(key=lambda item: (-item[1], chunks[item[0]]["path"], chunks[item[0]]["id"]))
    return ranked


def snippet(text: str, limit: int = 360) -> str:
    compact = re.sub(r"\s+", " ", text).strip()
    if len(compact) <= limit:
        return compact
    return compact[: limit - 1].rstrip() + "…"


def query_index(index: dict[str, Any], query: str, top_k: int = 5) -> list[dict[str, Any]]:
    hits = []
    for idx, score in score_query(index, query)[: max(top_k, 0)]:
        chunk = index["chunks"][idx]
        hits.append(
            {
                "id": chunk["id"],
                "path": chunk["path"],
                "heading": chunk["heading"],
                "breadcrumb": chunk["breadcrumb"],
                "tags": chunk.get("tags") or [],
                "score": round(float(score), 6),
                "citation": f"{chunk['path']} :: {' > '.join(chunk['breadcrumb'])}",
                "snippet": snippet(chunk["text"]),
            }
        )
    return hits


def index_fingerprint(index: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": index.get("schema_version"),
        "k1": index.get("k1"),
        "b": index.get("b"),
        "chunk_count": index.get("chunk_count"),
        "avgdl": index.get("avgdl"),
        "sources": index.get("sources"),
        "chunks": [
            {
                "id": chunk.get("id"),
                "path": chunk.get("path"),
                "heading": chunk.get("heading"),
                "breadcrumb": chunk.get("breadcrumb"),
                "tags": chunk.get("tags"),
                "text": chunk.get("text"),
                "length": chunk.get("length"),
            }
            for chunk in index.get("chunks") or []
        ],
        "postings": index.get("postings"),
    }


def check_index(root: Path, index_path: Path) -> list[str]:
    errors: list[str] = []
    if not index_path.exists():
        return [f"missing index: {index_path}"]
    try:
        current = load_index(index_path)
    except json.JSONDecodeError as exc:
        return [f"{index_path}: {exc}"]
    fresh = build_index(root)
    if index_fingerprint(current) != index_fingerprint(fresh):
        errors.append(
            f"{index_path.relative_to(root).as_posix()} is stale; run python3 scripts/wiki_rag.py build"
        )
    return errors


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build and query the studio wiki BM25 index.")
    parser.add_argument("--root", type=Path, default=None, help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="rebuild wiki/search-index.json")
    build.add_argument("--out", type=Path, default=None, help="index output path")

    query = sub.add_parser("query", help="rank chunks for a query")
    query.add_argument("text", help="query text")
    query.add_argument("--top-k", type=int, default=5)
    query.add_argument("--json", action="store_true", help="print JSON hits")
    query.add_argument("--index", type=Path, default=None)

    check = sub.add_parser("check", help="fail if the committed index is stale")
    check.add_argument("--index", type=Path, default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    root = args.root.resolve() if args.root else REPO_ROOT
    default_index = root / "wiki" / "search-index.json"

    if args.command == "build":
        out = args.out if args.out else default_index
        if not out.is_absolute():
            out = (root / out).resolve()
        index = build_index(root)
        write_index(index, out)
        print(f"wrote {out} ({index['chunk_count']} chunks from {len(index['sources'])} files)")
        return 0

    if args.command == "check":
        index_path = args.index if args.index else default_index
        if not index_path.is_absolute():
            index_path = (root / index_path).resolve()
        errors = check_index(root, index_path)
        if errors:
            for error in errors:
                print(error, file=sys.stderr)
            return 1
        print(f"index fresh: {index_path}")
        return 0

    index_path = args.index if args.index else default_index
    if not index_path.is_absolute():
        index_path = (root / index_path).resolve()
    if not index_path.exists():
        print(f"missing index: {index_path}; run python3 scripts/wiki_rag.py build", file=sys.stderr)
        return 1
    index = load_index(index_path)
    hits = query_index(index, args.text, top_k=args.top_k)
    if args.json:
        json.dump({"query": args.text, "top_k": args.top_k, "hits": hits}, sys.stdout, indent=2, ensure_ascii=False)
        sys.stdout.write("\n")
        return 0
    if not hits:
        print("no hits")
        return 0
    for rank, hit in enumerate(hits, start=1):
        print(f"{rank}. {hit['score']:.4f}  {hit['citation']}")
        print(f"   {hit['snippet']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
