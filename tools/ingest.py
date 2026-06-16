#!/usr/bin/env python3
"""Build a local Markdown wiki and graph from raw text documents."""

from __future__ import annotations

import argparse
import json
import re
import hashlib
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RAW_DIR = REPO_ROOT / "raw"
DEFAULT_WIKI_DIR = REPO_ROOT / "wiki"
SUPPORTED_EXTENSIONS = {".md", ".txt"}
STOPWORDS = {
    "about",
    "after",
    "also",
    "and",
    "are",
    "for",
    "from",
    "has",
    "into",
    "the",
    "this",
    "that",
    "with",
    "without",
    "your",
    "것은",
    "그리고",
    "대한",
    "에서",
    "으로",
    "있는",
}


@dataclass(frozen=True)
class WikiPage:
    slug: str
    title: str
    source: str
    path: str
    summary: str
    tags: list[str]
    generated_at: str
    body: str

    def to_index_item(self) -> dict[str, object]:
        return {
            "slug": self.slug,
            "title": self.title,
            "source": self.source,
            "path": self.path,
            "summary": self.summary,
            "tags": self.tags,
            "generated_at": self.generated_at,
        }


def slugify(value: str) -> str:
    lowered = value.lower()
    replaced = re.sub(r"[^a-z0-9가-힣]+", "-", lowered).strip("-")
    ascii_slug = re.sub(r"[^a-z0-9-]", "", replaced)
    if ascii_slug:
        return ascii_slug[:80].strip("-") or "page"
    digest = hashlib.sha1(value.encode("utf-8")).hexdigest()[:10]
    return f"page-{digest}"


def raw_documents(raw_dir: Path) -> list[Path]:
    if not raw_dir.exists():
        return []
    return sorted(
        path
        for path in raw_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    )


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")


def title_from_text(path: Path, text: str) -> str:
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            title = stripped.lstrip("#").strip()
            if title:
                return title
    return path.stem.replace("-", " ").replace("_", " ").title()


def paragraphs(text: str) -> list[str]:
    blocks = re.split(r"\n\s*\n", text)
    clean: list[str] = []
    for block in blocks:
        lines = [line.strip() for line in block.splitlines()]
        filtered = [
            line
            for line in lines
            if line and not line.startswith("#") and not line.startswith("---")
        ]
        if filtered:
            clean.append(" ".join(filtered))
    return clean


def summarize(text: str) -> str:
    paras = paragraphs(text)
    if not paras:
        return "No summary could be generated because the source document is empty."
    summary = " ".join(paras[:2])
    return summary[:700].rstrip()


def extract_terms(text: str, limit: int = 8) -> list[str]:
    words = re.findall(r"[A-Za-z][A-Za-z0-9-]{2,}|[가-힣]{2,}", text.lower())
    filtered = [word.strip("-") for word in words if word not in STOPWORDS and len(word.strip("-")) > 1]
    counts = Counter(filtered)
    terms = [word for word, _count in counts.most_common(limit)]
    return terms or ["note"]


def key_points(text: str, terms: Iterable[str]) -> list[str]:
    lines = [line.strip("-* ").strip() for line in text.splitlines()]
    bullets = [line for line in lines if line and len(line) > 10 and not line.startswith("#")]
    if bullets:
        return bullets[:5]
    return [f"Related concept: {term}" for term in list(terms)[:5]]


def frontmatter(page: WikiPage) -> str:
    tags = ", ".join(page.tags)
    return "\n".join(
        [
            "---",
            f"title: {page.title}",
            f"source: {page.source}",
            f"generated_at: {page.generated_at}",
            f"tags: [{tags}]",
            "---",
            "",
        ]
    )


def render_page(source_path: Path, wiki_dir: Path, generated_at: str, slug: str) -> WikiPage:
    text = read_text(source_path)
    title = title_from_text(source_path, text)
    source_rel = source_path.relative_to(REPO_ROOT).as_posix()
    wiki_path = f"{slug}.md"
    summary = summarize(text)
    tags = extract_terms(text, limit=8)
    points = key_points(text, tags)
    body_lines = [
        f"# {title}",
        "",
        "## Summary",
        "",
        summary,
        "",
        "## Key Concepts",
        "",
        *[f"- {point}" for point in points],
        "",
        "## Tags",
        "",
        ", ".join(f"`{tag}`" for tag in tags),
        "",
        "## Source",
        "",
        f"- `{source_rel}`",
        "",
    ]
    page = WikiPage(
        slug=slug,
        title=title,
        source=source_rel,
        path=wiki_path,
        summary=summary,
        tags=tags,
        generated_at=generated_at,
        body="\n".join(body_lines),
    )
    (wiki_dir / wiki_path).write_text(frontmatter(page) + page.body, encoding="utf-8")
    return page


def build_graph(pages: list[WikiPage]) -> dict[str, list[dict[str, object]]]:
    nodes: list[dict[str, object]] = []
    edges: list[dict[str, object]] = []
    tag_ids: set[str] = set()

    for page in pages:
        nodes.append({"id": page.slug, "label": page.title, "type": "page"})
        for tag in page.tags:
            tag_id = f"tag:{tag}"
            if tag_id not in tag_ids:
                tag_ids.add(tag_id)
                nodes.append({"id": tag_id, "label": tag, "type": "tag"})
            edges.append({"source": page.slug, "target": tag_id, "type": "has_tag", "weight": 1})

    for left, right in combinations(pages, 2):
        overlap = sorted(set(left.tags).intersection(right.tags))
        if len(overlap) >= 2:
            edges.append(
                {
                    "source": left.slug,
                    "target": right.slug,
                    "type": "related",
                    "weight": len(overlap),
                }
            )

    return {"nodes": nodes, "edges": edges}


def ingest(raw_dir: Path = DEFAULT_RAW_DIR, wiki_dir: Path = DEFAULT_WIKI_DIR) -> dict[str, object]:
    raw_dir = raw_dir.resolve()
    wiki_dir = wiki_dir.resolve()
    wiki_dir.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()

    pages: list[WikiPage] = []
    used_slugs: set[str] = set()
    for path in raw_documents(raw_dir):
        base_slug = slugify(path.stem)
        slug = base_slug
        counter = 2
        while slug in used_slugs:
            slug = f"{base_slug}-{counter}"
            counter += 1
        used_slugs.add(slug)
        pages.append(render_page(source_path=path, wiki_dir=wiki_dir, generated_at=generated_at, slug=slug))
    index = {
        "generated_at": generated_at,
        "count": len(pages),
        "pages": [page.to_index_item() for page in pages],
    }
    graph = build_graph(pages)
    (wiki_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8")
    (wiki_dir / "graph.json").write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"index": index, "graph": graph}


def main() -> int:
    parser = argparse.ArgumentParser(description="Build wiki pages from raw Markdown or text documents.")
    parser.add_argument("--raw", default=str(DEFAULT_RAW_DIR), help="Raw source directory.")
    parser.add_argument("--wiki", default=str(DEFAULT_WIKI_DIR), help="Generated wiki output directory.")
    args = parser.parse_args()

    result = ingest(raw_dir=Path(args.raw), wiki_dir=Path(args.wiki))
    print(
        json.dumps(
            {
                "status": "ok",
                "pages": result["index"]["count"],
                "wiki": str(Path(args.wiki).resolve()),
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
