"""Which host paths a run's agents touched outside the folders the task allows
(run directory, skills, toolbox, tools, the Matter specification corpus; for
profiling also the APK folder and vendor notes, for modeling the TLA+ library,
for validation also the model run).

Rule-based: absolute paths under the home directory, and relative paths
resolved against the command's working directory, are taken from every tool
call's input. A parent of an allowed folder is reported only when a command
searches or lists it. Paths in variables or written into scripts are not
followed, so the report is evidence, not a guarantee.
"""

from __future__ import annotations

import json
import os
import re
import shlex
from collections import defaultdict
from pathlib import Path

from matterlens.tooling import ToolError, load_tools, repository_root

AUDIT_FILE = "access-audit.md"
_LISTING = re.compile(r"^\s*(find|rg|grep|ls|tree|du)\b")
_SEGMENTS = re.compile(r"&&|\|\||;|\n")
_CWD_RESET = re.compile(r"Shell cwd was reset to ([^\s\"'\\]+)")


def _roots(run_directory: Path, values: dict[str, str],
           skill_directory: Path | None) -> list[Path]:
    """The folders a run's agents may read. Profile runs add the APK folder and
    the vendor notes; model runs the TLA+ library (``formal_model/``)."""
    repo = Path(values.get("repo") or repository_root())
    roots = [run_directory, Path(values.get("profile_dir", run_directory)),
             repo / "skills", repo / "toolbox",
             Path(os.environ.get("MATTERLENS_TOOLS_DIR", repo / ".tools")),
             Path.home() / "Library"]       # SDKs and application support, not analyses
    if "apk_dir" in values or "analysis_apk" in values:   # the app version's folder
        roots.append(Path(values.get("apk_dir") or Path(values["analysis_apk"]).parent))
    if "notes_path" in values:
        roots.append(Path(values["notes_path"]).parent)
    if "example_dir" in values:
        roots.append(repo / "formal_model")
    if "model_dir" in values:
        roots.append(Path(values["model_dir"]))
    if skill_directory:
        roots.append(skill_directory)
    if (corpus := _spec_corpus()) is not None:
        roots.append(corpus)
    return [root.resolve() for root in roots]


def _spec_corpus() -> Path | None:
    """The Matter specification corpus of the matter-spec MCP server, which its
    instructions let agents search directly (built in its source/ folder)."""
    try:
        return Path(load_tools()["matter-spec-mcp"].path("source")) / "corpus"
    except (ToolError, KeyError):
        return None


def _words(segment: str) -> list[str]:
    try:
        return shlex.split(segment, posix=True)
    except ValueError:
        return segment.split()


def _path(token: str, cwd: Path) -> Path | None:
    """A host path named by one token, or None."""
    home = str(Path.home())
    token = token.strip("'\"`,:").split("#", 1)[0]     # drop a Markdown link's #anchor
    if token in ("~", "$HOME") or token.startswith(("~/", "$HOME/")):
        token = home + token[token.index("/"):] if "/" in token else home
    if token.startswith(home):
        path = Path(token)
    elif token == ".." or token.startswith("../"):
        path = cwd / token
    else:
        return None
    return None if "*" in str(path) or "$" in str(path) else Path(os.path.normpath(path))


def _calls(run_directory: Path):
    """(session, input, output, first call of its file) for every tool call."""
    files = sorted(run_directory.glob("sessions/*/events.jsonl"))
    files += sorted(run_directory.glob("sessions/*/subagents/*/events.jsonl"))
    for events in files:
        session = events.relative_to(run_directory / "sessions").parts[0]
        first = True
        for line in events.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if isinstance(event, dict) and event.get("kind") == "tool_call":
                yield session, event.get("input") or {}, str(event.get("output") or ""), first
                first = False


def audit(run_directory: Path, values: dict[str, str],
          skill_directory: Path | None = None) -> dict[str, set[str]]:
    """Out-of-scope path -> sessions that touched it."""
    roots = _roots(run_directory, values, skill_directory)
    found: dict[str, set[str]] = defaultdict(set)

    def allowed(path: Path) -> bool:
        return any(path == root or root in path.parents for root in roots)

    def check(path: Path | None, listing: bool, session: str, relative: str = "") -> None:
        if path is None or not str(path).startswith(str(Path.home())):
            return                                        # not a host path (e.g. on a phone)
        if allowed(path):
            return
        if relative:      # the shell may have been deeper than tracked
            rest = re.sub(r"^(\.\./)+", "", relative)
            if rest and any(allowed(base / rest) and ((base / rest).exists() or
                                                      "/" in rest and (base / rest).parent.exists())
                            for root in roots for base in (root, *list(root.parents)[:3])):
                return
        if any(path in root.parents for root in roots) and not listing:
            return                                        # a parent folder, passed through
        found[str(path)].add(session)

    cwd = run_directory
    for session, call, output, first in _calls(run_directory):
        if first:
            cwd = run_directory                           # each session's shell starts here
        for key in ("file_path", "path"):
            if isinstance(call.get(key), str):
                check(_path(call[key], cwd) or Path(os.path.normpath(cwd / call[key])),
                      key == "path", session, call[key] if call[key].startswith("..") else "")
        command = call.get("command") if isinstance(call.get("command"), str) else ""
        for segment in _SEGMENTS.split(command):
            words = _words(segment)
            if words[:1] == ["cd"] and len(words) > 1:
                target = _path(words[1], cwd) or Path(os.path.normpath(cwd / words[1]))
                check(target, False, session)
                cwd = target
                continue
            if words[:1] in (["echo"], ["printf"]):        # text, except a redirect target
                words = [word for before, word in zip(["", *words], words)
                         if before.endswith(">") or word.startswith(">")]
            listing = bool(_LISTING.match(segment))
            for word in words:
                for token in re.split(r"[|&<>()=,]", word):
                    token = token.strip("'\"`").split("#", 1)[0]
                    if token in ("~", "$HOME") and words[0] not in ("ls", "find", "tree", "du"):
                        continue                          # e.g. awk's ~ operator
                    check(_path(token, cwd), listing, session,
                          token if token.startswith("..") else "")
        if (reset := _CWD_RESET.search(output)):
            cwd = Path(reset.group(1))
    return found


def write_report(run_directory: Path, found: dict[str, set[str]]) -> Path:
    lines = ["# Access audit", "",
             "Host paths in the agents' tool calls outside the allowed folders "
             "(rule-based; see `matterlens.profiling.audit`).", ""]
    if not found:
        lines.append("None found.")
    for path in sorted(found):
        lines.append(f"- `{path}` (sessions {', '.join(sorted(found[path]))})")
    report = run_directory / AUDIT_FILE
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report
