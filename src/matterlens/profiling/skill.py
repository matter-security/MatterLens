"""Prompts for agent sessions, rendered from a stage skill such as
``skills/matter-profiling/``.

The skill is the single source of the task instructions. A harness never
discovers it by itself during an experiment: MatterLens drops the
frontmatter, fills the ``{{placeholders}}`` and sends the result as the
prompt, so every harness and model gets exactly the same text, and the run
record keeps it. In Claude Code the same folder works as a native skill.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from matterlens.tooling import repository_root

PHASES = ("static-recon", "scenario-explore", "boundary-explore", "consolidation")
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
_INTERACTIVE = re.compile(r"<!-- interactive-only -->.*?<!-- /interactive-only -->\n*", re.S)


class SkillError(ValueError):
    """The skill files are missing or a placeholder has no value."""


def skill_directory() -> Path:
    return repository_root() / "skills" / "matter-profiling"


def tool_guides_directory(skill: Path) -> Path:
    """The shared tool guides, a sibling of the stage skill."""
    return skill.parent / "matter-tool-guides"


def strip_frontmatter(text: str) -> str:
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5:].lstrip("\n")
    return text


def render(template: str, values: dict[str, str]) -> str:
    missing = sorted({name for name in _PLACEHOLDER.findall(template) if name not in values})
    if missing:
        raise SkillError(f"no value for placeholder(s): {', '.join(missing)}")
    return _PLACEHOLDER.sub(lambda match: str(values[match.group(1)]), template)


@dataclass(frozen=True)
class SessionPrompt:
    """What changes per session; the testbed and vendor values come separately."""

    phase: str
    session_number: int
    end_file: Path
    briefing: str


def build_prompt(session: SessionPrompt, values: dict[str, str],
                 directory: Path | None = None) -> str:
    """The full prompt for one session: SKILL.md with the phase's
    instructions and the briefing in its last section. A skill without
    ``phases/`` (validation: one "phase" per finding) gets the briefing only."""
    directory = directory or skill_directory()
    phases = directory / "phases"
    if phases.is_dir() and not (phases / f"{session.phase}.md").is_file():
        known = sorted(path.stem for path in phases.glob("*.md"))
        raise SkillError(f"unknown phase {session.phase!r}; phases: {', '.join(known)}")
    try:
        skill = strip_frontmatter((directory / "SKILL.md").read_text(encoding="utf-8"))
        skill = _INTERACTIVE.sub("", skill)     # notes for use as a native skill only
        phase = ((phases / f"{session.phase}.md").read_text(encoding="utf-8")
                 if phases.is_dir() else "")
    except FileNotFoundError as error:
        raise SkillError(f"skill file missing: {error.filename}") from None
    values = {
        **values,
        "skill_dir": str(directory),
        "tool_guides": str(tool_guides_directory(directory)),
        "session_number": f"{session.session_number:02d}",
        "end_file": str(session.end_file),
    }
    instructions = (render(phase, values).rstrip() + "\n\n### Briefing\n\n" if phase else "") \
        + session.briefing.strip()
    return render(skill, {**values, "phase_instructions": instructions}).rstrip() + "\n"
