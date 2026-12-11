"""Thin adb wrapper for checks and setup on testbed phones."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

ADB_ENV = "MATTERLENS_ADB"


class AdbError(RuntimeError):
    """adb is missing or a command failed."""


@dataclass(frozen=True)
class Adb:
    executable: str

    @classmethod
    def locate(cls) -> Adb:
        sdk = os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT") \
            or str(Path.home() / "Library" / "Android" / "sdk")
        for candidate in (os.environ.get(ADB_ENV), str(Path(sdk) / "platform-tools" / "adb"),
                          shutil.which("adb")):
            if candidate and os.access(candidate, os.X_OK):
                return cls(candidate)
        raise AdbError("adb not found (install Android platform tools or set MATTERLENS_ADB)")

    def run(self, serial: str | None, *args: str, timeout: float = 120) -> str:
        command = [self.executable, *(["-s", serial] if serial else []), *args]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout,
                                    stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            raise AdbError(f"timed out: {' '.join(args)}") from None
        if result.returncode != 0:
            raise AdbError((result.stderr or result.stdout).strip() or f"adb {args[0]} failed")
        return result.stdout.replace("\r", "")

    def shell(self, serial: str, command: str, timeout: float = 60) -> str:
        return self.run(serial, "shell", command, timeout=timeout)

    def state(self, serial: str) -> str | None:
        try:
            return self.run(serial, "get-state", timeout=15).strip()
        except AdbError:
            return None
