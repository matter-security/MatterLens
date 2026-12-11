"""Install pinned tools into the tools directory.

A tool counts as installed only once its marker file is written, which is the
last step, so an interrupted install is redone from scratch next time. The
marker records the recipe it was built from; a changed recipe (new version,
new artifact) is installed afresh.
"""

from __future__ import annotations

import hashlib
import json
import lzma
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

from matterlens.tooling import INSTALL_MARKER, Tool, ToolError


def recipe_digest(tool: Tool) -> str:
    install = tool.recipe.get("install", {})
    return hashlib.sha256(
        json.dumps({"version": tool.version, "install": install}, sort_keys=True).encode()
    ).hexdigest()


def is_current(tool: Tool) -> bool:
    if not tool.installed:
        return False
    marker = json.loads((tool.directory / INSTALL_MARKER).read_text(encoding="utf-8"))
    return marker.get("recipe") == recipe_digest(tool)


def install(tool: Tool, log=print) -> Path:
    if not tool.installable:
        raise ToolError(f"{tool.name} is a system tool and is not installed by MatterLens")
    target = tool.directory
    if target.exists():
        shutil.rmtree(target)        # stale or partial: start clean
    target.mkdir(parents=True)
    install_recipe = tool.recipe.get("install", {})
    try:
        for artifact in install_recipe.get("artifacts", []):
            _fetch_artifact(artifact, target, log)
        if tool.kind == "npm":
            # `extra`: further pinned packages the tool needs, e.g. "qrcode@1.5.4".
            _run([_prerequisite("npm"), "install", "--prefix", str(target), "--no-audit", "--no-fund",
                  "--save-exact", f"{install_recipe['package']}@{tool.version}",
                  *install_recipe.get("extra", [])], log)
        elif tool.kind == "python":
            _install_python(tool, target, install_recipe.get("python", {}), log)
    except BaseException:
        shutil.rmtree(target, ignore_errors=True)
        raise
    # Written last: its presence is what makes the tool count as installed.
    (target / INSTALL_MARKER).write_text(
        json.dumps({"tool": tool.name, "version": tool.version,
                    "recipe": recipe_digest(tool)}, indent=2) + "\n",
        encoding="utf-8",
    )
    return target


def _fetch_artifact(artifact: dict[str, Any], target: Path, log) -> None:
    url = artifact["url"]
    file_name = url.rsplit("/", 1)[-1]
    destination = target / file_name
    log(f"  downloading {url}")
    request = urllib.request.Request(url, headers={"User-Agent": "matterlens-setup"})
    digest = hashlib.sha256()
    with urllib.request.urlopen(request, timeout=300) as response, destination.open("wb") as out:
        while chunk := response.read(1 << 20):
            digest.update(chunk)
            out.write(chunk)
    expected = artifact.get("sha256")
    if expected is None:
        raise ToolError(f"{url}: no sha256 pinned in the recipe")
    if digest.hexdigest() != expected:
        raise ToolError(f"{url}: sha256 mismatch (got {digest.hexdigest()}, expected {expected})")
    unpack = artifact.get("unpack")
    if unpack == "xz":                       # a single compressed file
        with lzma.open(destination) as source, \
                (target / file_name.removesuffix(".xz")).open("wb") as out:
            shutil.copyfileobj(source, out)
        destination.unlink()
    elif unpack:                             # true: a zip archive
        _unzip(destination, target)
        destination.unlink()


def _unzip(archive: Path, destination: Path) -> None:
    """Unzip, keeping Unix permissions (zipfile drops them) and refusing paths
    that would land outside ``destination``."""
    root = destination.resolve()
    with zipfile.ZipFile(archive) as zf:
        for member in zf.infolist():
            path = (destination / member.filename).resolve()
            if root not in path.parents and path != root:
                raise ToolError(f"{archive.name}: unsafe path {member.filename!r}")
            zf.extract(member, destination)
            mode = member.external_attr >> 16
            if mode and not member.is_dir():
                path.chmod(mode & 0o777)


def _install_python(tool: Tool, target: Path, spec: dict[str, Any], log) -> None:
    uv = _prerequisite("uv")
    venv = target / "venv"
    _run([uv, "venv", "--quiet", str(venv)], log)
    command = [uv, "pip", "install", "--quiet", "--python", str(venv / "bin" / "python")]
    if "requirements" in spec:
        requirements = spec["requirements"].replace("{dir}", str(target))
        command += ["-r", requirements]
    command += spec.get("packages", [])
    _run(command, log)


def _prerequisite(name: str) -> str:
    path = shutil.which(name)
    if path is None:
        raise ToolError(f"{name} is required (see toolbox/README.md) but was not found on PATH")
    return path


def _run(command: list[str], log) -> None:
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        output = (result.stdout + result.stderr).strip()
        raise ToolError(f"{' '.join(command[:3])}... failed:\n{output[-2000:]}")


def default_log(message: str) -> None:
    print(message, file=sys.stderr)
