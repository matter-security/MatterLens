"""Exercise the MCP tool functions directly against the committed corpus."""

import json

import pytest

from matter_spec_mcp import server


def test_get_toc_top_level():
    out = server.get_toc("1.5")
    assert "4. Secure Channel" in out
    assert "A. Tag-length-value (TLV) Encoding Format" in out
    # default depth 1: chapters only, compact and cheap
    assert "4.1. General Description" not in out
    assert len(out) < 4000
    assert out.splitlines()[0].startswith("document 1.5 | printed p.N = pdf page N+4")
    assert "deeper levels omitted" in out


def test_get_toc_subtree():
    out = server.get_toc("1.5", section_id="4.4", depth=3)
    assert "4.4.1.1. Message Flags" in out
    assert "| 8 sub]" in out or "sub]" in out


def test_get_section_grounding_and_text():
    out = server.get_section("1.5", "4.4.1.3")
    assert "[document 1.5 | section 4.4.1.3 |" in out
    assert "pdf pages" in out and "printed pages" in out
    assert "SHALL be set to zero on transmission" in out


def test_get_section_subtree_and_size_guard():
    out = server.get_section("1.5", "4.4.1", include_subsections=True)
    assert "Message Flags" in out and "Security Flags" in out
    big = server.get_section("1.5", "4", include_subsections=True)
    assert "Fetch children individually" in big


def test_get_section_unknown_id():
    with pytest.raises(ValueError, match="unknown section"):
        server.get_section("1.5", "99.99")


def test_get_page_both_numberings_agree():
    by_label = server.get_page("1.5", page_label="296")
    by_phys = server.get_page("1.5", pdf_page=300)
    assert by_label.splitlines()[1:] == by_phys.splitlines()[1:]
    assert "printed page 296" in by_label


def test_get_page_requires_exactly_one():
    with pytest.raises(ValueError):
        server.get_page("1.5")
    with pytest.raises(ValueError):
        server.get_page("1.5", page_label="10", pdf_page=14)


def test_list_requirements_filters():
    out = server.list_requirements("1.5", section_id="6.5.12", polarity="SHALL")
    lines = out.splitlines()
    assert "requirements match" in lines[0]
    recs = [json.loads(l) for l in lines[1:]]
    assert recs
    for r in recs:
        assert r["document"] == "1.5"
        assert r["section_id"].startswith("6.5.12")
        assert "SHALL" in r["polarity"]


def test_list_requirements_pagination():
    out = server.list_requirements("1.5", limit=5)
    assert len(out.splitlines()) == 6  # header + 5


def test_search_spec_literal():
    out = server.search_spec("Destination Node ID", document="1.5", max_results=10)
    assert "§" in out and "[1.5" in out


def test_search_spec_phrase_across_line_wrap():
    # this phrase spans a PDF line break in the original layout
    out = server.search_spec(
        "SHALL be set to zero on transmission and SHALL be silently ignored",
        document="1.5",
    )
    assert "no matches" not in out


def test_search_all_documents_fair_share():
    out = server.search_spec("Check-In Protocol", max_results=40)
    for doc in ("1.4", "1.4.2", "1.5", "1.5.1", "1.6"):
        assert f"[{doc} " in out


def test_get_pdf_path():
    out = server.get_pdf_path("1.5")
    assert "Matter-1.5-Core-Specification.pdf" in out
    assert "N+4" in out


def test_unknown_document():
    with pytest.raises(ValueError, match="available:"):
        server.get_toc("2.0")
