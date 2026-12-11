"""Tests for the OpenCode runtime adapter, against a fake OpenCode CLI."""

import asyncio
import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from matterlens.agent_runtime import AgentRequest, AgentResult, McpServer
from matterlens.agent_runtime.harnesses import (
    ALLOW_UNPINNED_ENV,
    HarnessVersionError,
    find_executable,
)
from matterlens.tooling import INSTALL_MARKER, TOOLS_DIR_ENV, load_harnesses
from matterlens.agent_runtime.opencode import OpenCodeRuntime
from matterlens.cli import main

FAKE = str(Path(__file__).parent / "fixtures" / "fake_opencode.py")


class OpenCodeRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.workdir = Path(self._tmp.name) / "work"
        self.run_dir = Path(self._tmp.name) / "run"
        self.tools = Path(self._tmp.name) / "tools"
        self.workdir.mkdir()
        patch = mock.patch.dict(os.environ, {TOOLS_DIR_ENV: str(self.tools)})
        patch.start()
        self.addCleanup(patch.stop)

    def run_agent(self, prompt: str, **fields: object) -> AgentResult:
        runtime = OpenCodeRuntime(
            executable=FAKE,
            extra_config={"provider": {"litellm": {"options": {"baseURL": "http://localhost:4000"}}}},
            require_pinned_version=False,     # the fake reports its own version
        )
        request = AgentRequest(
            prompt=prompt, working_directory=self.workdir, run_directory=self.run_dir,
            model="litellm/some-model", **fields,
        )
        return asyncio.run(runtime.run(request))

    def read_json(self, path: Path) -> object:
        return json.loads(path.read_text(encoding="utf-8"))

    def test_completed_run_writes_the_record(self) -> None:
        result = self.run_agent(
            "- do the task",
            reasoning_effort="high",
            mcp_servers=(
                McpServer("spec", command=("spec-server", "--stdio"), env={"A": "1"}),
                McpServer("remote", url="http://localhost:9000/mcp"),
            ),
        )

        self.assertEqual(result.status, "completed")
        self.assertEqual(result.final_text, "done")
        self.assertEqual(result.harness_version, "9.9.9-fake")
        self.assertEqual(result.session_id, "ses_fake")
        self.assertEqual((result.steps, result.tool_calls), (2, 1))
        usage = result.usage
        self.assertEqual(
            (usage.input_tokens, usage.output_tokens, usage.reasoning_tokens,
             usage.cache_read_tokens), (120, 15, 4, 90))
        self.assertAlmostEqual(usage.cost_usd, 0.02)

        events = [json.loads(line) for line in
                  (self.run_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual([e["kind"] for e in events],
                         ["tool_call", "step", "reasoning", "text", "step"])
        self.assertEqual([e["seq"] for e in events], list(range(5)))
        tool_call = events[0]
        self.assertEqual((tool_call["tool"], tool_call["output"], tool_call["duration_ms"]),
                         ("read", "alpha beta", 7))

        self.assertEqual((self.run_dir / "prompt.md").read_text(encoding="utf-8"), "- do the task")
        self.assertEqual(self.read_json(self.run_dir / "result.json")["status"], "completed")
        self.assertEqual(self.read_json(self.run_dir / "harness" / "session.json")["info"]["id"],
                         "ses_fake")
        raw = (self.run_dir / "harness" / "raw-events.jsonl").read_text(encoding="utf-8")
        self.assertIn("not json, must be ignored", raw)

    def test_harness_invocation_is_isolated_and_configured(self) -> None:
        self.run_agent(
            "- do the task",
            reasoning_effort="high",
            mcp_servers=(McpServer("spec", command=("spec-server",)),
                         McpServer("remote", url="http://localhost:9000/mcp")),
        )
        seen = self.read_json(self.workdir / "seen.json")

        # A prompt starting with "-" must not be parsed as a flag: it goes via stdin.
        self.assertEqual(seen["prompt"], "- do the task")
        self.assertNotIn("- do the task", seen["args"])
        args = seen["args"]
        self.assertEqual(args[:6], ["run", "--format", "json", "--auto", "--pure", "--thinking"])
        self.assertEqual(args[args.index("--model") + 1], "litellm/some-model")
        self.assertEqual(args[args.index("--variant") + 1], "high")

        config = seen["config"]
        self.assertEqual(config["mcp"]["spec"]["command"], ["spec-server"])
        self.assertEqual(config["mcp"]["remote"], {
            "type": "remote", "url": "http://localhost:9000/mcp", "enabled": True})
        self.assertEqual(config["provider"]["litellm"]["options"]["baseURL"],
                         "http://localhost:4000")
        self.assertEqual(config["share"], "disabled")

        env = seen["env"]
        for flag in ("OPENCODE_DISABLE_CLAUDE_CODE", "OPENCODE_DISABLE_EXTERNAL_SKILLS",
                     "OPENCODE_DISABLE_PROJECT_CONFIG"):
            self.assertEqual(env[flag], "true")
        # Session state is per run; OpenCode's dependencies and caches are shared.
        per_run = str((self.run_dir / "harness" / "state").resolve())
        shared = str(self.tools / "opencode-state" / "9.9.9-fake")
        for variable in ("XDG_DATA_HOME", "XDG_STATE_HOME"):
            self.assertTrue(env[variable].startswith(per_run))
        for variable in ("XDG_CONFIG_HOME", "XDG_CACHE_HOME"):
            self.assertTrue(env[variable].startswith(shared))

    def test_default_reasoning_effort_passes_no_variant(self) -> None:
        self.run_agent("do the task")
        self.assertNotIn("--variant", self.read_json(self.workdir / "seen.json")["args"])

    def test_harness_error_is_reported_as_failed(self) -> None:
        result = self.run_agent("FAIL")
        self.assertEqual(result.status, "failed")
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.error, "model not found")
        self.assertEqual(self.read_json(self.run_dir / "result.json")["status"], "failed")

    def test_timeout_stops_the_harness(self) -> None:
        result = self.run_agent("HANG", timeout_seconds=1.0)
        self.assertEqual(result.status, "timed_out")
        self.assertLess(result.duration_seconds, 10)
        self.assertIn("1s wall-clock budget", result.error)
        self.assertTrue((self.run_dir / "result.json").exists())

    def test_unpinned_version_is_refused_before_the_agent_starts(self) -> None:
        runtime = OpenCodeRuntime(executable=FAKE)
        request = AgentRequest(prompt="x", working_directory=self.workdir,
                               run_directory=self.run_dir, model="a/b")
        with self.assertRaisesRegex(HarnessVersionError, "9.9.9-fake.*is pinned"):
            asyncio.run(runtime.run(request))
        self.assertFalse((self.workdir / "seen.json").exists())
        self.assertFalse(self.run_dir.exists())

    def test_unpinned_version_can_be_allowed_explicitly(self) -> None:
        runtime = OpenCodeRuntime(executable=FAKE)
        request = AgentRequest(prompt="x", working_directory=self.workdir,
                               run_directory=self.run_dir, model="a/b")
        with mock.patch.dict(os.environ, {ALLOW_UNPINNED_ENV: "1"}):
            result = asyncio.run(runtime.run(request))
        self.assertEqual(result.status, "completed")

    def test_missing_executable_is_a_clear_error(self) -> None:
        runtime = OpenCodeRuntime(executable="no-such-opencode-binary")
        request = AgentRequest(prompt="x", working_directory=self.workdir,
                               run_directory=self.run_dir, model="a/b")
        with self.assertRaises(FileNotFoundError):
            asyncio.run(runtime.run(request))


class AgentCommandTests(unittest.TestCase):
    def test_runtime_config_file_reaches_the_harness_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "work").mkdir()
            (root / "prompt.md").write_text("do the task", encoding="utf-8")
            (root / "providers.json").write_text(
                json.dumps({"provider": {"local": {"options": {"baseURL": "http://localhost:1"}}}}),
                encoding="utf-8",
            )
            environ = {"MATTERLENS_OPENCODE_BIN": FAKE, ALLOW_UNPINNED_ENV: "1",
                       TOOLS_DIR_ENV: str(root / "tools")}
            with mock.patch.dict(os.environ, environ), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(io.StringIO()):
                code = main([
                    "agent", "--runtime", "opencode", "--model", "local/some-model",
                    "--runtime-config", str(root / "providers.json"),
                    "--prompt-file", str(root / "prompt.md"),
                    "--workdir", str(root / "work"), "--output", str(root / "run"),
                ])
            self.assertEqual(code, 0)
            config = json.loads((root / "run" / "harness" / "opencode.json").read_text("utf-8"))
            self.assertEqual(config["provider"]["local"]["options"]["baseURL"], "http://localhost:1")
            self.assertIn("mcp", config)


class HarnessLookupTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.tools = Path(self._tmp.name)
        version = load_harnesses()["opencode"].version
        self.install_dir = self.tools / "opencode" / version
        self.local = self.install_dir / "node_modules" / ".bin" / "opencode"

    def install_fake(self) -> None:
        self.local.parent.mkdir(parents=True)
        self.local.write_text("#!/bin/sh\n")
        self.local.chmod(0o755)
        (self.install_dir / INSTALL_MARKER).write_text("{}")

    def find(self, path: str, **env: str) -> str | None:
        environ = {TOOLS_DIR_ENV: str(self.tools), "PATH": path, **env}
        with mock.patch.dict(os.environ, environ, clear=True):
            return find_executable("opencode", None, "MATTERLENS_OPENCODE_BIN")

    def test_installed_copy_is_preferred_over_path(self) -> None:
        self.install_fake()
        self.assertEqual(self.find(str(Path(FAKE).parent)), str(self.local))

    def test_environment_override_wins_over_installed_copy(self) -> None:
        self.install_fake()
        self.assertEqual(self.find("", MATTERLENS_OPENCODE_BIN=FAKE), FAKE)

    def test_unfinished_install_is_ignored(self) -> None:
        self.install_fake()
        (self.install_dir / INSTALL_MARKER).unlink()
        self.assertIsNone(self.find(""))

    def test_nothing_installed_and_not_on_path(self) -> None:
        self.assertIsNone(self.find(""))

