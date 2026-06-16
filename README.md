# LLM Wiki Studio

Clone this repository, place one note in `raw/`, run the ingest command, and open a local wiki with a searchable page list and knowledge graph.

The project is intentionally local-first. It does not require an API key and it does not send your documents to an external service.

## Package Contents

- `RULES.md` and `context/PROJECT_CONTEXT.md`: agent operating rules and project context.
- `skills/wiki-curator/SKILL.md`: reusable agent skill for turning raw notes into wiki pages.
- `raw/`: source documents to ingest.
- `wiki/`: generated wiki pages plus `index.json` and `graph.json`.
- `schema/`: JSON schemas for generated wiki data.
- `tools/ingest.py`: converts raw documents into wiki pages and graph data.
- `tools/mcp_server.py`: MCP stdio server that lets agents inspect, search, and update the wiki.
- `tools/viewer.py` and `viewer/index.html`: local viewer for the wiki and graph.
- `demo/`: rendered screenshot proof.

## Quick Start

Requirements:

- Python 3.10 or newer.
- `pip` for installing the optional MCP dependency.

```powershell
git clone <your-repo-url>
cd llm-wiki-studio
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Create your first source document:

```powershell
New-Item -ItemType Directory -Force raw
notepad raw\my-first-note.md
```

Use this minimal template:

```markdown
# My First Note

This note explains one topic I want in my personal wiki.

Key points:
- first point
- second point
- third point
```

Build the wiki:

```powershell
python tools\ingest.py
```

Open the viewer:

```powershell
python tools\viewer.py
```

Then open:

```text
http://127.0.0.1:8000/viewer/
```

## MCP Server

Run the MCP server over stdio:

```powershell
python tools\mcp_server.py
```

Example client configuration:

```json
{
  "mcpServers": {
    "llm-wiki-studio": {
      "command": "python",
      "args": ["tools/mcp_server.py"],
      "cwd": "C:/path/to/llm-wiki-studio"
    }
  }
}
```

### MCP Tools

- `llm_wiki_list_pages`: list generated wiki pages with pagination.
- `llm_wiki_read_page`: read one generated wiki page by slug or file name.
- `llm_wiki_search`: search titles, summaries, tags, and page content.
- `llm_wiki_get_graph`: return nodes and edges used by the visual graph.
- `llm_wiki_ingest_raw_document`: add or update one raw document and rebuild the wiki.

Suggested agent request:

```text
Use the llm-wiki-studio MCP server. Add this note as raw/my-topic.md, ingest it, then summarize the generated wiki page and graph links.
```

## Verification

Run these checks before publishing:

```powershell
python -m py_compile tools\ingest.py tools\viewer.py tools\mcp_server.py
python tools\ingest.py
python tools\viewer.py
```

Confirm that:

- `wiki/index.json` exists.
- `wiki/graph.json` exists.
- `http://127.0.0.1:8000/viewer/` shows the page list, content, tags, and graph.
- `demo/wiki-viewer.png` exists.

## Notes

- Do not commit `.env` files or private source notes unless you intend to publish them.
- The ingest step is deterministic and local. Re-running it updates `wiki/` from the current `raw/` files.
- The viewer is a static HTML page served by a tiny local Python HTTP server.

