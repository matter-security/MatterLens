"""Model runs: an agent turns a profile into a TLA+ vendor model.

A model run lives in ``workspace/<vendor>/models/<run>/``:

- ``profile/``: the profile documents handed over (not the profiling
  journal, scratch or session records);
- ``vendor-notes.md``: a copy of the person's notes on the vendor
  (``vendors/<vendor>/<vendor>-notes.md``), if there are any;
- ``MatterCore.tla``, ``ThreatModel.tla``, ``Properties.tla``: the agent's
  copies of the library, which it may adjust; ``library-original/`` keeps the
  library as copied and ``library.diff`` what the agent changed;
- ``<Module>.tla`` / ``<Module>.cfg``, ``model-notes.md``, ``journal.md``,
  ``work/``: what the agent writes;
- ``profile.json`` and ``sessions/``: run state and records, as in profiling.
"""

from __future__ import annotations

import difflib
import json
import re
import shutil
from pathlib import Path

from matterlens.formal_analysis.tlc import library_directory
from matterlens.profiling.orchestrator import STATE_FILE, ProfileState
from matterlens.tooling import repository_root

MODEL_PHASES = ("fact-mapping", "model-construction")
MODEL_PHASE_LIMITS = {"fact-mapping": 2, "model-construction": 8}
MODEL_TOOLS = "tlaplus,matter-spec-mcp"
LIBRARY_FILES = ("MatterCore.tla", "ThreatModel.tla", "Properties.tla")
ORIGINAL_DIR = "library-original"
LIBRARY_DIFF = "library.diff"
SOURCE_FILE = "source.json"
VENDOR_NOTES = "vendor-notes.md"

# What a profile hands to modeling (journal.md, work/ and sessions/ stay behind).
HANDOFF_FILES = ("summary.md", "cloud-api.md", "chip-sdk.md", "app-data.md", "boundary.md",
                 "testbed-initial.md")
HANDOFF_DIRS = ("scenarios", "evidence")


class ModelingError(ValueError):
    """A profile or model run is missing or unusable."""


def skill_directory() -> Path:
    return repository_root() / "skills" / "matter-modeling"


def module_name(vendor: str) -> str:
    """The TLA+ module name for a vendor folder: ``google-home`` -> ``GoogleHome``."""
    name = "".join(part[:1].upper() + part[1:] for part in re.split(r"[^A-Za-z0-9]+", vendor) if part)
    if not name or not name[0].isalpha():
        name = "Vendor" + name
    return name


def profiles_directory(vendor: str) -> Path:
    return repository_root() / "workspace" / vendor / "profiles"


def models_directory(vendor: str) -> Path:
    return repository_root() / "workspace" / vendor / "models"


def finished_profile(vendor: str, name: str | None = None) -> Path:
    """The named profile run, or the latest one whose phases are all done."""
    profiles = profiles_directory(vendor)
    if name:
        path = Path(name) if Path(name).is_absolute() else profiles / name
        if not (path / "summary.md").is_file():
            raise ModelingError(f"{path} has no summary.md (consolidation not done?)")
        return path
    if profiles.is_dir():
        for run in sorted((p for p in profiles.iterdir() if (p / STATE_FILE).is_file()), reverse=True):
            if ProfileState.load(run).phase is None and (run / "summary.md").is_file():
                return run
    raise ModelingError(f"no finished profile run with a summary.md under {profiles}")


def prepare(run_directory: Path, profile: Path, vendor_notes: Path | None = None) -> None:
    """Copy the profile handoff, the vendor notes and the library into a new
    model run."""
    run_directory.mkdir(parents=True, exist_ok=True)
    if vendor_notes is not None and vendor_notes.is_file() \
            and not (run_directory / VENDOR_NOTES).exists():
        shutil.copy2(vendor_notes, run_directory / VENDOR_NOTES)
    target = run_directory / "profile"
    if not target.exists():
        target.mkdir()
        for name in HANDOFF_FILES:
            if (profile / name).is_file():
                shutil.copy2(profile / name, target / name)
        for name in HANDOFF_DIRS:
            if (profile / name).is_dir():
                shutil.copytree(profile / name, target / name)
    original = run_directory / ORIGINAL_DIR
    if not original.exists():
        original.mkdir()
        for name in LIBRARY_FILES:
            shutil.copy2(library_directory() / name, original / name)
            shutil.copy2(library_directory() / name, run_directory / name)
    source = run_directory / SOURCE_FILE
    if not source.exists():
        source.write_text(json.dumps({"profile": str(profile)}, indent=2) + "\n", encoding="utf-8")


def write_library_diff(run_directory: Path) -> str:
    """Diff the agent's library copies against the originals; written to
    ``library.diff`` (removed when there is no change). Returns the diff."""
    chunks = []
    for name in LIBRARY_FILES:
        before = (run_directory / ORIGINAL_DIR / name)
        after = run_directory / name
        if not before.is_file():
            continue
        old = before.read_text(encoding="utf-8").splitlines(keepends=True)
        new = after.read_text(encoding="utf-8").splitlines(keepends=True) if after.is_file() else []
        chunks.extend(difflib.unified_diff(old, new, f"{ORIGINAL_DIR}/{name}", name))
    diff = "".join(chunks)
    path = run_directory / LIBRARY_DIFF
    if diff:
        path.write_text(diff, encoding="utf-8")
    elif path.exists():
        path.unlink()
    return diff


def session_values(vendor: str, run_directory: Path) -> dict[str, str]:
    return {
        "vendor": vendor,
        "module": module_name(vendor),
        "model_dir": str(run_directory),
        "profile_dir": str(run_directory / "profile"),
        "vendor_notes": str(run_directory / VENDOR_NOTES),
        "example_dir": str(library_directory() / "examples"),
    }
