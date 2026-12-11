"""``matterlens ui``: a local web interface to watch profile runs and answer
the agents' requests for a person.

It reads the harness-neutral run records on disk (``profile.json``, each
session's ``events.jsonl`` and ``human/``, the documents) and writes only
answers (through ``matterlens.human``), so it works whoever started the run,
with any harness, and can be restarted at any time.

API (JSON unless noted)::

    GET  /api/health                                {app, pid, workspace}
    GET  /api/runs                                  every run, newest first
    GET  /api/runs/<vendor>/<run>                   state, sessions, documents, requests
    GET  /api/runs/<vendor>/<run>/events?session=<dir>[&subagent=<id>][&after=<seq>]
    GET  /api/runs/<vendor>/<run>/event?session=<dir>&seq=<n>[&subagent=<id>]
                                                    one event, untruncated
    GET  /api/runs/<vendor>/<run>/file?path=<relative>      a file of the run (raw)
    GET  /api/runs/<vendor>/<run>/chain             a model run's checking rounds,
                                                    with each round's check matrix
    GET  /api/requests                              pending requests of every run
    POST /api/runs/<vendor>/<run>/requests/<id>     {"text", "outcome"} answer one
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from matterlens.formal_analysis.checking import CHECKING_DIR, FINDINGS, ROUNDS_FILE, STATUS_TEXT
from matterlens.human import CANNOT, DONE, AlreadyAnswered, HumanQueue
from matterlens.profiling.orchestrator import RUNNER_FILE, STATE_FILE
from matterlens.tooling import repository_root

STATIC = Path(__file__).parent / "static"
APP = "matterlens-ui"
OUTPUT_LIMIT = 4000            # characters of a tool output sent in event lists
MAX_EVENTS = 2000              # events per response; the client pages with `after`
TEXT_SUFFIXES = {".log", ".jsonl", ".har", ".pem", ".java", ".smali", ".kt", ".hex", ".tlv"}
mimetypes.add_type("text/markdown", ".md")


_NAME = re.compile(r"[\w.-]+")


class NotFound(Exception):
    pass


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _runner_alive(run: Path) -> dict | None:
    """The orchestrator process working on this run, if it is still alive."""
    runner = _json(run / RUNNER_FILE)
    if not isinstance(runner, dict) or not isinstance(runner.get("pid"), int):
        return None
    try:
        os.kill(runner["pid"], 0)
    except ProcessLookupError:
        return None
    except PermissionError:
        pass
    return runner


STAGES = {"profiles": "profile", "models": "model",   # workspace/<vendor>/<folder>/ -> stage
          "validations": "validation"}
KINDS = tuple(STAGES)


class Workspace:
    def __init__(self, root: Path) -> None:
        self.root = root

    # --- locating ----------------------------------------------------------------

    def runs(self) -> list[Path]:
        """State files of every run: profile runs and model runs."""
        return sorted([path for kind in KINDS for path in self.root.glob(f"*/{kind}/*/{STATE_FILE}")],
                      key=lambda p: p.parent.name, reverse=True)

    def run(self, vendor: str, name: str) -> Path:
        if not all(_NAME.fullmatch(part) and part not in (".", "..") for part in (vendor, name)):
            raise NotFound(f"no run {vendor}/{name}")
        for kind in KINDS:
            run = self.root / vendor / kind / name
            if (run / STATE_FILE).is_file():
                return run.resolve()
        raise NotFound(f"no run {vendor}/{name}")

    @staticmethod
    def inside(run: Path, relative: str) -> Path:
        path = (run / relative).resolve()
        if path != run and run not in path.parents:
            raise NotFound(relative)
        if not path.exists():
            raise NotFound(relative)
        return path

    # --- views -------------------------------------------------------------------

    def summary(self, state_file: Path) -> dict:
        run = state_file.parent
        state = _json(state_file) or {}
        sessions = state.get("sessions") or []
        phases = state.get("phases") or []
        index = state.get("phase_index", 0)
        return {
            "vendor": run.parent.parent.name,
            "name": run.name,
            "stage": STAGES.get(run.parent.name, run.parent.name),
            "parent": self.parent(run),
            "model": state.get("model"),
            "runtime": state.get("runtime"),
            "phases": phases,
            "phase": phases[index] if index < len(phases) else None,
            "sessions": len(sessions),
            "last_outcome": sessions[-1]["outcome"] if sessions else None,
            "pending": len(HumanQueue(run).pending()),
            "running": _runner_alive(run) is not None,
            "updated": max((p.stat().st_mtime for p in
                            [state_file, *run.glob("sessions/*/events.jsonl")]), default=0),
        }

    @staticmethod
    def parent(run: Path) -> dict | None:
        """The run this one was built on: a model run's profile run, a
        validation run's model run."""
        source = _json(run / "source.json") or {}
        for key, stage in (("profile", "profile"), ("model_run", "model")):
            if source.get(key):
                return {"stage": stage, "name": Path(source[key]).name}
        return None

    def detail(self, run: Path) -> dict:
        state = _json(run / STATE_FILE) or {}
        for session in state.get("sessions") or []:
            session["stats"] = self.session_stats(run / session["directory"])
        queue = HumanQueue(run)
        requests = []
        for request in queue.requests():
            answer = queue.answer_of(request.id)
            requests.append({**request.__dict__, "answer": answer.__dict__ if answer else None})
        documents = sorted(p.relative_to(run).as_posix() for p in run.rglob("*.md")
                           if p.relative_to(run).parts[0] not in ("sessions", "work", "human", "devices"))
        # A model run's model, library diff and counterexamples.
        documents += sorted(p.relative_to(run).as_posix() for pattern in
                            ("*.tla", "*.cfg", "*.diff", "checking/*/counterexample.trace")
                            for p in run.glob(pattern))
        # evidence/, and a validation run's <finding>/evidence/.
        evidence = sorted(p.relative_to(run).as_posix() for pattern in ("evidence", "*/evidence")
                          for folder in run.glob(pattern) if folder.is_dir()
                          and folder.parts[-2] != "profile"
                          for p in folder.rglob("*") if p.is_file())
        return {**self.summary(run / STATE_FILE), "path": str(run), "state": state,
                "requests": requests,
                "documents": documents, "evidence": evidence, "runner": _runner_alive(run)}

    def chain(self, run: Path) -> dict:
        """A model run's checking: each round's counterexample (parsed into
        steps), its explanation and repair (with the diff), and, once
        validated, the verdict of the latest validation run built on it."""
        checking = run / CHECKING_DIR
        findings = _json(run / f"{FINDINGS}.json") or {}
        ids = {item["round"]: item["id"] for item in findings.get("findings") or []}
        validation = self._latest_validation(run)
        rounds = []
        for item in _json(checking / ROUNDS_FILE) or []:
            folder = checking / f"{item['number']:02d}"
            trace = folder / "counterexample.trace"
            diff = folder / "repair.diff"
            finding = ids.get(item["number"])
            verdict = (_json(validation / finding / "validation.json")
                       if validation and finding else None)
            rounds.append({
                **item, "finding": finding,
                "trace_steps": _trace_steps(trace.read_text(encoding="utf-8"))
                               if trace.is_file() else None,
                "diff": diff.read_text(encoding="utf-8") if diff.is_file() else None,
                "check": _check_cells(folder / "check" / "check.json"),
                "verdict": ({"verdict": verdict.get("verdict"), "summary": verdict.get("summary"),
                             "run": validation.name, "report": f"{finding}/report.md"}
                            if isinstance(verdict, dict) else None),
            })
        status = findings.get("status")
        return {"rounds": rounds, "status": status, "status_text": STATUS_TEXT.get(status),
                "initial_check": _check_cells(checking / "00" / "check" / "check.json"),
                "open": findings.get("open") or [],
                "validation": validation.name if validation else None}

    @staticmethod
    def _latest_validation(model_run: Path) -> Path | None:
        runs = [path.parent for path in (model_run.parent.parent / "validations").glob("*/source.json")
                if Path((_json(path) or {}).get("model_run") or "").name == model_run.name]
        return max(runs, key=lambda p: p.name) if runs else None

    @staticmethod
    def session_stats(directory: Path) -> dict:
        result = _json(directory / "result.json")
        if isinstance(result, dict):
            usage = result.get("usage") or {}
            return {"steps": result.get("steps"), "tool_calls": result.get("tool_calls"),
                    "duration": result.get("duration_seconds"), "usage": usage, "live": False}
        steps = tools = 0
        usage: dict[str, float] = {}
        first = last = None
        try:
            with (directory / "events.jsonl").open(encoding="utf-8") as stream:
                for line in stream:
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    ts = event.get("ts_ms")
                    if ts:
                        first = first or ts
                        last = ts
                    if event["kind"] == "step":
                        steps += 1
                        for key, value in (event.get("usage") or {}).items():
                            usage[key] = usage.get(key, 0) + value
                    elif event["kind"] == "tool_call":
                        tools += 1
        except FileNotFoundError:
            pass
        duration = (last - first) / 1000 if first and last else None
        return {"steps": steps, "tool_calls": tools, "duration": duration, "usage": usage,
                "live": True, "last_event_ms": last}

    def events(self, run: Path, session: str, subagent: str | None, after: int) -> dict:
        path = self._events_path(run, session, subagent)
        events = []
        more = False
        try:
            with path.open(encoding="utf-8") as stream:
                for line in stream:
                    if not line.endswith("\n"):
                        break                       # still being written
                    try:
                        event = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    if event.get("seq", -1) <= after:
                        continue
                    if len(events) >= MAX_EVENTS:
                        more = True
                        break
                    events.append(_shorten(event))
        except FileNotFoundError:
            pass
        return {"events": events, "more": more, "base": self._record_base(session, subagent)}

    def event(self, run: Path, session: str, subagent: str | None, seq: int) -> dict:
        with self._events_path(run, session, subagent).open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("seq") == seq:
                    return event
        raise NotFound(f"event {seq}")

    @staticmethod
    def _record_base(session: str, subagent: str | None) -> str:
        return f"{session}/subagents/{subagent}" if subagent else session

    def _events_path(self, run: Path, session: str, subagent: str | None) -> Path:
        if not session.startswith("sessions/"):
            raise NotFound(session)
        return self.inside(run, self._record_base(session, subagent)) / "events.jsonl"

    def pending(self) -> list[dict]:
        found = []
        for state_file in self.runs():
            run = state_file.parent
            for request in HumanQueue(run).pending():
                found.append({**request.__dict__, "vendor": run.parent.parent.name,
                              "run": run.name})
        return found


