"""Heading detection over extracted lines, plus cross-validation against the
PDF bookmark outline.

A heading is a fully-bold line starting with a section number. Font sizes are
tiered (22pt chapter/appendix, 18pt x.y, 13pt x.y.z, 10.5pt deeper) but the
10.5pt tier matches inline-bold body text, so detection relies on the number
pattern + full-line boldness rather than size. Long titles wrap; continuation
lines (bold, same size, same block, no number) are absorbed into the title.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pymupdf

from .extract import ExtractedDoc, Line

_CHAPTER = re.compile(r"^Chapter (\d+)\.\s+(.+)$")
_APPENDIX = re.compile(r"^Appendix ([A-Z]):\s+(.+)$")
_NUMBERED = re.compile(r"^((?:\d+|[A-Z])(?:\.\d+)+)\.\s+(.+)$")

# Headings start at (or near) the left margin; measured body margin is x≈42-56.
_MAX_HEADING_X0 = 100.0
# Level-5 headings are set at 9.0pt (smaller than 10.5pt body text).
_MIN_HEADING_SIZE = 8.5
# Titles may embed mono/regular spans for code identifiers (e.g. "(GeneralCode)"),
# so require a bold majority rather than a fully bold line.
_MIN_BOLD_FRAC = 0.6


@dataclass
class Heading:
    section_id: str  # "4", "4.4.1.1", "A", "A.2.1"
    title: str
    level: int  # 1 for chapter/appendix, len(dot parts) otherwise
    pdf_page: int
    page_label: str
    flat_index: int  # index into the flattened line stream
    flat_end: int  # first flat index after the title line(s)


def match_heading_text(text: str) -> tuple[str, str] | None:
    """Return (section_id, title) if the text looks like a heading, else None."""
    m = _CHAPTER.match(text)
    if m:
        return m.group(1), m.group(2)
    m = _APPENDIX.match(text)
    if m:
        return m.group(1), m.group(2)
    m = _NUMBERED.match(text)
    if m:
        return m.group(1), m.group(2)
    return None


def _is_heading_line(line: Line) -> bool:
    return (
        line.lead_bold
        and line.bold_frac >= _MIN_BOLD_FRAC
        and line.size >= _MIN_HEADING_SIZE
        and line.x0 <= _MAX_HEADING_X0
        and match_heading_text(line.text) is not None
    )


def flatten_lines(doc: ExtractedDoc) -> list[tuple[Line, int, str]]:
    """Flatten the document into (line, pdf_page, page_label) in reading order."""
    flat: list[tuple[Line, int, str]] = []
    for page in doc.pages:
        for line in page.lines:
            flat.append((line, page.pdf_page, page.page_label))
    return flat


def scan_headings(doc: ExtractedDoc) -> list[Heading]:
    flat = flatten_lines(doc)

    headings: list[Heading] = []
    i = 0
    while i < len(flat):
        line, pdf_page, label = flat[i]
        if _is_heading_line(line):
            section_id, title = match_heading_text(line.text)
            # Absorb wrapped title continuation lines: bold, same size, not a
            # new heading, directly following within the same block.
            j = i + 1
            while j < len(flat):
                nxt = flat[j][0]
                if (
                    nxt.bold_frac >= _MIN_BOLD_FRAC
                    and not nxt.block_start
                    and abs(nxt.size - line.size) < 0.1
                    and match_heading_text(nxt.text) is None
                ):
                    title = f"{title} {nxt.text}"
                    j += 1
                else:
                    break
            level = 1 if "." not in section_id else len(section_id.split("."))
            headings.append(
                Heading(
                    section_id=section_id,
                    title=title.strip(),
                    level=level,
                    pdf_page=pdf_page,
                    page_label=label,
                    flat_index=i,
                    flat_end=j,
                )
            )
            i = j
        else:
            i += 1
    return headings


@dataclass
class OutlineCheck:
    matched: int
    missing: list[str]  # in outline, not found by the scan
    mismatched: list[str]  # found but page/title differs
    outline_total: int


def validate_against_outline(pdf_path: str, headings: list[Heading]) -> OutlineCheck:
    """Compare scanned headings against the publisher's PDF bookmarks.

    The outline only covers levels 1-3 (987 entries on the 1.5 spec), so this
    validates those levels exhaustively; deeper levels have no ground truth.
    """
    doc = pymupdf.open(pdf_path)
    outline = doc.get_toc()  # [level, title, 1-based physical page]
    doc.close()

    by_id = {h.section_id: h for h in headings}
    matched = 0
    missing: list[str] = []
    mismatched: list[str] = []
    for _, title, page in outline:
        parsed = match_heading_text(title)
        if parsed is None:
            continue  # front matter ("Table of Contents" etc.)
        sec_id, sec_title = parsed
        h = by_id.get(sec_id)
        if h is None:
            missing.append(f"{sec_id} ({title!r} @ p{page})")
        elif h.pdf_page != page:
            mismatched.append(f"{sec_id}: outline p{page} vs scanned p{h.pdf_page}")
        elif _norm(h.title) != _norm(sec_title):
            mismatched.append(f"{sec_id}: outline title {sec_title!r} vs {h.title!r}")
        else:
            matched += 1
    return OutlineCheck(
        matched=matched,
        missing=missing,
        mismatched=mismatched,
        outline_total=len(outline),
    )


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()
