"""OpenCode runtime adapter (https://opencode.ai).

Runs ``opencode run --format json`` once per task. Tested against OpenCode
1.19.5; the raw event stream is always kept under ``harness/`` so a format
change in a later version cannot silently lose data.

Things the adapter does on purpose, because they are easy to get wrong:

* The prompt goes in on stdin, and stdin is then closed. ``opencode run``
  waits on a piped stdin forever if it is left open.
* Session state (database, credentials, logs) lives under the run directory,
  so runs do not share sessions and provider credentials can only come from
  the environment or the generated config, never from a previous login.
  OpenCode's own dependencies and model catalogue (about 70 MB, identical for
  every run) are kept once in the tools directory and reused.
* OpenCode otherwise picks up instructions and skills from ``~/.claude``, from
  external skill directories and from project config. All of that is switched
  off: the agent sees the prompt, the working directory and the MCP servers of
  the request, nothing else. On 1.19.5 this also stops an ``AGENTS.md`` in the
  working directory from being loaded, so task instructions belong in the
  prompt.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from matterlens.agent_runtime.base import (
    COMPLETED,
    FAILED,
    TIMED_OUT,
    AgentRequest,
    AgentResult,
    McpServer,
    Usage,
    run_within_budget,
)
from matterlens.agent_runtime.harnesses import check_version, find_executable
from matterlens.agent_runtime.process import capture as _capture
from matterlens.agent_runtime.process import terminate as _terminate
from matterlens.tooling import tools_directory
from matterlens.agent_runtime.record import RunRecorder

EXECUTABLE_ENV = "MATTERLENS_OPENCODE_BIN"
_STREAM_LIMIT = 256 * 1024 * 1024      # one event line can carry a large tool output

# Sources of instructions that are not part of the request.
_ISOLATION_ENV = {
    "OPENCODE_DISABLE_CLAUDE_CODE": "true",
    "OPENCODE_DISABLE_EXTERNAL_SKILLS": "true",
    "OPENCODE_DISABLE_PROJECT_CONFIG": "true",
    "OPENCODE_DISABLE_AUTOUPDATE": "true",
}


class OpenCodeRuntime:
    name = "opencode"

    def __init__(
        self,
        executable: str | None = None,
        extra_config: dict[str, Any] | None = None,
        require_pinned_version: bool = True,
    ) -> None:
        """The executable is looked up in this order: ``executable``, the
        ``MATTERLENS_OPENCODE_BIN`` environment variable, the local tools
        directory filled by ``matterlens setup``, then ``PATH``.

        ``extra_config`` is merged into the generated OpenCode config, e.g. a
        ``provider`` block that points a provider at a LiteLLM endpoint. Do not
        put secrets in it: the config is saved with the run record. Reference
        them as ``{env:NAME}`` instead."""
        self._executable = executable
        self._extra_config = extra_config or {}
        self._require_pinned_version = require_pinned_version

    async def run(self, request: AgentRequest) -> AgentResult:
        executable = find_executable(self.name, self._executable, EXECUTABLE_ENV)
        if executable is None:
            raise FileNotFoundError(
                f"OpenCode executable not found. Run `matterlens setup` or set {EXECUTABLE_ENV}."
            )

        # Check the version before anything is written, so a refused run leaves
        # no partial record behind.
        with tempfile.TemporaryDirectory() as scratch:
            version = (
                await _capture(
                    executable, "--version", env=_state_env(Path(scratch), Path(scratch))
                )
            ).strip()
        if self._require_pinned_version:
            warning = check_version(self.name, version)
            if warning:
                print(f"warning: {warning}", file=sys.stderr)

        run_directory = request.run_directory.resolve()
        working_directory = request.working_directory.resolve()
        recorder = RunRecorder(run_directory)
        recorder.write_prompt(request.prompt)
        harness_directory = recorder.harness_directory

        config_path = harness_directory / "opencode.json"
        config_path.write_text(
            json.dumps(self._build_config(request.mcp_servers), indent=2) + "\n",
            encoding="utf-8",
        )
        shared = tools_directory() / "opencode-state" / (version or "unknown")
        if request.resume_run_directory is not None:
            # The conversation lives in the earlier run's session database;
            # copy it so that this run record is complete on its own.
            previous = request.resume_run_directory.resolve() / "harness" / "state"
            if not previous.is_dir():
                raise FileNotFoundError(f"no OpenCode state to resume in {previous}")
            shutil.copytree(previous, harness_directory / "state", dirs_exist_ok=True)
        env = self._build_env(harness_directory, shared, config_path)
        env.update(request.extra_env)
        if request.extra_path:
            env["PATH"] = os.pathsep.join([*map(str, request.extra_path), env.get("PATH", "")])

        command = [
            executable, "run", "--format", "json", "--auto", "--pure",
            "--thinking",                 # without it reasoning is left out of the stream
            "--dir", str(working_directory), "--model", request.model,
        ]
        if request.reasoning_effort:
            command += ["--variant", request.reasoning_effort]
        if request.resume_session_id:
            command += ["--session", request.resume_session_id]

        started = time.monotonic()
        session_id: str | None = None
        subagent_sessions: list[str] = []
        timed_out = False
        with (harness_directory / "stderr.log").open("wb") as stderr_file:
            process = await asyncio.create_subprocess_exec(
                *command,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=stderr_file,
                env=env,
                limit=_STREAM_LIMIT,
                start_new_session=True,      # own process group, so we can kill tool children
            )
            assert process.stdin and process.stdout
            process.stdin.write(request.prompt.encode("utf-8"))
            await process.stdin.drain()
            process.stdin.close()

            async def pump() -> None:
                nonlocal session_id
                with (harness_directory / "raw-events.jsonl").open("wb") as raw:
                    async for line in process.stdout:
                        raw.write(line)
                        raw.flush()
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            continue          # kept in the raw stream only
                        session_id = event.get("sessionID") or session_id
                        child = _subagent_session(event)
                        if child and child not in subagent_sessions:
                            subagent_sessions.append(child)
                        _normalize(event, recorder)
                await process.wait()

            try:
                await run_within_budget(pump(), request.timeout_seconds,
                                        request.paused_seconds)
            except TimeoutError:
                timed_out = True
                await _terminate(process)
        duration = time.monotonic() - started

        if session_id is not None:
            await _export(executable, session_id, harness_directory / "session.json", env)
            # `opencode run` does not report compactions; they are in the export.
            for event in _compactions(harness_directory / "session.json"):
                recorder.emit("compaction", event.pop("ts_ms"), **event)
        # Subagents (the `task` tool) run in child sessions whose steps are not
        # in the event stream; keep their transcripts too, raw and normalized.
        for child in subagent_sessions:
            exported = harness_directory / "subagents" / f"{child}.json"
            await _export(executable, child, exported, env)
            if exported.is_file():
                normalize_export(exported, run_directory / "subagents" / child)

        if timed_out:
            status, error = TIMED_OUT, f"exceeded {request.timeout_seconds:g}s wall-clock budget"
        elif process.returncode != 0 or recorder.errors:
            status = FAILED
            error = "; ".join(recorder.errors) or f"opencode exited with {process.returncode}"
        else:
            status, error = COMPLETED, None

        result = AgentResult(
            status=status,
            final_text=recorder.final_text,
            harness=self.name,
            harness_version=version,
            model=request.model,
            reasoning_effort=request.reasoning_effort,
            session_id=session_id,
            exit_code=process.returncode,
            duration_seconds=round(duration, 3),
            steps=recorder.steps,
            tool_calls=recorder.tool_calls,
            usage=recorder.usage,
            error=error,
        )
        recorder.close(result)
        return result

    def _build_config(self, mcp_servers: tuple[McpServer, ...]) -> dict[str, Any]:
        mcp: dict[str, Any] = {}
        for server in mcp_servers:
            if server.url is not None:
                mcp[server.name] = {"type": "remote", "url": server.url, "enabled": True}
            else:
                mcp[server.name] = {
                    "type": "local",
                    "command": list(server.command),
                    "environment": dict(server.env),
                    "enabled": True,
                }
        config: dict[str, Any] = {
            "$schema": "https://opencode.ai/config.json",
            "share": "disabled",
            "autoupdate": False,
            "mcp": mcp,
        }
        for key, value in self._extra_config.items():
            if isinstance(value, dict) and isinstance(config.get(key), dict):
                config[key] = {**config[key], **value}
            else:
                config[key] = value
        return config

    @staticmethod
    def _build_env(harness_directory: Path, shared: Path, config_path: Path) -> dict[str, str]:
        env = _state_env(harness_directory / "state", shared)
        env.update(_ISOLATION_ENV)
        env["OPENCODE_CONFIG"] = str(config_path)
        return env


def _state_env(per_run: Path, shared: Path) -> dict[str, str]:
    """The current environment with OpenCode's directories redirected: session
    data under ``per_run``, reusable dependencies and caches under ``shared``."""
    env = dict(os.environ)
    for variable, root, name in (
        ("XDG_DATA_HOME", per_run, "data"),        # session database, credentials, logs
        ("XDG_STATE_HOME", per_run, "state"),
        ("XDG_CONFIG_HOME", shared, "config"),     # OpenCode installs its plugin package here
        ("XDG_CACHE_HOME", shared, "cache"),       # model catalogue, provider packages
    ):
        (root / name).mkdir(parents=True, exist_ok=True)
        env[variable] = str(root / name)
    return env


def _subagent_session(event: dict[str, Any]) -> str | None:
    """The child session id of a `task` (subagent) tool call, if this is one."""
    part = event.get("part") or {}
    if event.get("type") != "tool_use" or part.get("tool") != "task":
        return None
    metadata = (part.get("state") or {}).get("metadata") or {}
    return metadata.get("sessionId")


def _normalize(event: dict[str, Any], recorder: RunRecorder) -> None:
    """Map one raw OpenCode event to the harness-neutral record."""
    kind = event.get("type")
    ts_ms = event.get("timestamp")
    part = event.get("part") or {}
    if kind == "text":
        recorder.emit("text", ts_ms, text=part.get("text", ""))
    elif kind == "reasoning":
        recorder.emit("reasoning", ts_ms, text=part.get("text", ""))
    elif kind == "tool_use":
        state = part.get("state") or {}
        span = state.get("time") or {}
        duration = span["end"] - span["start"] if "end" in span and "start" in span else None
        extra: dict[str, Any] = {}
        images = [path for attachment in state.get("attachments") or []
                  if (path := recorder.save_image(str(attachment.get("url") or "")))]
        if images:
            extra["images"] = images
        child = _subagent_session(event)
        if child:
            extra["subagent"] = child
        recorder.emit(
            "tool_call", ts_ms,
            tool=part.get("tool"),
            call_id=part.get("callID"),
            status=state.get("status"),
            input=state.get("input"),
            output=state.get("output", state.get("error")),
            duration_ms=duration,
            **extra,
        )
    elif kind == "step_finish":
        tokens = part.get("tokens") or {}
        cache = tokens.get("cache") or {}
        recorder.emit(
            "step", ts_ms,
            finish_reason=part.get("reason"),
            usage=Usage(
                input_tokens=tokens.get("input", 0),
                output_tokens=tokens.get("output", 0),
                reasoning_tokens=tokens.get("reasoning", 0),
                cache_read_tokens=cache.get("read", 0),
                cache_write_tokens=cache.get("write", 0),
                cost_usd=part.get("cost", 0.0),
            ),
        )
    elif kind == "error":
        error = event.get("error") or {}
        message = (error.get("data") or {}).get("message") or error.get("name") or "unknown error"
        recorder.emit("error", ts_ms, message=message)
    # step_start and unknown event types stay in the raw stream only.


_EXPORT_PART_TYPES = {"text": "text", "reasoning": "reasoning", "tool": "tool_use",
                      "step-finish": "step_finish"}


def normalize_export(exported: Path, directory: Path) -> None:
    """Write the normalized events of an ``opencode export`` (used for
    subagent sessions, whose steps are not in the parent's event stream)."""
    try:
        session = json.loads(exported.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return
    recorder = RunRecorder(directory, harness=False)
    try:
        for message in session.get("messages") or []:
            if (message.get("info") or {}).get("role") != "assistant":
                continue
            for part in message.get("parts") or []:
                kind = _EXPORT_PART_TYPES.get(part.get("type"))
                if kind is None:
                    continue
                span = part.get("time") or (part.get("state") or {}).get("time") or {}
                event = {"type": kind, "timestamp": span.get("end") or span.get("start"),
                         "part": part}
                _normalize(event, recorder)
        for compaction in _compactions(exported):
            recorder.emit("compaction", compaction.pop("ts_ms"), **compaction)
    finally:
        recorder.close()


def _compactions(exported: Path) -> list[dict[str, Any]]:
    """The compactions in an ``opencode export``: a user message holding a
    ``compaction`` part, answered by an assistant message marked ``summary``."""
    try:
        messages = json.loads(exported.read_text(encoding="utf-8")).get("messages") or []
    except (OSError, json.JSONDecodeError, AttributeError):
        return []
    found: list[dict[str, Any]] = []
    for message in messages:
        info = message.get("info") or {}
        parts = message.get("parts") or []
        compaction = next((part for part in parts if part.get("type") == "compaction"), None)
        if compaction is not None:
            found.append({"ts_ms": (info.get("time") or {}).get("created"),
                          "trigger": "auto" if compaction.get("auto", True) else "manual"})
        elif info.get("summary") and info.get("role") == "assistant" and found and "summary" not in found[-1]:
            text = "\n".join(part.get("text", "") for part in parts if part.get("type") == "text").strip()
            if text:
                found[-1]["summary"] = text
    return found


async def _export(executable: str, session_id: str, path: Path, env: dict[str, str]) -> None:
    """Save `opencode export <session>` to ``path``. Its stdout must be a file:
    through a pipe OpenCode 1.19.5 cuts the export off at 192 KiB."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as output:
        process = await asyncio.create_subprocess_exec(
            executable, "export", session_id,
            stdin=asyncio.subprocess.DEVNULL, stdout=output,
            stderr=asyncio.subprocess.DEVNULL, env=env,
        )
        await process.wait()
    if process.returncode != 0 or path.stat().st_size == 0:
        path.unlink(missing_ok=True)