_STATE = re.compile(r"^State (\d+)\s+(.*?)(?:\s+\((\w+)\))?\s*$")


def _check_cells(path: Path) -> list[dict] | None:
    """A round's check matrix: per cell its verdict, states explored and time."""
    cells = _json(path)
    if not isinstance(cells, list):
        return None
    keys = ("kind", "invariant", "sharing", "verdict", "distinct_states", "seconds",
            "trace_length")
    return [{key: cell.get(key) for key in keys} for cell in cells]


def _trace_steps(text: str) -> list[dict]:
    """A formatted TLC trace as steps: number, action, module, changed lines."""
    steps: list[dict] = []
    for line in text.splitlines():
        match = _STATE.match(line)
        if match:
            steps.append({"number": int(match[1]), "action": match[2], "module": match[3],
                          "changes": []})
        elif steps and line.startswith("  "):
            steps[-1]["changes"].append(line.strip())
    return steps


def _shorten(event: dict) -> dict:
    output = event.get("output")
    if isinstance(output, str) and len(output) > OUTPUT_LIMIT:
        event = {**event, "output": output[:OUTPUT_LIMIT], "output_length": len(output)}
    return event


class Handler(BaseHTTPRequestHandler):
    workspace: Workspace
    server_version = "MatterLens"

    def log_message(self, format: str, *args: Any) -> None:     # quiet
        pass

    # --- plumbing ----------------------------------------------------------------

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, data: Any, status: int = 200) -> None:
        self._send(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _send_file(self, path: Path) -> None:
        kind = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if kind == "application/octet-stream" and path.suffix in TEXT_SUFFIXES:
            kind = "text/plain"
        if kind.startswith("text/") or kind in ("application/json", "application/javascript"):
            kind += "; charset=utf-8"
        self._send(200, path.read_bytes(), kind)

    def do_GET(self) -> None:
        url = urlparse(self.path)
        query = {k: v[0] for k, v in parse_qs(url.query).items()}
        parts = [p for p in url.path.split("/") if p]
        try:
            if not parts or parts[0] != "api":
                name = "/".join(parts) or "index.html"
                path = (STATIC / name).resolve()
                if STATIC.resolve() not in path.parents or not path.is_file():
                    path = STATIC / "index.html"
                return self._send_file(path)
            if parts == ["api", "health"]:
                return self._send_json({"app": APP, "pid": os.getpid(),
                                        "workspace": str(self.workspace.root.resolve())})
            if parts == ["api", "runs"]:
                return self._send_json([self.workspace.summary(p) for p in self.workspace.runs()])
            if parts == ["api", "requests"]:
                return self._send_json(self.workspace.pending())
            if len(parts) >= 4 and parts[1] == "runs":
                run = self.workspace.run(parts[2], parts[3])
                rest = parts[4:]
                if not rest:
                    return self._send_json(self.workspace.detail(run))
                if rest == ["events"]:
                    return self._send_json(self.workspace.events(
                        run, query.get("session", ""), query.get("subagent"),
                        int(query.get("after", -1))))
                if rest == ["event"]:
                    return self._send_json(self.workspace.event(
                        run, query.get("session", ""), query.get("subagent"),
                        int(query.get("seq", -1))))
                if rest == ["chain"]:
                    return self._send_json(self.workspace.chain(run))
                if rest == ["file"]:
                    path = self.workspace.inside(run, query.get("path", ""))
                    if path.is_file():
                        return self._send_file(path)
            raise NotFound(url.path)
        except NotFound as error:
            self._send_json({"error": f"not found: {error}"}, 404)
        except ValueError as error:
            self._send_json({"error": str(error)}, 400)

    def do_POST(self) -> None:
        # Only pages served from this server may answer (no cross-site posts).
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            return self._send_json({"error": "cross-origin request refused"}, 403)
        parts = [p for p in urlparse(self.path).path.split("/") if p]
        try:
            if len(parts) == 6 and parts[:2] == ["api", "runs"] and parts[4] == "requests":
                run = self.workspace.run(parts[2], parts[3])
                length = int(self.headers.get("Content-Length") or 0)
                body = json.loads(self.rfile.read(length) or b"{}")
                outcome = CANNOT if body.get("outcome") == CANNOT else DONE
                answer = HumanQueue(run).answer(parts[5], str(body.get("text") or ""), outcome,
                                                via="web")
                return self._send_json(answer.__dict__)
            raise NotFound(self.path)
        except NotFound as error:
            self._send_json({"error": f"not found: {error}"}, 404)
        except KeyError as error:
            self._send_json({"error": str(error)}, 404)
        except AlreadyAnswered as error:
            self._send_json({"error": str(error)}, 409)
        except (ValueError, json.JSONDecodeError) as error:
            self._send_json({"error": str(error)}, 400)


def serve(host: str, port: int, workspace: Path) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"workspace": Workspace(workspace)})
    return ThreadingHTTPServer((host, port), handler)


def default_workspace() -> Path:
    """The repository's workspace, or the bundled example when there is none yet."""
    own = repository_root() / "workspace"
    if own.is_dir() and any(own.glob(f"*/*/*/{STATE_FILE}")):
        return own
    return repository_root() / "examples" / "workspace"


def run_ui(args: argparse.Namespace) -> int:
    workspace = Path(args.workspace) if args.workspace else default_workspace()
    url = f"http://{args.host}:{args.port}/"
    try:
        server = serve(args.host, args.port, workspace)
    except OSError as error:
        running = running_instance(args.host, args.port)
        if running is None:
            print(f"cannot listen on {args.host}:{args.port}: {error}\n"
                  "Another program uses this port; choose another with --port.", file=sys.stderr)
            return 1
        pid = f" (pid {running['pid']})" if running.get("pid") else ""
        if running.get("workspace") not in (None, str(workspace.resolve())):
            print(f"A MatterLens UI for another workspace is running at {url}{pid}: "
                  f"{running['workspace']}\nStop it, or use --port for this one.",
                  file=sys.stderr)
            return 1
        print(f"MatterLens UI is already running: {url}{pid}", file=sys.stderr)
        return 0
    if args.host not in ("127.0.0.1", "localhost", "::1"):
        print("warning: the interface has no login; anyone who can reach this address can "
              "read the runs and answer requests.", file=sys.stderr)
    print(f"MatterLens UI: http://{args.host}:{args.port}/  (Ctrl-C to stop)", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


def running_instance(host: str, port: int) -> dict | None:
    """What a MatterLens UI already listening on host:port says about
    itself; None if the port belongs to something else."""
    from urllib.error import HTTPError, URLError
    from urllib.request import urlopen

    try:
        with urlopen(f"http://{host}:{port}/api/health", timeout=3) as response:
            body = json.load(response)
    except HTTPError as error:       # a version without /api/health still names itself
        server = error.headers.get("Server", "") if error.headers else ""
        return {} if server.startswith(Handler.server_version) else None
    except (URLError, OSError, ValueError):
        return None
    return body if isinstance(body, dict) and body.get("app") == APP else None


def add_parser(commands) -> None:
    ui = commands.add_parser("ui", help="Web interface: watch runs, answer agents' requests.")
    ui.add_argument("--port", type=int, default=8766, help="Port (default: 8766).")
    ui.add_argument("--host", default="127.0.0.1",
                    help="Address to listen on (default: 127.0.0.1, this machine only).")
    ui.add_argument("--workspace", help="Workspace directory (default: the repository's, "
                    "else the bundled example in examples/workspace).")
    ui.set_defaults(handler=run_ui)
