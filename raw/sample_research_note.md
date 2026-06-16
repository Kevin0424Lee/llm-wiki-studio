# Local Knowledge Workflow

This note records the operating pattern for a small personal knowledge base. The goal is to make raw notes easy to reuse without exposing private source material or depending on a hosted service.

The workflow has three stages:

- Capture one focused source document in the `raw/` directory.
- Generate a traceable wiki page with summary, tags, and source path.
- Inspect the page and relationship graph in the local viewer.

Useful constraints:

- Keep each page focused on one reusable concept.
- Prefer short summaries and concrete tags.
- Link related pages through shared terms instead of manually drawing a graph.
- Keep private credentials outside the repository.

The most important validation step is visual: after ingestion, open the viewer and confirm that the page list, page body, tags, and graph all render from generated files.

