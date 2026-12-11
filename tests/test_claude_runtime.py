"""Tests for the Claude Code runtime adapter, against a fake `claude`."""

import asyncio
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from matterlens.agent_runtime import AgentRequest, McpServer
from matterlens.agent_runtime.claude import HOME_ENV, ClaudeRuntime

FAKE = str(Path(__file__).parent / "fixtures" / "fake_claude.py")


class ClaudeRuntimeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.workdir, self.run_dir, self.home = root / "work", root / "run", root / "claude-home"
        self.workdir.mkdir()
        self.log = root / "invocation.json"
        patch = mock.patch.dict(os.environ, {HOME_ENV: str(self.home), "FAKE_CLAUDE_LOG": str(self.log),
                                             "ANTHROPIC_API_KEY": "sk-should-not-be-used"})
        patch.start()
        self.addCleanup(patch.stop)

    def run_agent(self, prompt, **fields):
        runtime = ClaudeRuntime(executable=FAKE, require_pinned_version=False,
                                extra_settings=fields.pop("settings", None))
        request = AgentRequest(prompt=prompt, working_directory=self.workdir,
                               run_directory=self.run_dir, model="claude-opus-5-5", **fields)
        return asyncio.run(runtime.run(request))

    def events(self, directory=None):
        path = (directory or self.run_dir) / "events.jsonl"
        return [json.loads(line) for line in path.read_text().splitlines()]

    def test_completed_run_writes_the_record(self) -> None:
        result = self.run_agent("do it", reasoning_effort="high",
                                extra_env={"MATTERLENS_DEVICES_DIR": "/run/devices"}, mcp_servers=(
            McpServer("human", command=("python3", "-m", "x"), env={"A": "1"}),
            McpServer("remote", url="http://localhost:9000/mcp")))
        self.assertEqual((result.status, result.final_text, result.harness_version),
                         ("completed", "done", "9.9.9"))
        self.assertEqual(result.session_id, "11111111-2222-3333-4444-555555555555")
        self.assertEqual((result.steps, result.tool_calls), (4, 3))
        usage = result.usage                      # from modelUsage, subagents and all models
        self.assertEqual((usage.input_tokens, usage.output_tokens, usage.reasoning_tokens,
                          usage.cache_read_tokens, usage.cache_write_tokens), (13, 62, 7, 400, 40))
        self.assertAlmostEqual(usage.cost_usd, 0.5)

        events = self.events()
        self.assertEqual([e["kind"] for e in events],
                         ["reasoning", "text", "step", "tool_call", "step", "tool_call",
                          "compaction", "step", "tool_call", "text", "step"])
        compaction = next(e for e in events if e["kind"] == "compaction")
        self.assertEqual((compaction["trigger"], compaction["pre_tokens"], compaction["post_tokens"]),
                         ("auto", 180000, 9000))
        shot, task, bad = [e for e in events if e["kind"] == "tool_call"]
        self.assertEqual((shot["tool"], shot["output"], shot["images"]),
                         ("mcp__mobile__screenshot", "a screen", ["attachments/00003-0.png"]))
        self.assertTrue((self.run_dir / shot["images"][0]).is_file())
        self.assertEqual((task["subagent"], task["output"]), ("toolu_task", "found x"))
        self.assertEqual(bad["status"], "error")
        self.assertEqual(events[2]["usage"]["output_tokens"], 40)   # one step per message
        sub = self.events(self.run_dir / "subagents" / "toolu_task")
        self.assertEqual([e["kind"] for e in sub], ["text", "step", "tool_call"])
        self.assertEqual(sub[2]["tool"], "Grep")

        harness = self.run_dir / "harness"
        self.assertTrue((harness / "session.jsonl").is_file())
        self.assertTrue((harness / "session" / "subagents" / "agent-1.jsonl").is_file())
        mcp = json.loads((harness / "mcp.json").read_text())["mcpServers"]
        self.assertEqual(mcp["human"], {"command": "python3", "args": ["-m", "x"], "env": {"A": "1"}})
        self.assertEqual(mcp["remote"], {"type": "http", "url": "http://localhost:9000/mcp"})

        call = json.loads(self.log.read_text())
        args = call["args"]
        for flag in ("-p", "--verbose", "--strict-mcp-config", "--forward-subagent-text",
                     "--disable-slash-commands"):
            self.assertIn(flag, args)
        self.assertIn("PushNotification", args[args.index("--disallowed-tools") + 1].split(","))
        settings = json.loads(Path(args[args.index("--settings") + 1]).read_text())
        self.assertFalse(settings["enabledPlugins"]["cc-plugin-easel@builtin"])
        self.assertEqual(args[args.index("--setting-sources") + 1], "user")
        self.assertEqual(args[args.index("--effort") + 1], "high")
        self.assertEqual(args[args.index("--output-format") + 1], "stream-json")
        self.assertNotIn("--resume", args)
        self.assertEqual(call["cwd"], str(self.workdir.resolve()))
        self.assertEqual(call["prompt"], "do it")
        self.assertEqual(call["env"], {"CLAUDE_CONFIG_DIR": str(self.home.resolve()), "ANTHROPIC_API_KEY": None,
                                       "ENABLE_TOOL_SEARCH": "false",
                                       "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
                                       "MATTERLENS_DEVICES_DIR": "/run/devices"})

    def test_resume_and_settings(self) -> None:
        self.run_agent("again", resume_session_id="sess-1", settings={"env": {"X": "1"}})
        args = json.loads(self.log.read_text())["args"]
        self.assertEqual(args[args.index("--resume") + 1], "sess-1")
        settings = Path(args[args.index("--settings") + 1])
        settings = json.loads(settings.read_text())
        self.assertEqual(settings["env"], {"X": "1"})
        self.assertIn("enabledPlugins", settings)

    def test_login_failure_says_how_to_log_in(self) -> None:
        result = self.run_agent("LOGIN")
        self.assertEqual(result.status, "failed")
        self.assertIn("/login", result.error)
        self.assertIn(f"CLAUDE_CONFIG_DIR={self.home.resolve()}", result.error)

    def test_timeout_stops_the_harness(self) -> None:
        result = self.run_agent("HANG", timeout_seconds=1)
        self.assertEqual(result.status, "timed_out")


if __name__ == "__main__":
    unittest.main()
