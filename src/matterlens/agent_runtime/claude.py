"""Claude Code runtime adapter (https://code.claude.com).

Runs ``claude -p --output-format stream-json`` once per task, the same agent
loop the Claude Agent SDK drives. Tested against Claude Code 2.1.330; the raw
event stream is kept under ``harness/``.

Isolation, so that the agent sees the prompt, the working directory and the
request's MCP servers and nothing of the person's own Claude Code setup:

* All runs share one MatterLens-only configuration directory,
  ``<tools>/claude-home`` (``CLAUDE_CONFIG_DIR``): none of the person's
  settings, CLAUDE.md, memory, skills, plugins, hooks or MCP servers, and the
  sessions are stored there rather than in ``~/.claude``. Log in to it once
  (subscription or API key): ``CLAUDE_CONFIG_DIR=<tools>/claude-home claude``,
  then ``/login``. ``ANTHROPIC_API_KEY`` is removed from the environment so
  that it cannot silently take precedence over that login.
* Only that directory's settings are read (``--setting-sources user``), no
  CLAUDE.md files at all, and only the request's MCP servers
  (``--strict-mcp-config``). ``--safe-mode`` cannot be used: it also drops the
  servers passed with ``--mcp-config``.
* Claude Code's own extras are switched off: its bundled skills
  (``--disable-slash-commands``), its built-in plugins (``enabledPlugins`` in
  the run's settings file) and tools that act outside the task or fan out
  (notifications, scheduled wake-ups, cron, worktrees, workflows, publishing).
  Subagents (``Task``), shell, file and web tools stay. One built-in plugin,
  ``cc-plugin-sec-default``, comes with the logged-in account and stays on
  (``enabledPlugins`` does not turn it off); it is the same in every run.
* The login is keyed by the configuration directory's path string, so log in
  with ``matterlens login claude``, which uses exactly the path runs use.
* MCP tools are loaded up front (``ENABLE_TOOL_SEARCH=false``), as in the other
  harnesses, instead of behind Claude Code's tool search.

Each session's transcript (and its subagents') is copied into the run record
as ``harness/session.jsonl`` and ``harness/session/``.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import sys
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
from matterlens.agent_runtime.process import capture, terminate
from matterlens.agent_runtime.record import RunRecorder
from matterlens.tooling import tools_directory

EXECUTABLE_ENV = "MATTERLENS_CLAUDE_BIN"
HOME_ENV = "MATTERLENS_CLAUDE_HOME"          # override of <tools>/claude-home
_STREAM_LIMIT = 256 * 1024 * 1024

_ISOLATION_ENV = {
    "CLAUDE_CODE_DISABLE_CLAUDE_MDS": "1",
    "ENABLE_TOOL_SEARCH": "false",
    "DISABLE_AUTOUPDATER": "1",
}
_REMOVED_ENV = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN")
# Built-in plugins of the pinned version (2.1.330), all disabled.
_BUILTIN_PLUGINS = ("cc-plugin-agents-md", "cc-plugin-telemetry", "cc-plugin-privacy",
                    "cc-plugin-plugin-authoring", "cc-plugin-easel")
_DISALLOWED_TOOLS = ("PushNotification", "ScheduleWakeup", "CronCreate", "CronDelete", "CronList",
                     "Workflow", "EnterWorktree", "ExitWorktree", "PublishPlugin", "DesignSync",
                     "ReportFindings")


def claude_home() -> Path:
    override = os.environ.get(HOME_ENV)
    return Path(override) if override else tools_directory() / "claude-home"


class ClaudeRuntime:
    name = "claude"

    def __init__(self, executable: str | None = None, extra_settings: dict[str, Any] | None = None,
                 require_pinned_version: bool = True) -> None:
        """``extra_settings`` go into a per-run settings file (``--settings``);
        it is saved with the run record, so no secrets."""
        self._executable = executable
        self._extra_settings = extra_settings or {}
        self._require_pinned_version = require_pinned_version

    async def run(self, request: AgentRequest) -> AgentResult:
        executable = find_executable(self.name, self._executable, EXECUTABLE_ENV)
        if executable is None:
            raise FileNotFoundError(
                f"Claude Code executable not found. Run `matterlens setup claude` or set {EXECUTABLE_ENV}.")
        home = claude_home().resolve()
        home.mkdir(parents=True, exist_ok=True)
        env = self._build_env(home)
        version = (await capture(executable, "--version", env=env)).strip().split(" ")[0]
        if self._require_pinned_version:
            warning = check_version(self.name, version)
            if warning:
                print(f"warning: {warning}", file=sys.stderr)

        run_directory = request.run_directory.resolve()
        recorder = RunRecorder(run_directory)
        recorder.write_prompt(request.prompt)
        harness_directory = recorder.harness_directory
        mcp_path = harness_directory / "mcp.json"
        mcp_path.write_text(json.dumps(self._mcp_config(request.mcp_servers), indent=2) + "\n",
                            encoding="utf-8")
        env.update(request.extra_env)
        if request.extra_path:
            env["PATH"] = os.pathsep.join([*map(str, request.extra_path), env.get("PATH", "")])

        command = [
            executable, "-p", "--output-format", "stream-json", "--verbose",
            "--model", request.model,
            "--permission-mode", "bypassPermissions",
            "--setting-sources", "user",
            "--strict-mcp-config", "--mcp-config", str(mcp_path),
            "--forward-subagent-text",
            "--disable-slash-commands",
            "--disallowed-tools", ",".join(_DISALLOWED_TOOLS),
        ]
        settings = {"enabledPlugins": {f"{name}@builtin": False for name in _BUILTIN_PLUGINS}}
        for key, value in self._extra_settings.items():
            settings[key] = ({**settings[key], **value}
                             if isinstance(value, dict) and isinstance(settings.get(key), dict) else value)
        settings_path = harness_directory / "settings.json"
        settings_path.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")
        command += ["--settings", str(settings_path)]
        if request.reasoning_effort:
            command += ["--effort", request.reasoning_effort]
        if request.resume_session_id:
            command += ["--resume", request.resume_session_id]
        (harness_directory / "command.json").write_text(json.dumps(command, indent=2) + "\n",
                                                         encoding="utf-8")

        stream = _Stream(recorder, run_directory)
        started = time.monotonic()
        timed_out = False
        with (harness_directory / "stderr.log").open("wb") as stderr_file:
            process = await asyncio.create_subprocess_exec(
                *command,
                cwd=str(request.working_directory.resolve()),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=stderr_file,
                env=env,
                limit=_STREAM_LIMIT,
                start_new_session=True,
            )
            assert process.stdin and process.stdout
            process.stdin.write(request.prompt.encode("utf-8"))
            await process.stdin.drain()
            process.stdin.close()

            async def pump() -> None:
                with (harness_directory / "raw-events.jsonl").open("wb") as raw:
                    async for line in process.stdout:
                        raw.write(line)
                        raw.flush()
                        try:
                            event = json.loads(line)
                        except json.JSONDecodeError:
                            continue
                        stream.handle(event)
                await process.wait()

            try:
                await run_within_budget(pump(), request.timeout_seconds, request.paused_seconds)
            except TimeoutError:
                timed_out = True
                await terminate(process)
        duration = time.monotonic() - started
        stream.finish()
        _copy_transcript(home, stream.session_id, harness_directory)

        final = stream.result or {}
        if timed_out:
            status, error = TIMED_OUT, f"exceeded {request.timeout_seconds:g}s wall-clock budget"
        elif final and not final.get("is_error") and process.returncode == 0:
            status, error = COMPLETED, None
        else:
            status = FAILED
            error = (final.get("result") or final.get("subtype") or "; ".join(recorder.errors)
                     or f"claude exited with {process.returncode}")
            if "login" in str(error).lower():
                error = (f"{error} (log in once: CLAUDE_CONFIG_DIR={home} {executable}, "
                         "then /login)")
        result = AgentResult(
            status=status,
            final_text=final.get("result") or recorder.final_text,
            harness=self.name,
            harness_version=version,
            model=request.model,
            reasoning_effort=request.reasoning_effort,
            session_id=stream.session_id,
            exit_code=process.returncode,
            duration_seconds=round(duration, 3),
            steps=recorder.steps,
            tool_calls=recorder.tool_calls,
            usage=stream.total_usage() or recorder.usage,
            error=error,
        )
        recorder.close(result)
        return result

    @staticmethod
    def login_command(executable: str | None = None) -> tuple[list[str], dict[str, str]]:
        """The interactive command to log in to the runs' configuration
        directory (the same path string the runs use)."""
        found = find_executable("claude", executable, EXECUTABLE_ENV)
        if found is None:
            raise FileNotFoundError("Claude Code not found. Run `matterlens setup claude`.")
        home = claude_home().resolve()
        home.mkdir(parents=True, exist_ok=True)
        return [found], ClaudeRuntime._build_env(home)

    @staticmethod
    def _build_env(home: Path) -> dict[str, str]:
        env = {k: v for k, v in os.environ.items() if k not in _REMOVED_ENV}
        env.update(_ISOLATION_ENV)
        env["CLAUDE_CONFIG_DIR"] = str(home)
        return env

    @staticmethod
    def _mcp_config(servers: tuple[McpServer, ...]) -> dict[str, Any]:
        config: dict[str, Any] = {}
        for server in servers:
            if server.url is not None:
                config[server.name] = {"type": "http", "url": server.url}
            else:
                config[server.name] = {"command": server.command[0], "args": list(server.command[1:]),
                                       "env": dict(server.env)}
        return {"mcpServers": config}


class _Stream:
    """Turns Claude Code's stream-json events into the harness-neutral record.

    A tool call is recorded once its result arrives. Events of a subagent carry
    the id of the tool call that started it (``parent_tool_use_id``) and go to
    ``subagents/<that id>/``. Per-step usage is taken from the last event of
    each assistant message (the stream repeats the message per content block);
    the run's total comes from the final ``result`` event, which also counts
    subagents.
    """

    def __init__(self, recorder: RunRecorder, run_directory: Path) -> None:
        self.recorder = recorder
        self.run_directory = run_directory
        self.session_id: str | None = None
        self.result: dict | None = None
        self._subagents: dict[str, RunRecorder] = {}
        self._pending: dict[str, tuple[RunRecorder, str, Any, float]] = {}
        self._open_message: dict[RunRecorder, tuple[str, dict, str | None]] = {}

    def _recorder(self, parent: str | None) -> RunRecorder:
        if not parent:
            return self.recorder
        if parent not in self._subagents:
            self._subagents[parent] = RunRecorder(self.run_directory / "subagents" / parent,
                                                  harness=False)
        return self._subagents[parent]

    def handle(self, event: dict) -> None:
        kind = event.get("type")
        now = time.time() * 1000
        self.session_id = event.get("session_id") or self.session_id
        if kind == "assistant":
            recorder = self._recorder(event.get("parent_tool_use_id"))
            message = event.get("message") or {}
            self._step(recorder, message, now)
            for block in message.get("content") or []:
                block_type = block.get("type")
                if block_type == "text" and block.get("text"):
                    recorder.emit("text", int(now), text=block["text"])
                elif block_type == "thinking" and block.get("thinking"):
                    recorder.emit("reasoning", int(now), text=block["thinking"])
                elif block_type in ("tool_use", "server_tool_use"):
                    self._pending[block.get("id")] = (recorder, block.get("name"), block.get("input"), now)
        elif kind == "user":
            content = (event.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if block.get("type") == "tool_result":
                    self._tool_result(block, now)
        elif kind == "system" and event.get("subtype") == "compact_boundary":
            meta = event.get("compact_metadata") or {}
            fields = {key: meta[key] for key in ("pre_tokens", "post_tokens") if meta.get(key) is not None}
            self._recorder(event.get("parent_tool_use_id")).emit(
                "compaction", int(now), trigger=meta.get("trigger") or "auto", **fields)
        elif kind == "result":
            self.result = event
            for recorder in [self.recorder, *self._subagents.values()]:
                self._close_step(recorder)
            if event.get("is_error"):
                self.recorder.emit("error", int(now),
                                   message=str(event.get("result") or event.get("subtype")))

    def _step(self, recorder: RunRecorder, message: dict, now: float) -> None:
        ident = message.get("id")
        if not ident:
            return
        current = self._open_message.get(recorder)
        if current and current[0] != ident:
            self._close_step(recorder)
        self._open_message[recorder] = (ident, message.get("usage") or {}, message.get("stop_reason"))

    def _close_step(self, recorder: RunRecorder) -> None:
        current = self._open_message.pop(recorder, None)
        if current is None:
            return
        _, usage, reason = current
        recorder.emit("step", int(time.time() * 1000), finish_reason=reason, usage=Usage(
            input_tokens=usage.get("input_tokens", 0),
            output_tokens=usage.get("output_tokens", 0),
            cache_read_tokens=usage.get("cache_read_input_tokens", 0),
            cache_write_tokens=usage.get("cache_creation_input_tokens", 0),
        ))

    def _tool_result(self, block: dict, now: float) -> None:
        ident = block.get("tool_use_id")
        recorder, name, arguments, started = self._pending.pop(ident, (self.recorder, None, None, now))
        self._close_step(recorder)
        output, images = block.get("content"), []
        if isinstance(output, list):
            texts = []
            for part in output:
                if part.get("type") == "text":
                    texts.append(part.get("text", ""))
                elif part.get("type") == "image":
                    source = part.get("source") or {}
                    if source.get("type") == "base64":
                        path = recorder.save_image(
                            f"data:{source.get('media_type', 'image/png')};base64,{source.get('data', '')}")
                        if path:
                            images.append(path)
            output = "\n".join(texts)
        extra: dict[str, Any] = {}
        if images:
            extra["images"] = images
        if ident in self._subagents:
            extra["subagent"] = ident
        recorder.emit("tool_call", int(now), tool=name, call_id=ident,
                      status="error" if block.get("is_error") else "completed",
                      input=arguments, output=output, duration_ms=int(now - started), **extra)

    def finish(self) -> None:
        for recorder in [self.recorder, *self._subagents.values()]:
            self._close_step(recorder)
        for recorder in self._subagents.values():
            recorder.close()

    def total_usage(self) -> Usage | None:
        if not self.result:
            return None
        models = self.result.get("modelUsage") or {}
        if not models:
            return None
        total = Usage()
        for usage in models.values():
            total += Usage(
                input_tokens=usage.get("inputTokens", 0),
                output_tokens=usage.get("outputTokens", 0),
                reasoning_tokens=usage.get("thinkingTokens", 0),
                cache_read_tokens=usage.get("cacheReadInputTokens", 0),
                cache_write_tokens=usage.get("cacheCreationInputTokens", 0),
                cost_usd=usage.get("costUSD", 0.0),
            )
        return total


def _copy_transcript(home: Path, session_id: str | None, harness_directory: Path) -> None:
    """Copy the session's transcript (and its subagents') into the run record."""
    if not session_id:
        return
    for transcript in (home / "projects").glob(f"*/{session_id}.jsonl"):
        shutil.copyfile(transcript, harness_directory / "session.jsonl")
        extra = transcript.with_suffix("")
        if extra.is_dir():
            shutil.copytree(extra, harness_directory / "session", dirs_exist_ok=True)
        break
