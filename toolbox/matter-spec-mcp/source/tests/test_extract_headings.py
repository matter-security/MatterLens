"""Extraction + heading-scan checks against the 1.5 Core Spec PDF.

The PDF is part of the repo, so these run everywhere; extraction of the full
1283-page document takes ~20s and is shared via a session fixture.
"""

import collections
from pathlib import Path

import pytest

from matter_spec_mcp.pipeline.extract import extract_pages
from matter_spec_mcp.pipeline.headings import (
    match_heading_text,
    scan_headings,
    validate_against_outline,
)

PDF_15 = Path(__file__).parent.parent / "specifications" / "Matter-1.5-Core-Specification.pdf"


@pytest.fixture(scope="session")
def doc_15():
    return extract_pages(str(PDF_15))


@pytest.fixture(scope="session")
def headings_15(doc_15):
    return scan_headings(doc_15)


def test_match_heading_text():
    assert match_heading_text("Chapter 4. Secure Channel") == ("4", "Secure Channel")
    assert match_heading_text("Appendix A: TLV Encoding") == ("A", "TLV Encoding")
    assert match_heading_text("4.4.1.1. Some Title") == ("4.4.1.1", "Some Title")
    assert match_heading_text("A.2.1. Profile-Specific Tags") == ("A.2.1", "Profile-Specific Tags")
    assert match_heading_text("plain body text") is None
    assert match_heading_text("4.4.1.1 missing period after number") is None
    assert match_heading_text("described in Section 4.4.1.") is None


def test_page_labels(doc_15):
    assert len(doc_15.pages) == 1283
    assert doc_15.pages[0].page_label == "i"
    assert doc_15.pages[4].page_label == "1"
    assert doc_15.pages[299].page_label == "296"


def test_no_margin_anomalies(doc_15):
    assert doc_15.margin_anomalies == []


def test_headers_footers_stripped(doc_15):
    for page in doc_15.pages[10:50]:
        for line in page.lines:
            assert not line.text.startswith("Matter Specification R1.5")
            assert not line.text.startswith("Copyright © Connectivity")


def test_heading_ids_unique_and_rooted(headings_15):
    ids = [h.section_id for h in headings_15]
    assert len(ids) == len(set(ids))
    idset = set(ids)
    orphans = [i for i in ids if "." in i and i.rsplit(".", 1)[0] not in idset]
    assert orphans == []


def test_heading_level_distribution(headings_15):
    counts = collections.Counter(h.level for h in headings_15)
    # 14 chapters + 7 appendices
    assert counts[1] == 21
    # exact totals pinned so silent regressions in detection are caught
    assert len(headings_15) == 2434


def test_outline_cross_validation(headings_15):
    chk = validate_against_outline(str(PDF_15), headings_15)
    assert chk.missing == []
    assert chk.mismatched == []
    assert chk.matched == 982  # 987 bookmarks minus 5 front-matter entries
