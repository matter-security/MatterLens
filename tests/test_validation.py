"""PoC Validation orchestration: one finding per phase, with a fake runtime."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from matterlens.poc_validation.validation import (ValidationRun, prepare, read_validation,
                                                   skill_directory)
from matterlens.profiling.orchestrator import ProfileState, RunSettings
from tests.fakes import FakeDevices, FakeRuntime, end, no_server

VALUES = {
    "vendor": "acme", "app_package": "com.acme", "app_version": "1.0",
    "notes_path": "/v/acme-notes.md", "analysis_apk": "/w/merged.apk", "frida_version": "17.7.3",
    "owner_description": "an emulator", "owner_serial": "emulator-5554",
    "owner_mobile": "owner-avd", "owner_model": "`sdk`",
    "guest_description": "a phone", "guest_serial": "SERIAL", "guest_mobile": "SERIAL",
    "guest_model": "`Pixel`", "accounts": "Owner and guest phones.",
}

FINDINGS = {
    "vendor": "acme", "model_run": "20261207-model", "profile_run": "20261130-profile",
    "model": {"module": "Acme.tla", "cfg": "Acme.cfg", "notes": "model-notes.md",
              "profile": "profile/"},
    "rounds": 2, "status": "open",
    "findings": [
        {"id": "acme-01", "round": 1, "property": "NormalGuestCannotAdminister",
         "sharing": "Member", "trace": "checking/01/counterexample.trace", "trace_length": 7,
         "meaning": "A Member writes the device ACL over its commissioning session.",
         "root_cause": "The commissionee endpoint issues a device NOC to a Member.",
         "assumptions": ["A2: the commissionee endpoint accepts a Member"],
         "repair": "Require an admin role at the commissionee endpoint.",
         "repair_diff": "checking/01/repair.diff", "repair_status": "repaired",
         "agent_label": "new", "refines": None},
        {"id": "acme-02", "round": 2, "property": "RevokedCannotOperate", "sharing": "Member",
         "trace": "checking/02/counterexample.trace", "trace_length": 9,
         "meaning": "After removal the guest controller still opens CASE.",
         "root_cause": "Removal leaves the guest fabric on the device.",
         "assumptions": [], "repair": "Removal deletes the guest fabric.",
         "repair_diff": "checking/02/repair.diff", "repair_status": "repaired",
         "agent_label": "new", "refines": None},
    ],
    "open": [],
}


def validates(verdict):
    """A session that writes the finding's validation.json, then ends the phase."""
    def step(request):
        fid = re.sub(r"^\d+-", "", Path(request.run_directory).name)
        out = Path(request.working_directory) / fid / "validation.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"verdict": verdict, "summary": f"{verdict} on the device"}))
        return end("phase_done", f"validated {fid}")
    return step


class ValidationRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.model_run = root / "models" / "20261207-model"
        (self.model_run / "profile").mkdir(parents=True)
        (self.model_run / "profile" / "summary.md").write_text("# summary\n")
        (self.model_run / "model-checking-findings.json").write_text(json.dumps(FINDINGS))
        for number in (1, 2):
            trace = self.model_run / "checking" / f"{number:02d}" / "counterexample.trace"
            trace.parent.mkdir(parents=True)
            trace.write_text(f"VIOLATED property (trace of {number} states)\n")
        self.run_dir = root / "validations" / "20261207-run"

    def make_run(self, script, skip=(), answers=("",)):
        findings = prepare(self.run_dir, self.model_run, list(skip))
        phases = [item["id"] for item in findings["findings"] if item["id"] not in skip]
        state = ProfileState(vendor="acme", runtime="fake", model="m", reasoning_effort=None,
                             phases=phases, created="t")
        state.save(self.run_dir)
        values = {**VALUES, "model_dir": str(self.model_run),
                  "profile_dir": str(self.model_run / "profile")}
        runtime = FakeRuntime(script)
        answers = list(answers)

        def await_answer(queue, request):
            return queue.answer(request.id, answers.pop(0) if answers else "", "done", via="test")

        settings = RunSettings(phase_limits={item: 4 for item in phases})
        run = ValidationRun(self.run_dir, state, runtime, values, settings, findings,
                            await_answer=await_answer, terminal=False)
        run.human_server = no_server
        run.devices = FakeDevices()
        return run, runtime

    def test_each_finding_is_one_phase(self) -> None:
        run, runtime = self.make_run([validates("confirmed"), validates("not_reproduced")])
        self.assertEqual(run.run(), 0)
        phases = [r.run_directory.name for r in runtime.requests]
        self.assertEqual(phases, ["01-acme-01", "02-acme-02"])
        self.assertEqual(read_validation(self.run_dir / "acme-01" / "validation.json")["verdict"],
                         "confirmed")
        summary = (self.run_dir / "summary.md").read_text()
        self.assertIn("| [acme-01](acme-01/report.md) |", summary)
        self.assertIn("confirmed", summary)
        self.assertIn("not_reproduced", summary)

    def test_a_model_only_trace_is_left_for_a_person(self) -> None:
        run, _ = self.make_run([validates("confirmed"), validates("model_only")])
        self.assertEqual(run.run(), 0)
        summary = (self.run_dir / "summary.md").read_text()
        self.assertIn("| model_only |", summary)
        self.assertIn("left for a person to judge", summary)

    def test_phase_done_without_validation_json_continues(self) -> None:
        run, runtime = self.make_run([end("phase_done", "forgot to write it"),
                                      validates("confirmed"), validates("blocked")])
        self.assertEqual(run.run(), 0)
        phases = [r.run_directory.name for r in runtime.requests]
        self.assertEqual(phases, ["01-acme-01", "02-acme-01", "03-acme-02"])
        self.assertEqual(run.state.sessions[0].outcome, "continue")
        self.assertIn("validation.json is missing or invalid", run.state.sessions[0].summary)

    def test_the_briefing_carries_the_finding_and_earlier_results(self) -> None:
        run, runtime = self.make_run([validates("confirmed"), validates("not_reproduced")])
        run.run()
        first, second = runtime.requests[0].prompt, runtime.requests[1].prompt
        self.assertIn("acme-01", first)
        self.assertIn("A Member writes the device ACL", first)
        self.assertIn("A2: the commissionee endpoint accepts a Member", first)
        self.assertIn(str(self.model_run / "checking/01/counterexample.trace"), first)
        # the second finding's session is told the first finding's verdict
        self.assertIn("acme-01: confirmed", second)
        # and that its trace ran on the model with round 1's repair in it
        self.assertIn("with no repairs", first)
        self.assertIn("this finding is round 2", second)
        self.assertIn("- Round 1 (acme-01, `NormalGuestCannotAdminister` / `Member`): Require "
                      "an admin role at the commissionee endpoint.", second)
        self.assertNotIn("Removal deletes the guest fabric",
                         second.split("this finding is round 2")[1])
        # only the run's last finding is told to clean up fully
        self.assertNotIn("This is the run's last finding", first)
        self.assertIn("This is the run's last finding", second)

    def test_skip_drops_a_finding(self) -> None:
        run, runtime = self.make_run([validates("confirmed")], skip=["acme-02"])
        self.assertEqual(run.run(), 0)
        self.assertEqual([r.run_directory.name for r in runtime.requests], ["01-acme-01"])
        self.assertIn("| acme-02 | `RevokedCannotOperate` / `Member` | skipped |",
                      (self.run_dir / "summary.md").read_text())

    def test_the_skill_prompt_renders(self) -> None:
        run, _ = self.make_run([validates("confirmed"), validates("confirmed")])
        prompt = run.preview()
        self.assertNotIn("{{", prompt)
        self.assertIn(str(skill_directory()), prompt)


if __name__ == "__main__":
    unittest.main()
