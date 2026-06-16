#!/usr/bin/env python3
"""MCP stdio server for local wiki inspection and ingestion."""

from __future__ import annotations

import json
import sys
from enum import Enum
from pathlib import Path
from typing import Any, Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field, field_validator

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ingest import DEFAULT_RAW_DIR, DEFAULT_WIKI_DIR, ingest  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
mcp = FastMCP("llm_wiki_mcp")


class ResponseFormat(str, Enum):
    markdown = "markdown"
    json = "json"


class ListPagesInput(BaseModel):
    """Input for listing wiki pages."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    limit: int = Field(default=20, ge=1, le=100, description="Maximum number of pages to return.")
    offset: int = Field(default=0, ge=0, description="Number of pages to skip.")
    response_format: ResponseFormat = Field(default=ResponseFormat.markdown, description="Output format.")


class ReadPageInput(BaseModel):
    """Input for reading a wiki page."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    slug_or_path: str = Field(..., min_length=1, max_length=120, description="Page slug or wiki file name.")
    response_format: ResponseFormat = Field(default=ResponseFormat.markdown, description="Output format.")

    @field_validator("slug_or_path")
    @classmethod
    def validate_slug_or_path(cls, value: str) -> str:
        if "/" in value or "\\" in value or ".." in value:
            raise ValueError("Use a page slug or file name only, not a path.")
        return value


