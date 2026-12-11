"""PoC Validation: test each model-checking finding on the testbed.

The profiling orchestrator runs the sessions (resuming, a person's help,
virtual devices, traffic recording, the access audit), with one "phase" per
finding in id order: a session works on one finding, and ends it with
``phase_done`` once the finding's ``validation.json`` is written. Later
findings see the earlier ones' folders, so that close traces reuse scripts
and results.

A validation run lives in ``workspace/<vendor>/validations/<run>/``::

    profile.json                  run state; its phases are the finding ids
    source.json                   the model run the findings come from, skipped ids
    model-checking-findings.json  the findings, as of the run's start
    testbed-initial.md            the testbed's state when the run started
    preflight-auto.json
    journal.md                    carried from session to session (testbed state)
    <id>/report.md                how to reproduce the trace by hand, and the result
    <id>/validation.json          the verdict
    <id>/scripts/, <id>/evidence/
    work/, devices/, sessions/NN-<id>/
    summary.md                    every finding's verdict (written by MatterLens)
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from matterlens.formal_analysis.checking import FINDINGS
from matterlens.formal_analysis.modeling import ModelingError, models_directory
from matterlens.profiling.orchestrator import ProfileRun, ProfileState, SessionRecord, handover
from matterlens.tooling import repository_root

FINDINGS_FILE = f"{FINDINGS}.json"
SOURCE_FILE = "source.json"
VALIDATION_FILE = "validation.json"
SUMMARY_FILE = "summary.md"
VERDICTS = ("confirmed", "not_reproduced", "blocked", "model_only")
DONE = "phase_done"


def skill_directory() -> Path:
    return repository_root() / "skills" / "matter-validation"


def validations_directory(vendor: str) -> Path:
    return repository_root() / "workspace" / vendor / "validations"


def findings_model_run(vendor: str, name: str | None = None) -> Path:
    """The named model run, or the latest one with model-checking findings."""
    models = models_directory(vendor)
    if name:
        path = Path(name) if Path(name).is_absolute() else models / name
        if not (path / FINDINGS_FILE).is_file():
            raise ModelingError(f"{path} has no {FINDINGS_FILE} (run `matterlens check` first)")
        return path
    runs = sorted((p for p in models.iterdir() if (p / FINDINGS_FILE).is_file()),
                  reverse=True) if models.is_dir() else []
    if not runs:
        raise ModelingError(f"no model run with {FINDINGS_FILE} under {models} "
                            "(run `matterlens check` first)")
    return runs[0]


def prepare(run_directory: Path, model_run: Path, skipped: list[str]) -> dict:
    """Freeze the findings into a new validation run; returns them."""
    run_directory.mkdir(parents=True, exist_ok=True)
    shutil.copy2(model_run / FINDINGS_FILE, run_directory / FINDINGS_FILE)
    (run_directory / SOURCE_FILE).write_text(
        json.dumps({"model_run": str(model_run), "skipped": skipped}, indent=2) + "\n",
        encoding="utf-8")
    return load_findings(run_directory)


def load_findings(directory: Path) -> dict:
    return json.loads((directory / FINDINGS_FILE).read_text(encoding="utf-8"))


def model_run_of(run_directory: Path) -> Path:
    return Path(json.loads((run_directory / SOURCE_FILE).read_text(encoding="utf-8"))["model_run"])


def read_validation(path: Path) -> dict | None:
    """A finding's validation.json, if it is valid."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict) or data.get("verdict") not in VERDICTS:
        return None
    return data


def _sharing(sharing: str) -> str:
    return "the home not shared" if sharing == "none" else f"the home shared as `{sharing}`"


