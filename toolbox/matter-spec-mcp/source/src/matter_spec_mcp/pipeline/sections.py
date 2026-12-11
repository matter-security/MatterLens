"""Slice the document into sections.

Each heading owns the lines up to the next heading of any depth (DESIGN §5).
Parent/child relations come from the section-id string. A section whose own
content spans more than SPLIT_THRESHOLD printed pages is split into "#1"/"#2"
chunk children at page boundaries; requirements extraction runs on the
unsplit line ranges, so chunking is purely a retrieval-granularity concern.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .extract import ExtractedDoc, Line
from .headings import Heading, flatten_lines

SPLIT_THRESHOLD_PAGES = 10

ContentLine = tuple[Line, int, str]  # (line, pdf_page, page_label)


@dataclass
class Section:
    section_id: str
    title: str
    level: int
    parent_id: str | None
    pdf_page_start: int
    pdf_page_end: int
    page_label_start: str
    page_label_end: str
    lines: list[ContentLine] = field(default_factory=list)  # own content
    children: list[str] = field(default_factory=list)


def _parent_id(section_id: str) -> str | None:
    if "#" in section_id:
        return section_id.split("#", 1)[0]
    if "." in section_id:
        return section_id.rsplit(".", 1)[0]
    return None


def build_sections(
    doc: ExtractedDoc,
    headings: list[Heading],
    split_threshold: int = SPLIT_THRESHOLD_PAGES,
) -> dict[str, Section]:
    """Return sections keyed by id, in document order (dict preserves order)."""
    flat = flatten_lines(doc)
    sections: dict[str, Section] = {}

    for idx, h in enumerate(headings):
        end = headings[idx + 1].flat_index if idx + 1 < len(headings) else len(flat)
        own = flat[h.flat_end : end]
        last_page = own[-1][1] if own else h.pdf_page
        last_label = own[-1][2] if own else h.page_label
        sections[h.section_id] = Section(
            section_id=h.section_id,
            title=h.title,
            level=h.level,
            parent_id=_parent_id(h.section_id),
            pdf_page_start=h.pdf_page,
            pdf_page_end=last_page,
            page_label_start=h.page_label,
            page_label_end=last_label,
            lines=own,
        )

    for sec in sections.values():
        if sec.parent_id is not None:
            parent = sections.get(sec.parent_id)
            if parent is not None:
                parent.children.append(sec.section_id)

    _split_oversized(sections, split_threshold)
    return sections


def _split_oversized(sections: dict[str, Section], threshold: int) -> None:
    for sec in list(sections.values()):
        span = sec.pdf_page_end - sec.pdf_page_start + 1
        if span <= threshold or not sec.lines:
            continue
        # Group own content by page, then cut into chunks of <= threshold pages.
        chunks: list[list[ContentLine]] = []
        current: list[ContentLine] = []
        pages_in_current: set[int] = set()
        for entry in sec.lines:
            page = entry[1]
            if page not in pages_in_current and len(pages_in_current) >= threshold:
                chunks.append(current)
                current, pages_in_current = [], set()
            current.append(entry)
            pages_in_current.add(page)
        if current:
            chunks.append(current)
        if len(chunks) < 2:
            continue

        chunk_ids = []
        for n, chunk in enumerate(chunks, start=1):
            cid = f"{sec.section_id}#{n}"
            sections[cid] = Section(
                section_id=cid,
                title=f"{sec.title} (part {n}/{len(chunks)})",
                level=sec.level + 1,
                parent_id=sec.section_id,
                pdf_page_start=chunk[0][1],
                pdf_page_end=chunk[-1][1],
                page_label_start=chunk[0][2],
                page_label_end=chunk[-1][2],
                lines=chunk,
            )
            chunk_ids.append(cid)
        sec.lines = []
        sec.children = chunk_ids + sec.children


def reflow_lines(lines: list[ContentLine], page_markers: bool = True) -> list[str]:
    """Reflow prose into one line per paragraph (soft hyphens merged) —
    otherwise phrases split across PDF line wraps are invisible to
    grep/search_spec. Paragraph boundaries come from vertical line gaps:
    measured body line pitch is 15.8pt, paragraph/bullet spacing 20pt+, and
    side labels like "NOTE" arrive with negative gaps. Mono (code) lines keep
    their line breaks; a page turn always starts a new paragraph, so [p.N]
    markers (printed labels, matching page_label_*) are exact.
    """
    out: list[str] = []
    prev_page: int | None = None
    prev_y0: float | None = None
    buf = ""

    def flush() -> None:
        nonlocal buf
        if buf:
            out.append(buf.replace("­", ""))
            buf = ""

    for line, pdf_page, label in lines:
        new_page = prev_page is not None and pdf_page != prev_page
        same_para = (
            not new_page
            and prev_y0 is not None
            and -3.0 <= (line.y0 - prev_y0) <= 18.0
        )
        if new_page:
            flush()
            if page_markers:
                out.append(f"[p.{label}]")
        if line.mono_frac >= 0.5:  # code line: keep its own line break
            flush()
            out.append(line.text.replace("­", ""))
        elif same_para and buf:
            if buf.endswith("­"):
                buf = buf[:-1] + line.text
            else:
                buf += " " + line.text
        else:
            flush()
            buf = line.text
        prev_page, prev_y0 = pdf_page, line.y0
    flush()
    return out


def render_section_text(sec: Section) -> str:
    """Section file content: heading line, then reflowed body."""
    out = [f"{sec.section_id}. {sec.title}", ""] + reflow_lines(sec.lines)
    return "\n".join(out).rstrip() + "\n"


def toc_tree(sections: dict[str, Section]) -> list[dict]:
    """Nested toc.json structure, document order, roots = chapters/appendices."""

    def node(sec: Section) -> dict:
        return {
            "section_id": sec.section_id,
            "title": sec.title,
            "level": sec.level,
            "pdf_page_start": sec.pdf_page_start,
            "pdf_page_end": sec.pdf_page_end,
            "page_label_start": sec.page_label_start,
            "page_label_end": sec.page_label_end,
            "char_count": len(render_section_text(sec)) if sec.lines else 0,
            "children": [node(sections[c]) for c in sec.children],
        }

    return [node(s) for s in sections.values() if s.parent_id is None]
