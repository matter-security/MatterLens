"""The local testbed: phones and network, from an ignored TOML file.

Example (``testbed.example.toml`` in the repository root)::

    [network]
    wifi_ssid = "Lab-WiFi"          # the network the vendor hubs are on

    [phones.owner]
    adb_serial = "emulator-5554"
    avd = "matterlens-owner"       # an Android Virtual Device ...

    [phones.guest]
    adb_serial = "0123456789ABCDEF"
    physical = "Pixel 8 Pro"        # ... or a physical phone

A vendor can use other phones, e.g. one phone for both roles when its app
switches accounts easily::

    [vendors.google-home.phones.owner]
    adb_serial = "0123456789ABCDEF"
    physical = "Pixel 8 Pro"

Other keys (e.g. which account a phone is signed in to) are free-form notes.
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

ROLES = ("owner", "guest")


class TestbedError(ValueError):
    """The testbed file is missing or malformed."""


@dataclass(frozen=True)
class Phone:
    role: str
    adb_serial: str
    avd: str | None = None              # set for an emulator
    physical: str | None = None         # model name of a physical phone

    @property
    def label(self) -> str:
        """How tools such as HTTP Toolkit name the phone."""
        return self.avd or self.physical or self.adb_serial

    @property
    def is_emulator(self) -> bool:
        return self.avd is not None


@dataclass(frozen=True)
class Testbed:
    phones: dict[str, Phone]
    wifi_ssid: str | None

    @property
    def shared_phone(self) -> bool:
        """Owner and guest are one phone, signed in to both accounts."""
        return len({phone.adb_serial for phone in self.phones.values()}) == 1


def load_testbed(path: Path, vendor: str | None = None) -> Testbed:
    if not path.is_file():
        raise TestbedError(f"testbed file not found: {path} (see testbed.example.toml)")
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as error:
        raise TestbedError(f"{path}: {error}") from None
    overrides = data.get("vendors", {}).get(vendor, {}).get("phones", {}) if vendor else {}
    phones: dict[str, Phone] = {}
    for role in ROLES:
        entry = overrides.get(role) or data.get("phones", {}).get(role)
        if entry is None:
            raise TestbedError(f"{path}: missing [phones.{role}]")
        if not entry.get("adb_serial"):
            raise TestbedError(f"{path}: [phones.{role}] needs adb_serial")
        phones[role] = Phone(role=role, adb_serial=entry["adb_serial"], avd=entry.get("avd"),
                             physical=entry.get("physical"))
    return Testbed(phones=phones, wifi_ssid=data.get("network", {}).get("wifi_ssid"))
