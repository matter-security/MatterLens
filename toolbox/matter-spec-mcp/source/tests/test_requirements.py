from pathlib import Path

import pytest

from matter_spec_mcp.pipeline.extract import extract_pages
from matter_spec_mcp.pipeline.headings import scan_headings
from matter_spec_mcp.pipeline.requirements import extract_requirements
from matter_spec_mcp.pipeline.sections import build_sections

PDF_15 = Path(__file__).parent.parent / "specifications" / "Matter-1.5-Core-Specification.pdf"


@pytest.fixture(scope="session")
def reqs_15():
    doc = extract_pages(str(PDF_15))
    return extract_requirements(build_sections(doc, scan_headings(doc)))


def test_volume_and_polarities(reqs_15):
    assert 6000 < len(reqs_15) < 7000
    seen = {p for r in reqs_15 for p in r.polarity}
    assert {"SHALL", "SHALL NOT", "SHOULD", "SHOULD NOT", "MAY"} <= seen


def test_uppercase_only(reqs_15):
    # every record's polarity keyword must appear verbatim (uppercase) in text
    for r in reqs_15:
        for p in r.polarity:
            assert p in r.text


def test_soft_hyphens_merged(reqs_15):
    for r in reqs_15:
        assert "­" not in r.text
        assert "Mes sage" not in r.text  # hyphenation join regression


def test_nested_bullet_context_line(reqs_15):
    """The DESIGN §6 hard case: is-ca polarity depends on the parent bullet."""
    noc = [
        r
        for r in reqs_15
        if r.section_id == "6.5.12" and "is-ca set to false" in r.text
    ]
    ica = [
        r
        for r in reqs_15
        if r.section_id == "6.5.12" and "is-ca set to true" in r.text
    ]
    assert any(r.context_line and "(NOC)" in r.context_line for r in noc)
    assert any(r.context_line and "ICA" in r.context_line for r in ica)


def test_error_condition_flag(reqs_15):
    flagged = [r for r in reqs_15 if r.is_error_condition]
    assert len(flagged) > 500
    assert any("dropped" in r.text for r in flagged)


def test_grounding_fields_present(reqs_15):
    for r in reqs_15:
        assert r.section_id
        assert r.pdf_page_start <= r.pdf_page_end
        assert r.page_label_start.isdigit()
