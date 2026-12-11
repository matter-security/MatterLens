"""Per-page text extraction from a Matter Core Specification PDF.

Produces line-level records carrying position and font attributes, with the
running header/footer stripped by page position. Measured on the 1.4-1.6 Core
Spec PDFs (A4, 842pt tall): header block sits at y 17-30, footer block at
y 818-830, body content spans roughly y 39-789.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pymupdf

# Lines entirely above/below these y coordinates are header/footer.
HEADER_MAX_Y = 36.0
FOOTER_MIN_Y = 812.0

# What stripped lines are expected to look like; anything else is reported.
_EXPECTED_MARGIN_LINE = re.compile(
    r"^(Matter Specification R\d"
    r"|Connectivity Standards Alliance Document"
    r"|Page \d+"
    r"|Copyright © Connectivity Standards Alliance)"
)


@dataclass
class Line:
    text: str
    x0: float
    y0: float
    y1: float
    size: float  # max span size on the line
    lead_bold: bool  # first span uses a bold, non-mono font
    bold_frac: float  # fraction of characters set in a bold font
    mono_frac: float  # fraction of characters set in a monospace font
    block_start: bool  # first line of its text block (≈ paragraph start)


@dataclass
class Page:
    pdf_page: int  # physical page, 1-based
    page_label: str  # printed page label ("i", "iv", "1", "296", ...)
    lines: list[Line] = field(default_factory=list)


@dataclass
class ExtractedDoc:
    pdf_path: str
    pages: list[Page]
    margin_anomalies: list[str]  # stripped lines that matched no known pattern


def _is_bold(font: str) -> bool:
    return "Bold" in font


def _is_mono(font: str) -> bool:
    return "Mono" in font


def extract_pages(pdf_path: str, page_numbers: list[int] | None = None) -> ExtractedDoc:
    """Extract all pages, or only the given 1-based physical pages."""
    doc = pymupdf.open(pdf_path)
    pages: list[Page] = []
    anomalies: list[str] = []
    indices = (
        range(len(doc)) if page_numbers is None else [n - 1 for n in page_numbers]
    )
    for i in indices:
        p = doc[i]
        page = Page(pdf_page=i + 1, page_label=p.get_label() or str(i + 1))
        blocks = p.get_text("dict")["blocks"]
        blocks.sort(key=lambda b: (b["bbox"][1], b["bbox"][0]))
        for blk in blocks:
            first_in_block = True
            for line in blk.get("lines", []):
                spans = [s for s in line["spans"] if s["text"].strip()]
                if not spans:
                    continue
                text = "".join(s["text"] for s in line["spans"]).strip()
                if not text:
                    continue
                x0, y0, _, y1 = line["bbox"]
                if y1 <= HEADER_MAX_Y or y0 >= FOOTER_MIN_Y:
                    if not _EXPECTED_MARGIN_LINE.match(text):
                        anomalies.append(f"p{i + 1}: {text[:80]}")
                    continue
                total_chars = sum(len(s["text"]) for s in spans)
                bold_chars = sum(len(s["text"]) for s in spans if _is_bold(s["font"]))
                mono_chars = sum(len(s["text"]) for s in spans if _is_mono(s["font"]))
                page.lines.append(
                    Line(
                        text=text,
                        x0=x0,
                        y0=y0,
                        y1=y1,
                        size=max(s["size"] for s in spans),
                        lead_bold=_is_bold(spans[0]["font"])
                        and not _is_mono(spans[0]["font"]),
                        bold_frac=bold_chars / total_chars if total_chars else 0.0,
                        mono_frac=mono_chars / total_chars if total_chars else 0.0,
                        block_start=first_in_block,
                    )
                )
                first_in_block = False
        pages.append(page)
    doc.close()
    return ExtractedDoc(pdf_path=pdf_path, pages=pages, margin_anomalies=anomalies)
