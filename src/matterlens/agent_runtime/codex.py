"""Codex runtime adapter."""

from matterlens.agent_runtime.base import AgentRequest, AgentResult


class CodexRuntime:
    name = "codex"

    async def run(self, request: AgentRequest) -> AgentResult:
        raise NotImplementedError("The Codex runtime adapter is not implemented yet.")
