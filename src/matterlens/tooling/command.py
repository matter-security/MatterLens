"""Command handlers for ``matterlens setup`` and ``matterlens doctor``."""

from __future__ import annotations

import argparse
import sys

from matterlens.tooling import Tool, ToolError, load_harnesses, load_tools, select, tools_directory
from matterlens.tooling.check import check
from matterlens.tooling.install import install, is_current


def run_setup(args: argparse.Namespace) -> int:
    """Install the pinned version of each installable tool (all by default)."""
    try:
        tools = _everything()
        selected = select(tools, args.tools)
    except ToolError as error:
        print(error, file=sys.stderr)
        return 2

    print(f"Tools directory: {tools_directory()}", file=sys.stderr)
    failed = False
    for tool in selected:
        if not tool.installable:
            result = check(tool)
            if not result.ok:
                print(f"{tool.name}: unavailable: {result.detail}", file=sys.stderr)
                failed = True
            continue
        if not args.force and is_current(tool):
            print(f"{tool.name} {tool.version}: already installed")
            continue
        if any(not check(tools[name]).ok for name in tool.requires):
            print(f"{tool.name}: skipped, a required tool is unavailable", file=sys.stderr)
            failed = True
            continue
        print(f"{tool.name} {tool.version}: installing", file=sys.stderr)
        try:
            install(tool, log=lambda message: print(message, file=sys.stderr))
        except (ToolError, OSError) as error:
            print(f"{tool.name}: installation failed: {error}", file=sys.stderr)
            failed = True
            continue
        print(f"{tool.name} {tool.version}: installed")
    return 1 if failed else 0


def run_doctor(args: argparse.Namespace) -> int:
    """Check each tool (all by default) and print one line per tool."""
    try:
        tools = _everything()
        selected = select(tools, args.tools)
    except ToolError as error:
        print(error, file=sys.stderr)
        return 2

    width = max(len(tool.name) for tool in selected)
    version_width = max(len(tool.version or tool.kind) for tool in selected)
    failures = 0
    for tool in selected:
        result = check(tool)
        failures += not result.ok
        version = tool.version or tool.kind
        mark = "ok  " if result.ok else "FAIL"
        print(f"{mark} {tool.name:<{width}}  {version:<{version_width}}  {result.detail}")
    return 1 if failures else 0


def _everything() -> dict[str, Tool]:
    """Agent harnesses followed by toolbox tools."""
    harnesses, tools = load_harnesses(), load_tools()
    clash = harnesses.keys() & tools.keys()
    if clash:
        raise ToolError(f"name used by both a harness and a toolbox tool: {', '.join(clash)}")
    return {**harnesses, **tools}
