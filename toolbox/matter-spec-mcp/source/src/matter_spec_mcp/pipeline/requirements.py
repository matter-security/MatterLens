"""Sentence-level extraction of normative statements (DESIGN §6).

Only uppercase SHALL / SHOULD / MAY (+ NOT) are normative (Core Spec §1.5).
Sentences are segmented per paragraph with pysbd; paragraphs are rebuilt from
line geometry like the section renderer, except a page turn joins the running
paragraph (sentences legitimately span pages) unless the previous line already
ended with terminal punctuation. Code lines (mono) never contribute.

Results are navigation hints, not standalone facts: nested-bullet applicability
often lives in a parent lead-in line, approximated here by `context_line`.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from dataclasses import dataclass

import pysbd

from .sections import ContentLine, Section

_KEYWORD = re.compile(r"\b(SHALL NOT|SHALL|SHOULD NOT|SHOULD|MAY NOT|MAY)\b")

# Error/rejection branches are the highest-value statements for violation
# checks: plain words in any case, or all-caps status constants.
_ERROR_HINT = re.compile(
    r"\b(error|fail(?:s|ed|ure)?|invalid|reject(?:s|ed)?|abort(?:s|ed)?"
    r"|discard(?:s|ed)?|drop(?:s|ped)?|terminate(?:s|d)?|ignore(?:s|d)?)\b"
    r"|\b[A-Z][A-Z_]{3,}\b(?=.*\b(?:status|code|response)\b)"
    r"|\b(?:INVALID|UNSUPPORTED|CONSTRAINT|FAILSAFE)_[A-Z_]+\b|\bFAILURE\b",
    re.IGNORECASE,
)

_TERMINAL = (".", ":", "?", "!", "”", '"')

_SEGMENTER = pysbd.Segmenter(language="en", clean=False, char_span=True)


@dataclass
class Requirement:
    text: str
    section_id: str
    polarity: list[str]  # distinct keywords, document order
    is_error_condition: bool
    pdf_page_start: int
    pdf_page_end: int
    page_label_start: str
    page_label_end: str
    context_line: str | None


@dataclass
class _Para:
    text: str
    # char offset in `text` at which each contributing line starts
    offsets: list[int]
    line_indices: list[int]  # indices into sec.lines


def _paragraphs(lines: list[ContentLine]) -> list[_Para]:
    paras: list[_Para] = []
    buf = ""
    offs: list[int] = []
    idxs: list[int] = []
    prev_page: int | None = None
    prev_y0: float | None = None
    prev_hyphenated = False

    def flush() -> None:
        nonlocal buf, offs, idxs
        if buf:
            paras.append(_Para(text=buf, offsets=offs, line_indices=idxs))
        buf, offs, idxs = "", [], []

    for i, (line, pdf_page, _label) in enumerate(lines):
        if line.mono_frac >= 0.5:
            flush()
            prev_page, prev_y0 = pdf_page, line.y0
            continue
        new_page = prev_page is not None and pdf_page != prev_page
        if new_page:
            joinable = bool(buf) and not buf.rstrip().endswith(_TERMINAL)
        else:
            joinable = (
                bool(buf)
                and prev_y0 is not None
                and -3.0 <= (line.y0 - prev_y0) <= 18.0
            )
        if not joinable:
            flush()
        if buf and not prev_hyphenated:
            buf += " "
        text = line.text
        prev_hyphenated = text.endswith("­")
        offs.append(len(buf))
        idxs.append(i)
        buf += text.replace("­", "")
        prev_page, prev_y0 = pdf_page, line.y0
    flush()
    return paras


def _context_line(lines: list[ContentLine], start_idx: int, lookback: int = 40) -> str | None:
    """Nearest preceding lead-in line with shallower indent ending in ':'."""
    own_x0 = lines[start_idx][0].x0
    for j in range(start_idx - 1, max(-1, start_idx - 1 - lookback), -1):
        line = lines[j][0]
        if line.x0 < own_x0 - 2.0 and line.text.rstrip().endswith(":"):
            return line.text
    return None


def extract_requirements(sections: dict[str, Section]) -> list[Requirement]:
    out: list[Requirement] = []
    for sec in sections.values():
        if not sec.lines:
            continue
        for para in _paragraphs(sec.lines):
            if not _KEYWORD.search(para.text):
                continue
            for span in _SEGMENTER.segment(para.text):
                sent = span.sent.strip()
                keywords = _KEYWORD.findall(sent)
                if not keywords:
                    continue
                li = para.line_indices[
                    max(0, bisect_right(para.offsets, span.start) - 1)
                ]
                le = para.line_indices[
                    max(0, bisect_right(para.offsets, max(span.start, span.end - 1)) - 1)
                ]
                polarity = list(dict.fromkeys(keywords))
                out.append(
                    Requirement(
                        text=sent,
                        section_id=sec.section_id,
                        polarity=polarity,
                        is_error_condition=bool(_ERROR_HINT.search(sent)),
                        pdf_page_start=sec.lines[li][1],
                        pdf_page_end=sec.lines[le][1],
                        page_label_start=sec.lines[li][2],
                        page_label_end=sec.lines[le][2],
                        context_line=_context_line(sec.lines, li),
                    )
                )
    return out
