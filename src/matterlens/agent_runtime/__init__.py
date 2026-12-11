"""Interchangeable agent-runtime adapters."""

from typing import Any

from matterlens.agent_runtime.base import (
    AgentRequest,
    AgentResult,
    AgentRuntime,
    McpServer,
    Usage,
)

RUNTIME_NAMES = ("opencode", "codex", "claude")


def get_runtime(name: str, config: dict[str, Any] | None = None) -> AgentRuntime:
    """Return the adapter for a harness name from ``RUNTIME_NAMES``.

    ``config`` is a fragment of that harness's own configuration (for example
    provider endpoints), merged into what the adapter generates.
    """
    if name == "opencode":
        from matterlens.agent_runtime.opencode import OpenCodeRuntime

        return OpenCodeRuntime(extra_config=config)
    if name == "codex":
        from matterlens.agent_runtime.codex import CodexRuntime

        return CodexRuntime()
    if name == "claude":
        from matterlens.agent_runtime.claude import ClaudeRuntime

        return ClaudeRuntime(extra_settings=config)
    raise ValueError(f"unknown agent runtime: {name!r}")


__all__ = [
    "RUNTIME_NAMES",
    "AgentRequest",
    "AgentResult",
    "AgentRuntime",
    "McpServer",
    "Usage",
    "get_runtime",
]
