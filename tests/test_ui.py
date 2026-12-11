"""Tests for the web interface's API (matterlens ui)."""

import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from matterlens.human import HumanQueue
from matterlens.ui import server as ui


class UiApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.run = root / "demo/profiles/r1"
        session = self.run / "sessions/01-static-recon"
        session.mkdir(parents=True)
        (self.run / "profile.json").write_text(json.dumps({
            "vendor": "demo", "runtime": "opencode", "model": "m", "reasoning_effort": None,
            "phases": ["static-recon", "scenario-explore"], "created": "t", "phase_index": 0,
            "sessions": [{"number": 1, "phase": "static-recon", "directory": "sessions/01-static-recon",
                          "outcome": "running"}]}))
        events = [{"seq": 0, "ts_ms": 1000, "kind": "text", "text": "hello"},
                  {"seq": 1, "ts_ms": 2000, "kind": "tool_call", "tool": "bash",
                   "status": "completed", "input": {"command": "ls"},
                   "output": "x" * (ui.OUTPUT_LIMIT + 10), "duration_ms": 5},
                  {"seq": 2, "ts_ms": 4000, "kind": "step", "usage": {"input_tokens": 7}}]
        (session / "events.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events)
                                              + '{"seq": 3, "kind": "te')   # being written
        (self.run / "journal.md").write_text("# Journal\n")
        (self.run / "evidence").mkdir()
        (self.run / "evidence/01-a.txt").write_text("evidence")
        (root / "secret.txt").write_text("not served")
        self.request_id = HumanQueue(self.run, "sessions/01-recon").ask(
            "press the button", session=1).id

        self.server = ui.serve("127.0.0.1", 0, root)
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def get(self, path):
        with urllib.request.urlopen(self.base + path) as response:
            return json.load(response)

    def post(self, path, body, origin=None):
        request = urllib.request.Request(self.base + path, data=json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        if origin:
            request.add_header("Origin", origin)
        try:
            with urllib.request.urlopen(request) as response:
                return response.status, json.load(response)
        except urllib.error.HTTPError as error:
            return error.code, json.load(error)

    def test_runs_detail_and_events(self) -> None:
        runs = self.get("/api/runs")
        self.assertEqual([(r["vendor"], r["name"], r["pending"], r["running"]) for r in runs],
                         [("demo", "r1", 1, False)])
        detail = self.get("/api/runs/demo/r1")
        self.assertEqual(detail["documents"], ["journal.md"])
        self.assertEqual(detail["evidence"], ["evidence/01-a.txt"])
        stats = detail["state"]["sessions"][0]["stats"]
        self.assertEqual((stats["steps"], stats["tool_calls"], stats["live"]), (1, 1, True))
        self.assertEqual(stats["usage"], {"input_tokens": 7})
        page = self.get("/api/runs/demo/r1/events?session=sessions/01-static-recon&after=0")
        self.assertEqual([e["seq"] for e in page["events"]], [1, 2])   # partial line skipped
        self.assertEqual(page["events"][0]["output_length"], ui.OUTPUT_LIMIT + 10)
        full = self.get("/api/runs/demo/r1/event?session=sessions/01-static-recon&seq=1")
        self.assertEqual(len(full["output"]), ui.OUTPUT_LIMIT + 10)

    def test_runs_nest_and_a_model_run_shows_its_chain(self) -> None:
        root = self.run.parent.parent
        model, validation = root / "models/m1", root / "validations/v1"
        for run, source in ((model, {"profile": str(self.run)}),
                            (validation, {"model_run": str(model), "skipped": []})):
            run.mkdir(parents=True)
            (run / "profile.json").write_text(json.dumps({"phases": [], "sessions": []}))
            (run / "source.json").write_text(json.dumps(source))
        rounds = model / "checking"
        (rounds / "01").mkdir(parents=True)
        (rounds / "rounds.json").write_text(json.dumps([{
            "number": 1, "property": "RevokedCannotOperate", "sharing": "Admin",
            "status": "repaired", "kind": "new", "root_cause": "removal leaves the fabric"}]))
        (rounds / "01/counterexample.trace").write_text(
            "VIOLATED RevokedCannotOperate (trace of 2 states)\n\nState 1  Initial predicate\n"
            "  homeRole = [guestApp |-> \"None\"]\nState 2  ShareHome (Demo)\n"
            "  homeRole[guestApp]: \"None\" -> \"Admin\"\n")
        (rounds / "01/repair.diff").write_text("+removal deletes the fabric\n")
        cell = {"kind": "property", "invariant": "RevokedCannotOperate", "sharing": "Admin",
                "verdict": "ok", "distinct_states": 1234, "seconds": 2.5, "trace_length": 0,
                "label": "x", "trace": None, "message": ""}
        for number in ("00", "01"):
            (rounds / number / "check").mkdir(parents=True)
            (rounds / number / "check/check.json").write_text(json.dumps([cell]))
        (model / "model-checking-findings.json").write_text(json.dumps(
            {"status": "all_hold", "findings": [{"id": "demo-01", "round": 1}], "open": []}))
        (validation / "demo-01").mkdir()
        (validation / "demo-01/validation.json").write_text(json.dumps({"verdict": "confirmed"}))

        parents = {r["name"]: r["parent"] for r in self.get("/api/runs")}
        self.assertEqual(parents["m1"], {"stage": "profile", "name": "r1"})
        self.assertEqual(parents["v1"], {"stage": "model", "name": "m1"})
        chain = self.get("/api/runs/demo/m1/chain")
        self.assertEqual((chain["status"], chain["validation"]), ("all_hold", "v1"))
        step = chain["rounds"][0]["trace_steps"][1]
        self.assertEqual((step["number"], step["action"], step["module"]), (2, "ShareHome", "Demo"))
        self.assertEqual(step["changes"], ['homeRole[guestApp]: "None" -> "Admin"'])
        self.assertEqual(chain["rounds"][0]["verdict"]["verdict"], "confirmed")
        self.assertEqual(chain["rounds"][0]["diff"], "+removal deletes the fabric\n")
        self.assertEqual(chain["initial_check"][0]["distinct_states"], 1234)
        self.assertEqual(chain["rounds"][0]["check"][0]["seconds"], 2.5)

    def test_files_stay_inside_the_run(self) -> None:
        with urllib.request.urlopen(self.base + "/api/runs/demo/r1/file?path=journal.md") as r:
            self.assertIn("markdown", r.headers["Content-Type"])
        for path in ("../../../secret.txt", "/etc/hosts"):
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(f"{self.base}/api/runs/demo/r1/file?path={path}")
            self.assertEqual(caught.exception.code, 404)
        with self.assertRaises(urllib.error.HTTPError):
            urllib.request.urlopen(self.base + "/api/runs/demo/..%2F..")

    def test_answering_a_request(self) -> None:
        status, _ = self.post(f"/api/runs/demo/r1/requests/{self.request_id}", {"text": "x"},
                              origin="http://evil.example")
        self.assertEqual(status, 403)
        status, body = self.post(f"/api/runs/demo/r1/requests/{self.request_id}",
                                 {"text": "pressed", "outcome": "done"}, origin=self.base)
        self.assertEqual((status, body["via"]), (200, "web"))
        status, _ = self.post(f"/api/runs/demo/r1/requests/{self.request_id}", {"text": "again"})
        self.assertEqual(status, 409)
        status, _ = self.post("/api/runs/demo/r1/requests/h404", {"text": "?"})
        self.assertEqual(status, 404)
        self.assertEqual(self.get("/api/requests"), [])

    def test_a_second_start_reports_the_running_one(self) -> None:
        import argparse
        import io
        from contextlib import redirect_stderr

        port = self.server.server_address[1]
        root = Path(self._tmp.name)
        self.assertEqual(ui.running_instance("127.0.0.1", port)["workspace"], str(root.resolve()))
        err = io.StringIO()
        with redirect_stderr(err):
            code = ui.run_ui(argparse.Namespace(host="127.0.0.1", port=port, workspace=str(root)))
        self.assertEqual(code, 0)
        self.assertIn("already running", err.getvalue())
        with redirect_stderr(io.StringIO()):
            code = ui.run_ui(argparse.Namespace(host="127.0.0.1", port=port, workspace="/elsewhere"))
        self.assertEqual(code, 1)

    def test_static_page(self) -> None:
        with urllib.request.urlopen(self.base + "/") as response:
            self.assertIn(b"MatterLens", response.read())
        with urllib.request.urlopen(self.base + "/app.js") as response:
            self.assertIn("javascript", response.headers["Content-Type"])


if __name__ == "__main__":
    unittest.main()
