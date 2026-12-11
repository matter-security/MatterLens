"""Requests from an agent to a person, kept as files in a run directory.

An agent asks for help with the ``ask_human`` tool (``matterlens.human.server``)
or by pausing its session (``paused_for_human``); either way the request is a
file, and whoever answers it (the web interface, ``matterlens answer``, the
terminal running the profile) writes the answer as a file next to it. Nothing
holds the state in memory, so every component can be restarted, and the files
double as the record of every human intervention in a run.

Requests belong to the session that asked, like its conversation, so a session
that is archived or discarded takes its requests along::

    <run>/sessions/<session>/human/requests/<id>.json   written once by the asker
    <run>/sessions/<session>/human/answers/<id>.json    written once by whoever answers first

(Runs from before this layout keep theirs in ``<run>/human/``; they are still
read.) Ids are the request's UTC time, e.g. ``h20261123-204309``, so they stay
unique however sessions are moved. A request without an answer file is pending.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

HUMAN_DIRECTORY = "human"
KINDS = ("action", "question", "confirm")
# Answer outcomes: the person did it / answered; could not do it; the asker
# stopped waiting (its session ended without the request being carried over).
DONE, CANNOT, WITHDRAWN = "done", "cannot", "withdrawn"
OUTCOMES = (DONE, CANNOT, WITHDRAWN)
NOTIFY_ENV = "MATTERLENS_NOTIFY"        # "0" turns desktop notifications off


class AlreadyAnswered(Exception):
    pass


@dataclass(frozen=True)
class HumanRequest:
    id: str
    session: int | None          # the profile session that asked
    kind: str                    # one of KINDS
    question: str
    source: str                  # "ask_human" (a tool call) or "paused" (end of session)
    created: str
    created_ts: float


@dataclass(frozen=True)
class Answer:
    request_id: str
    outcome: str                 # one of OUTCOMES
    text: str
    via: str                     # who wrote it: web, cli, terminal, claude-code, ...
    answered: str
    answered_ts: float

    def describe(self) -> str:
        if self.outcome == CANNOT:
            return "The person could not do it" + (f": {self.text}" if self.text else ".")
        return f"The person answered: {self.text}" if self.text else "The person has done it."


def _now() -> tuple[str, float]:
    ts = time.time()
    return datetime.fromtimestamp(ts, timezone.utc).isoformat(timespec="seconds"), ts


def _write_new(path: Path, data: dict) -> bool:
    """Create ``path`` with ``data`` unless it exists; atomic for readers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".tmp-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        try:
            os.link(temporary, path)      # fails if the file is already there
        except FileExistsError:
            return False
        return True
    finally:
        os.unlink(temporary)


def _read(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None


class HumanQueue:
    """Every request of a run. ``session_directory`` (relative to the run, e.g.
    ``sessions/03-scenario-explore``) is where :meth:`ask` files new ones."""

    def __init__(self, run_directory: Path, session_directory: str | Path | None = None) -> None:
        self.run_directory = run_directory
        self.session_directory = session_directory

    def _homes(self) -> list[Path]:
        """The ``human/`` directories of the run: the legacy run-level one, then
        one per session."""
        return [self.run_directory / HUMAN_DIRECTORY,
                *sorted(self.run_directory.glob(f"sessions/*/{HUMAN_DIRECTORY}"))]

    def _request_path(self, request_id: str) -> Path | None:
        for home in self._homes():
            path = home / "requests" / f"{request_id}.json"
            if path.is_file():
                return path
        return None

    # --- asking --------------------------------------------------------------

    def ask(self, question: str, kind: str = "action", session: int | None = None,
            source: str = "ask_human") -> HumanRequest:
        if kind not in KINDS:
            raise ValueError(f"kind must be one of {', '.join(KINDS)}")
        if self.session_directory is None:
            raise ValueError("asking needs the session directory the request belongs to")
        requests_directory = self.run_directory / self.session_directory / HUMAN_DIRECTORY / "requests"
        created, created_ts = _now()
        stem = datetime.fromtimestamp(created_ts, timezone.utc).strftime("h%Y%m%d-%H%M%S")
        suffix = 1
        while True:
            request_id = stem if suffix == 1 else f"{stem}-{suffix}"
            request = HumanRequest(id=request_id, session=session, kind=kind,
                                   question=question.strip(), source=source,
                                   created=created, created_ts=created_ts)
            if (self._request_path(request_id) is None
                    and _write_new(requests_directory / f"{request_id}.json", asdict(request))):
                return request
            suffix += 1

    # --- answering -------------------------------------------------------------

    def answer(self, request_id: str, text: str = "", outcome: str = DONE,
               via: str = "cli") -> Answer:
        if outcome not in OUTCOMES:
            raise ValueError(f"outcome must be one of {', '.join(OUTCOMES)}")
        path = self._request_path(request_id)
        if path is None:
            raise KeyError(f"no request {request_id} in {self.run_directory}")
        answered, answered_ts = _now()
        answer = Answer(request_id=request_id, outcome=outcome, text=text.strip(), via=via,
                        answered=answered, answered_ts=answered_ts)
        if not _write_new(path.parent.parent / "answers" / path.name, asdict(answer)):
            raise AlreadyAnswered(f"{request_id} has already been answered")
        return answer

    # --- reading ---------------------------------------------------------------

    def request(self, request_id: str) -> HumanRequest | None:
        path = self._request_path(request_id)
        data = _read(path) if path else None
        return HumanRequest(**data) if data else None

    def answer_of(self, request_id: str) -> Answer | None:
        path = self._request_path(request_id)
        data = _read(path.parent.parent / "answers" / path.name) if path else None
        return Answer(**data) if data else None

    def requests(self) -> list[HumanRequest]:
        found = []
        for home in self._homes():
            for path in home.glob("requests/h*.json"):
                data = _read(path)
                if data:
                    found.append(HumanRequest(**data))
        return sorted(found, key=lambda request: (request.created_ts, request.id))

    def resolve(self, text: str) -> list[str]:
        """Ids matching what a person typed: the id itself, or else every id
        ending with it (``204309`` for ``h20261123-204309``)."""
        ids = [request.id for request in self.requests()]
        return [text] if text in ids else [i for i in ids if i.endswith(text)]

    def pending(self) -> list[HumanRequest]:
        return [r for r in self.requests() if self.answer_of(r.id) is None]

    def waiting_seconds(self, session: int) -> float:
        """Time the session's tool calls have spent waiting for a person (not
        counted against its time budget)."""
        total = 0.0
        now = time.time()
        for request in self.requests():
            if request.session != session or request.source != "ask_human":
                continue
            answer = self.answer_of(request.id)
            total += (answer.answered_ts if answer else now) - request.created_ts
        return total

    def wait(self, request_id: str, seconds: float, poll: float = 1.0) -> Answer | None:
        deadline = time.monotonic() + seconds
        while True:
            answer = self.answer_of(request_id)
            if answer is not None or time.monotonic() >= deadline:
                return answer
            time.sleep(min(poll, max(0.0, deadline - time.monotonic())))


def notify(request: HumanRequest) -> None:
    """Best-effort desktop notification (macOS only)."""
    if sys.platform != "darwin" or os.environ.get(NOTIFY_ENV) == "0":
        return
    script = ("on run argv\n"
              "display notification (item 1 of argv) with title (item 2 of argv) "
              "sound name \"Glass\"\nend run")
    title = f"MatterLens {request.id}: the agent needs a person"
    try:
        subprocess.run(["osascript", "-e", script, request.question[:240], title],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass
