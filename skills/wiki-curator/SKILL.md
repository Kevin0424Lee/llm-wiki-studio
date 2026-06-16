---
name: wiki-curator
description: Convert raw personal notes into traceable wiki pages with summaries, tags, and relationship links.
---

# Wiki Curator Skill

Use this skill when a user asks an agent to add material to this LLM Wiki Studio repository.

## Workflow

1. Read `RULES.md` and `context/PROJECT_CONTEXT.md`.
2. Put user-provided source material in `raw/` as Markdown or plain text.
3. Run `python tools/ingest.py` from the repository root.
4. Inspect `wiki/index.json` and the generated page in `wiki/`.
5. Use `tools/viewer.py` to verify the page appears in the viewer.

## Page Quality Rules

- Keep the title specific and human-readable.
- Keep the summary short enough to scan.
- Use tags that would help future retrieval.
- Preserve the source path.
- Do not invent facts that are not present in the raw source.
- If the source is incomplete, mark the gap in the summary instead of filling it with guesses.

## MCP Usage

When the MCP server is available, prefer these tools:

- `llm_wiki_ingest_raw_document` to add or update a raw document.
- `llm_wiki_search` to find related material.
- `llm_wiki_get_graph` to inspect relationships.
- `llm_wiki_read_page` to verify generated content.

