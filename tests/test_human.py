"""Tests for agent requests for a person: the queue, the MCP server, the CLI."""

import asyncio
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from matterlens.agent_runtime.base import run_within_budget
from matterlens.cli import main
from matterlens.human import CANNOT, AlreadyAnswered, HumanQueue
from matterlens.human.server import Server

SOURCE = Path(__file__).resolve().parents[1] / "src"


class QueueTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.run = Path(self._tmp.name)
        self.queue = HumanQueue(self.run, "sessions/02-scenario-explore")

    def test_ask_answer_and_first_answer_wins(self) -> None:
        first = self.queue.ask("accept the invitation on the guest phone", session=2)
        second = self.queue.ask("what is the code?", "question", session=2)
        self.assertRegex(first.id, r"^h\d{8}-\d{6}$")          # the UTC time it was asked
        self.assertTrue(second.id.startswith(first.id[:10]))
        self.assertNotEqual(first.id, second.id)
        self.assertTrue((self.run / f"sessions/02-scenario-explore/human/requests/{first.id}.json")
                        .is_file())
        self.assertEqual([r.id for r in self.queue.pending()], [first.id, second.id])
        HumanQueue(self.run).answer(first.id, "accepted", via="web")     # any queue of the run
        with self.assertRaises(AlreadyAnswered):
            self.queue.answer(first.id, "again")
        self.assertEqual(self.queue.answer_of(first.id).via, "web")
        self.assertEqual([r.id for r in self.queue.pending()], [second.id])
        with self.assertRaises(KeyError):
            self.queue.answer("h009", "?")
        with self.assertRaises(ValueError):
            self.queue.ask("x", kind="chat")
        with self.assertRaises(ValueError):
            HumanQueue(self.run).ask("no session to file it under")

    def test_requests_go_with_their_session_and_old_runs_still_read(self) -> None:
        request = self.queue.ask("press the button", session=2)
        legacy = self.run / "human/requests/h001.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps({"id": "h001", "session": 1, "kind": "action",
                                      "question": "old", "source": "ask_human",
                                      "created": "t", "created_ts": 1.0}))
        self.assertEqual([r.id for r in HumanQueue(self.run).requests()], ["h001", request.id])
        self.assertEqual(self.queue.resolve(request.id[-6:]), [request.id])
        self.assertEqual(self.queue.resolve("h001"), ["h001"])
        (self.run / "sessions/02-scenario-explore").rename(self.run / "archived")
        self.assertEqual([r.id for r in HumanQueue(self.run).requests()], ["h001"])

    def test_waiting_seconds_counts_only_the_sessions_tool_requests(self) -> None:
        request = self.queue.ask("press the button", session=3)
        self.queue.ask("paused one", session=3, source="paused")
        self.queue.ask("other session", session=4)
        time.sleep(0.05)
        self.queue.answer(request.id)
        waited = self.queue.waiting_seconds(3)
        self.assertGreater(waited, 0.04)
        self.assertLess(waited, 1.0)


class ServerTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name)
        self.queue = HumanQueue(self.directory, "sessions/05-scenario-explore")
        os.environ["MATTERLENS_NOTIFY"] = "0"

    def only_id(self) -> str:
        (request,) = self.queue.requests()
        return request.id

    def server(self, **limits):
        out = io.StringIO()
        settings = {"wait": 0.3, "wait_with_progress": 2.5, "give_up_after": 1800, **limits}
        return Server(self.queue, 5, out=out, **settings), out

    @staticmethod
    def messages(out):
        return [json.loads(line) for line in out.getvalue().splitlines()]

    def call(self, server, out, ident, name, arguments, meta=None):
        params = {"name": name, "arguments": arguments}
        if meta:
            params["_meta"] = meta
        server.handle({"jsonrpc": "2.0", "id": ident, "method": "tools/call", "params": params})
        for _ in range(100):
            replies = [m for m in self.messages(out) if m.get("id") == ident]
            if replies:
                return replies[0]["result"]
            time.sleep(0.05)
        self.fail("no reply")

    def test_handshake_and_tool_list(self) -> None:
        server, out = self.server()
        server.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2025-03-26"}})
        server.handle({"jsonrpc": "2.0", "method": "notifications/initialized"})
        server.handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        server.handle({"jsonrpc": "2.0", "id": 3, "method": "resources/list"})
        replies = self.messages(out)
        self.assertEqual(replies[0]["result"]["protocolVersion"], "2025-03-26")
        self.assertEqual([t["name"] for t in replies[1]["result"]["tools"]],
                         ["ask_human", "wait_for_human"])
        self.assertEqual(replies[2]["error"]["code"], -32601)

    def test_answer_comes_back_as_the_tool_result(self) -> None:
        server, out = self.server(wait=5)
        threading.Timer(0.3, lambda: self.queue.answer(self.only_id(), "done, it is on")).start()
        result = self.call(server, out, 7, "ask_human", {"question": "turn on the hub"})
        self.assertFalse(result["isError"])
        self.assertEqual(result["content"][0]["text"],
                         f"{self.only_id()}: The person answered: done, it is on")
        request = self.queue.request(self.only_id())
        self.assertEqual((request.session, request.kind, request.source), (5, "action", "ask_human"))

    def test_no_answer_yet_then_wait_for_human(self) -> None:
        server, out = self.server()
        result = self.call(server, out, 1, "ask_human", {"question": "type the code"})
        request_id = self.only_id()
        self.assertIn(f'wait_for_human with request_id "{request_id}"', result["content"][0]["text"])
        self.queue.answer(request_id, "no SMS arrived", CANNOT)
        result = self.call(server, out, 2, "wait_for_human", {"request_id": request_id})
        self.assertIn("could not do it: no SMS arrived", result["content"][0]["text"])
        result = self.call(server, out, 3, "wait_for_human", {"request_id": "h404"})
        self.assertTrue(result["isError"])

    def test_progress_keeps_a_long_call_alive(self) -> None:
        import matterlens.human.server as module
        interval, module.PROGRESS_INTERVAL = module.PROGRESS_INTERVAL, 0.5
        self.addCleanup(setattr, module, "PROGRESS_INTERVAL", interval)
        server, out = self.server()
        result = self.call(server, out, 9, "ask_human", {"question": "wait"},
                           meta={"progressToken": "tok"})
        progress = [m for m in self.messages(out) if m.get("method") == "notifications/progress"]
        self.assertGreaterEqual(len(progress), 3)        # waited longer than `wait`
        self.assertEqual(progress[0]["params"]["progressToken"], "tok")
        self.assertIn(f"No answer to {self.only_id()} yet", result["content"][0]["text"])

    def test_tells_the_agent_to_pause_after_a_long_wait(self) -> None:
        server, out = self.server(give_up_after=0)
        result = self.call(server, out, 1, "ask_human", {"question": "anyone?"})
        self.assertIn(f'"human_request_id": "{self.only_id()}"', result["content"][0]["text"])
        self.assertIn("paused_for_human", result["content"][0]["text"])

    def test_runs_as_a_stdio_process(self) -> None:
        process = subprocess.Popen(
            [sys.executable, "-m", "matterlens.human.server", "--run-dir", str(self.directory),
             "--session", "1", "--session-dir", "sessions/05-scenario-explore", "--wait", "0.2"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
            env={**os.environ, "PYTHONPATH": str(SOURCE)})
        self.addCleanup(process.wait, 10)
        self.addCleanup(process.stdin.close)
        for message in [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
                        {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                         "params": {"name": "ask_human", "arguments": {"question": "hi"}}}]:
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
        first = json.loads(process.stdout.readline())
        second = json.loads(process.stdout.readline())
        self.assertEqual(first["result"]["serverInfo"]["name"], "matterlens-human")
        self.assertIn(f"No answer to {self.only_id()} yet", second["result"]["content"][0]["text"])
        process.stdout.close()


class CommandTests(unittest.TestCase):
    def test_answer_by_id_across_runs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            run = Path(tmp) / "xiaomi/profiles/r1"
            request = HumanQueue(run, "sessions/04-scenario-explore").ask(
                "accept the invitation", session=4)
            out, err = io.StringIO(), io.StringIO()
            with redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main(["requests", "--run", str(run)]), 0)
                self.assertEqual(main(["answer", request.id[-6:], "accepted", "on", "the", "Pixel",
                                       "--run", str(run), "--via", "claude-code"]), 0)
                self.assertEqual(main(["answer", request.id, "again", "--run", str(run)]), 1)
            self.assertIn(f"[{request.id}]", out.getvalue())
            answer = HumanQueue(run).answer_of(request.id)
            self.assertEqual((answer.text, answer.via), ("accepted on the Pixel", "claude-code"))


class BudgetTests(unittest.TestCase):
    def test_paused_time_extends_the_budget(self) -> None:
        async def work():
            await asyncio.sleep(0.4)
            return "finished"

        self.assertEqual(asyncio.run(run_within_budget(
            work(), 0.2, paused=lambda: 0.5, check_every=0.05)), "finished")
        with self.assertRaises(TimeoutError):
            asyncio.run(run_within_budget(work(), 0.2, check_every=0.05))


if __name__ == "__main__":
    unittest.main()
