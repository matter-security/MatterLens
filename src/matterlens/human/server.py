"""The ``human`` MCP server: lets an agent ask a person for help mid-session.

    python -m matterlens.human.server --run-dir <run> --session <n>

Tools:

* ``ask_human(question, kind)`` files a request (``matterlens.human``),
  notifies the person, and waits for the answer, which comes back as the tool
  result, so the agent carries on in the same turn.
* ``wait_for_human(request_id)`` keeps waiting for a request.

A call never blocks for long: harnesses time MCP calls out (often after 60 s).
When the client asked for progress notifications (OpenCode does, and resets
its timeout on each) the server sends one every few seconds and waits up to
``--wait-with-progress``; otherwise it waits ``--wait``. Without an answer by
then the result says so, and the agent calls ``wait_for_human``. After
``--give-up-after`` seconds in total the result tells the agent to stop
waiting and end the session as ``paused_for_human`` instead.

Plain JSON-RPC over stdio (newline-delimited), standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import threading
import time
from pathlib import Path
from typing import Any

from matterlens.human import CANNOT, KINDS, WITHDRAWN, HumanQueue, notify

PROTOCOL_VERSION = "2025-06-18"
PROGRESS_INTERVAL = 10.0

TOOLS = [
    {
        "name": "ask_human",
        "description": (
            "Ask the person running the testbed to do something you cannot do yourself "
            "(kind 'action': type a password or code, accept an invitation, solve a CAPTCHA, "
            "reconnect a phone in HTTP Toolkit, restart a frozen emulator), to answer a "
            "question only they can answer (kind 'question'), or to confirm something you "
            "see (kind 'confirm'). Say exactly what to do, on which phone, and what you will "
            "do next. Waits for the answer and returns it. If no answer has come yet, the "
            "result gives a request id: call wait_for_human with it to keep waiting."),
        "inputSchema": {
            "type": "object",
            "properties": {
                "question": {"type": "string",
                             "description": "What the person should do or answer."},
                "kind": {"type": "string", "enum": list(KINDS),
                         "description": "action (default), question or confirm."},
            },
            "required": ["question"],
        },
    },
    {
        "name": "wait_for_human",
        "description": "Keep waiting for the answer to an earlier ask_human request.",
        "inputSchema": {
            "type": "object",
            "properties": {"request_id": {"type": "string",
                                          "description": "The id ask_human returned, e.g. h003."}},
            "required": ["request_id"],
        },
    },
]


class Server:
    def __init__(self, queue: HumanQueue, session: int | None, wait: float,
                 wait_with_progress: float, give_up_after: float, out=None) -> None:
        self.queue = queue
        self.session = session
        self.wait = wait
        self.wait_with_progress = wait_with_progress
        self.give_up_after = give_up_after
        self._out = out or sys.stdout
        self._lock = threading.Lock()
        self._cancelled: dict[Any, threading.Event] = {}

    # --- transport -------------------------------------------------------------

    def send(self, message: dict) -> None:
        with self._lock:
            self._out.write(json.dumps(message, ensure_ascii=False) + "\n")
            self._out.flush()

    def serve(self, stream) -> None:
        for line in stream:
            line = line.strip()
            if not line:
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                self.send({"jsonrpc": "2.0", "id": None,
                           "error": {"code": -32700, "message": "parse error"}})
                continue
            self.handle(message)

    def handle(self, message: dict) -> None:
        method, ident, params = message.get("method"), message.get("id"), message.get("params") or {}
        if method == "notifications/cancelled":
            event = self._cancelled.get(params.get("requestId"))
            if event:
                event.set()
            return
        if ident is None:                     # other notifications need no reply
            return
        if method == "initialize":
            self.reply(ident, {
                "protocolVersion": params.get("protocolVersion") or PROTOCOL_VERSION,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "matterlens-human", "version": "1"},
            })
        elif method == "ping":
            self.reply(ident, {})
        elif method == "tools/list":
            self.reply(ident, {"tools": TOOLS})
        elif method == "tools/call":
            self._cancelled[ident] = threading.Event()
            threading.Thread(target=self._call, args=(ident, params), daemon=True).start()
        else:
            self.send({"jsonrpc": "2.0", "id": ident,
                       "error": {"code": -32601, "message": f"unknown method {method}"}})

    def reply(self, ident: Any, result: dict) -> None:
        self.send({"jsonrpc": "2.0", "id": ident, "result": result})

    # --- tools -----------------------------------------------------------------

    def _call(self, ident: Any, params: dict) -> None:
        cancelled = self._cancelled[ident]
        name, arguments = params.get("name"), params.get("arguments") or {}
        token = (params.get("_meta") or {}).get("progressToken")
        try:
            if name == "ask_human":
                question = str(arguments.get("question") or "").strip()
                if not question:
                    raise ValueError("question is empty")
                request = self.queue.ask(question, arguments.get("kind") or "action",
                                         session=self.session)
                notify(request)
                text = self._wait(request.id, token, cancelled)
            elif name == "wait_for_human":
                request_id = str(arguments.get("request_id") or "").strip()
                if self.queue.request(request_id) is None:
                    raise ValueError(f"no request {request_id!r}")
                text = self._wait(request_id, token, cancelled)
            else:
                raise ValueError(f"unknown tool {name}")
            result = {"content": [{"type": "text", "text": text}], "isError": False}
        except (ValueError, OSError) as error:
            result = {"content": [{"type": "text", "text": str(error)}], "isError": True}
        finally:
            self._cancelled.pop(ident, None)
        if not cancelled.is_set():
            self.reply(ident, result)

    def _wait(self, request_id: str, token: Any, cancelled: threading.Event) -> str:
        limit = self.wait_with_progress if token is not None else self.wait
        started = time.monotonic()
        deadline = started + limit
        step = 0
        while not cancelled.is_set():
            if self.queue.answer_of(request_id) is not None or time.monotonic() >= deadline:
                break
            if token is not None and time.monotonic() - started >= (step + 1) * PROGRESS_INTERVAL:
                step += 1
                self.send({"jsonrpc": "2.0", "method": "notifications/progress",
                           "params": {"progressToken": token, "progress": step,
                                      "message": f"waiting for a person ({request_id})"}})
            cancelled.wait(min(1.0, PROGRESS_INTERVAL, max(0.01, deadline - time.monotonic())))
        return self._describe(request_id)

    def _describe(self, request_id: str) -> str:
        request = self.queue.request(request_id)
        answer = self.queue.answer_of(request_id)
        if answer is not None and answer.outcome != WITHDRAWN:
            text = f"{request_id}: {answer.describe()}"
            if answer.outcome == CANNOT:
                text += ("\nAdapt your plan; if the step is essential, record what is blocked "
                         "in the journal as an open question.")
            return text
        if answer is not None:
            return f"{request_id} was withdrawn; ask again if you still need it."
        waited = time.time() - request.created_ts
        minutes = int(waited // 60)
        if waited >= self.give_up_after:
            return (f"No answer to {request_id} after {minutes} minutes; the person is "
                    "probably away. Stop waiting: update the documents and the journal, then "
                    "end the session with status \"paused_for_human\", \"human_request\" set "
                    f"to what you asked and \"human_request_id\": \"{request_id}\". The session "
                    "will be continued in this conversation once the person answers.")
        return (f"No answer to {request_id} yet ({minutes} min so far); the person has been "
                f"notified. Call wait_for_human with request_id \"{request_id}\" to keep "
                "waiting.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-dir", required=True, help="Profile run directory.")
    parser.add_argument("--session", type=int, help="Number of the asking session.")
    parser.add_argument("--session-dir", required=True,
                        help="The asking session's directory, relative to the run directory; "
                             "its requests are filed there.")
    parser.add_argument("--wait", type=float, default=45,
                        help="Seconds one call waits without progress support (default 45).")
    parser.add_argument("--wait-with-progress", type=float, default=240,
                        help="Seconds one call waits when progress notifications keep it "
                             "alive (default 240; Claude Code's -p mode gives up on tool "
                             "calls that run longer than 10 minutes).")
    parser.add_argument("--give-up-after", type=float, default=1800,
                        help="Seconds after which the agent is told to pause the session "
                             "instead (default 1800).")
    args = parser.parse_args(argv)
    server = Server(HumanQueue(Path(args.run_dir), args.session_dir), args.session, args.wait,
                    args.wait_with_progress, args.give_up_after)
    server.serve(sys.stdin)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
