"""Locating a harness executable and enforcing its pinned version.

Harness recipes live in ``harnesses/<name>.toml`` next to this module and use
the same recipe format and installer as the toolbox; this module adds the two
rules specific to running a harness for an experiment.
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from matterlens.tooling import load_harnesses

ALLOW_UNPINNED_ENV = "MATTERLENS_ALLOW_UNPINNED_HARNESS"


class HarnessVersionError(RuntimeError):
    """The harness that would run is not the pinned version."""


def pinned_version(name: str) -> str:
    return load_harnesses()[name].version


def find_executable(name: str, explicit: str | None, env_variable: str) -> str | None:
    """Explicit argument, then the environment override, then the copy
    installed by ``matterlens setup``, then ``PATH``."""
    for candidate in (explicit, os.environ.get(env_variable)):
        if candidate:
            return shutil.which(candidate)
    tool = load_harnesses()[name]
    if tool.installed:
        return tool.path("executable")
    return shutil.which(Path(tool.path("executable")).name)


def check_version(name: str, actual: str) -> str | None:
    """Raise if ``actual`` is not the pinned version. With the escape hatch set,
    return a warning message instead; return None when the versions match."""
    pinned = pinned_version(name)
    if actual == pinned:
        return None
    message = (
        f"{name} is version {actual or 'unknown'}, but {pinned} is pinned. "
        f"Run `matterlens setup {name}` to install the pinned version."
    )
    if os.environ.get(ALLOW_UNPINNED_ENV):
        return message
    raise HarnessVersionError(f"{message} Set {ALLOW_UNPINNED_ENV}=1 to run anyway.")
