"""Tests for profiling prompts and the session orchestrator (fake runtime)."""

import tempfile
import unittest
from pathlib import Path

from matterlens.human import CANNOT, WITHDRAWN, HumanQueue
from matterlens.profiling.orchestrator import (ProfileRun, ProfileState, RunSettings, SessionRecord,
                                                handover)
from matterlens.profiling.command import add_phases
from matterlens.profiling.skill import PHASES, SessionPrompt, SkillError, build_prompt, render
from tests.fakes import FakeDevices, FakeRuntime, end, no_server

VALUES = {
    "vendor": "demo", "app_package": "com.demo", "app_version": "1.0",
    "notes_path": "/v/demo-notes.md", "analysis_apk": "/w/merged.apk", "frida_version": "17.7.3",
    "repo": "/repo", "profile_dir": "/w/profile", "testbed_state": "/w/profile/testbed-initial.md",
    "owner_description": "an emulator", "owner_serial": "emulator-5554",
    "owner_mobile": "owner-avd", "owner_model": "`sdk`",
    "guest_description": "a phone", "guest_serial": "SERIAL", "guest_mobile": "SERIAL",
    "guest_model": "`Pixel`", "accounts": "Owner and guest phones.",
}


class SkillTests(unittest.TestCase):
    def test_every_phase_renders_completely(self) -> None:
        for phase in PHASES:
            with self.subTest(phase=phase):
                prompt = build_prompt(
                    SessionPrompt(phase, 3, Path("/w/sessions/03/end.json"), "BRIEFING TEXT"),
                    VALUES)
                self.assertNotIn("{{", prompt)
                self.assertFalse(prompt.startswith("---"))
                self.assertIn("/w/sessions/03/end.json", prompt)
                self.assertIn("(session 03)", prompt)
                self.assertTrue(prompt.rstrip().endswith("BRIEFING TEXT"))

    def test_missing_value_is_reported(self) -> None:
        with self.assertRaisesRegex(SkillError, "owner_serial"):
            render("{{owner_serial}}", {})


class HandoverTests(unittest.TestCase):
    def test_only_handover_sections_are_shown(self) -> None:
        journal = ("# Journal: demo\n\n<!-- note -->\n\n## Testbed state now\n\nguest Member\n\n"
                   "## Key findings\n\nlong results\n\n## Open questions\n\n- q1\n\n"
                   "## Tool notes\n\nfrida hiccup\n\n## Next steps\n\n- s1\n\n## Current session\n")
        shown = handover(journal)
        for kept in ("## Testbed state now", "guest Member", "- q1", "- s1", "## Current session"):
            self.assertIn(kept, shown)
        for dropped in ("# Journal: demo", "long results", "frida hiccup"):
            self.assertNotIn(dropped, shown)
        self.assertIn("not shown here: Key findings, Tool notes.", shown)
        self.assertEqual(handover("free text, no sections"), "free text, no sections")


class OrchestratorTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name)

    def make_run(self, script, answers=("",), state=None):
        state = state or ProfileState(vendor="demo", runtime="fake", model="m",
                                      reasoning_effort=None, phases=["static-recon", "scenario-explore", "consolidation"], created="t")
        state.save(self.directory)
        runtime = FakeRuntime(script)
        answers = list(answers)
        self.asked = []

        def await_answer(queue, request):
            self.asked.append(request)
            if not answers:
                return None
            text = answers.pop(0)
            cannot = text.startswith("!")
            return queue.answer(request.id, text.lstrip("!"), CANNOT if cannot else "done",
                                via="test")

        run = ProfileRun(self.directory, state, runtime, VALUES, RunSettings(),
                         await_answer=await_answer, terminal=False)
        run.human_server = no_server
        run.devices = FakeDevices()
        return run, runtime

    def test_devices_are_stopped_on_exit_and_started_again_on_resume(self) -> None:
        def add_devices(request):
            self.assertEqual(request.extra_env["MATTERLENS_DEVICES_DIR"], "/run/devices")
            self.assertTrue(request.extra_env["MATTERLENS_INTERCEPTION_LOG"]
                            .endswith("sessions/01-static-recon/interception.jsonl"))
            run.devices.running_now = ["light1", "light2", "gone"]
            return "killed"

        run, _ = self.make_run([add_devices])
        self.assertEqual(run.run(), 130)
        state = ProfileState.load(self.directory)
        self.assertEqual(state.devices_stopped, ["gone", "light1", "light2"])
        self.assertEqual(run.devices.running_now, [])

        run, runtime = self.make_run([end("phase_done")] * 3, state=state)
        devices = run.devices
        self.assertEqual(run.run(), 0)
        self.assertEqual(devices.started, ["gone", "light1", "light2"])
        self.assertIn("started them again: light1, light2", runtime.requests[0].prompt)
        self.assertIn("Could not start: gone (no longer exists)", runtime.requests[0].prompt)
        self.assertNotIn("started them again", runtime.requests[1].prompt)
        # stopped again when the run is done
        self.assertEqual(ProfileState.load(self.directory).devices_stopped, ["light1", "light2"])

    def test_phases_with_a_person_in_the_loop(self) -> None:
        run, runtime = self.make_run([
            end("phase_done", "static recon done"),
            end("paused_for_human", request="type the password"),
            end("continue", "added a device"),
            end("phase_done"),
            end("phase_done"),
        ], answers=["typed it"])
        self.assertEqual(run.run(), 0)
        phases = [r.run_directory.name for r in runtime.requests]
        self.assertEqual(phases, ["01-static-recon", "02-scenario-explore", "03-scenario-explore", "04-scenario-explore",
                                  "05-consolidation"])
        resumed = runtime.requests[2]
        self.assertIsNone(resumed.resume_session_id)             # a fresh conversation
        self.assertIn(f"Session 02 paused and asked a person ({self.asked[0].id}): "
                      "type the password\nThe person answered: typed it", resumed.prompt)
        self.assertTrue((self.directory / "sessions/02-scenario-explore/human/requests"
                         / f"{self.asked[0].id}.json").is_file())
        self.assertIn("sessions/03-scenario-explore/end.json", resumed.prompt)
        # marked resumed once the answer is in, before the next session runs
        self.assertIn("02 scenario-explore: paused_for_human_resumed", resumed.prompt)
        self.assertIn("02 scenario-explore: paused_for_human_resumed", runtime.requests[3].prompt)
        self.assertEqual(self.asked[0].question, "type the password")
        self.assertEqual(self.asked[0].source, "paused")
        self.assertEqual([s.command[-1] for s in (r.mcp_servers[-1] for r in runtime.requests)],
                         ["1", "2", "3", "4", "5"])
        state = ProfileState.load(self.directory)
        self.assertIsNone(state.phase)
        self.assertIsNone(state.sessions[2].continues)

    def test_waiting_for_a_person_stops_and_resumes(self) -> None:
        run, _ = self.make_run([end("needs_human", request="press the button")], answers=[])
        # (the old status name is still understood)
        self.assertEqual(run.run(), 3)
        state = ProfileState.load(self.directory)
        run, runtime = self.make_run([end("phase_done"), end("phase_done"), end("phase_done")],
                                     answers=["pressed"], state=state)
        self.assertEqual(run.run(), 0)
        self.assertIsNone(runtime.requests[0].resume_session_id)
        self.assertIn("press the button\nThe person answered: pressed", runtime.requests[0].prompt)
        self.assertEqual(len({r.id for r in self.asked}), 1)    # the same request again

    def test_pause_waits_on_the_request_the_agent_named(self) -> None:
        def ask_then_pause(request):
            queue = HumanQueue(self.directory, request.run_directory)
            self.named = queue.ask("restart the emulator", session=1)        # what ask_human does
            self.abandoned = queue.ask("an abandoned question", session=1)
            return end("paused_for_human", request="restart the emulator",
                       request_id=self.named.id)

        run, runtime = self.make_run([ask_then_pause, end("phase_done"), end("phase_done"),
                                      end("phase_done")], answers=["!no emulator today"])
        self.assertEqual(run.run(), 0)
        self.assertEqual([r.id for r in self.asked], [self.named.id])
        queue = HumanQueue(self.directory)
        self.assertEqual(queue.answer_of(self.abandoned.id).outcome, WITHDRAWN)
        self.assertIn("could not do it: no emulator today", runtime.requests[1].prompt)
        self.assertEqual(len(queue.requests()), 2)

    def test_waiting_time_is_reported_to_the_runtime(self) -> None:
        def ask(request):
            HumanQueue(self.directory, request.run_directory).ask("press it", session=1)
            self.waited = request.paused_seconds()
            return end("phase_done")

        state = ProfileState(vendor="demo", runtime="fake", model="m", reasoning_effort=None,
                             phases=["static-recon"], created="t")
        run, _ = self.make_run([ask], state=state)
        self.assertEqual(run.run(), 0)
        self.assertGreaterEqual(self.waited, 0.0)
        self.assertLess(self.waited, 5.0)

    def test_interrupted_session_is_followed_by_a_fresh_one(self) -> None:
        state = ProfileState(vendor="demo", runtime="fake", model="m", reasoning_effort=None,
                             phases=["static-recon"], created="t")
        run, _ = self.make_run([], state=state)
        run.state.sessions.append(SessionRecord(number=1, phase="static-recon", directory="sessions/01-static-recon"))
        run.state.save(self.directory)
        (self.directory / "journal.md").write_text("JOURNAL CONTENT")
        run, runtime = self.make_run([end("phase_done")], state=ProfileState.load(self.directory))
        self.assertEqual(run.run(), 0)
        prompt = runtime.requests[0].prompt
        self.assertIn("did not end normally (interrupted)", prompt)
        self.assertIn("JOURNAL CONTENT", prompt)
        self.assertIsNone(runtime.requests[0].resume_session_id)

    def test_phases_can_be_added_after_a_runs_own(self) -> None:
        state = ProfileState(vendor="demo", runtime="claude", model="m",
                             reasoning_effort=None, phases=["static-recon"], created="t")
        state.phase_index = 1                                     # static-recon done
        self.assertEqual(add_phases(state, ["static-recon", "scenario-explore"]),
                         ["scenario-explore"])
        self.assertEqual(state.phase, "scenario-explore")
        for wrong in (["scenario-explore"], ["static-recon"], ["consolidation", "static-recon"]):
            with self.assertRaises(ValueError):
                add_phases(state, wrong)

    def test_old_phase_names_are_mapped(self) -> None:
        state = ProfileState(vendor="demo", runtime="fake", model="m", reasoning_effort=None,
                             phases=["recon", "scenarios", "consolidation"], created="t")
        state.sessions.append(SessionRecord(number=1, phase="recon", directory="sessions/01-recon"))
        state.save(self.directory)
        loaded = ProfileState.load(self.directory)
        self.assertEqual(loaded.phases, ["static-recon", "scenario-explore", "consolidation"])
        self.assertEqual(loaded.sessions[0].phase, "static-recon")
        self.assertEqual(loaded.sessions[0].directory, "sessions/01-recon")

    def test_interrupted_session_continues_its_conversation(self) -> None:
        raw_events = {   # the harness's raw stream as left when the run was cut off
            "opencode": ('{"type":"step_start","sessionID":"ses_cut"}\n', "ses_cut"),
            "claude": ('[1]\n{"type":"system","subtype":"init","session_id":"13fbd879"}\n'
                       '{"type":"assi', "13fbd879"),
        }
        for harness_name, (raw, session_id) in raw_events.items():
            with self.subTest(harness=harness_name), tempfile.TemporaryDirectory() as tmp:
                directory = Path(tmp)
                state = ProfileState(vendor="demo", runtime="fake", model="m", reasoning_effort=None,
                                     phases=["scenarios"], created="t")      # the old phase name
                state.sessions.append(SessionRecord(number=1, phase="scenarios",
                                                    directory="sessions/01-scenarios"))
                state.save(directory)
                harness = directory / "sessions/01-scenarios/harness"
                harness.mkdir(parents=True)
                (harness / "raw-events.jsonl").write_text(raw)
                runtime = FakeRuntime([end("phase_done")])
                run = ProfileRun(directory, ProfileState.load(directory), runtime, VALUES,
                                 RunSettings(), await_answer=lambda queue, request: None,
                                 note="the emulator was restarted", terminal=False)
                run.human_server = no_server
                run.devices = FakeDevices()
                self.assertEqual(run.run(), 0)
                request = runtime.requests[0]
                self.assertEqual(request.resume_session_id, session_id)
                self.assertIn("the emulator was restarted", request.prompt)
                self.assertIn("SKILL.md", request.prompt)
                self.assertIn("sessions/02-scenario-explore/end.json", request.prompt)
                saved = ProfileState.load(directory)
                self.assertEqual(saved.sessions[0].outcome, "interrupted_resumed")
                self.assertEqual(saved.sessions[1].continues, 1)

    def test_killed_harness_is_an_interruption_and_continues(self) -> None:
        run, _ = self.make_run(["killed"])
        self.assertEqual(run.run(), 130)
        state = ProfileState.load(self.directory)
        self.assertEqual(state.sessions[0].outcome, "interrupted")
        run, runtime = self.make_run([end("phase_done"), end("phase_done"), end("phase_done")],
                                     state=state)
        self.assertEqual(run.run(), 0)
        self.assertEqual(runtime.requests[0].resume_session_id, "sid-1")

    def test_harness_failure_and_missing_end_files_stop_the_run(self) -> None:
        run, _ = self.make_run(["fail"])
        self.assertEqual(run.run(), 1)
        run, _ = self.make_run([None, None], state=ProfileState(
            vendor="demo", runtime="fake", model="m", reasoning_effort=None,
            phases=["static-recon"], created="t"))
        self.assertEqual(run.run(), 4)


if __name__ == "__main__":
    unittest.main()
