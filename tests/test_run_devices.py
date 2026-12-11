"""Tests for a run's virtual devices, against a fake vdev."""

import os
import stat
import tempfile
import unittest
from pathlib import Path

from matterlens.profiling.devices import DEVICES_ENV, RunDevices

FAKE_VDEV = """#!/bin/sh
echo "$DEVICES_ENV_VALUE $*" >> "$(dirname "$0")/calls.log"
[ "$2" = "broken" ] && { echo "broken exited with 1" >&2; exit 1; }
exit 0
"""


class RunDevicesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.vdev = root / "vdev"
        self.vdev.write_text(FAKE_VDEV.replace("$DEVICES_ENV_VALUE", f"${DEVICES_ENV}"))
        self.vdev.chmod(self.vdev.stat().st_mode | stat.S_IEXEC)
        self.run_dir = root / "run"
        self.devices = RunDevices(self.run_dir, self.vdev)

    def device(self, name: str, pid: int | None) -> None:
        path = self.run_dir / "devices" / name
        path.mkdir(parents=True)
        if pid is not None:
            (path / "pid").write_text(f"{pid}\n")

    def calls(self) -> list[str]:
        return (self.vdev.parent / "calls.log").read_text().splitlines()

    def test_stop_all_stops_only_running_devices_of_the_run(self) -> None:
        self.assertEqual(self.devices.stop_all(), [])            # no devices directory yet
        self.device("live", os.getpid())
        self.device("stale", 999999)                              # pid file of a dead process
        self.device("stopped", None)
        self.assertEqual(self.devices.running(), ["live"])
        self.assertEqual(self.devices.stop_all(), ["live"])
        self.assertEqual(self.calls(), [f"{self.run_dir / 'devices'} stop live"])

    def test_start_reports_failures(self) -> None:
        self.device("a", None)
        self.device("broken", None)
        failed = self.devices.start(["a", "broken", "missing"])
        self.assertEqual(failed, {"broken": "broken exited with 1", "missing": "no longer exists"})
        self.assertEqual(self.devices.env(), {DEVICES_ENV: str(self.run_dir / "devices")})


if __name__ == "__main__":
    unittest.main()
