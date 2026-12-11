"""Model checking with agent repair: one root cause per round.

Round 00 checks the model run as it is (the check matrix of ``check.py``).
While a property is violated, the next round takes the shortest
counterexample of any property and shared role and gives it to an agent
session (``skills/matter-modeling/repair.md``) that explains it, names its
root cause and repairs the model minimally. MatterLens validates the repair
mechanically and checks the repaired model; the next counterexample then has
a different root cause. When the agent cannot repair a counterexample, its
cell (property and shared role) is set aside and checking goes on with the
others. Checking ends when every property holds (or only set-aside cells are
violated), a repair stays invalid, or the round limit is reached. The repairs only serve to
reach the next counterexample: the findings are the counterexamples, not the
repaired models.

Everything goes to ``checking/`` in the model run; the run's own model files
are not changed::

    checking/00/model/                the run's model files (library copies included)
    checking/00/check/                their check matrix
    checking/NN/counterexample.trace  the trace round NN starts from
    checking/NN/model/                the model after repair NN (the agent edits it)
    checking/NN/session-K/            agent run records (K > 1: follow-ups)
    checking/NN/repair.json           the agent's account: meaning, root cause, repair
    checking/NN/repair.diff           what repair NN changed
    checking/NN/check/                the check matrix after repair NN
    checking/rounds.json              the rounds, for resuming
    model-checking-findings.json      the findings, for PoC validation
    model-checking-findings.md        the same, for people
"""

from __future__ import annotations

import asyncio
import difflib
import json
import re
import shutil
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

from matterlens.agent_runtime import AgentRequest, AgentRuntime
from matterlens.formal_analysis.check import (LIBRARY_WITNESSES, Cell, check_model, witnesses_of,
                                               write_results)
from matterlens.formal_analysis.modeling import (LIBRARY_FILES, SOURCE_FILE, module_name,
                                                  skill_directory)

CHECKING_DIR = "checking"
ROUNDS_FILE = "rounds.json"
REPAIR_FILE = "repair.json"
FINDINGS = "model-checking-findings"
MAX_SESSIONS = 3                 # per round: the first and two follow-ups
FIXED_CONSTANTS = ("SharedRoles", "AdminRoles", "WindowRoles", "OwnerDevices",
                   "AdversaryEntities")


@dataclass
class Round:
    number: int
    property: str
    sharing: str
    trace: str                       # counterexample.trace, relative to the model run
    trace_length: int
    status: str = "running"          # repaired, cannot_repair, invalid, failed
    kind: str | None = None          # the agent's label: new, refine, model_error
    refines: int | None = None
    trace_meaning: str = ""
    root_cause: str = ""
    repair: str = ""
    files: list[str] = field(default_factory=list)
    assumptions: list[str] = field(default_factory=list)
    witness_changes: dict[str, str] = field(default_factory=dict)   # witness -> reason
    sessions: int = 0
    violated_before: list[str] = field(default_factory=list)
    violated_after: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def _log(message: str) -> None:
    print(f"[{datetime.now():%H:%M:%S}] {message}", file=sys.stderr, flush=True)


def _cell_name(cell: Cell) -> str:
    return f"{cell.invariant} / {cell.sharing}"


def _actions(trace: Path) -> list[str]:
    return re.findall(r"^State \d+\s+(\w+)", trace.read_text(encoding="utf-8"), re.M)


def threat_actions(threat_model: str) -> list[str]:
    """The guest's actions in ThreatModel.tla: those taking the vendor's variables."""
    return re.findall(r"^(\w+)\([^)]*\bvendorVars\)\s*==", threat_model, re.M)


def _constants(cfg: str) -> dict[str, str]:
    found = {}
    for name in FIXED_CONSTANTS:
        match = re.search(rf"^\s*{name}\s*=\s*(.*?)\s*(\\\*.*)?$", cfg, re.M)
        found[name] = match.group(1) if match else ""
    return found


