"""A run's virtual Matter devices (``vdev``).

Each run keeps its own devices in ``<run>/devices/``: the agent's ``vdev``
works there (``MATTERLENS_DEVICES_DIR`` in its environment), so runs of the
same vendor never share a device or its fabrics. A device runs detached from
whoever started it, so the run stops its devices when the runner exits and
starts the same ones again when the run is continued; a device keeps its
fabrics across stop and start.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from matterlens.tooling import toolbox_directory

DEVICES_DIRECTORY = "devices"
DEVICES_ENV = "MATTERLENS_DEVICES_DIR"


class RunDevices:
    def __init__(self, run_directory: Path, vdev: Path | None = None) -> None:
        self.directory = run_directory / DEVICES_DIRECTORY
        self.vdev = vdev or toolbox_directory() / "matter-virtual-device" / "bin" / "vdev"

    def env(self) -> dict[str, str]:
        """What the agent's tools need to work on this run's devices."""
        return {DEVICES_ENV: str(self.directory)}

    def running(self) -> list[str]:
        if not self.directory.is_dir():
            return []
        return sorted(path.name for path in self.directory.iterdir() if _alive(path / "pid"))

    def stop_all(self) -> list[str]:
        """Stop every running device; returns their names."""
        names = self.running()
        for name in names:
            self._vdev("stop", name)
        return names

    def start(self, names: list[str]) -> dict[str, str]:
        """Start these devices; returns the ones that failed, with the reason."""
        failed = {}
        for name in names:
            if (self.directory / name).is_dir():
                result = self._vdev("start", name)
                if result.returncode != 0:
                    lines = (result.stderr or result.stdout).strip().splitlines()
                    failed[name] = lines[-1] if lines else f"vdev exited with {result.returncode}"
            else:
                failed[name] = "no longer exists"
        return failed

    def _vdev(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run([str(self.vdev), *args], env={**os.environ, **self.env()},
                              capture_output=True, text=True, timeout=120)


def _alive(pid_file: Path) -> bool:
    try:
        os.kill(int(pid_file.read_text().strip()), 0)
    except (OSError, ValueError):
        return False
    return True
