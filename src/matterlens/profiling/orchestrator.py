"""Runs Ecosystem Behavior Profiling as a sequence of agent sessions.

One profile run lives in ``workspace/<vendor>/profiles/<run>/``::

    profile.json        run settings and the session list (resume state)
    runner.json         pid of the process running it (removed when it stops)
    testbed-initial.md  the testbed's state when the run started (a person's
                        description, copied in when the run is created)
    preflight-auto.json the automatic environment check
    cloud-api.md ...    the agent's documents (it works in this directory)
    journal.md          carried from session to session
    evidence/
    devices/            the run's virtual devices (vdev); stopped when the
                        runner exits, started again when the run continues
    sessions/NN-<phase>/  one run record per session (prompt, events, result,
                          harness state) plus the agent's end.json,
                          traffic.har (everything HTTP Toolkit captured),
                          interception.jsonl (when a phone's interception was
                          switched off or on) and human/ (the session's
                          requests for a person and their answers)

Phases run in order (static-recon, scenario-explore, boundary-explore, consolidation). Each session starts
from a briefing (earlier sessions, the journal's handover sections) and ends
with the agent writing ``end.json``: continue the phase, the phase is done, or
it paused for a person. Within a session the agent asks a person through the
``human`` MCP server (``matterlens.human``) and gets the answer as a tool
result; time spent waiting does not count against the session's budget. A
session that paused for a person is followed, once the person has answered,
by a fresh session told the question and the answer. Running the same
command again resumes an unfinished run where it stopped.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from matterlens.agent_runtime import AgentRequest, AgentRuntime
from matterlens.agent_runtime.base import COMPLETED, TIMED_OUT
from matterlens.human import CANNOT, WITHDRAWN, AlreadyAnswered, Answer, HumanQueue, \
    HumanRequest, notify
from matterlens.human.command import human_server
from matterlens.profiling.audit import audit, write_report
from matterlens.profiling.devices import RunDevices
from matterlens.human.terminal import TerminalDesk
from matterlens.profiling.skill import PHASES, SessionPrompt, build_prompt, skill_directory
from matterlens.profiling.traffic import HttpToolkitSource, TrafficRecorder, write_har

STATE_FILE = "profile.json"
TESTBED_STATE_FILE = "testbed-initial.md"
RUNNER_FILE = "runner.json"       # the process running the run, while it runs
END_FILE = "end.json"
PAUSED = "paused_for_human"
# Journal sections shown to the next session (by title prefix, any case).
HANDOVER_SECTIONS = ("testbed state", "open questions", "next steps", "current session")
INTERCEPTION_LOG = "interception.jsonl"     # the phones' interception switches (intercept)
INTERCEPTION_LOG_ENV = "MATTERLENS_INTERCEPTION_LOG"
END_STATUSES = ("continue", "phase_done", PAUSED)
_OLD_NAMES = {"needs_human": PAUSED, "needs_human_resolved": f"{PAUSED}_resumed"}
# Sessions per phase before moving on regardless; generous on purpose.
DEFAULT_PHASE_LIMITS = {"static-recon": 3, "scenario-explore": 10, "boundary-explore": 6,
                        "consolidation": 3}
_OLD_PHASES = {"scenarios": "scenario-explore", "recon": "static-recon"}     # names used by earlier runs
MAX_SESSIONS_WITHOUT_END = 2     # stop if the agent repeatedly ends without end.json


@dataclass
class SessionRecord:
    number: int
    phase: str
    directory: str                      # relative to the run directory
    outcome: str = "running"            # an END_STATUSES value, or running / interrupted /
                                        # timed_out / failed / no_end; *_resumed once a
                                        # later session continued it
    summary: str = ""
    human_request: str | None = None
    human_request_id: str | None = None # the request it waits on (paused sessions)
    harness_session_id: str | None = None
    continues: int | None = None        # number of the session this one continues
    started: str = ""
    finished: str | None = None


@dataclass
class ProfileState:
    vendor: str
    runtime: str
    model: str
    reasoning_effort: str | None
    phases: list[str]
    created: str
    phase_index: int = 0
    sessions: list[SessionRecord] = field(default_factory=list)
    # Devices the runner stopped when it last exited, to start again on resume.
    devices_stopped: list[str] = field(default_factory=list)

    @property
    def phase(self) -> str | None:
        return self.phases[self.phase_index] if self.phase_index < len(self.phases) else None

    def save(self, run_directory: Path) -> None:
        data = asdict(self)
        run_directory.mkdir(parents=True, exist_ok=True)
        (run_directory / STATE_FILE).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, run_directory: Path) -> ProfileState:
        data = json.loads((run_directory / STATE_FILE).read_text(encoding="utf-8"))
        data["phases"] = [_OLD_PHASES.get(phase, phase) for phase in data.get("phases", [])]
        sessions = []
        for session in data.get("sessions", []):
            session["outcome"] = _OLD_NAMES.get(session.get("outcome"), session.get("outcome"))
            session["phase"] = _OLD_PHASES.get(session.get("phase"), session.get("phase"))
            sessions.append(SessionRecord(**session))
        data["sessions"] = sessions
        return cls(**data)


@dataclass(frozen=True)
class RunSettings:
    """Everything a session request needs besides its prompt."""

    mcp_servers: tuple = ()
    extra_path: tuple = ()
    traffic_command: tuple = ()         # HTTP Toolkit's MCP server, to record all traffic
    session_timeout: float | None = None
    max_sessions: int = 60
    phase_limits: dict[str, int] = field(default_factory=lambda: dict(DEFAULT_PHASE_LIMITS))


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_run_name(model: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9.-]+", "-", model.split("/")[-1]).strip("-")
    return f"{datetime.now(timezone.utc):%Y%m%d-%H%M}-{slug}"


def unfinished_run(profiles: Path) -> Path | None:
    """The most recent run in ``profiles`` whose phases are not all done."""
    if not profiles.is_dir():
        return None
    for run in sorted((p for p in profiles.iterdir() if (p / STATE_FILE).is_file()), reverse=True):
        if ProfileState.load(run).phase is not None:
            return run
    return None


# Waits for the answer to a paused session's request; None = stop the run for now.
AwaitAnswer = Callable[[HumanQueue, HumanRequest], Answer | None]


def wait_for_answer(queue: HumanQueue, request: HumanRequest) -> Answer | None:
    """Wait until someone answers (terminal, `matterlens answer`, web)."""
    while True:
        answer = queue.wait(request.id, 3600)
        if answer is not None:
            return answer


class ProfileRun:
    def __init__(self, run_directory: Path, state: ProfileState, runtime: AgentRuntime,
                 values: dict[str, str], settings: RunSettings,
                 await_answer: AwaitAnswer = wait_for_answer,
                 skill_directory: Path | None = None, note: str | None = None,
                 terminal: bool = True) -> None:
        self.directory = run_directory
        self.state = state
        self.runtime = runtime
        self.values = {"run_dir": str(run_directory), "profile_dir": str(run_directory),
                       "testbed_state": TESTBED_STATE_FILE, **values}     # relative: the agent works here
        self.settings = settings
        self.await_answer = await_answer
        self.queue = HumanQueue(run_directory)
        self.human_server = human_server
        self.devices = RunDevices(run_directory)
        self.traffic_source = HttpToolkitSource
        self.skill_directory = skill_directory
        self._human_note: str | None = None
        self._operator_note = note          # --note: told to the next session, once
        self._device_note: str | None = None    # devices restarted on resume, told likewise
        self._terminal = terminal           # show requests and take answers on the terminal
        self._desk: TerminalDesk | None = None

    # --- main loop -----------------------------------------------------------

    def run(self) -> int:
        """Run sessions until every phase is done (0), or stop early: a person
        is needed but not available (3), a limit was hit (4), the harness
        failed (1) or was stopped from outside (130). Rerunning resumes."""
        self._recover_interrupted()
        self._restart_devices()
        runner = self.directory / RUNNER_FILE
        runner.write_text(json.dumps({"pid": os.getpid(), "started": now()}) + "\n",
                          encoding="utf-8")
        try:
            if not self._terminal:
                return self._loop()
            with TerminalDesk(self.queue) as desk:
                self._desk = desk
                return self._loop()
        finally:
            self._desk = None
            self._stop_devices()
            self._audit()
            runner.unlink(missing_ok=True)

    def _audit(self) -> None:
        """Record host paths the agents touched outside the allowed folders."""
        try:
            found = audit(self.directory, self.values, self.skill_directory)
            report = write_report(self.directory, found)
        except (OSError, KeyError) as error:
            self._log(f"access audit failed: {error}")
            return
        self._log(f"access audit: {len(found)} path(s) outside the allowed folders ({report.name})")

    def _loop(self) -> int:
        try:
            while (phase := self.state.phase) is not None:
                if len(self.state.sessions) >= self.settings.max_sessions:
                    self._log(f"stopping: reached {self.settings.max_sessions} sessions")
                    return 4
                last = self.state.sessions[-1] if self.state.sessions else None
                if last is not None and last.outcome == PAUSED:
                    request = self._paused_request(last)
                    answer = self.await_answer(self.queue, request)
                    if answer is None:
                        self._log("stopped: waiting for a person. Rerun the same command to continue.")
                        return 3
                    # A fresh conversation, told the question and the answer: the
                    # paused one may hold content the harness will not continue
                    # from (e.g. a write a safety classifier stopped).
                    self._human_note = (f"Session {last.number:02d} paused and asked a person "
                                        f"({request.id}): {request.question}\n"
                                        f"{answer.describe()}")
                    if answer.outcome == CANNOT:
                        self._human_note += (" Adapt your plan; if the step is essential, "
                                             "record it as an open question.")
                    # Marked resumed as soon as the answer is in, not when the
                    # next session ends: the run no longer waits for a person.
                    last.outcome = f"{PAUSED}_resumed"
                    record = self._run_session(phase, None)
                elif (last is not None and last.outcome in ("interrupted", "timed_out")
                      and last.harness_session_id and last.phase == phase):
                    message = self._interrupted_message(last)
                    last.outcome = f"{last.outcome}_resumed"
                    record = self._run_session(phase, message, continues=last)
                else:
                    if self._phase_sessions(phase) >= self.settings.phase_limits.get(phase, 10):
                        self._log(f"{phase}: session limit reached; moving to the next phase")
                        self._advance()
                        continue
                    record = self._run_session(phase, None)
                if record.outcome == "failed":
                    self._log(f"session {record.number:02d} failed: {record.summary}")
                    return 1
                if record.outcome == "interrupted":       # the harness was killed from outside
                    self._log(f"session {record.number:02d} was stopped; rerun the same command "
                              "to continue it")
                    return 130
                if record.outcome == "phase_done":
                    self._advance()
                elif self._sessions_without_end() >= MAX_SESSIONS_WITHOUT_END:
                    self._log("stopping: the agent ended sessions without writing end.json")
                    return 4
            self._log("all phases done")
            return 0
        except KeyboardInterrupt:
            self._log("interrupted; rerun the same command to resume")
            raise

    def preview(self) -> str:
        """The prompt the next fresh session would get (nothing is run)."""
        phase = self.state.phase
        if phase is None:
            return "(all phases are done)"
        number = len(self.state.sessions) + 1
        end_file = Path(f"sessions/{number:02d}-{phase}") / END_FILE
        return build_prompt(SessionPrompt(phase, number, end_file, self._briefing(phase, number)),
                            self.values, self.skill_directory)

    # --- one session -----------------------------------------------------------

    def _run_session(self, phase: str, resume_message: str | None,
                     continues: SessionRecord | None = None) -> SessionRecord:
        number = len(self.state.sessions) + 1
        relative = f"sessions/{number:02d}-{phase}"
        session_directory = self.directory / relative
        end_file = session_directory / END_FILE
        record = SessionRecord(number=number, phase=phase, directory=relative, started=now(),
                               continues=continues.number if continues else None)
        self.state.sessions.append(record)
        self.state.save(self.directory)
        session_directory.mkdir(parents=True, exist_ok=True)

        if continues is None:
            prompt = build_prompt(
                SessionPrompt(phase, number, end_file.relative_to(self.directory),
                              self._briefing(phase, number)),
                self.values, self.skill_directory)
            resume_directory = resume_id = None
        else:
            skill_md = (self.skill_directory or skill_directory()) / "SKILL.md"
            prompt = (resume_message.replace("{end_file}", str(end_file.relative_to(self.directory)))
                      .replace("{skill_md}", str(skill_md)))
            resume_directory = self.directory / continues.directory
            resume_id = continues.harness_session_id

        self._log(f"session {number:02d} ({phase}{', continuing %02d' % continues.number if continues else ''}) started")
        request = AgentRequest(
            prompt=prompt,
            working_directory=self.directory,
            run_directory=session_directory,
            model=self.state.model,
            reasoning_effort=self.state.reasoning_effort,
            mcp_servers=(*self.settings.mcp_servers,
                         self.human_server(self.directory, number, relative)),
            extra_path=self.settings.extra_path,
            extra_env={**self.devices.env(),
                       INTERCEPTION_LOG_ENV: str(session_directory / INTERCEPTION_LOG)},
            timeout_seconds=self.settings.session_timeout,
            paused_seconds=lambda: self.queue.waiting_seconds(number),
            resume_run_directory=resume_directory,
            resume_session_id=resume_id,
        )
        recorder = self._start_traffic(session_directory)
        try:
            result = asyncio.run(self.runtime.run(request))
        finally:
            self._stop_traffic(recorder, session_directory)
        record.harness_session_id = result.session_id
        record.finished = now()

        end = _read_end(end_file)
        if end is not None:
            _apply_end(record, end)
        elif result.status == TIMED_OUT:
            record.outcome, record.summary = "timed_out", result.error or ""
        elif result.exit_code is not None and result.exit_code < 0:
            # The harness was killed by a signal (a person stopped the run):
            # an interruption to continue later, not a failure.
            record.outcome = "interrupted"
            record.summary = f"stopped by signal {-result.exit_code}"
        elif result.status != COMPLETED:
            record.outcome, record.summary = "failed", result.error or ""
        elif end_file.is_file():
            record.outcome = "no_end"
            record.summary = f"end.json is not valid: {end_file.read_text(encoding='utf-8')[:200]}"
        else:
            record.outcome, record.summary = "no_end", "ended without end.json"
        self._withdraw_open_requests(record)
        self.state.save(self.directory)
        self._log(f"session {number:02d} -> {record.outcome}: {record.summary}")
        return record

    def _start_traffic(self, directory: Path) -> TrafficRecorder | None:
        if not self.settings.traffic_command:
            return None
        try:
            return TrafficRecorder(self.traffic_source(self.settings.traffic_command),
                                   directory).start()
        except (OSError, RuntimeError) as error:
            self._log(f"warning: not recording traffic: {error}")
            return None

    def _stop_traffic(self, recorder: TrafficRecorder | None, directory: Path) -> None:
        if recorder is None:
            return
        recorder.stop()
        write_har(directory)
        note = f" (last error: {recorder.error})" if recorder.error else ""
        self._log(f"recorded {recorder.recorded} HTTP exchanges{note}")

    def _withdraw_open_requests(self, record: SessionRecord) -> None:
        """Requests the session left unanswered and did not carry over into a
        pause would otherwise wait forever."""
        for request in self.queue.pending():
            if request.session == record.number and request.id != record.human_request_id:
                try:
                    self.queue.answer(request.id, f"session {record.number:02d} ended "
                                      f"({record.outcome})", WITHDRAWN, via="matterlens")
                except AlreadyAnswered:
                    pass

    def _paused_request(self, session: SessionRecord) -> HumanRequest:
        """The request a paused session waits on: the one it named, else a new one."""
        if session.human_request_id:
            request = self.queue.request(session.human_request_id)
            if request is not None:
                answer = self.queue.answer_of(request.id)
                if answer is None or answer.outcome != WITHDRAWN:
                    if answer is None and self._desk is not None:
                        self._desk.announce(request)
                    return request
        request = HumanQueue(self.directory, session.directory).ask(
            session.human_request or "(no request given)", "action",
            session=session.number, source="paused")
        session.human_request_id = request.id
        self.state.save(self.directory)
        notify(request)
        if self._desk is not None:
            self._desk.announce(request)
        return request

    def _take_operator_note(self) -> str:
        devices, self._device_note = self._device_note, None
        note, self._operator_note = self._operator_note, None
        return ((f"\n\n{devices}" if devices else "")
                + (f"\n\nA note from the person running MatterLens: {note}" if note else ""))

    def _interrupted_message(self, session: SessionRecord) -> str:
        reason = ("ran out of time" if session.outcome == "timed_out"
                  else "was stopped from outside (the MatterLens run was interrupted)")
        return (f"This session {reason}; it is being continued now.{self._take_operator_note()}"
                "\n\nFirst write up what the cut-off part found: evidence in evidence/ or work/ "
                "that the documents and the journal do not cover yet. "
                "The testbed may have changed meanwhile: check the phones and devices "
                "before you go on. The instructions may have been updated as well: re-read the "
                "Rules section of {skill_md} and the tool guides you use, and follow the current "
                "version. Then continue where you stopped. When you stop, update the documents "
                "and the journal and write the end-of-session file to {end_file}, with "
                f"\"status\" one of \"continue\", \"phase_done\" or \"{PAUSED}\".\n")

    def _briefing(self, phase: str, number: int) -> str:
        lines = [f"This is session {number:02d} of this run, in the {phase} phase "
                 f"(phases: {', '.join(self.state.phases)})."]
        earlier = [s for s in self.state.sessions if s.number < number]
        if earlier:
            lines.append("\nEarlier sessions:")
            for session in earlier:
                lines.append(f"- {session.number:02d} {session.phase}: {session.outcome}"
                             + (f". {session.summary}" if session.summary else ""))
            last = earlier[-1]
            if last.outcome in ("interrupted", "timed_out", "failed", "no_end"):
                lines.append(f"\nSession {last.number:02d} did not end normally ({last.outcome}); "
                             "its documents and journal may be incomplete. Check them first, and "
                             "write up evidence it saved that they do not cover yet.")
        if self._human_note:
            lines.append("\n" + self._human_note)
            self._human_note = None
        operator = self._take_operator_note()
        if operator:
            lines.append(operator.strip())
        journal = self.directory / "journal.md"
        if journal.is_file():
            lines.append("\nThe documents so far are in your working directory; read what you "
                         "need. From journal.md:\n\n" + handover(journal.read_text(encoding="utf-8")))
        else:
            lines.append("\nNo documents yet: this is the first session. Create journal.md "
                         "from its template.")
        return "\n".join(lines)

    # --- bookkeeping -----------------------------------------------------------

    def _recover_interrupted(self) -> None:
        """A session still marked running was cut off (e.g. Ctrl-C)."""
        changed = False
        for session in self.state.sessions:
            if session.outcome == "running":
                end = _read_end(self.directory / session.directory / END_FILE)
                if end is not None:
                    _apply_end(session, end)
                else:
                    session.outcome = "interrupted"
                session.harness_session_id = (session.harness_session_id
                                              or _harness_session_id(self.directory / session.directory))
                self._withdraw_open_requests(session)
                write_har(self.directory / session.directory)
                changed = True
                if session.outcome == "phase_done" and self.state.phase == session.phase:
                    self.state.phase_index += 1
        if changed:
            self.state.save(self.directory)

    def _stop_devices(self) -> None:
        """Devices run detached; stop the run's own when the runner exits."""
        try:
            stopped = self.devices.stop_all()
        except Exception as error:      # never mask the run's own outcome
            self._log(f"could not stop the run's virtual devices: {error}")
            return
        if stopped:
            self.state.devices_stopped = sorted(set(self.state.devices_stopped) | set(stopped))
            self.state.save(self.directory)
            self._log(f"stopped virtual devices: {', '.join(stopped)}")

    def _restart_devices(self) -> None:
        """Start again the devices stopped when the run last exited, and tell the
        next session."""
        names = self.state.devices_stopped
        if not names or self.state.phase is None:
            return
        failed = self.devices.start(names)
        started = [name for name in names if name not in failed]
        self.state.devices_stopped = []
        self.state.save(self.directory)
        note = ("MatterLens stopped this run's virtual devices when the run stopped and has "
                f"started them again: {', '.join(started) or 'none'} (they keep their fabrics).")
        if failed:
            note += " Could not start: " + "; ".join(f"{n} ({why})" for n, why in failed.items()) + "."
        self._log(note)
        self._device_note = note

    def _advance(self) -> None:
        self.state.phase_index += 1
        self.state.save(self.directory)

    def _phase_sessions(self, phase: str) -> int:
        return sum(1 for s in self.state.sessions if s.phase == phase and s.continues is None)

    def _sessions_without_end(self) -> int:
        count = 0
        for session in reversed(self.state.sessions):
            if session.outcome != "no_end":
                break
            count += 1
        return count

    def _log(self, message: str) -> None:
        print(f"[{datetime.now():%H:%M:%S}] {message}", file=sys.stderr, flush=True)


