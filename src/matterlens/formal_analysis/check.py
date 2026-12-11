"""The check matrix: check one vendor model against the security properties.

For one model: the cfg's structural invariants and the reachability
witnesses once, then every security property with the home not shared and
with each role of the cfg's ``SharedRoles`` on its own. Each property is one
TLC run, so every violation comes with its own shortest counterexample.
Results go to the given directory (``checking/NN/check/`` in a model run):
``check.json``, ``report.md`` and one ``.trace`` per violation.
"""

from __future__ import annotations

import json
import os
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass
from pathlib import Path

from matterlens.formal_analysis.tlc import TlcResult, run_tlc

PROPERTIES = ("NormalGuestCannotAdminister", "RevokedCannotOperate")
LIBRARY_WITNESSES = ("NeverCommissioned", "NeverToggled", "GuestNeverDelegated")


@dataclass
class Cell:
    label: str
    kind: str                 # "structure", "witness", "property"
    invariant: str
    sharing: str              # "cfg", "none" or a role
    verdict: str
    distinct_states: int | None
    seconds: float
    trace_length: int
    trace: str | None         # file name under check/, when violated
    message: str = ""


def shared_roles_of(cfg_text: str) -> list[str]:
    match = re.search(r"^\s*SharedRoles\s*=\s*\{([^}]*)\}", cfg_text, re.M)
    return re.findall(r'"([^"]*)"', match.group(1)) if match else []


def witnesses_of(module_text: str) -> list[str]:
    """The library's witnesses plus the model's own ``Never...`` definitions."""
    own = re.findall(r"^(Never\w*)\s*==", module_text, re.M)
    return list(dict.fromkeys([*LIBRARY_WITNESSES, *own]))


def check_model(module: Path, out_dir: Path, *, timeout: float = 600, jobs: int | None = None,
                properties: tuple[str, ...] = PROPERTIES, log=print) -> list[Cell]:
    config = module.with_suffix(".cfg")
    roles = shared_roles_of(config.read_text(encoding="utf-8"))
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*"):
        if old.suffix in (".trace", ".log", ".cfg"):
            old.unlink()

    def run(kind: str, invariant: str | None, sharing: str) -> Cell:
        overrides = None
        if sharing == "none":
            overrides = {"SharedRoles": "{}"}
        elif sharing != "cfg":
            overrides = {"SharedRoles": '{"%s"}' % sharing}
        name = invariant or "cfg"
        label = f"{kind}-{re.sub(r'[^A-Za-z0-9]+', '', sharing)}-{name}"
        result: TlcResult = run_tlc(module, config, invariants=[invariant] if invariant else None,
                                    overrides=overrides, timeout=timeout, out_dir=out_dir,
                                    label=label)
        if result.verdict != "error":
            for suffix in (".log", ".cfg"):
                (out_dir / f"{label}{suffix}").unlink(missing_ok=True)
        return Cell(label=label, kind=kind, invariant=result.invariant or name, sharing=sharing,
                    verdict=result.verdict, distinct_states=result.distinct_states,
                    seconds=round(result.seconds, 1), trace_length=len(result.trace),
                    trace=f"{label}.trace" if result.trace else None, message=result.message)

    structure = run("structure", None, "cfg")
    log(f"structure: {structure.verdict} ({structure.distinct_states} states)")
    if structure.verdict != "ok":
        return [structure]
    tasks = [("witness", w, "cfg") for w in witnesses_of(module.read_text(encoding="utf-8"))]
    tasks += [("property", p, sharing) for sharing in ["none", *roles] for p in properties]
    workers = jobs or max(1, (os.cpu_count() or 2) // 2)
    log(f"{len(tasks)} checks, {workers} at a time")
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return [structure, *pool.map(lambda task: run(*task), tasks)]


def write_results(cells: list[Cell], out_dir: Path, title: str) -> Path:
    (out_dir / "check.json").write_text(json.dumps([asdict(cell) for cell in cells], indent=2) + "\n",
                                        encoding="utf-8")
    lines = [f"# Check: {title}", ""]
    structure = cells[0]
    path = out_dir / "report.md"
    if structure.verdict != "ok":
        lines += [f"The model does not check: {structure.verdict} {structure.message}"]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path
    lines += [f"Structural invariants hold ({structure.distinct_states} distinct states).", "",
              "## Reachability witnesses", "",
              "Expected VIOLATED: the normal flow is reachable.", "",
              "| Witness | Result |", "| --- | --- |"]
    for cell in (c for c in cells if c.kind == "witness"):
        ok = "reachable" if cell.verdict == "violated" else f"**{cell.verdict}**"
        lines.append(f"| {cell.invariant} | {ok} |")
    properties = list(dict.fromkeys(c.invariant for c in cells if c.kind == "property"))
    sharings = list(dict.fromkeys(c.sharing for c in cells if c.kind == "property"))
    index = {(c.sharing, c.invariant): c for c in cells if c.kind == "property"}
    lines += ["", "## Properties", "",
              "`ok` holds; `VIOLATED (n)` with a trace of n states. Sharing `none` is the "
              "baseline with the home not shared; a role means the owner may share with that "
              "role only.", "",
              "| Property | " + " | ".join(sharings) + " |",
              "| --- | " + " | ".join("---" for _ in sharings) + " |"]
    for prop in properties:
        row = []
        for sharing in sharings:
            cell = index.get((sharing, prop))
            if cell is None:
                row.append("")
            elif cell.verdict == "violated":
                row.append(f"[VIOLATED ({cell.trace_length})]({cell.trace})")
            else:
                row.append(cell.verdict)
        lines.append(f"| {prop} | " + " | ".join(row) + " |")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
