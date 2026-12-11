"""External programs MatterLens depends on, described by recipes.

Two sets of recipes share this machinery:

* tools for agents and analysts, in ``toolbox/<name>/tool.toml``;
* agent harnesses (e.g. OpenCode), in
  ``src/matterlens/agent_runtime/harnesses/<name>.toml``. They run the agent
  and are never handed to it as tools.

Each recipe A recipe says what kind
of tool it is, which version is pinned, how to install it, how to check that
it works, and (optionally) how to start it as an MCP server or which of its
directories agents should find on ``PATH``.

Kinds:

``download`` / ``npm`` / ``python``
    Installed by ``matterlens setup`` into ``.tools/<name>/<version>/``
    (ignored by git). Versions are pinned.
``system``
    Installed on the machine by other means (e.g. a desktop app). Only checked.
``local``
    A checkout on this machine whose location each user gives in
    ``toolbox.local.toml``. Only checked.

Basic prerequisites (Java, uv, Node/npm, git, adb) are not recipes; they are
listed in ``toolbox/README.md``.

Recipe strings may use placeholders: ``{dir}`` (install directory),
``{tool_dir}`` (the recipe's folder in the toolbox), ``{home}``,
``{version}``, any key of the recipe's ``[paths]`` table (e.g. ``{executable}``),
``{python}`` (the tool's virtual environment), and the prerequisites ``{uv}``
and ``{node}`` as found on ``PATH``.

A ``toolbox.local.toml`` at the repository root (ignored by git) sets the
paths of ``local`` tools and can override any recipe field per tool::

    [matter-chip-exp.paths]
    build = "/path/to/chip-exp-build"
"""

from __future__ import annotations

import copy
import os
import re
import shutil
import string
import tomllib
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Any

from matterlens.agent_runtime.base import McpServer

TOOLBOX_DIR_ENV = "MATTERLENS_TOOLBOX_DIR"
TOOLS_DIR_ENV = "MATTERLENS_TOOLS_DIR"
INSTALLABLE_KINDS = ("download", "npm", "python")
KINDS = (*INSTALLABLE_KINDS, "system", "local")
PREREQUISITES = ("uv", "node")      # usable as {uv} / {node} in recipes
STAGES = ("profile", "model", "check", "validation")   # workflow commands


class ToolError(RuntimeError):
    """A recipe is invalid or a tool is unusable."""


def repository_root() -> Path:
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file() and (parent / "toolbox").is_dir():
            return parent
    raise ToolError("MatterLens must be run from a source checkout (no toolbox/ found).")


def toolbox_directory() -> Path:
    override = os.environ.get(TOOLBOX_DIR_ENV)
    return Path(override) if override else repository_root() / "toolbox"


def tools_directory() -> Path:
    """Where installable tools go: ``$MATTERLENS_TOOLS_DIR`` or ``.tools/``."""
    override = os.environ.get(TOOLS_DIR_ENV)
    return Path(override) if override else repository_root() / ".tools"


@dataclass
class Tool:
    name: str
    recipe: dict[str, Any]

    @property
    def kind(self) -> str:
        return self.recipe["kind"]

    @property
    def version(self) -> str | None:
        return self.recipe.get("version")

    @property
    def description(self) -> str:
        return self.recipe.get("description", "")

    @property
    def requires(self) -> list[str]:
        return list(self.recipe.get("requires", []))

    @property
    def stages(self) -> list[str]:
        """Workflow stages whose agents may use the tool (all by default)."""
        return list(self.recipe.get("stages", STAGES))

    @property
    def installable(self) -> bool:
        return self.kind in INSTALLABLE_KINDS

    @property
    def directory(self) -> Path | None:
        if not self.installable:
            return None
        return tools_directory() / self.name / self.version

    @property
    def installed(self) -> bool:
        return self.directory is not None and (self.directory / INSTALL_MARKER).is_file()

    @cached_property
    def _values(self) -> dict[str, str]:
        values = {"home": str(Path.home()), "version": self.version or "",
                  "tool_dir": str(toolbox_directory() / self.name)}
        if self.directory is not None:
            values["dir"] = str(self.directory)
            values["python"] = str(self.directory / "venv" / "bin" / "python")
        for name in PREREQUISITES:
            values[name] = shutil.which(name) or name
        # Paths may refer to each other in any order; resolve until nothing changes.
        # One still unresolved (e.g. a local path not set yet) is reported when used.
        pending = dict(self.recipe.get("paths", {}))
        while pending:
            ready = {key: template for key, template in pending.items()
                     if _fields(template) <= values.keys()}
            if not ready:
                break
            for key, template in ready.items():
                values[key] = _format(template, values, self.name)
                del pending[key]
        return values

    def path(self, key: str) -> str:
        """A resolved entry of the recipe's ``[paths]`` table."""
        try:
            return self._values[key]
        except KeyError:
            raise ToolError(self._missing_path_message(key)) from None

    def _missing_path_message(self, key: str) -> str:
        if self.kind == "local":
            return (f"{self.name}: set its location in toolbox.local.toml:\n"
                    f"  [{self.name}.paths]\n  {key} = \"/path/to/{self.name}\"")
        return f"{self.name}: no path {key!r}"

    def expand(self, template: str) -> str:
        unset_local = [field for field in self.recipe.get("local", [])
                       if field not in self._values]
        if unset_local:
            raise ToolError(self._missing_path_message(unset_local[0]))
        return _format(template, self._values, self.name)

    def expand_all(self, templates: list[str]) -> list[str]:
        return [self.expand(template) for template in templates]

    def mcp_server(self) -> McpServer | None:
        mcp = self.recipe.get("mcp")
        if not mcp:
            return None
        command = self.expand_all(mcp["command"])
        env = {key: self.expand(value) for key, value in mcp.get("env", {}).items()}
        return McpServer(name=self.name, command=tuple(command), env=env)

    def agent_path(self) -> list[Path]:
        return [Path(self.expand(entry)) for entry in self.recipe.get("agent_path", [])]


