from pathlib import Path

import pytest

from matter_spec_mcp.pipeline.extract import extract_pages
from matter_spec_mcp.pipeline.headings import scan_headings
from matter_spec_mcp.pipeline.sections import build_sections, render_section_text, toc_tree

PDF_15 = Path(__file__).parent.parent / "specifications" / "Matter-1.5-Core-Specification.pdf"


@pytest.fixture(scope="session")
def sections_15():
    doc = extract_pages(str(PDF_15))
    return build_sections(doc, scan_headings(doc))


def test_all_sections_have_content_or_children(sections_15):
    empty = [s.section_id for s in sections_15.values() if not s.lines and not s.children]
    assert empty == []


def test_parent_links(sections_15):
    assert sections_15["4.4.1.1"].parent_id == "4.4.1"
    assert sections_15["4"].parent_id is None
    assert "4.4.1.1" in sections_15["4.4.1"].children


def test_reflow_joins_wrapped_sentences(sections_15):
    text = render_section_text(sections_15["4.4.1.3"])
    # spans a PDF line wrap in the original; must be greppable as one phrase
    assert "SHALL be set to zero on transmission and SHALL be silently ignored" in text
    assert "­" not in text  # no soft hyphens survive


def test_page_markers_use_printed_labels(sections_15):
    sec = sections_15["4.11.1"]
    text = render_section_text(sec)
    assert sec.pdf_page_start != int(sec.page_label_start)  # two numbering systems
    for line in text.splitlines():
        if line.startswith("[p."):
            label = line[3:-1]
            assert int(sec.page_label_start) < int(label) <= int(sec.page_label_end)


def test_oversized_leaves_split(sections_15):
    chunks = [s for s in sections_15.values() if "#" in s.section_id]
    assert chunks, "expected some oversized sections to be chunked"
    for c in chunks:
        assert c.pdf_page_end - c.pdf_page_start + 1 <= 10
        parent = sections_15[c.parent_id]
        assert not parent.lines  # content moved into chunks
        assert c.section_id in parent.children


def test_toc_tree_roots(sections_15):
    tree = toc_tree(sections_15)
    assert len(tree) == 21  # 14 chapters + 7 appendices
    ch4 = next(n for n in tree if n["section_id"] == "4")
    assert ch4["children"], "chapter 4 has subsections"
    assert ch4["pdf_page_start"] == 93
