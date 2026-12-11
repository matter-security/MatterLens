"""Tests for model runs and the check matrix."""

import shutil
import tempfile
import unittest
from pathlib import Path

from matterlens.formal_analysis import modeling
from matterlens.formal_analysis.check import shared_roles_of, witnesses_of
from matterlens.formal_analysis.modeling import (LIBRARY_DIFF, MODEL_PHASES, module_name, prepare,
                                                  session_values, write_library_diff)
from matterlens.profiling.orchestrator import ProfileRun, ProfileState, RunSettings
from matterlens.profiling.skill import build_prompt, SessionPrompt

from tests.fakes import FakeRuntime, end, no_server


class ModelRunTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.profile, self.run_dir = root / "profile-run", root / "model-run"
        (self.profile / "scenarios").mkdir(parents=True)
        (self.profile / "evidence").mkdir()
        for name in ("summary.md", "cloud-api.md", "journal.md", "testbed-initial.md"):
            (self.profile / name).write_text(name)
        (self.profile / "scenarios" / "add.md").write_text("add")
        (self.profile / "evidence" / "01.txt").write_text("e")

    def test_module_names(self) -> None:
        self.assertEqual(module_name("xiaomi"), "Xiaomi")
        self.assertEqual(module_name("google-home"), "GoogleHome")
        self.assertEqual(module_name("3m"), "Vendor3m")

    def test_prepare_copies_the_handoff_and_the_library(self) -> None:
        notes = Path(self._tmp.name) / "acme-notes.md"
        notes.write_text("the hub controls devices")
        prepare(self.run_dir, self.profile, notes)
        self.assertEqual((self.run_dir / modeling.VENDOR_NOTES).read_text(),
                         "the hub controls devices")
        copied = sorted(p.relative_to(self.run_dir / "profile").as_posix()
                        for p in (self.run_dir / "profile").rglob("*") if p.is_file())
        self.assertEqual(copied, ["cloud-api.md", "evidence/01.txt", "scenarios/add.md",
                                  "summary.md", "testbed-initial.md"])     # no journal.md
        for name in modeling.LIBRARY_FILES:
            self.assertTrue((self.run_dir / name).is_file())
        self.assertEqual(write_library_diff(self.run_dir), "")
        core = self.run_dir / "ThreatModel.tla"
        core.write_text(core.read_text() + "\\* a change\n")
        self.assertIn("+\\* a change", write_library_diff(self.run_dir))
        self.assertTrue((self.run_dir / LIBRARY_DIFF).is_file())

    def test_every_phase_renders(self) -> None:
        prepare(self.run_dir, self.profile)
        for phase in MODEL_PHASES:
            prompt = build_prompt(SessionPrompt(phase, 1, self.run_dir / "end.json", "BRIEF"),
                                  session_values("google-home", self.run_dir),
                                  modeling.skill_directory())
            self.assertNotIn("{{", prompt)
            self.assertIn("GoogleHome.tla", prompt)

    def test_sessions_run_through_both_phases(self) -> None:
        prepare(self.run_dir, self.profile)
        state = ProfileState(vendor="xiaomi", runtime="fake", model="m", reasoning_effort=None,
                             phases=list(MODEL_PHASES), created="t")
        state.save(self.run_dir)
        runtime = FakeRuntime([end("phase_done"), end("continue"), end("phase_done")])
        run = ProfileRun(self.run_dir, state, runtime, session_values("xiaomi", self.run_dir),
                         RunSettings(), skill_directory=modeling.skill_directory(), terminal=False)
        run.human_server = no_server
        self.assertEqual(run.run(), 0)
        phases = [s.phase for s in ProfileState.load(self.run_dir).sessions]
        self.assertEqual(phases, ["fact-mapping", "model-construction", "model-construction"])
        self.assertIn("Phase: model construction", runtime.requests[1].prompt)


class MatrixTests(unittest.TestCase):
    def test_cfg_parsing(self) -> None:
        self.assertEqual(shared_roles_of('CONSTANTS\n    SharedRoles  = {"Member", "Admin"}\n'),
                         ["Member", "Admin"])
        self.assertEqual(witnesses_of("NeverHubCompletes == TRUE\nOther == 1\n")[-1],
                         "NeverHubCompletes")


if __name__ == "__main__":
    unittest.main()
