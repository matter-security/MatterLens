"""Subprocess helpers shared by the runtime adapters."""

from __future__ import annotations

import asyncio
import contextlib
import os
import signal

KILL_GRACE_SECONDS = 5.0


async def capture(executable: str, *args: str, env: dict[str, str]) -> str:
    """Run a short harness subcommand and return its stdout ('' on failure)."""
    process = await asyncio.create_subprocess_exec(
        executable, *args,
        stdin=asyncio.subprocess.DEVNULL,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
        env=env,
    )
    stdout, _ = await process.communicate()
    return stdout.decode("utf-8", "replace") if process.returncode == 0 else ""


async def terminate(process: asyncio.subprocess.Process) -> None:
    """Stop the agent and everything it spawned (it runs in its own process group)."""
    for sig in (signal.SIGTERM, signal.SIGKILL):
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, sig)
        try:
            await asyncio.wait_for(process.wait(), KILL_GRACE_SECONDS)
            return
        except TimeoutError:
            continue
