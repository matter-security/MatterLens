"""Vendor configurations in ``vendors/<vendor>/`` (see vendors/README.md)."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from matterlens.tooling import repository_root

REQUIRED_APP_KEYS = ("package", "version_name", "version_code", "local_dir", "install",
                     "analysis_apk")


class VendorError(ValueError):
    """A vendor configuration is missing or malformed."""


@dataclass(frozen=True)
class Component:
    """Another package on the phone whose code was analysed with the app's,
    e.g. Google Play services for Google Home; it updates on its own."""
    package: str
    version_name: str
    version_code: int | None = None


@dataclass(frozen=True)
class AppSpec:
    package: str
    version_name: str
    version_code: int
    local_dir: Path                      # absolute
    install: tuple[Path, ...]            # absolute, in install order
    analysis_apk: Path                   # absolute
    sha256: dict[Path, str]              # absolute path -> expected digest
    components: tuple[Component, ...] = ()


@dataclass(frozen=True)
class Vendor:
    name: str
    directory: Path
    app: AppSpec
    requirements: dict[str, Any] = field(default_factory=dict)

    @property
    def notes(self) -> Path:
        """The human-written notes, ``vendors/<vendor>/<vendor>-notes.md``."""
        return self.directory / f"{self.name}-notes.md"

    @property
    def testbed_state(self) -> Path:
        """The testbed's state before profiling, written by a person:
        ``workspace/<vendor>/testbed-state.md`` (local, not committed)."""
        return self.directory.parent.parent / "workspace" / self.name / "testbed-state.md"


def vendors_directory() -> Path:
    return repository_root() / "vendors"


def load_vendor(name: str) -> Vendor:
    directory = vendors_directory() / name
    app_file = directory / "app.toml"
    if not app_file.is_file():
        known = sorted(p.parent.name for p in vendors_directory().glob("*/app.toml"))
        raise VendorError(f"no vendor {name!r} (no {app_file}); known: {', '.join(known)}")
    try:
        data = tomllib.loads(app_file.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise VendorError(f"{app_file}: {error}") from None
    missing = [key for key in REQUIRED_APP_KEYS if key not in data]
    if missing:
        raise VendorError(f"{app_file}: missing {', '.join(missing)}")

    local_dir = repository_root() / data["local_dir"]
    try:
        components = tuple(
            Component(package=item["package"], version_name=str(item["version_name"]),
                      version_code=int(item["version_code"]) if "version_code" in item else None)
            for item in data.get("components", []))
    except (KeyError, TypeError, ValueError) as error:
        raise VendorError(f"{app_file}: [[components]] needs package and version_name "
                          f"({error})") from None
    app = AppSpec(
        package=data["package"],
        version_name=str(data["version_name"]),
        version_code=int(data["version_code"]),
        local_dir=local_dir,
        install=tuple(local_dir / name for name in data["install"]),
        analysis_apk=local_dir / data["analysis_apk"],
        sha256={local_dir / name: digest for name, digest in data.get("sha256", {}).items()},
        components=components,
    )
    return Vendor(name=name, directory=directory, app=app,
                  requirements=dict(data.get("requirements", {})))