INSTALL_MARKER = ".matterlens-installed.json"


def load_tools() -> dict[str, Tool]:
    """Every recipe in the toolbox, with local overrides applied."""
    files = sorted(toolbox_directory().glob("*/tool.toml"))
    return _load({recipe_file.parent.name: recipe_file for recipe_file in files})


def load_harnesses() -> dict[str, Tool]:
    """Every agent-harness recipe, with local overrides applied."""
    directory = Path(__file__).resolve().parent.parent / "agent_runtime" / "harnesses"
    return _load({recipe_file.stem: recipe_file for recipe_file in sorted(directory.glob("*.toml"))})


def _load(recipe_files: dict[str, Path]) -> dict[str, Tool]:
    overrides: dict[str, Any] = {}
    local = repository_root() / "toolbox.local.toml"
    if local.is_file():
        overrides = tomllib.loads(local.read_text(encoding="utf-8"))

    tools: dict[str, Tool] = {}
    for name, recipe_file in recipe_files.items():
        recipe = tomllib.loads(recipe_file.read_text(encoding="utf-8"))
        recipe = _merge(recipe, overrides.get(name, {}))
        _validate(name, recipe)
        tools[name] = Tool(name=name, recipe=recipe)
    for tool in tools.values():
        for requirement in tool.requires:
            if requirement not in tools:
                raise ToolError(f"{tool.name}: requires unknown tool {requirement!r}")
    return tools


def select(tools: dict[str, Tool], names: list[str] | None) -> list[Tool]:
    """The named tools (all when ``names`` is empty), dependencies first."""
    wanted = list(tools) if not names else names
    unknown = [name for name in wanted if name not in tools]
    if unknown:
        raise ToolError(f"unknown tool(s): {', '.join(unknown)}. Known: {', '.join(tools)}")
    ordered: list[Tool] = []

    def visit(name: str, trail: tuple[str, ...]) -> None:
        if name in trail:
            raise ToolError(f"dependency cycle: {' -> '.join((*trail, name))}")
        if any(tool.name == name for tool in ordered):
            return
        for requirement in tools[name].requires:
            visit(requirement, (*trail, name))
        ordered.append(tools[name])

    for name in wanted:
        visit(name, ())
    return ordered


def _validate(name: str, recipe: dict[str, Any]) -> None:
    kind = recipe.get("kind")
    if kind not in KINDS:
        raise ToolError(f"{name}: kind must be one of {', '.join(KINDS)}, not {kind!r}")
    if kind in INSTALLABLE_KINDS and not recipe.get("version"):
        raise ToolError(f"{name}: an installable tool must pin a version")
    checks = recipe.get("check")
    checks = checks if isinstance(checks, list) else [checks or {}]
    if not checks or any("command" not in check for check in checks):
        raise ToolError(f"{name}: every [check] needs a command")
    unknown_stages = set(recipe.get("stages", [])) - set(STAGES)
    if unknown_stages:
        raise ToolError(f"{name}: unknown stage(s) {sorted(unknown_stages)}; use {', '.join(STAGES)}")
    if kind == "local" and not recipe.get("local"):
        raise ToolError(f"{name}: a local tool must list its user-set paths in `local`")


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = copy.deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _fields(template: str) -> set[str]:
    return {field for _, field, _, _ in string.Formatter().parse(template) if field}


def _format(template: str, values: dict[str, str], tool: str) -> str:
    missing = _fields(template) - values.keys()
    if missing:
        raise ToolError(f"{tool}: unknown placeholder(s) {sorted(missing)} in {template!r}")
    return template.format(**values)


def matches(pattern: str, output: str) -> bool:
    return re.search(pattern, output, re.MULTILINE) is not None


def agent_tools(names: str | None, stage: str | None = None) -> tuple[list[McpServer], list[Path]]:
    """MCP servers and PATH entries for an agent, from comma-separated tool
    names or ``all``. With a ``stage``, only tools allowed in that stage are
    given; naming any other tool is an error."""
    if not names:
        return [], []
    tools = load_tools()
    if names == "all":
        selected = [tool for tool in tools.values() if stage is None or stage in tool.stages]
    else:
        wanted = [name.strip() for name in names.split(",")]
        selected = [tool for tool in select(tools, wanted) if tool.name in wanted]
        barred = [tool.name for tool in selected if stage is not None and stage not in tool.stages]
        if barred:
            raise ToolError(f"not available in the {stage} stage: {', '.join(barred)}")
    # Pinned tools go first on PATH so they win over other copies on the machine.
    selected.sort(key=lambda tool: not tool.installable)
    servers, path = [], []
    for tool in selected:
        if tool.installable and not tool.installed:
            raise ToolError(f"{tool.name} is not installed. Run `matterlens setup {tool.name}`.")
        server = tool.mcp_server()
        if server is not None:
            servers.append(server)
        path.extend(tool.agent_path())
    return servers, path
