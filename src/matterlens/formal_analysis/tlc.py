"""Run TLC on a TLA+ model and summarise the result for people and agents.

``run_tlc`` checks one module with a cfg, optionally replacing the cfg's
invariants and overriding constants, and returns the verdict, the state
count and the counterexample. ``format_trace`` turns TLC's full state dumps
into a short list of steps that shows only what each action changed.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path

from matterlens.tooling import ToolError, load_tools, repository_root

JAR_ENV = "MATTERLENS_TLA2TOOLS"
_SECTIONS = ("SPECIFICATION", "INIT", "NEXT", "CONSTANT", "CONSTANTS", "INVARIANT", "INVARIANTS",
             "PROPERTY", "PROPERTIES", "CHECK_DEADLOCK", "SYMMETRY", "VIEW", "CONSTRAINT",
             "CONSTRAINTS", "ACTION_CONSTRAINT", "ACTION_CONSTRAINTS", "ALIAS", "POSTCONDITION")


def library_directory() -> Path:
    return repository_root() / "formal_model"


def tla_tools_jar() -> Path:
    override = os.environ.get(JAR_ENV)
    if override:
        return Path(override)
    tool = load_tools()["tlaplus"]
    if not tool.installed:
        raise ToolError("tlaplus is not installed. Run `matterlens setup tlaplus`.")
    return Path(tool.path("jar"))


# ---------------------------------------------------------------------------
# cfg rewriting

def rewrite_config(text: str, invariants: list[str] | None = None,
                   overrides: dict[str, str] | None = None) -> str:
    """The cfg with its INVARIANT(S) section replaced by ``invariants`` (when
    given) and constants set to ``overrides`` (name -> TLA+ value, or
    ``"<- Other"`` to substitute a definition)."""
    def assign(name: str, value: str) -> str:
        return f"{name} {value}" if value.startswith("<-") else f"{name} = {value}"

    lines = text.splitlines()
    if overrides:
        remaining = dict(overrides)
        for index, line in enumerate(lines):
            match = re.match(r"^(\s*)([A-Za-z_]\w*)\s*(=|<-)\s*(.*?)\s*(\\\*.*)?$", line)
            if match and match.group(2) in remaining:
                lines[index] = match.group(1) + assign(match.group(2), remaining.pop(match.group(2)))
        if remaining:
            extra = [f"    {assign(name, value)}" for name, value in remaining.items()]
            position = next((i + 1 for i, line in enumerate(lines)
                             if line.strip() in ("CONSTANT", "CONSTANTS")), None)
            if position is None:
                lines += ["CONSTANTS", *extra]
            else:
                lines[position:position] = extra
    if invariants is not None:
        kept, skipping = [], False
        for line in lines:
            head = line.split()[0] if line.split() else ""
            if head in ("INVARIANT", "INVARIANTS"):
                skipping = True
                continue
            if skipping and head in _SECTIONS:
                skipping = False
            if not skipping:
                kept.append(line)
        lines = kept
        if invariants:
            lines += ["INVARIANTS", *(f"    {name}" for name in invariants)]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# TLC output

@dataclass
class TraceState:
    number: int
    action: str                      # "Initial predicate" for state 1
    module: str | None
    variables: dict[str, str]


@dataclass
class TlcResult:
    verdict: str                     # "ok", "violated", "error", "timeout"
    invariant: str | None = None     # the violated invariant
    message: str = ""                # first error line, for "error"
    distinct_states: int | None = None
    seconds: float = 0.0
    trace: list[TraceState] = field(default_factory=list)
    log: Path | None = None

    def summary(self) -> str:
        states = f"{self.distinct_states} distinct states" if self.distinct_states is not None else "states unknown"
        if self.verdict == "violated":
            head = f"VIOLATED {self.invariant} (trace of {len(self.trace)} states)"
        elif self.verdict == "ok":
            head = "OK: no invariant violated"
        elif self.verdict == "timeout":
            head = "TIMEOUT: TLC did not finish"
        else:
            head = f"ERROR: {self.message}"
        return f"{head}; {states}; {self.seconds:.0f} s"


_STATE = re.compile(r"^State (\d+): <(.*?)>\s*$")
_ACTION = re.compile(r"^(\w+)(?: line .* of module (\w+))?$")


def parse_output(text: str) -> TlcResult:
    result = TlcResult(verdict="error")
    distinct = re.findall(r"([\d,]+) distinct states? found", text)
    if distinct:
        result.distinct_states = int(distinct[-1].replace(",", ""))
    violated = re.search(r"Invariant (\w+) is violated", text)
    if violated:
        result.verdict, result.invariant = "violated", violated.group(1)
        result.trace = parse_trace(text)
    elif "No error has been found" in text or (
            # Simulation ends with "Finished in" and no verdict line.
            "Finished in" in text and not re.search(r"^(Error|Exception)", text, re.M)):
        result.verdict = "ok"
    else:
        result.message = _first_error(text)
    return result


def _first_error(text: str) -> str:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.match(r"^(Error|\*\*\*|Fatal|Exception|Encountered|Lexical error|Unknown operator|"
                    r"Semantic error|Parse Error)", line) or "error" in line.lower() and "line" in line:
            detail = " ".join(part.strip() for part in lines[index:index + 4] if part.strip())
            return detail[:600]
    return (lines[-1] if lines else "no output")[:600]


def parse_trace(text: str) -> list[TraceState]:
    states: list[TraceState] = []
    current: TraceState | None = None
    variable: str | None = None
    for line in text.splitlines():
        match = _STATE.match(line)
        if match:
            label = match.group(2)
            action = _ACTION.match(label)
            name, module = (action.group(1), action.group(2)) if action else (label, None)
            current = TraceState(int(match.group(1)), name, module, {})
            states.append(current)
            variable = None
            continue
        if current is None:
            continue
        if line.startswith("/\\ "):
            name, _, value = line[3:].partition(" = ")
            variable = name.strip()
            current.variables[variable] = value
        elif variable and line.startswith(" "):
            current.variables[variable] += " " + line.strip()
        elif line.strip():                   # anything else ends the trace
            current = variable = None
    for state in states:
        state.variables = {name: _squash(value) for name, value in state.variables.items()}
    return states


# ---------------------------------------------------------------------------
# TLA+ value parsing (just enough to diff states)

def _squash(value: str) -> str:
    return " ".join(value.split())


def split_top(text: str, separator: str) -> list[str]:
    """Split on ``separator`` outside brackets and strings."""
    parts, depth, start, index, in_string = [], 0, 0, 0, False
    while index < len(text):
        char = text[index]
        if in_string:
            if char == "\\":
                index += 1
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif text.startswith("<<", index):
            depth += 1
            index += 1
        elif text.startswith(">>", index):
            depth -= 1
            index += 1
        elif char in "([{":
            depth += 1
        elif char in ")]}":
            depth -= 1
        elif depth == 0 and text.startswith(separator, index):
            parts.append(text[start:index].strip())
            index += len(separator)
            start = index
            continue
        index += 1
    parts.append(text[start:].strip())
    return [part for part in parts if part]


def parse_value(text: str):
    """A function ``(k :> v @@ ...)`` or record ``[f |-> v, ...]`` becomes a
    dict, a set ``{...}`` a frozenset of element strings; anything else stays
    a string."""
    text = text.strip()
    if text.startswith("(") and text.endswith(")") and ":>" in text:
        inner = text[1:-1]
        pairs = [split_top(part, ":>") for part in split_top(inner, "@@")]
        if all(len(pair) == 2 for pair in pairs):
            return {key: parse_value(value) for key, value in pairs}
    if text.startswith("[") and text.endswith("]") and "|->" in text:
        fields = [split_top(part, "|->") for part in split_top(text[1:-1], ",")]
        if all(len(pair) == 2 for pair in fields):
            return {key: parse_value(value) for key, value in fields}
    if text.startswith("{") and text.endswith("}"):
        return frozenset(split_top(text[1:-1], ","))
    return text


def _show(value) -> str:
    if isinstance(value, frozenset):
        return "{" + ", ".join(sorted(value)) + "}"
    if isinstance(value, dict):
        return "[" + ", ".join(f"{key} |-> {_show(item)}" for key, item in value.items()) + "]"
    return value


def format_trace(states: list[TraceState]) -> str:
    """Each step with its action and only the values it changed; the initial
    state with only non-empty values."""
    if not states:
        return ""
    lines = []
    first = states[0]
    lines.append(f"State 1  {first.action}")
    for name, raw in first.variables.items():
        value = parse_value(raw)
        if isinstance(value, dict) and all(isinstance(item, dict) for item in value.values()):
            for key, record in value.items():
                shown = {field: item for field, item in record.items() if item not in ("{}", frozenset(), '"Off"', '"Closed"')}
                lines.append(f"  {name}[{key}] = {_show(shown)}")
        else:
            lines.append(f"  {name} = {_show(value)}")
    for previous, state in zip(states, states[1:]):
        where = f" ({state.module})" if state.module else ""
        lines.append(f"State {state.number}  {state.action}{where}")
        changes = []
        for name in state.variables:
            old, new = parse_value(previous.variables.get(name, "")), parse_value(state.variables[name])
            changes += _diff_top(name, old, new)
        lines += [f"  {change}" for change in changes] or ["  (no change)"]
    return "\n".join(lines) + "\n"


def _diff_top(name: str, old, new) -> list[str]:
    if old == new:
        return []
    if isinstance(old, dict) and isinstance(new, dict):
        lines = []
        for key in list(old) + [key for key in new if key not in old]:
            before, after = old.get(key, "<absent>"), new.get(key, "<absent>")
            if isinstance(before, dict) and isinstance(after, dict):
                for field in list(before) + [f for f in after if f not in before]:
                    lines += _leaf(f"{name}[{key}].{field}", before.get(field, "<absent>"),
                                   after.get(field, "<absent>"))
            else:
                lines += _leaf(f"{name}[{key}]", before, after)
        return lines
    return _leaf(name, old, new)


def _leaf(path: str, old, new) -> list[str]:
    if old == new:
        return []
    if isinstance(old, frozenset) and isinstance(new, frozenset):
        lines = []
        if new - old:
            lines.append(f"{path}: + " + ", ".join(sorted(new - old)))
        if old - new:
            lines.append(f"{path}: - " + ", ".join(sorted(old - new)))
        return lines
    return [f"{path}: {_show(old)} -> {_show(new)}"]


# ---------------------------------------------------------------------------
# Running TLC

def run_tlc(module: Path, config: Path | None = None, *, invariants: list[str] | None = None,
            overrides: dict[str, str] | None = None, timeout: float = 600, workers: int = 1,
            simulate: int | None = None, depth: int = 100, out_dir: Path | None = None,
            label: str | None = None, library: Path | None = None,
            jar: Path | None = None) -> TlcResult:
    """Check ``module`` (a .tla file) with ``config`` (default: the .cfg next
    to it). The log, the cfg used and the formatted trace go to ``out_dir``
    as ``<label>.log``, ``<label>.cfg`` and ``<label>.trace``."""
    module = module.resolve()
    config = (config or module.with_suffix(".cfg")).resolve()
    label = label or module.stem
    out_dir = (out_dir or module.parent / "tlc-out").resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = out_dir / f"{label}.cfg"
    cfg.write_text(rewrite_config(config.read_text(encoding="utf-8"), invariants, overrides),
                   encoding="utf-8")
    jar = jar or tla_tools_jar()
    library = library or library_directory()
    java = shutil.which("java")
    if java is None:
        raise ToolError("java is not on PATH (TLC needs Java 11 or newer)")
    log = out_dir / f"{label}.log"
    with tempfile.TemporaryDirectory(prefix="tlc-meta-") as meta:
        # Its own temp dir: TLC unpacks its standard modules there, and runs
        # in parallel would otherwise race on the same files.
        command = [java, "-XX:+UseParallelGC", f"-Djava.io.tmpdir={meta}",
                   f"-DTLA-Library={library}", "-cp", str(jar),
                   "tlc2.TLC", "-workers", str(workers), "-metadir", f"{meta}/states",
                   "-config", str(cfg)]
        if simulate:
            command += ["-simulate", f"num={simulate}", "-depth", str(depth)]
        command.append(module.name)
        started = time.monotonic()
        try:
            completed = subprocess.run(command, cwd=module.parent, capture_output=True, text=True,
                                       timeout=timeout)
            output = completed.stdout + completed.stderr
            timed_out = False
        except subprocess.TimeoutExpired as expired:
            output = (expired.stdout or "") if isinstance(expired.stdout, str) else \
                (expired.stdout or b"").decode(errors="replace")
            timed_out = True
        seconds = time.monotonic() - started
    log.write_text(output, encoding="utf-8")
    result = parse_output(output)
    if timed_out and result.verdict != "violated":
        result.verdict, result.message = "timeout", f"no result within {timeout:.0f} s"
    result.seconds, result.log = seconds, log
    trace_file = out_dir / f"{label}.trace"
    if result.trace:
        trace_file.write_text(f"{result.summary()}\n\n{format_trace(result.trace)}", encoding="utf-8")
    elif trace_file.exists():
        trace_file.unlink()
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="tlc-check",
        description="Check a TLA+ module with TLC and print a short result with a readable trace.")
    parser.add_argument("module", help="The .tla file (its directory is TLC's working directory).")
    parser.add_argument("--config", help="cfg file (default: the .cfg next to the module).")
    parser.add_argument("--inv", action="append", metavar="NAME",
                        help="Check these invariants instead of the cfg's (repeat; "
                             "--inv '' checks none).")
    parser.add_argument("--set", action="append", default=[], metavar="NAME=VALUE",
                        help="Override a constant of the cfg, e.g. --set UidIDOR=TRUE.")
    parser.add_argument("--timeout", type=float, default=600, help="Seconds (default 600).")
    parser.add_argument("--workers", type=int, default=1,
                        help="TLC workers (default 1: shortest counterexample).")
    parser.add_argument("--simulate", type=int, metavar="N",
                        help="Random simulation of N behaviours instead of exhaustive search.")
    parser.add_argument("--depth", type=int, default=100, help="Simulation depth.")
    parser.add_argument("--out", help="Directory for the log, cfg and trace "
                                      "(default: tlc-out/ next to the module).")
    parser.add_argument("--label", help="File name stem for the outputs (default: the module name).")
    args = parser.parse_args(argv)
    invariants = None if args.inv is None else [name for name in args.inv if name]
    overrides = {}
    for item in args.set:
        name, separator, value = item.partition("=")
        if not separator:
            parser.error(f"--set needs NAME=VALUE: {item}")
        overrides[name.strip()] = value.strip()
    try:
        result = run_tlc(Path(args.module), Path(args.config) if args.config else None,
                         invariants=invariants, overrides=overrides, timeout=args.timeout,
                         workers=args.workers, simulate=args.simulate, depth=args.depth,
                         out_dir=Path(args.out) if args.out else None, label=args.label)
    except (ToolError, OSError) as error:
        print(f"tlc-check: {error}", file=sys.stderr)
        return 2
    print(result.summary())
    print(f"log: {result.log}")
    if result.trace:
        print()
        print(format_trace(result.trace), end="")
    return {"ok": 0, "violated": 1}.get(result.verdict, 2)


if __name__ == "__main__":
    sys.exit(main())
