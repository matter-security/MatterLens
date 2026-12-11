"""Check that tools are present and work (``matterlens doctor``)."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

from matterlens.tooling import Tool, ToolError, matches

CHECK_TIMEOUT_SECONDS = 120
_ANSI = re.compile(r"\x1b\[[0-9;]*m")    # terminal colour codes


@dataclass(frozen=True)
class CheckResult:
    tool: str
    ok: bool
    detail: str


def check(tool: Tool) -> CheckResult:
    if tool.installable and not tool.installed:
        return CheckResult(tool.name, False, "not installed (run `matterlens setup`)")
    checks = tool.recipe["check"]
    details = []
    for spec in checks if isinstance(checks, list) else [checks]:
        result = _run_check(tool, spec)
        if not result.ok:
            return result
        details.append(result.detail)
    return CheckResult(tool.name, True, "; ".join(details))


def _run_check(tool: Tool, spec: dict) -> CheckResult:
    try:
        command = tool.expand_all(spec["command"])
    except ToolError as error:
        return CheckResult(tool.name, False, str(error))
    try:
        result = subprocess.run(
            command, capture_output=True, text=True, timeout=CHECK_TIMEOUT_SECONDS,
            stdin=subprocess.DEVNULL,
        )
    except FileNotFoundError:
        return CheckResult(tool.name, False, f"not found: {command[0]}")
    except subprocess.TimeoutExpired:
        return CheckResult(tool.name, False, f"timed out: {' '.join(command)}")
    output = _ANSI.sub("", result.stdout + "\n" + result.stderr).strip()
    first_line = next((line for line in output.splitlines() if line.strip()), "")
    if result.returncode != spec.get("exit_code", 0):
        return CheckResult(tool.name, False, f"exit {result.returncode}: {first_line}")
    if not matches(spec.get("expect", ""), output):
        return CheckResult(tool.name, False, f"unexpected output: {first_line}")
    return CheckResult(tool.name, True, first_line)
