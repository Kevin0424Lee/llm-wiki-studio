# Agent Operating Rules

These rules define how an agent should operate inside this repository.

1. Keep all private knowledge in `raw/` unless the user explicitly asks to publish it.
2. Generate public wiki output only through `tools/ingest.py` or the MCP tool `llm_wiki_ingest_raw_document`.
3. Do not store API keys, access tokens, passwords, or private credentials in this repository.
4. Preserve source traceability. Every generated wiki page must include its source file path.
5. Prefer concise summaries, concrete tags, and explicit relationships between notes.
6. Before changing generated files, rebuild from raw sources instead of hand-editing `wiki/`.
7. When asked to explain the wiki, cite the generated page slug and source path.
8. Keep MCP operations local to this repository. Reject absolute paths and parent-directory traversal.

