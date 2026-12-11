"""Command handler for running one agent task directly.

This is the low-level entry point under the workflow stages: it runs a prompt
with a chosen harness and model and writes the run record. Use it to check a
harness/model combination before running a stage with it.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

from matterlens.agent_runtime import AgentRequest, get_runtime
from matterlens.agent_runtime.base import COMPLETED
from matterlens.agent_runtime.harnesses import HarnessVersionError
from matterlens.tooling import ToolError, agent_tools


def run_agent(args: argparse.Namespace) -> int:
    prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    try:
        mcp_servers, extra_path = agent_tools(args.tools, args.stage)
    except ToolError as error:
        print(error, file=sys.stderr)
        return 2
    request = AgentRequest(
        prompt=prompt,
        working_directory=Path(args.workdir),
        run_directory=Path(args.output),
        model=args.model,
        reasoning_effort=args.reasoning_effort,
        timeout_seconds=args.timeout,
        mcp_servers=tuple(mcp_servers),
        extra_path=tuple(extra_path),
    )
    config = None
    if args.runtime_config:
        config = json.loads(Path(args.runtime_config).read_text(encoding="utf-8"))
    try:
        result = asyncio.run(get_runtime(args.runtime, config).run(request))
    except (NotImplementedError, FileNotFoundError, HarnessVersionError) as error:
        print(error, file=sys.stderr)
        return 2

    usage = result.usage
    print(
        f"{result.status}: {result.harness} {result.harness_version}, {result.model}, "
        f"{result.duration_seconds:.1f}s, {result.steps} steps, {result.tool_calls} tool calls, "
        f"{usage.input_tokens} in / {usage.output_tokens} out / "
        f"{usage.cache_read_tokens} cached tokens, ${usage.cost_usd:.4f}",
        file=sys.stderr,
    )
    if result.error:
        print(f"error: {result.error}", file=sys.stderr)
    print(result.final_text)
    return 0 if result.status == COMPLETED else 1



def run_login(args: argparse.Namespace) -> int:
    """Log in to the configuration directory a harness uses for runs."""
    import os
    import subprocess

    from matterlens.agent_runtime.claude import ClaudeRuntime

    try:
        command, env = ClaudeRuntime.login_command()
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 2
    if args.status:
        return subprocess.run([*command, "auth", "status"], env=env).returncode
    print(f"Claude Code for MatterLens runs (CLAUDE_CONFIG_DIR={env['CLAUDE_CONFIG_DIR']}).\n"
          "Type /login and sign in, then /exit.", file=sys.stderr)
    os.execvpe(command[0], command, env)
    return 0
