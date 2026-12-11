"""Shared interface for agent runtimes.

A runtime adapter launches one agent harness (OpenCode, Codex CLI, Claude
Code, ...) for one task and reduces whatever that harness emits to the same
on-disk run record, so later analysis never depends on the harness.
"""

from __future__ import annotations

import asyncio
import contextlib
import time
from collections.abc import Awaitable, Callable, Mapping
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Protocol


@dataclass(frozen=True)
class McpServer:
    """One MCP server exposed to the agent. Every harness gets the same set."""

    name: str
    command: tuple[str, ...] = ()          # local (stdio) server
    url: str | None = None                 # remote server
    env: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class AgentRequest:
    prompt: str
    working_directory: Path
    run_directory: Path                    # where the run record is written
    model: str                             # harness-specific id, e.g. "anthropic/claude-..."
    reasoning_effort: str | None = None    # harness-specific level; None = harness default
    mcp_servers: tuple[McpServer, ...] = ()
    extra_path: tuple[Path, ...] = ()      # directories put first on the agent's PATH
    extra_env: Mapping[str, str] = field(default_factory=dict)   # set for the agent's tools
    timeout_seconds: float | None = None   # wall-clock budget
    # Seconds the agent has spent waiting for a person so far; not counted
    # against the budget.
    paused_seconds: Callable[[], float] | None = None
    # Continue an earlier run's conversation instead of starting a new one:
    # the earlier run directory and the session id from its result. The prompt
    # is then the next user message.
    resume_run_directory: Path | None = None
    resume_session_id: str | None = None


@dataclass(frozen=True)
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    reasoning_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    cost_usd: float = 0.0                  # as reported by the harness

    def __add__(self, other: Usage) -> Usage:
        return Usage(**{k: v + getattr(other, k) for k, v in asdict(self).items()})


# status values of AgentResult
COMPLETED = "completed"
FAILED = "failed"
TIMED_OUT = "timed_out"


@dataclass(frozen=True)
class AgentResult:
    status: str
    final_text: str
    harness: str
    harness_version: str
    model: str
    reasoning_effort: str | None
    session_id: str | None
    exit_code: int | None
    duration_seconds: float
    steps: int
    tool_calls: int
    usage: Usage
    error: str | None = None

    def to_json(self) -> dict[str, Any]:
        return asdict(self)


async def run_within_budget(work: Awaitable[Any], timeout: float | None,
                            paused: Callable[[], float] | None = None,
                            check_every: float = 15.0) -> Any:
    """Await ``work``; cancel it and raise ``TimeoutError`` once its wall-clock
    time, less the time ``paused()`` reports, exceeds ``timeout``."""
    if timeout is None:
        return await work
    task = asyncio.ensure_future(work)
    started = time.monotonic()
    while True:
        remaining = timeout - (time.monotonic() - started - (paused() if paused else 0.0))
        if remaining <= 0:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
            raise TimeoutError
        done, _ = await asyncio.wait({task}, timeout=min(remaining, check_every))
        if task in done:
            return task.result()


class AgentRuntime(Protocol):
    name: str

    async def run(self, request: AgentRequest) -> AgentResult:
        """Run one agent task, write its run record, and return the summary."""
        ...
