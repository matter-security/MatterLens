"""Model checking with agent repair: check, hand the shortest counterexample
to an agent, validate its repair, follow up when the repair does not check;
the findings files."""

import json
import shutil
import tempfile
import unittest
from unittest import mock
from pathlib import Path

from matterlens.formal_analysis import checking as checking_module
from matterlens.formal_analysis.checking import ModelChecking, changed_witnesses
from matterlens.formal_analysis.modeling import LIBRARY_FILES
from matterlens.formal_analysis.tlc import library_directory, tla_tools_jar
from matterlens.tooling import ToolError
from tests.fakes import FakeRuntime

ACCOUNT = {"status": "repaired", "kind": "new", "refines": None,
           "trace_meaning": "The admin guest signs its own NOC and keeps it after removal.",
           "root_cause": "The local CA signs an admin-CAT NOC for any delegated app.",
           "repair": "Only the owner's app may request the admin CAT.",
           "files": ["Acme.tla"], "assumptions": []}
GUARD = "    /\\ AdminCAT \\in requested => homeRole[app] \\in AddRoles\n"


def writes_account(request):
    (Path(request.working_directory) / "repair.json").write_text(json.dumps(ACCOUNT))


def repairs(request):
    model = Path(request.working_directory) / "model" / "Acme.tla"
    text = model.read_text()
    model.write_text(text.replace(GUARD, GUARD + "    /\\ AdminCAT \\in requested => app = ownerApp"
                                              "   \\* REPAIR 01\n"))
    writes_account(request)


class ModelCheckingTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            tla_tools_jar()
        except ToolError as error:
            self.skipTest(str(error))
        if shutil.which("java") is None:
            self.skipTest("java missing")
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.run_dir = Path(self._tmp.name) / "run"
        self.run_dir.mkdir()
        for name in LIBRARY_FILES:
            shutil.copy2(library_directory() / name, self.run_dir / name)
        for name in ("Acme.tla", "Acme.cfg"):
            shutil.copy2(library_directory() / "examples" / name, self.run_dir / name)

    def test_once_checks_without_an_agent(self) -> None:
        checking = ModelChecking("acme", self.run_dir, jobs=4, check_timeout=300)
        self.assertEqual(checking.run(once=True), 0)
        data = json.loads((self.run_dir / "model-checking-findings.json").read_text())
        self.assertEqual((data["status"], data["rounds"], data["findings"]), ("open", 0, []))
        self.assertIn({"property": "RevokedCannotOperate", "sharing": "Admin"},
                      [{k: c[k] for k in ("property", "sharing")} for c in data["open"]])
        self.assertTrue(all((self.run_dir / c["trace"]).is_file() for c in data["open"]))

    def test_a_rejected_repair_gets_a_follow_up(self) -> None:
        reads_code = "    \\/ \\E device \\in OwnerDevices : GuestReadsSetupCode(device, vendorVars)\n"

        def edits_properties(request):
            props = Path(request.working_directory) / "model" / "Properties.tla"
            props.write_text(props.read_text().replace("RevokedCannotOperate ==",
                                                       "RevokedCannotOperate == TRUE\nOld =="))
            threat = Path(request.working_directory) / "model" / "ThreatModel.tla"
            threat.write_text(threat.read_text().replace("GuestResetsDevice(device, vendorVars) ==",
                                                         "GuestResetsDevice(device, vendorVars) == FALSE\nX =="))
            model = Path(request.working_directory) / "model" / "Acme.tla"
            self.assertIn(reads_code, model.read_text())
            model.write_text(model.read_text().replace(reads_code, ""))
            writes_account(request)

        def restores_and_repairs(request):
            model = Path(request.working_directory) / "model" / "Acme.tla"
            model.write_text(model.read_text().replace("ThreatNext ==\n", "ThreatNext ==\n" + reads_code))
            repairs(request)
        runtime = FakeRuntime([edits_properties, restores_and_repairs])
        checking = ModelChecking("acme", self.run_dir, runtime, "m", jobs=4, max_rounds=1,
                                 check_timeout=300)
        self.assertIn(checking.run(), (0, 4))
        first = checking.rounds[0]
        self.assertEqual((first.status, first.sessions, first.kind), ("repaired", 2, "new"))
        self.assertEqual((first.property, first.sharing), ("RevokedCannotOperate", "Admin"))
        self.assertIn("RevokedCannotOperate / Admin", first.violated_before)
        prompt, follow_up = runtime.requests[0].prompt, runtime.requests[1].prompt
        self.assertIn("counterexample.trace", prompt)
        self.assertIn("NeverCommissioned", prompt)
        self.assertIn("Properties.tla was changed", follow_up)
        self.assertIn("ThreatModel.tla was changed", follow_up)
        self.assertIn("ThreatNext no longer includes GuestReadsSetupCode", follow_up)
        self.assertEqual(runtime.requests[1].resume_session_id, "sid-1")
        rounds = self.run_dir / "checking"
        self.assertEqual((rounds / "01" / "model" / "Properties.tla").read_text(),
                         (library_directory() / "Properties.tla").read_text())
        self.assertEqual((rounds / "01" / "model" / "ThreatModel.tla").read_text(),
                         (library_directory() / "ThreatModel.tla").read_text())
        self.assertIn("REPAIR 01", (rounds / "01" / "repair.diff").read_text())
        self.assertEqual((self.run_dir / "Acme.tla").read_text(),
                         (library_directory() / "examples" / "Acme.tla").read_text())
        data = json.loads((self.run_dir / "model-checking-findings.json").read_text())
        finding = data["findings"][0]
        self.assertEqual((finding["id"], finding["trace"], finding["root_cause"]),
                         ("acme-01", "checking/01/counterexample.trace", ACCOUNT["root_cause"]))
        self.assertTrue((self.run_dir / finding["trace"]).is_file())
        self.assertIn("acme-01", (self.run_dir / "model-checking-findings.md").read_text())

    def test_a_cell_the_agent_cannot_repair_is_set_aside(self) -> None:
        def cannot(request):
            account = dict(ACCOUNT, status="cannot_repair", repair="The share grants it by design.")
            (Path(request.working_directory) / "repair.json").write_text(json.dumps(account))
        runtime = FakeRuntime([cannot])
        checking = ModelChecking("acme", self.run_dir, runtime, "m", jobs=4, max_rounds=3,
                                 check_timeout=300)
        statuses = []
        real = checking_module.write_findings

        def records(run, *, ongoing=False):
            statuses.append(checking_module.findings(run, ongoing=ongoing)["status"])
            return real(run, ongoing=ongoing)
        with mock.patch.object(checking_module, "write_findings", records):
            self.assertEqual(checking.run(), 0)      # nothing else to repair
        # between rounds the findings say the chain goes on; at the end, how it ended
        self.assertEqual(statuses, ["in_progress", "set_aside"])
        self.assertEqual([r.status for r in checking.rounds], ["cannot_repair"])
        self.assertEqual(checking.set_aside(), {"RevokedCannotOperate / Admin"})
        data = json.loads((self.run_dir / "model-checking-findings.json").read_text())
        self.assertEqual((data["status"], data["findings"][0]["repair_status"]),
                         ("set_aside", "cannot_repair"))
        self.assertEqual(ModelChecking("acme", self.run_dir, runtime, "m").run(), 0)  # resumes

    def test_a_changed_witness_needs_a_reason(self) -> None:
        acme = self.run_dir / "Acme.tla"
        acme.write_text(acme.read_text().replace("\n====", "\n\\* a vendor flow\n"
                        'NeverHubToggles == homeRole[ownerApp] # "Owner" \\* violated at once\n\n===='))

        def changes_witness(request):
            model = Path(request.working_directory) / "model" / "Acme.tla"
            model.write_text(model.read_text().replace(
                'NeverHubToggles == homeRole[ownerApp] # "Owner"',
                'NeverHubToggles ==\n    homeRole[ownerApp] \\notin {"Owner"}'))
            repairs(request)

        def explains(request):
            account = dict(ACCOUNT, witness_changes={"NeverHubToggles": "it named the mechanism"})
            (Path(request.working_directory) / "repair.json").write_text(json.dumps(account))

        before = acme.read_text()
        self.assertEqual(changed_witnesses(before, before.replace("\\* violated at once", "")), [])
        self.assertEqual(changed_witnesses(before, before.replace("# \"Owner\"", "# \"None\"")),
                         ["NeverHubToggles"])
        runtime = FakeRuntime([changes_witness, explains])
        checking = ModelChecking("acme", self.run_dir, runtime, "m", jobs=4, max_rounds=1,
                                 check_timeout=300)
        checking.run()
        self.assertIn("NeverHubToggles were changed or removed", runtime.requests[1].prompt)
        first = checking.rounds[0]
        self.assertEqual(first.witness_changes, {"NeverHubToggles": "it named the mechanism"})
        self.assertIn("Witness `NeverHubToggles` changed: it named the mechanism",
                      (self.run_dir / "model-checking-findings.md").read_text())


if __name__ == "__main__":
    unittest.main()
