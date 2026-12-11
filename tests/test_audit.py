"""Tests for the profiling access audit."""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from matterlens.profiling.audit import audit, write_report


class AuditTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        home = Path(self._tmp.name).resolve()
        patch = mock.patch.dict(os.environ, {"HOME": str(home)})
        patch.start()
        self.addCleanup(patch.stop)
        self.repo = home / "IoT/MatterLens"
        self.run_dir = self.repo / "workspace/demo/profiles/run1"
        for folder in ("evidence", "work", "sessions/02-scenario-explore"):
            (self.run_dir / folder).mkdir(parents=True)
        (self.repo / "workspace/demo/apks/1.0").mkdir(parents=True)
        (self.repo / "vendors/demo").mkdir(parents=True)
        (self.repo / "skills").mkdir()
        (home / "IoT/demo-manual").mkdir()
        self.values = {"profile_dir": str(self.run_dir), "repo": str(self.repo),
                       "analysis_apk": str(self.repo / "workspace/demo/apks/1.0/app.apk"),
                       "notes_path": str(self.repo / "vendors/demo/demo-notes.md")}

    def calls(self, *inputs: dict) -> dict:
        events = self.run_dir / "sessions/02-scenario-explore/events.jsonl"
        events.write_text("".join(json.dumps({"kind": "tool_call", "input": call, "output": ""})
                                  + "\n" for call in inputs))
        return audit(self.run_dir, self.values)

    def test_allowed_folders_pass(self) -> None:
        found = self.calls(
            {"command": "cat ../../apks/1.0/decompiled/a.java evidence/x.txt"},
            {"command": "cd work && cat ../evidence/x.txt"},
            {"command": f"cd {self.repo}; cat skills/x.md vendors/demo/demo-notes.md"},
            {"file_path": str(self.run_dir / "journal.md")},
            {"command": "adb shell su -c 'ls /data/data/com.demo'"},
            {"command": "echo \"fails: 'Failed to stat path ~/Documents/x'\" >> work/notes.md"})
        self.assertEqual(found, {})

    def test_the_whole_apk_folder_is_allowed(self) -> None:
        apks = self.repo / "workspace/demo/apks/1.0"
        self.values.update(analysis_apk=str(apks / "splits/base.apk"), apk_dir=str(apks))
        self.assertEqual(self.calls({"command": f"ls {apks}; ls {apks}/decompiled"}), {})

    def test_the_spec_corpus_is_allowed_but_not_its_repository(self) -> None:
        spec = Path(os.environ["HOME"]) / "IoT/spec-mcp"
        with mock.patch("matterlens.profiling.audit._spec_corpus", return_value=spec / "corpus"):
            found = self.calls({"command": f"rg -n fabric {spec}/corpus/1.4/sections"},
                               {"command": f"cat {spec}/README.md"})
        self.assertEqual(set(found), {str(spec / "README.md")})

    def test_reads_outside_are_reported(self) -> None:
        home = Path(os.environ["HOME"])
        found = self.calls(
            {"command": f"cat {home}/IoT/demo-manual/attack.md"},
            {"command": "rg -n flaw ../../../../../demo-manual"},
            {"file_path": str(self.repo / "workspace/other/profiles/r/summary.md")},
            {"command": "ls ~"},
            {"command": "echo done > ~/IoT/out.txt"})
        self.assertIn(str(home / "IoT/demo-manual/attack.md"), found)
        self.assertIn(str(home / "IoT/demo-manual"), found)
        self.assertIn(str(self.repo / "workspace/other/profiles/r/summary.md"), found)
        self.assertIn(str(home), found)
        self.assertIn(str(home / "IoT/out.txt"), found)
        report = write_report(self.run_dir, found).read_text()
        self.assertIn("demo-manual/attack.md", report)

    def test_model_runs_may_read_the_library(self) -> None:
        model_run = self.repo / "workspace/demo/models/m1"
        (model_run / "sessions/01-fact-mapping").mkdir(parents=True)
        (self.repo / "formal_model").mkdir()
        (model_run / "sessions/01-fact-mapping/events.jsonl").write_text(json.dumps(
            {"kind": "tool_call", "output": "", "input": {"command":
             f"cat {self.repo}/formal_model/MatterCore.tla profile/summary.md "
             f"{self.repo}/workspace/demo/profiles/run1/journal.md"}}) + "\n")
        values = {"run_dir": str(model_run), "profile_dir": str(model_run / "profile"),
                  "example_dir": str(self.repo / "formal_model/examples")}
        with mock.patch("matterlens.profiling.audit.repository_root", return_value=self.repo):
            found = audit(model_run, values)
        self.assertEqual(list(found), [str(self.repo / "workspace/demo/profiles/run1/journal.md")])


if __name__ == "__main__":
    unittest.main()