class SearchInput(BaseModel):
    """Input for searching wiki pages."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    query: str = Field(..., min_length=2, max_length=120, description="Search text.")
    limit: int = Field(default=10, ge=1, le=50, description="Maximum number of matches to return.")
    response_format: ResponseFormat = Field(default=ResponseFormat.markdown, description="Output format.")


class GraphInput(BaseModel):
    """Input for reading the wiki graph."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    node_type: Optional[str] = Field(default=None, description="Optional node type filter: page or tag.")
    response_format: ResponseFormat = Field(default=ResponseFormat.json, description="Output format.")

    @field_validator("node_type")
    @classmethod
    def validate_node_type(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in {"page", "tag"}:
            raise ValueError("node_type must be page or tag.")
        return value


class IngestRawDocumentInput(BaseModel):
    """Input for adding a raw document and rebuilding the wiki."""

    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    filename: str = Field(..., min_length=1, max_length=120, description="File name under raw/, such as my-note.md.")
    content: str = Field(..., min_length=1, max_length=200000, description="Markdown or plain-text source content.")

    @field_validator("filename")
    @classmethod
    def validate_filename(cls, value: str) -> str:
        path = Path(value)
        if path.is_absolute() or path.name != value or ".." in value:
            raise ValueError("filename must be a single file name inside raw/.")
        if path.suffix.lower() not in {".md", ".txt"}:
            raise ValueError("filename must end with .md or .txt.")
        return value


def _json(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _read_index() -> dict[str, Any]:
    path = DEFAULT_WIKI_DIR / "index.json"
    if not path.exists():
        ingest(DEFAULT_RAW_DIR, DEFAULT_WIKI_DIR)
    return json.loads(path.read_text(encoding="utf-8"))


def _read_graph() -> dict[str, Any]:
    path = DEFAULT_WIKI_DIR / "graph.json"
    if not path.exists():
        ingest(DEFAULT_RAW_DIR, DEFAULT_WIKI_DIR)
    return json.loads(path.read_text(encoding="utf-8"))


def _format_pages(items: list[dict[str, Any]], total: int, offset: int) -> str:
    lines = [f"# Wiki Pages ({len(items)} of {total})", ""]
    for item in items:
        tags = ", ".join(item.get("tags", []))
        lines.extend(
            [
                f"## {item['title']} (`{item['slug']}`)",
                f"- Source: `{item['source']}`",
                f"- Tags: {tags}",
                f"- Summary: {item.get('summary', '')}",
                "",
            ]
        )
    next_offset = offset + len(items)
    if next_offset < total:
        lines.append(f"Next offset: {next_offset}")
    return "\n".join(lines).strip()


@mcp.tool(
    name="llm_wiki_list_pages",
    annotations={
        "title": "List LLM Wiki Pages",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def llm_wiki_list_pages(params: ListPagesInput) -> str:
    """List generated wiki pages with pagination.

    Args:
        params: ListPagesInput with limit, offset, and response_format.

    Returns:
        Markdown or JSON containing total count, pagination fields, and page metadata.
    """

    index = _read_index()
    pages = index.get("pages", [])
    items = pages[params.offset : params.offset + params.limit]
    response = {
        "total": len(pages),
        "count": len(items),
        "offset": params.offset,
        "has_more": params.offset + len(items) < len(pages),
        "next_offset": params.offset + len(items) if params.offset + len(items) < len(pages) else None,
        "pages": items,
    }
    if params.response_format == ResponseFormat.json:
        return _json(response)
    return _format_pages(items, response["total"], params.offset)


@mcp.tool(
    name="llm_wiki_read_page",
    annotations={
        "title": "Read LLM Wiki Page",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def llm_wiki_read_page(params: ReadPageInput) -> str:
    """Read a generated wiki page by slug or file name.

    Args:
        params: ReadPageInput with slug_or_path and response_format.

    Returns:
        Markdown page content or JSON containing metadata and content.
    """

    name = params.slug_or_path
    file_name = name if name.endswith(".md") else f"{name}.md"
    page_path = DEFAULT_WIKI_DIR / file_name
    if not page_path.exists():
        return f"Error: Wiki page '{name}' was not found. Use llm_wiki_list_pages to find valid slugs."
    content = page_path.read_text(encoding="utf-8")
    if params.response_format == ResponseFormat.json:
        return _json({"path": page_path.relative_to(REPO_ROOT).as_posix(), "content": content})
    return content


@mcp.tool(
    name="llm_wiki_search",
    annotations={
        "title": "Search LLM Wiki",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def llm_wiki_search(params: SearchInput) -> str:
    """Search generated wiki pages by title, summary, tags, and content.

    Args:
        params: SearchInput with query, limit, and response_format.

    Returns:
        Markdown or JSON search results ordered by simple relevance score.
    """

    query = params.query.lower()
    index = _read_index()
    matches: list[dict[str, Any]] = []
    for item in index.get("pages", []):
        page_path = DEFAULT_WIKI_DIR / item["path"]
        content = page_path.read_text(encoding="utf-8") if page_path.exists() else ""
        haystack = " ".join(
            [
                item.get("title", ""),
                item.get("summary", ""),
                " ".join(item.get("tags", [])),
                content,
            ]
        ).lower()
        score = haystack.count(query)
        if score:
            matches.append({**item, "score": score})
    matches.sort(key=lambda item: item["score"], reverse=True)
    matches = matches[: params.limit]
    if params.response_format == ResponseFormat.json:
        return _json({"query": params.query, "count": len(matches), "results": matches})
    if not matches:
        return f"No wiki pages matched '{params.query}'."
    lines = [f"# Search Results: {params.query}", ""]
    for item in matches:
        lines.extend(
            [
                f"## {item['title']} (`{item['slug']}`)",
                f"- Score: {item['score']}",
                f"- Source: `{item['source']}`",
                f"- Summary: {item.get('summary', '')}",
                "",
            ]
        )
    return "\n".join(lines).strip()


@mcp.tool(
    name="llm_wiki_get_graph",
    annotations={
        "title": "Get LLM Wiki Graph",
        "readOnlyHint": True,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def llm_wiki_get_graph(params: GraphInput) -> str:
    """Return the generated wiki graph used by the visual viewer.

    Args:
        params: GraphInput with optional node_type and response_format.

    Returns:
        JSON or Markdown containing graph nodes and edges.
    """

    graph = _read_graph()
    if params.node_type:
        allowed_ids = {node["id"] for node in graph["nodes"] if node.get("type") == params.node_type}
        graph = {
            "nodes": [node for node in graph["nodes"] if node["id"] in allowed_ids],
            "edges": [
                edge
                for edge in graph["edges"]
                if edge["source"] in allowed_ids or edge["target"] in allowed_ids
            ],
        }
    if params.response_format == ResponseFormat.markdown:
        return "\n".join(
            [
                "# Wiki Graph",
                "",
                f"- Nodes: {len(graph['nodes'])}",
                f"- Edges: {len(graph['edges'])}",
                "",
                "Use JSON format for full graph data.",
            ]
        )
    return _json(graph)


@mcp.tool(
    name="llm_wiki_ingest_raw_document",
    annotations={
        "title": "Ingest Raw Wiki Document",
        "readOnlyHint": False,
        "destructiveHint": False,
        "idempotentHint": True,
        "openWorldHint": False,
    },
)
async def llm_wiki_ingest_raw_document(params: IngestRawDocumentInput) -> str:
    """Add or update a raw source document and rebuild the wiki.

    Args:
        params: IngestRawDocumentInput with filename and content.

    Returns:
        JSON containing the written source path and rebuilt page count.
    """

    DEFAULT_RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = DEFAULT_RAW_DIR / params.filename
    target.write_text(params.content, encoding="utf-8")
    result = ingest(DEFAULT_RAW_DIR, DEFAULT_WIKI_DIR)
    return _json(
        {
            "status": "ok",
            "source": target.relative_to(REPO_ROOT).as_posix(),
            "pages": result["index"]["count"],
        }
    )


if __name__ == "__main__":
    mcp.run()