class SubagentSessionTests(unittest.TestCase):
    def test_task_tool_events_name_their_child_session(self) -> None:
        from matterlens.agent_runtime.opencode import _subagent_session

        task = {"type": "tool_use", "part": {"tool": "task", "state": {
            "metadata": {"parentSessionId": "ses_parent", "sessionId": "ses_child"}}}}
        self.assertEqual(_subagent_session(task), "ses_child")
        other = {"type": "tool_use", "part": {"tool": "bash", "state": {"metadata": {}}}}
        self.assertIsNone(_subagent_session(other))
        self.assertIsNone(_subagent_session({"type": "text", "part": {"text": "hi"}}))


class NormalizationTests(unittest.TestCase):
    PNG = "data:image/png;base64,iVBORw0KGgo="

    def test_images_and_subagents_are_kept(self) -> None:
        from matterlens.agent_runtime.opencode import _normalize, normalize_export
        from matterlens.agent_runtime.record import RunRecorder

        with tempfile.TemporaryDirectory() as tmp:
            record = Path(tmp) / "run"
            recorder = RunRecorder(record)
            _normalize({"type": "tool_use", "timestamp": 5, "part": {
                "tool": "read", "callID": "c1", "state": {
                    "status": "completed", "input": {"filePath": "shot.png"}, "output": "image",
                    "attachments": [{"type": "file", "mime": "image/png", "url": self.PNG},
                                    {"type": "file", "url": "data:text/plain;base64,aGk="}]}}},
                recorder)
            _normalize({"type": "tool_use", "timestamp": 6, "part": {
                "tool": "task", "callID": "c2", "state": {
                    "status": "completed", "input": {"prompt": "look"}, "output": "found",
                    "metadata": {"sessionId": "ses_child"}}}}, recorder)
            recorder.close()
            events = [json.loads(line) for line in (record / "events.jsonl").open()]
            self.assertEqual(events[0]["images"], ["attachments/00000-0.png"])
            self.assertEqual((record / events[0]["images"][0]).read_bytes()[:4], b"\x89PNG")
            self.assertEqual(events[1]["subagent"], "ses_child")
            self.assertNotIn("images", events[1])

            exported = Path(tmp) / "child.json"
            exported.write_text(json.dumps({"info": {"id": "ses_child"}, "messages": [
                {"info": {"role": "user"}, "parts": [{"type": "text", "text": "look"}]},
                {"info": {"role": "assistant"}, "parts": [
                    {"type": "step-start"},
                    {"type": "reasoning", "text": "hmm", "time": {"start": 1, "end": 2}},
                    {"type": "tool", "tool": "grep", "callID": "g", "state": {
                        "status": "completed", "input": {"pattern": "x"}, "output": "1 match",
                        "time": {"start": 2, "end": 4}}},
                    {"type": "step-finish", "reason": "stop", "tokens": {"input": 3, "output": 1}},
                    {"type": "text", "text": "found", "time": {"start": 5, "end": 6}}]},
                {"info": {"role": "user", "time": {"created": 7}},
                 "parts": [{"type": "compaction", "auto": True, "overflow": True}]},
                {"info": {"role": "assistant", "summary": True},
                 "parts": [{"type": "text", "text": "Summary: found x."}]}]}))
            normalize_export(exported, record / "subagents" / "ses_child")
            child = [json.loads(line)
                     for line in (record / "subagents/ses_child/events.jsonl").open()]
            self.assertEqual([e["kind"] for e in child],
                             ["reasoning", "tool_call", "step", "text", "text", "compaction"])
            self.assertEqual({k: child[-1][k] for k in ("ts_ms", "trigger", "summary")},
                             {"ts_ms": 7, "trigger": "auto", "summary": "Summary: found x."})
            self.assertEqual(child[1]["duration_ms"], 2)
            self.assertFalse((record / "subagents/ses_child/harness").exists())


if __name__ == "__main__":
    unittest.main()

