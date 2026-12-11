"""MCP server exposing the preprocessed Matter Core Specification corpus.

Local stdio deployment (DESIGN §1): the agent shares a filesystem with the
corpus and the original PDFs, so every result carries document / section /
both page numberings / pdf_path for independent verification against the
source. Page numbers come in two systems: pdf_page_* are 1-based physical
pages (use these when opening pdf_path), page_label_* are the printed
"Page N" labels (use these when citing; body pages differ from physical by a
constant per-version offset).
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from .corpus import Corpus
from .pipeline.extract import extract_pages
from .pipeline.headings import flatten_lines
from .pipeline.sections import reflow_lines

corpus = Corpus()
_DOCS = ", ".join(corpus.doc_ids)

mcp = FastMCP(
    "matter-spec",
    instructions=(
        "Matter Core Specification retrieval with exact PDF grounding. "
        f"Available document versions: {_DOCS}. Typical flow: get_toc to "
        "navigate, get_section to read, list_requirements for normative "
        "SHALL/SHOULD/MAY statements (navigation hints — always confirm "
        "applicability conditions by reading the full section), get_page / "
        "the returned pdf_path to verify against the original PDF (tables "
        "and figures are best read from the PDF directly). "
        f"The corpus is plain text on disk at {corpus.root} — one file per "
        "section (<version>/sections/<section_id>.txt, paragraph-per-line), "
        "plus toc.json and requirements.jsonl per version. If you have "
        "filesystem access you can search it directly (rg/grep) instead of "
        "search_spec, e.g. for context lines, match counts, or unlimited "
        "results."
    ),
)

MAX_SECTION_CHARS = 100_000

# Optional string/int parameters use empty-string / 0 sentinels instead of
# None: `str | None` renders as an anyOf JSON schema that many clients display
# as type "unknown".
Document = Annotated[str, Field(description=f"Spec version, one of: {_DOCS}")]


def _grounding(document: str, node: dict) -> str:
    return (
        f"[document {document} | section {node['section_id']} | "
        f"pdf pages {node['pdf_page_start']}-{node['pdf_page_end']} (physical) | "
        f"printed pages {node['page_label_start']}-{node['page_label_end']} | "
        f"pdf: {corpus.pdf_path(document)}]"
    )


@mcp.tool(
    description=(
        f"Table of contents as an indented tree. document: one of {_DOCS}. "
        "Optionally rooted at section_id; depth levels shown (default 1 — "
        "drill into subtrees rather than raising depth on the whole tree). "
        "Each entry: [printed pages | own-content size | subsection count]; "
        "use the sizes to plan get_section calls."
    )
)
def get_toc(
    document: Document,
    section_id: Annotated[
        str,
        Field(description="Root the tree at this section (e.g. '4.14'); empty = whole document"),
    ] = "",
    depth: Annotated[
        int, Field(description="Number of levels to show below the root")
    ] = 1,
) -> str:
    corpus.check_doc(document)
    if section_id:
        index = corpus.section_index(document)
        if section_id not in index:
            raise ValueError(f"unknown section {section_id!r}")
        roots = [index[section_id]]
    else:
        roots = corpus.toc(document)

    offset = corpus.label_offset(document)
    out: list[str] = [
        f"document {document} | printed p.N = pdf page N+{offset} | "
        f"pdf: {corpus.pdf_path(document)}"
    ]
    omitted = False

    def fmt_size(n: int) -> str:
        return f"{n / 1000:.1f}k" if n >= 1000 else str(n)

    def walk(node: dict, level: int) -> None:
        nonlocal omitted
        n_sub = len(node["children"])
        parts = [f"p.{node['page_label_start']}-{node['page_label_end']}"]
        if node["char_count"]:
            parts.append(fmt_size(node["char_count"]))
        if n_sub:
            parts.append(f"{n_sub} sub")
        out.append(
            "  " * level
            + f"{node['section_id']}. {node['title']}  [{' | '.join(parts)}]"
        )
        if level + 1 < depth:
            for child in node["children"]:
                walk(child, level + 1)
        elif n_sub:
            omitted = True

    for r in roots:
        walk(r, 0)
    if omitted:
        out.append("(deeper levels omitted — pass section_id and/or raise depth)")
    return "\n".join(out)


@mcp.tool()
def get_section(
    document: Document,
    section_id: Annotated[
        str,
        Field(description="Section id from get_toc/search_spec, e.g. '4.4.1.1', 'A.2', '13.7#1'"),
    ],
    include_subsections: Annotated[
        bool,
        Field(description="Concatenate the whole subtree instead of just this section's own text"),
    ] = False,
) -> str:
    """Verbatim text of one section (leaf-granularity slices; [p.N] markers are
    printed page labels). include_subsections=True concatenates the whole
    subtree (refused above 100KB — narrow via get_toc instead)."""
    corpus.check_doc(document)
    index = corpus.section_index(document)
    if section_id not in index:
        raise ValueError(
            f"unknown section {section_id!r} in document {document}; "
            "use get_toc or search_spec to find section ids"
        )
    node = index[section_id]

    ids = [section_id]
    if include_subsections:
        def collect(n: dict) -> None:
            for c in n["children"]:
                ids.append(c["section_id"])
                collect(c)
        collect(node)
        total = sum(index[i]["char_count"] for i in ids)
        if total > MAX_SECTION_CHARS:
            listing = "\n".join(
                f"  {c['section_id']}. {c['title']} [{c['char_count']} chars, "
                f"{len(c['children'])} subsections]"
                for c in node["children"]
            )
            return (
                f"Subtree of {section_id} is {total} chars (> {MAX_SECTION_CHARS} limit). "
                f"Fetch children individually:\n{listing}"
            )

    parts = [_grounding(document, node)]
    for i in ids:
        if index[i]["char_count"] > 0 or not index[i]["children"]:
            parts.append(corpus.section_text(document, i))
        if i != section_id and index[i]["char_count"] == 0 and index[i]["children"]:
            parts.append(f"{i}. {index[i]['title']}\n")
    if not include_subsections and node["children"]:
        subs = ", ".join(c["section_id"] for c in node["children"])
        parts.append(f"(subsections not included: {subs})")
    return "\n".join(parts)


@mcp.tool()
def get_page(
    document: Document,
    page_label: Annotated[
        str,
        Field(description="Printed page number (the 'Page N' footer), body pages only"),
    ] = "",
    pdf_page: Annotated[
        int,
        Field(description="1-based physical PDF page (use for front-matter pages); 0 = unset"),
    ] = 0,
) -> str:
    """Text of a single PDF page, straight from the PDF (header/footer
    stripped, paragraphs reflowed). Give exactly one of page_label (printed
    "Page N") or pdf_page (1-based physical page)."""
    corpus.check_doc(document)
    if bool(page_label) == bool(pdf_page):
        raise ValueError("give exactly one of page_label / pdf_page")
    pdf = corpus.pdf_path(document)
    if not pdf_page:
        if not page_label.isdigit():
            raise ValueError(
                f"page_label {page_label!r} is not a numbered body page; "
                "front-matter pages (i, ii, ...) need pdf_page instead"
            )
        pdf_page = int(page_label) + corpus.label_offset(document)
    n_pages = corpus.documents[document]["pdf_pages"]
    if not 1 <= pdf_page <= n_pages:
        raise ValueError(f"pdf_page {pdf_page} out of range 1-{n_pages}")
    doc = extract_pages(str(pdf), page_numbers=[pdf_page])
    page = doc.pages[0]
    body = "\n".join(reflow_lines(flatten_lines(doc), page_markers=False))
    return (
        f"[document {document} | pdf page {pdf_page} (physical) | "
        f"printed page {page.page_label} | pdf: {pdf}]\n{body}"
    )


@mcp.tool()
def list_requirements(
    document: Document,
    section_id: Annotated[
        str,
        Field(description="Filter by section-id prefix (e.g. '4.4' includes '4.4.1.1'); empty = whole document"),
    ] = "",
    polarity: Annotated[
        str,
        Field(description="Filter: SHALL, SHALL NOT, SHOULD, SHOULD NOT, MAY, or MAY NOT; empty = all"),
    ] = "",
    is_error_condition: Annotated[
        str,
        Field(description="'true' = only error/rejection-branch requirements, 'false' = exclude them; empty = all"),
    ] = "",
    limit: Annotated[int, Field(description="Max records returned")] = 100,
    offset: Annotated[int, Field(description="Pagination offset into the match list")] = 0,
) -> str:
    """Normative sentences (uppercase SHALL/SHOULD/MAY [+NOT]) as JSON lines.
    These are navigation hints, not standalone facts — applicability often
    depends on surrounding context (see context_line); confirm with
    get_section before relying on one, especially for security judgments."""
    corpus.check_doc(document)
    reqs = corpus.requirements(document)
    if section_id:
        reqs = [
            r
            for r in reqs
            if r["section_id"] == section_id
            or r["section_id"].startswith((section_id + ".", section_id + "#"))
        ]
    if polarity:
        p = polarity.strip().upper()
        reqs = [r for r in reqs if p in r["polarity"]]
    if is_error_condition:
        if is_error_condition.lower() not in ("true", "false"):
            raise ValueError("is_error_condition must be 'true', 'false', or empty")
        want = is_error_condition.lower() == "true"
        reqs = [r for r in reqs if r["is_error_condition"] == want]

    total = len(reqs)
    window = reqs[offset : offset + limit]
    pdf = corpus.pdf_path(document)
    head = (
        f"{total} requirements match (showing {offset}-{offset + len(window)}) | "
        f"document {document} | pdf: {pdf}"
    )
    lines = [head] + [
        json.dumps({"document": document, **r}, ensure_ascii=False) for r in window
    ]
    return "\n".join(lines)


@mcp.tool(
    description=(
        "Literal (or regex) search over the section corpus — no ranking, "
        "exact matches only. Each hit is tagged with document, section id, "
        "and printed pages. Text is reflowed to one line per paragraph, so "
        "multi-word phrases match across original PDF line breaks. "
        f"Alternative: agents with filesystem access can rg/grep {corpus.root}"
        "/<version>/sections/ directly (filename = section id) for context "
        "lines, match counts, or results beyond max_results."
    )
)
def search_spec(
    query: Annotated[str, Field(description="Literal string, or a regex if regex=true")],
    document: Annotated[
        str,
        Field(description=f"Restrict to one version ({_DOCS}); empty = search all versions"),
    ] = "",
    regex: Annotated[bool, Field(description="Treat query as a ripgrep-style regex")] = False,
    ignore_case: Annotated[bool, Field(description="Case-insensitive matching")] = False,
    max_results: Annotated[
        int,
        Field(description="Overall hit cap; shared evenly across versions when searching all"),
    ] = 50,
) -> str:
    docs = [document] if document else corpus.doc_ids
    for d in docs:
        corpus.check_doc(d)

    hits: list[tuple[str, str, str]] = []  # (doc, section_id, line)
    truncated = False
    per_doc = max(1, max_results // len(docs))  # fair share across versions
    for d in docs:
        sec_dir = corpus.root / d / "sections"
        taken = 0
        for doc_id, sec, line in _grep(query, regex, ignore_case, d, sec_dir):
            if taken >= per_doc:
                truncated = True
                break
            hits.append((doc_id, sec, line))
            taken += 1

    if not hits:
        return f"no matches for {query!r} in {', '.join(docs)}"
    out = []
    for d, sec, line in hits:
        node = corpus.section_index(d).get(sec)
        pages = (
            f" p.{node['page_label_start']}-{node['page_label_end']}" if node else ""
        )
        snippet = line if len(line) <= 300 else line[:300] + "…"
        out.append(f"[{d} §{sec}{pages}] {snippet}")
    if truncated:
        out.append(f"(truncated at {max_results} matches — narrow the query)")
    return "\n".join(out)


def _grep(query: str, regex: bool, ignore_case: bool, doc_id: str, sec_dir: Path):
    rg = shutil.which("rg")
    if rg:
        cmd = [rg, "--no-heading", "--with-filename", "-N"]
        if not regex:
            cmd.append("-F")
        if ignore_case:
            cmd.append("-i")
        cmd += [query, str(sec_dir)]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        for line in proc.stdout.splitlines():
            path, _, content = line.partition(":")
            yield doc_id, Path(path).stem, content.strip()
    else:  # fallback: pure-python scan
        pat = re.compile(
            query if regex else re.escape(query), re.IGNORECASE if ignore_case else 0
        )
        for path in sorted(sec_dir.glob("*.txt")):
            for line in path.read_text(encoding="utf-8").splitlines():
                if pat.search(line):
                    yield doc_id, path.stem, line.strip()


@mcp.tool()
def get_pdf_path(document: Document) -> str:
    """Absolute path of the original spec PDF for direct reading. Physical
    page = printed page label + the returned offset."""
    corpus.check_doc(document)
    info = corpus.documents[document]
    return (
        f"{corpus.pdf_path(document)}\n"
        f"pdf_pages: {info['pdf_pages']}\n"
        f"page numbering: printed label N is physical page N+{corpus.label_offset(document)}"
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
