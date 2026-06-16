# Project Context

LLM Wiki Studio is a local knowledge-base scaffold. It turns plain text or Markdown documents into generated wiki pages, an index, and a relationship graph.

The repository has three responsibilities:

- Harness: agent rules, project context, and a reusable wiki-curator skill.
- LLM Wiki: `raw/`, `wiki/`, and `schema/` assets for a cloneable personal wiki.
- Visualization Tool: a local viewer plus an MCP server that agents can use to inspect and update the wiki.

The expected workflow is:

1. Put one or more `.md` or `.txt` documents in `raw/`.
2. Run `python tools/ingest.py`.
3. Run `python tools/viewer.py`.
4. Inspect the generated wiki at `http://127.0.0.1:8000/viewer/`.

Generated pages are intentionally simple Markdown so they can be reviewed, edited, or moved to another static site generator later.