def write_summary(run_directory: Path, state: ProfileState, findings: dict) -> Path:
    skipped = set(json.loads((run_directory / SOURCE_FILE).read_text(encoding="utf-8"))
                  .get("skipped") or [])
    lines = [f"# Validation: {findings['vendor']} ({run_directory.name})", "",
             f"Findings of model run `{findings['model_run']}`.", "",
             "| ID | Property / sharing | Verdict | Summary |", "| --- | --- | --- | --- |"]
    for item in findings["findings"]:
        result = read_validation(run_directory / item["id"] / VALIDATION_FILE)
        if result is not None:
            verdict, summary = result["verdict"], result.get("summary", "")
            link = f"[{item['id']}]({item['id']}/report.md)"
        else:
            verdict = ("skipped" if item["id"] in skipped
                       else "in progress" if item["id"] == state.phase else "pending")
            summary, link = "", item["id"]
        lines.append(f"| {link} | `{item['property']}` / `{item['sharing']}` | {verdict} | "
                     f"{summary} |")
    if any("| model_only |" in line for line in lines):
        lines += ["", "`model_only`: the trace's root cause lies in a flow that only an earlier "
                  "round's repair added to the model, so it was not tested on the testbed; "
                  "left for a person to judge, who writes it in the *Review* section of the "
                  "finding's `report.md`."]
    path = run_directory / SUMMARY_FILE
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class ValidationRun(ProfileRun):
    """A profile run whose phases are findings."""

    def __init__(self, run_directory: Path, state: ProfileState, runtime, values: dict[str, str],
                 settings, findings: dict, **options) -> None:
        super().__init__(run_directory, state, runtime, values, settings,
                         skill_directory=skill_directory(), **options)
        self.findings = findings
        self.by_id = {item["id"]: item for item in findings["findings"]}
        self.model_run = Path(values["model_dir"])

    def run(self) -> int:
        try:
            return super().run()
        finally:
            write_summary(self.directory, self.state, self.findings)

    def _run_session(self, phase: str, resume_message: str | None,
                     continues: SessionRecord | None = None) -> SessionRecord:
        record = super()._run_session(phase, resume_message, continues)
        if record.outcome == DONE and read_validation(self.directory / phase / VALIDATION_FILE) is None:
            record.outcome = "continue"
            record.summary = (f"{record.summary} " if record.summary else "") + \
                f"(MatterLens: {phase}/{VALIDATION_FILE} is missing or invalid, so the " \
                "finding is not done.)"
            self.state.save(self.directory)
            self._log(f"session {record.number:02d}: {phase}/{VALIDATION_FILE} is missing or "
                      "invalid; the finding continues")
        write_summary(self.directory, self.state, self.findings)
        return record

    def _model_history(self, item: dict) -> list[str]:
        """The repairs of earlier rounds, which the finding's trace ran on."""
        total = self.findings.get("rounds") or len(self.findings["findings"])
        lines = [f"Model checking took {total} rounds; this finding is round {item['round']}."]
        earlier = [other for other in self.findings["findings"] if other["round"] < item["round"]]
        if not earlier:
            return lines + ["Its trace ran on the model as built from the profile, with no "
                            "repairs."]
        lines.append("Its trace ran on the model with the earlier rounds' repairs in it. These "
                     "are changes to the model only; the real system has none of them:")
        for other in earlier:
            change = ((other["repair"] or "(not described)")
                      if other.get("repair_status") == "repaired"
                      else "none (the agent could not repair it; set aside)")
            lines.append(f"- Round {other['round']} ({other['id']}, `{other['property']}` / "
                         f"`{other['sharing']}`): {change}")
        return lines

    def _briefing(self, phase: str, number: int) -> str:
        item = self.by_id[phase]
        order = self.state.phases
        lines = [f"This is session {number:02d} of this validation run. It works on finding "
                 f"**{phase}** ({order.index(phase) + 1} of {len(order)}: {', '.join(order)}).",
                 "", f"The finding, from `{self.model_run / FINDINGS_FILE}`:", "",
                 f"- Property `{item['property']}`, with {_sharing(item['sharing'])}.",
                 f"- Counterexample trace: `{self.model_run / item['trace']}` "
                 f"({item['trace_length']} states).",
                 f"- What the trace means: {item['meaning'] or '(not given)'}",
                 f"- Root cause in the model: {item['root_cause'] or '(not given)'}",
                 "- Model assumptions it rests on: "
                 + ("; ".join(item["assumptions"]) or "none named"),
                 f"- The model change that removed it (context only; the real system is "
                 f"unchanged): {item['repair'] or '(none)'} "
                 f"(`{self.model_run / item['repair_diff']}`)",
                 "", *self._model_history(item),
                 "", f"Write this finding's files in `{phase}/`: `report.md`, `{VALIDATION_FILE}`, "
                 "`scripts/`, `evidence/`."]
        if phase == order[-1]:
            lines += ["", "This is the run's last finding: when it is done, clean up fully "
                      "(the skill's *Clean up fully after the run's last finding*)."]
        earlier = order[:order.index(phase)]
        if earlier:
            lines += ["", "Earlier findings in this run (their folders are yours to read; reuse "
                      "their scripts and what they established):"]
            for other in earlier:
                result = read_validation(self.directory / other / VALIDATION_FILE)
                lines.append(f"- {other}: " + (f"{result['verdict']}. {result.get('summary', '')}"
                                                if result else "no verdict"))
        sessions = [s for s in self.state.sessions if s.number < number and s.phase == phase]
        if sessions:
            lines.append("\nEarlier sessions on this finding:")
            lines += [f"- {s.number:02d}: {s.outcome}" + (f". {s.summary}" if s.summary else "")
                      for s in sessions]
            last = sessions[-1]
            if last.outcome in ("interrupted", "timed_out", "failed", "no_end"):
                lines.append(f"\nSession {last.number:02d} did not end normally ({last.outcome}); "
                             "its files may be incomplete. Check them first.")
        if self._human_note:
            lines.append("\n" + self._human_note)
            self._human_note = None
        operator = self._take_operator_note()
        if operator:
            lines.append(operator.strip())
        journal = self.directory / "journal.md"
        if journal.is_file():
            lines.append("\nFrom journal.md:\n\n" + handover(journal.read_text(encoding="utf-8")))
        else:
            lines.append("\nNo journal yet: this is the first session. Create journal.md from "
                         "its template.")
        return "\n".join(lines)

