# matter-spec-mcp

MCP server exposing the Matter **Core Specification** (versions 1.4 / 1.4.2 / 1.5 / 1.5.1 / 1.6) to LLM agents, with every result grounded to exact PDF pages and sections — nothing is LLM-generated.

Intended use: analyzing Matter SDK / IoT app implementations for logic flaws and spec violations, where retrieved text must be verifiable against the original PDF.

## Layout

- `specifications/` — the Core Spec PDFs you download from the CSA (not distributed here, ignored by git)
- `corpus/<version>/` — preprocessed corpus built from those PDFs (ignored by git): `sections/*.txt` (one file per leaf-level section, paragraph-reflowed, `[p.N]` printed-page markers), `toc.json`, `requirements.jsonl`
- `corpus/manifest.json` — available versions; the server enumerates from it at startup
- `src/matter_spec_mcp/pipeline/` — PDF → corpus preprocessing
- `src/matter_spec_mcp/server.py` — FastMCP stdio server

## MCP tools

| Tool | Purpose |
| --- | --- |
| `get_toc(document, section_id?, depth?)` | Section tree with page ranges + sizes |
| `get_section(document, section_id, include_subsections?)` | Verbatim section text (100KB guard) |
| `get_page(document, page_label? \| pdf_page?)` | One page, straight from the PDF |
| `list_requirements(document, section_id?, polarity?, is_error_condition?)` | Normative SHALL/SHOULD/MAY sentences with `context_line` |
| `search_spec(query, document?, regex?, ignore_case?)` | Literal/regex search, no ranking |
| `get_pdf_path(document)` | Absolute PDF path + page-numbering offset |

Two page numberings are always reported: `pdf_page_*` (physical, for opening the PDF) and `page_label_*` (printed "Page N", for citations). `list_requirements` results are navigation hints — confirm applicability with `get_section` before relying on one.

## Setup

Download the Matter Core Specification PDFs from the
[CSA](https://csa-iot.org/developer-resource/specifications-download-request/)
into `specifications/`, then build one corpus version per PDF:

```sh
uv sync
uv run matter-spec-pipeline specifications/Matter-1.5-Core-Specification.pdf 1.5
uv run matter-spec-pipeline specifications/Matter-1.6-Core-Specification.pdf 1.6
```

The version id is any dotted number (`1.4`, `1.4.2`, ...). The pipeline
validates itself against the publisher's PDF bookmarks (levels 1-3 must match
exactly), reports any header/footer stripping anomalies and adds the version
to `corpus/manifest.json`. Restart the MCP server afterwards.

`uv run pytest` validates the pipeline against
`specifications/Matter-1.5-Core-Specification.pdf` and the built 1.5 corpus
(about a minute).

MatterLens starts the server itself (see `../tool.toml`). To use it on its
own, register it with an MCP client, e.g. Claude Code:

```sh
claude mcp add matter-spec -- uv --directory /path/to/source run matter-spec-mcp
```