def _definition(module_text: str, name: str) -> str | None:
    """A top-level definition of a module, comments and layout dropped; None
    if the module does not define it."""
    match = re.search(rf"^{name}\s*==.*?(?=^\S|\Z)", module_text, re.M | re.S)
    if not match:
        return None
    return " ".join(re.sub(r"\\\*.*$", "", match.group(0), flags=re.M).split())


def changed_witnesses(before: str, after: str) -> list[str]:
    """The model's own witnesses whose definition a repair changed or removed."""
    return [name for name in witnesses_of(before) if name not in LIBRARY_WITNESSES
            and _definition(after, name) != _definition(before, name)]


def _read_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def round_name(number: int) -> str:
    return f"{number:02d}"


class ModelChecking:
    def __init__(self, vendor: str, run_directory: Path, runtime: AgentRuntime | None = None,
                 model: str | None = None, *, reasoning_effort: str | None = None,
                 mcp_servers=(), extra_path=(), session_timeout: float = 3600,
                 check_timeout: float = 600, jobs: int | None = None,
                 max_rounds: int = 10) -> None:
        self.vendor = vendor
        self.run_directory = run_directory
        self.module = module_name(vendor)
        self.directory = run_directory / CHECKING_DIR
        self.runtime = runtime
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.mcp_servers = tuple(mcp_servers)
        self.extra_path = tuple(extra_path)
        self.session_timeout = session_timeout
        self.check_timeout = check_timeout
        self.jobs = jobs
        self.max_rounds = max_rounds
        self.rounds: list[Round] = []

    # --- state ---------------------------------------------------------------

    def _load(self) -> None:
        path = self.directory / ROUNDS_FILE
        if path.is_file():
            self.rounds = [Round(**item) for item in json.loads(path.read_text(encoding="utf-8"))]
        # A round cut off before it was recorded is redone.
        done = {round_name(0)} | {round_name(item.number) for item in self.rounds}
        for stale in self.directory.glob("[0-9][0-9]"):
            if stale.name not in done:
                shutil.rmtree(stale)

    def _save(self, *, ongoing: bool = False) -> None:
        """Record the rounds and the findings; ``ongoing`` while the chain
        goes on to another round."""
        (self.directory / ROUNDS_FILE).write_text(
            json.dumps([asdict(item) for item in self.rounds], indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        write_findings(self, ongoing=ongoing)

    def _model_files(self) -> list[str]:
        return [f"{self.module}.tla", f"{self.module}.cfg", *LIBRARY_FILES]

    def _check(self, model_dir: Path, out_dir: Path) -> list[Cell]:
        cells = check_model(model_dir / f"{self.module}.tla", out_dir, timeout=self.check_timeout,
                            jobs=self.jobs, log=lambda message: None)
        write_results(cells, out_dir, f"{self.vendor} (round {out_dir.parent.name})")
        return cells

    def cells(self, number: int) -> list[Cell]:
        path = self.directory / round_name(number) / "check" / "check.json"
        return [Cell(**item) for item in json.loads(path.read_text(encoding="utf-8"))]

    def set_aside(self) -> set[str]:
        """Cells (``property / sharing``) the agent could not repair; later
        rounds do not take their counterexamples."""
        return {f"{item.property} / {item.sharing}" for item in self.rounds
                if item.status == "cannot_repair"}

    def last_checked(self) -> int:
        """The latest round whose model was checked: 0, or the last repaired one."""
        repaired = [item.number for item in self.rounds if item.status == "repaired"]
        return repaired[-1] if repaired else 0

    def _round_zero(self) -> None:
        directory = self.directory / round_name(0)
        model_dir = directory / "model"
        if not (directory / "check" / "check.json").is_file():
            model_dir.mkdir(parents=True, exist_ok=True)
            for name in self._model_files():
                shutil.copy2(self.run_directory / name, model_dir / name)
            _log(f"checking the model ({model_dir})")
            self._check(model_dir, directory / "check")

    # --- the loop ------------------------------------------------------------

    def run(self, *, once: bool = False) -> int:
        """0: every property holds, apart from cells the agent could not
        repair (with ``once``: the model checks); 1: stopped (the model does
        not check, a repair is invalid, a harness failure); 4: the round
        limit."""
        self.directory.mkdir(parents=True, exist_ok=True)
        self._load()
        self._round_zero()
        if once:
            self._save()
            return 0 if self.cells(0)[0].verdict == "ok" else 1
        if self.rounds and self.rounds[-1].status not in ("repaired", "cannot_repair"):
            last = self.rounds[-1]
            _log(f"checking stopped at round {round_name(last.number)} ({last.status})")
            self._save()
            return 1
        while True:
            previous = self.last_checked()
            cells = self.cells(previous)
            if cells[0].verdict != "ok":
                _log(f"the model of round {round_name(previous)} does not check: {cells[0].message}")
                self._save()
                return 1
            aside = self.set_aside()
            violated = [c for c in cells if c.kind == "property" and c.verdict == "violated"
                        and _cell_name(c) not in aside]
            if not violated:
                _log("every property holds" + (f" apart from cells set aside: {', '.join(sorted(aside))}"
                                               if aside else ""))
                self._save()
                return 0
            if len(self.rounds) >= self.max_rounds:
                _log(f"stopping: {self.max_rounds} rounds")
                self._save()
                return 4
            item = self._repair_round(previous, cells, violated)
            self.rounds.append(item)
            self._save(ongoing=item.status in ("repaired", "cannot_repair"))
            if item.status == "cannot_repair":
                _log(f"round {round_name(item.number)}: cannot_repair; "
                     f"{item.property} / {item.sharing} is set aside")
            elif item.status != "repaired":
                _log(f"round {round_name(item.number)}: {item.status}; checking stops")
                return 1

    def _repair_round(self, previous_number: int, cells: list[Cell],
                      violated: list[Cell]) -> Round:
        number = len(self.rounds) + 1
        previous = self.directory / round_name(previous_number)
        directory = self.directory / round_name(number)
        order = {id(cell): index for index, cell in enumerate(cells)}
        target = min(violated, key=lambda c: (c.trace_length, order[id(c)]))
        model_dir = directory / "model"
        shutil.copytree(previous / "model", model_dir)
        trace = directory / "counterexample.trace"
        shutil.copy2(previous / "check" / target.trace, trace)
        item = Round(number=number, property=target.invariant, sharing=target.sharing,
                     trace=trace.relative_to(self.run_directory).as_posix(),
                     trace_length=target.trace_length,
                     violated_before=[_cell_name(c) for c in violated])
        _log(f"round {round_name(number)}: {target.invariant} / {target.sharing} "
             f"({target.trace_length} states)")
        before = {name: (previous / "model" / name).read_text(encoding="utf-8")
                  for name in self._model_files()}
        message = self._prompt(number, directory, previous, target, violated, cells)
        session_id = None
        for attempt in range(1, MAX_SESSIONS + 1):
            item.sessions = attempt
            result = asyncio.run(self.runtime.run(AgentRequest(
                prompt=message, working_directory=directory,
                run_directory=directory / f"session-{attempt}",
                model=self.model, reasoning_effort=self.reasoning_effort,
                mcp_servers=self.mcp_servers, extra_path=self.extra_path,
                timeout_seconds=self.session_timeout,
                resume_run_directory=directory / f"session-{attempt - 1}" if session_id else None,
                resume_session_id=session_id)))
            session_id = result.session_id or session_id
            account = _read_json(directory / REPAIR_FILE)
            if account is None:
                if result.status != "completed" and session_id is None:
                    item.status = "failed"
                    item.problems.append(f"session {attempt}: {result.status} {result.error or ''}")
                    return item
                message = (f"`{REPAIR_FILE}` is missing or not valid JSON in {directory}. "
                           "Finish the repair and write it.")
                continue
            for key in ("kind", "refines", "trace_meaning", "root_cause", "repair", "files",
                        "assumptions", "witness_changes"):
                if key in account:
                    setattr(item, key, account[key])
            if account.get("status") == "cannot_repair":
                item.status = "cannot_repair"
                self._write_diff(directory, before)
                return item
            problems = self._validate(directory, before, target)
            if not problems:
                item.status, item.problems = "repaired", []
                item.violated_after = [_cell_name(c) for c in self.cells(number)
                                       if c.kind == "property" and c.verdict == "violated"]
                self._write_diff(directory, before)
                _log(f"round {round_name(number)} repaired: {item.root_cause}")
                return item
            item.problems = problems
            _log(f"round {round_name(number)}, session {attempt}: " + "; ".join(problems))
            message = ("MatterLens checked the repaired model and found problems:\n"
                       + "\n".join(f"- {p}" for p in problems)
                       + f"\n\nFix them in `{model_dir}` and update `{REPAIR_FILE}`.")
        item.status = "invalid"
        self._write_diff(directory, before)
        return item

    def _validate(self, directory: Path, before: dict[str, str], target: Cell) -> list[str]:
        model_dir = directory / "model"
        problems = []
        for name, what in (("Properties.tla", "the properties"),
                           ("ThreatModel.tla", "the threat model")):
            if (model_dir / name).read_text(encoding="utf-8") != before[name]:
                (model_dir / name).write_text(before[name], encoding="utf-8")
                problems.append(f"{name} was changed; MatterLens restored it. Repair the "
                                f"system model, not {what}.")
        module = (model_dir / f"{self.module}.tla").read_text(encoding="utf-8")
        dropped = [name for name in threat_actions(before["ThreatModel.tla"])
                   if f"{name}(" in before[f"{self.module}.tla"] and f"{name}(" not in module]
        if dropped or ("ThreatNext" in before[f"{self.module}.tla"] and "ThreatNext" not in module):
            problems.append("ThreatNext no longer includes "
                            + (", ".join(dropped) if dropped else "the guest's abilities")
                            + "; the guest's abilities in ThreatModel.tla must stay in the model "
                            "(ThreatNext as the template has it, in Next).")
        reasons = (_read_json(directory / REPAIR_FILE) or {}).get("witness_changes")
        reasons = reasons if isinstance(reasons, dict) else {}
        unexplained = [name for name in changed_witnesses(before[f"{self.module}.tla"], module)
                       if not str(reasons.get(name) or "").strip()]
        if unexplained:
            problems.append(f"the witnesses {', '.join(unexplained)} were changed or removed "
                            "without a reason in `witness_changes`. Keep them as they were, "
                            "unless one states the mechanism you are repairing rather than a "
                            "normal flow's outcome (see the rules).")
        cfg = (model_dir / f"{self.module}.cfg").read_text(encoding="utf-8")
        changed = [name for name, value in _constants(cfg).items()
                   if _constants(before[f"{self.module}.cfg"])[name] != value]
        if changed:
            problems.append(f"the cfg's {', '.join(changed)} changed; they must stay as they were.")
        if problems:
            return problems
        cells = self._check(model_dir, directory / "check")
        if cells[0].verdict != "ok":
            return [f"the structural check fails: {cells[0].verdict} {cells[0].message}"]
        lost = [c.invariant for c in cells if c.kind == "witness" and c.verdict != "violated"]
        if lost:
            problems.append("these reachability witnesses no longer hold as expected (a normal "
                            f"flow is no longer reachable): {', '.join(lost)}.")
        for cell in cells:
            if cell.kind == "property" and cell.verdict not in ("ok", "violated"):
                problems.append(f"{_cell_name(cell)}: {cell.verdict} {cell.message}")
            if (cell.kind == "property" and cell.invariant == target.invariant
                    and cell.sharing == target.sharing and cell.verdict == "violated"
                    and _actions(directory / "check" / cell.trace)
                    == _actions(directory / "counterexample.trace")):
                problems.append("the same counterexample is still found "
                                f"({target.invariant} with {target.sharing}).")
        return problems

    def _write_diff(self, directory: Path, before: dict[str, str]) -> None:
        chunks = []
        for name in self._model_files():
            after = (directory / "model" / name).read_text(encoding="utf-8")
            chunks.extend(difflib.unified_diff(before[name].splitlines(keepends=True),
                                               after.splitlines(keepends=True),
                                               f"before/{name}", f"after/{name}"))
        (directory / "repair.diff").write_text("".join(chunks), encoding="utf-8")

    # --- prompt --------------------------------------------------------------

    def _prompt(self, number: int, directory: Path, previous: Path, target: Cell,
                violated: list[Cell], cells: list[Cell]) -> str:
        roles = "{}" if target.sharing == "none" else '{"%s"}' % target.sharing
        listing = "\n".join(f"  - `{c.invariant}` with `{c.sharing}`: {c.trace_length} states, "
                            f"`{previous / 'check' / c.trace}`" for c in violated)
        if self.rounds:
            chain = "\n".join(
                f"  - Repair {round_name(item.number)} ({item.kind}"
                + (f" of {round_name(item.refines)}" if item.refines else "")
                + f"), from `{item.property}` with `{item.sharing}`: root cause: "
                f"{item.root_cause} Repair: {item.repair} "
                f"(diff: `{self.directory / round_name(item.number) / 'repair.diff'}`)"
                for item in self.rounds)
        else:
            chain = "  - (none yet: this is the first repair)"
        witnesses = ", ".join(f"`{c.invariant}`" for c in cells if c.kind == "witness") or "(none)"
        values = {
            "vendor": self.vendor, "module": self.module, "number": round_name(number),
            "trace": str(directory / "counterexample.trace"), "property": target.invariant,
            "sharing": target.sharing, "shared_roles": roles, "violations": listing,
            "work_dir": str(directory), "model_dir": str(self.run_directory),
            "skill_dir": str(skill_directory()), "chain": chain, "witnesses": witnesses,
        }
        text = (skill_directory() / "repair.md").read_text(encoding="utf-8")
        return re.sub(r"\{\{(\w+)\}\}", lambda m: values[m.group(1)], text)


# --- findings ------------------------------------------------------------------


def finding_id(vendor: str, number: int) -> str:
    return f"{vendor}-{round_name(number)}"


def findings(checking: ModelChecking, *, ongoing: bool = False) -> dict:
    """The findings of a model run: one per repair round (its counterexample),
    plus what is still violated in the last checked model. ``ongoing``: the
    chain is going on to another round."""
    run = checking.run_directory
    source = _read_json(run / SOURCE_FILE) or {}
    last = checking.last_checked()
    try:
        cells = checking.cells(last)
    except FileNotFoundError:
        cells = []
    if cells and cells[0].verdict != "ok":
        status = "model_does_not_check"
    elif checking.rounds and checking.rounds[-1].status not in ("repaired", "cannot_repair"):
        status = "stopped"
    elif ongoing:
        status = "in_progress"
    elif any(c.kind == "property" and c.verdict == "violated" and _cell_name(c) not in
             checking.set_aside() for c in cells):
        status = "open"
    elif checking.set_aside():
        status = "set_aside"
    else:
        status = "all_hold"
    check_dir = f"{CHECKING_DIR}/{round_name(last)}/check"
    return {
        "vendor": checking.vendor,
        "model_run": run.name,
        "profile_run": Path(source["profile"]).name if source.get("profile") else None,
        "model": {"module": f"{checking.module}.tla", "cfg": f"{checking.module}.cfg",
                  "notes": "model-notes.md", "profile": "profile/"},
        "rounds": len(checking.rounds),
        "status": status,
        "findings": [{
            "id": finding_id(checking.vendor, item.number),
            "round": item.number,
            "property": item.property,
            "sharing": item.sharing,
            "trace": item.trace,
            "trace_length": item.trace_length,
            "meaning": item.trace_meaning,
            "root_cause": item.root_cause,
            "assumptions": item.assumptions,
            "repair": item.repair,
            "witness_changes": item.witness_changes,
            "repair_diff": f"{CHECKING_DIR}/{round_name(item.number)}/repair.diff",
            "repair_status": item.status,
            "agent_label": item.kind,
            "refines": finding_id(checking.vendor, item.refines) if item.refines else None,
        } for item in checking.rounds],
        "open": [{"property": c.invariant, "sharing": c.sharing,
                  "trace": f"{check_dir}/{c.trace}", "trace_length": c.trace_length}
                 for c in cells if c.kind == "property" and c.verdict == "violated"],
    }


STATUS_TEXT = {
    "in_progress": "checking goes on to the next round (if it is not running, run it again "
                   "to continue)",
    "all_hold": "every property holds after the last repair",
    "open": "violations are left unrepaired (round limit, or checked without repair)",
    "stopped": "checking stopped at a round whose repair stayed invalid or failed",
    "set_aside": "every property holds apart from the cells the agent could not repair",
    "model_does_not_check": "the last model does not pass the structural check",
    "truncated": "this example keeps only the first round; the later rounds are withheld",
}


def write_findings(checking: ModelChecking, *, ongoing: bool = False) -> Path:
    data = findings(checking, ongoing=ongoing)
    run = checking.run_directory
    (run / f"{FINDINGS}.json").write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                                          encoding="utf-8")
    lines = [f"# Model checking findings: {data['vendor']} ({data['model_run']})", "",
             f"Profile `{data['profile_run']}`; model [{data['model']['module']}]"
             f"({data['model']['module']}), [{data['model']['cfg']}]({data['model']['cfg']}), "
             f"[model-notes.md](model-notes.md). {data['rounds']} repair rounds; "
             f"{STATUS_TEXT[data['status']]}.", "",
             "Each finding is the shortest counterexample of a round: the model as repaired "
             "by the earlier rounds still violates a property this way. Its repair only lets "
             "checking reach the next counterexample.", ""]
    if data["findings"]:
        lines += ["| ID | Property / sharing | Trace | Root cause | Assumptions |",
                  "| --- | --- | --- | --- | --- |"]
        for item in data["findings"]:
            lines.append(f"| {item['id']} | `{item['property']}` / `{item['sharing']}` | "
                         f"[{item['trace_length']} states]({item['trace']}) | "
                         f"{item['root_cause']} | {'; '.join(item['assumptions']) or '-'} |")
    if data["open"]:
        lines += ["", "Still violated in the last checked model:", ""]
        lines += [f"- `{c['property']}` / `{c['sharing']}`: [{c['trace_length']} states]"
                  f"({c['trace']})" for c in data["open"]]
    for item in data["findings"]:
        label = item["agent_label"] or "-"
        if item["refines"]:
            label += f" of {item['refines']}"
        lines += ["", f"## {item['id']}: `{item['property']}` with `{item['sharing']}`", "",
                  f"- Trace: [{item['trace']}]({item['trace']}) ({item['trace_length']} states)",
                  f"- Meaning: {item['meaning']}",
                  f"- Root cause: {item['root_cause']}",
                  "- Rests on assumptions: " + ("; ".join(item["assumptions"]) or "none"),
                  f"- Repair ({item['repair_status']}; agent label {label}): {item['repair']} "
                  f"([diff]({item['repair_diff']}))"]
        lines += [f"- Witness `{name}` changed: {reason}"
                  for name, reason in item["witness_changes"].items()]
    path = run / f"{FINDINGS}.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