def handover(journal: str) -> str:
    """The parts of a journal the next session is shown: its handover sections
    (testbed state, open questions, next steps, current session); any other
    sections are only named. A journal without them is shown whole."""
    parts = re.split(r"(?m)^(?=## )", journal)
    shown, other = [], []
    for part in parts[1:]:
        title = part.splitlines()[0][3:].strip()
        (shown if title.lower().startswith(HANDOVER_SECTIONS) else other).append((title, part))
    if not shown:
        return journal.strip()
    text = "".join(part for _, part in shown).strip()
    if other:
        text += ("\n\n(journal.md also has, not shown here: "
                 + ", ".join(title for title, _ in other) + ".)")
    return text


def _harness_session_id(session_directory: Path) -> str | None:
    """The harness conversation id of a session whose run was cut off before
    it reported one: OpenCode puts it on every raw event as ``sessionID``,
    Claude Code on its first (``system``/``init``) as ``session_id``."""
    raw = session_directory / "harness" / "raw-events.jsonl"
    try:
        with raw.open(encoding="utf-8") as stream:
            for line in stream:
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(event, dict):
                    continue
                session_id = event.get("sessionID") or event.get("session_id")
                if session_id:
                    return session_id
    except FileNotFoundError:
        pass
    return None


def _read_end(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    data["status"] = _OLD_NAMES.get(data.get("status"), data.get("status"))
    return data if data["status"] in END_STATUSES else None


def _apply_end(record: SessionRecord, end: dict[str, Any]) -> None:
    record.outcome = end["status"]
    record.summary = end.get("summary") or ""
    record.human_request = end.get("human_request")
    request_id = end.get("human_request_id")
    record.human_request_id = request_id if isinstance(request_id, str) and request_id else None


def check_phases(phases: list[str], allowed: tuple[str, ...] = PHASES) -> list[str]:
    unknown = [phase for phase in phases if phase not in allowed]
    if unknown:
        raise ValueError(f"unknown phase(s) {', '.join(unknown)}; phases: {', '.join(allowed)}")
    return phases
