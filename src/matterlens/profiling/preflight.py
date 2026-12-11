"""Automated environment checks run before a profiling agent starts.

Everything here is decided by fixed rules, so it costs nothing and gives the
same answer every time. What needs judgement (is the guest signed in, is the
home shared) is left to the agent's own self-check.

With ``fix=True`` some problems are repaired: an emulator's Wi-Fi is
reconnected, the vendor app is installed on an emulator, and JADX-GUI is
opened on the analysis APK. Problems that need a person (starting an emulator
with sudo, signing in, a physical phone) are reported with a hint.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from matterlens.android import Adb, AdbError
from matterlens.profiling import decompile
from matterlens.testbed import Phone, Testbed, TestbedError, load_testbed
from matterlens.tooling import load_tools, toolbox_directory
from matterlens.tooling.check import check as check_tool
from matterlens.vendors import Vendor, VendorError, load_vendor

STAGE = "profile"
JADX_PLUGIN = "http://127.0.0.1:8650"
HTTP_TOOLKIT_APP = "tech.httptoolkit.android"     # its Android app runs the VPN
# A real HTTP request: ping is not enough, since a VPN can answer ICMP itself
# while every TCP connection dies (e.g. HTTP Toolkit's VPN after its proxy stopped).
CONNECTIVITY_CHECK = (
    "(printf 'GET /generate_204 HTTP/1.1\\r\\nHost: connectivitycheck.gstatic.com\\r\\n"
    "Connection: close\\r\\n\\r\\n'; sleep 4) "
    "| toybox nc -w 8 connectivitycheck.gstatic.com 80 | head -1")

OK = "ok"
FIXED = "fixed"
FAIL = "fail"
NOT_CONFIGURED = "not_configured"   # a part of the testbed that is not set up yet
WARN = "warn"                       # recorded; the run still starts


@dataclass(frozen=True)
class CheckResult:
    check: str
    status: str
    detail: str
    hint: str = ""


class Preflight:
    def __init__(self, vendor_name: str, testbed_path: Path, fix: bool = False,
                 adb: Adb | None = None, stage: str = STAGE) -> None:
        self.vendor_name = vendor_name
        self.stage = stage              # whose tools to check (profile, validation)
        self.testbed_path = testbed_path
        self.fix = fix
        self._adb = adb
        self.results: list[CheckResult] = []

    # -- running -----------------------------------------------------------

    def run(self) -> list[CheckResult]:
        self._check_tools()
        vendor = self._check_vendor()
        testbed = self._check_testbed()
        self._check_http_toolkit_app()          # before the phones: reconnecting needs it
        self._check_lan_ipv6()
        if testbed is not None:
            for serial in dict.fromkeys(p.adb_serial for p in testbed.phones.values()):
                roles = [p.role for p in testbed.phones.values() if p.adb_serial == serial]
                phone = testbed.phones[roles[0]]
                self._check_phone(phone, testbed, vendor, f"phone:{'+'.join(roles)}")
        if vendor is not None:
            self._check_jadx(vendor)
            self._check_decompiled(vendor)
        return self.results

    @property
    def passed(self) -> bool:
        return all(result.status != FAIL for result in self.results)

    def _add(self, check: str, status: str, detail: str, hint: str = "") -> None:
        self.results.append(CheckResult(check, status, detail, hint))

    @property
    def adb(self) -> Adb:
        if self._adb is None:
            self._adb = Adb.locate()
        return self._adb

    # -- tools and configuration ---------------------------------------------

    def _check_tools(self) -> None:
        for tool in load_tools().values():
            if self.stage not in tool.stages:
                continue
            result = check_tool(tool)
            self._add(f"tool:{tool.name}", OK if result.ok else FAIL, result.detail,
                      "" if result.ok else f"matterlens setup {tool.name}; doctor {tool.name}")

    def _check_vendor(self) -> Vendor | None:
        try:
            vendor = load_vendor(self.vendor_name)
        except VendorError as error:
            self._add("vendor:config", FAIL, str(error))
            return None
        app = vendor.app
        self._add("vendor:config", OK, f"{app.package} {app.version_name} ({app.version_code})")

        notes = f"vendor:{vendor.notes.name}"
        if vendor.notes.is_file():
            self._add(notes, OK, "present")
        else:
            self._add(notes, FAIL, "missing",
                      "a person writes it, home sharing first (vendors/README.md)")
        state = vendor.testbed_state
        if state.is_file():
            self._add("vendor:testbed-state", OK, "present")
        else:
            self._add("vendor:testbed-state", FAIL, f"missing: {state}",
                      "a person describes the testbed (vendors/testbed-state.example.md)")

        # The installed files, the analysed APK and any other recorded file
        # (e.g. modules of a component): the code read is the code installed.
        for path in dict.fromkeys([*app.install, app.analysis_apk, *app.sha256]):
            name = f"vendor:file:{path.relative_to(app.local_dir)}"
            if not path.is_file():
                self._add(name, FAIL, f"missing: {path}", "pull the app (vendors/README.md)")
                continue
            expected = app.sha256.get(path)
            if expected is None:
                self._add(name, WARN, "present, but no checksum recorded",
                          f"record its sha256 in vendors/{vendor.name}/app.toml")
            elif _sha256(path) == expected:
                self._add(name, OK, "checksum matches")
            else:
                self._add(name, FAIL, "checksum differs from app.toml")
        return vendor

    def _check_testbed(self) -> Testbed | None:
        try:
            testbed = load_testbed(self.testbed_path, self.vendor_name)
        except TestbedError as error:
            self._add("testbed", FAIL, str(error))
            return None
        roles = ", ".join(f"{p.role}={p.adb_serial}" for p in testbed.phones.values())
        self._add("testbed", OK, roles)
        return testbed

    # -- phones ------------------------------------------------------------

    def _check_phone(self, phone: Phone, testbed: Testbed, vendor: Vendor | None,
                     prefix: str) -> None:
        try:
            state = self.adb.state(phone.adb_serial)
        except AdbError as error:
            self._add(f"{prefix}:adb", FAIL, str(error))
            return
        if state != "device":
            if phone.is_emulator:
                hint = (f"toolbox/android-emulator/avd.sh start {phone.avd} {_port(phone)}"
                        + (f" {testbed.wifi_ssid}" if testbed.wifi_ssid else ""))
            else:
                hint = "connect the phone over USB and allow debugging"
            self._add(f"{prefix}:adb", FAIL, f"{phone.adb_serial} is {state or 'not connected'}",
                      hint)
            return
        self._add(f"{prefix}:adb", OK, phone.adb_serial)

        self._check_interception(phone, prefix)
        self._check_certificate(phone, prefix)
        needs_hub_wifi = vendor is not None and vendor.requirements.get("wifi_name_matches_hub")
        self._check_network(phone, prefix, testbed.wifi_ssid if needs_hub_wifi else None)
        if needs_hub_wifi:
            self._check_wifi_name(phone, prefix, testbed.wifi_ssid)
        if vendor is not None:
            self._check_app(phone, prefix, vendor)
            self._check_components(phone, prefix, vendor)
        self._check_frida(phone, prefix)

    def _network_state(self, phone: Phone) -> tuple[str, bool]:
        """(LAN address on wlan0, whether an HTTP request to the internet succeeds)."""
        fields = self.adb.shell(phone.adb_serial, "ip -4 -br addr show wlan0 2>/dev/null").split()
        address = fields[2] if len(fields) > 2 else ""
        reply = self.adb.shell(phone.adb_serial, CONNECTIVITY_CHECK, timeout=30)
        return address, reply.startswith("HTTP/1.1 204")

    def _check_network(self, phone: Phone, prefix: str, wifi_name: str | None) -> None:
        address, online = self._network_state(phone)
        if address and online:
            self._add(f"{prefix}:network", OK, f"LAN {address}, internet reachable")
            return
        if self.fix and phone.is_emulator:
            command = [str(toolbox_directory() / "android-emulator" / "avd.sh"), "wifi",
                       _port(phone), *([wifi_name] if wifi_name else [])]
            subprocess.run(command, capture_output=True, text=True, timeout=600)
            address, online = self._network_state(phone)
            if address and online:
                self._add(f"{prefix}:network", FIXED, f"Wi-Fi reconnected: LAN {address}")
                return
        detail = f"LAN {address or 'none'}, internet {'ok' if online else 'unreachable'}"
        if address and self._http_toolkit_vpn(phone):
            hint = ("HTTP Toolkit's VPN is up but traffic does not get through: is HTTP Toolkit "
                    "running on the Mac? Reconnect the phone there, or disconnect the VPN")
        elif phone.is_emulator:
            hint = f"toolbox/android-emulator/avd.sh wifi {_port(phone)} (or --fix)"
        else:
            hint = "check the phone's Wi-Fi, proxy and VPN"
        self._add(f"{prefix}:network", FAIL, detail, hint)

    def _check_wifi_name(self, phone: Phone, prefix: str, expected: str | None) -> None:
        if not expected:
            self._add(f"{prefix}:wifi-name", FAIL,
                      "the vendor needs the phone on the hub's Wi-Fi name, and the testbed "
                      "names none", "set [network] wifi_ssid in the testbed file")
            return
        match = re.search(r'connected to "([^"]*)"',
                          self.adb.shell(phone.adb_serial, "cmd wifi status"))
        actual = match.group(1) if match else None
        if actual == expected:
            self._add(f"{prefix}:wifi-name", OK, f'"{actual}"')
            return
        if phone.is_emulator:
            hint = (f"restart it with the name: avd.sh stop {_port(phone)}; "
                    f"avd.sh start {phone.avd} {_port(phone)} {expected}")
        else:
            hint = f'join "{expected}" on the phone'
        detail = (f'connected to "{actual}", the vendor needs "{expected}"' if actual
                  else "not connected to Wi-Fi")
        self._add(f"{prefix}:wifi-name", FAIL, detail, hint)

    def _installed_version(self, phone: Phone, package: str) -> tuple[str, int] | None:
        output = self.adb.shell(phone.adb_serial, f"dumpsys package {package}")
        name = re.search(r"versionName=(\S+)", output)
        code = re.search(r"versionCode=(\d+)", output)
        if not name or not code:
            return None
        return name.group(1), int(code.group(1))

    def _check_app(self, phone: Phone, prefix: str, vendor: Vendor) -> None:
        app = vendor.app
        wanted = (app.version_name, app.version_code)
        installed = self._installed_version(phone, app.package)
        if installed == wanted:
            self._add(f"{prefix}:app", OK, f"{app.package} {app.version_name}")
            return
        if self.fix and phone.is_emulator and all(path.is_file() for path in app.install):
            verb = "install-multiple" if len(app.install) > 1 else "install"
            try:
                self.adb.run(phone.adb_serial, verb, "-r", *map(str, app.install), timeout=900)
            except AdbError as error:
                self._add(f"{prefix}:app", FAIL, f"install failed: {error}")
                return
            if self._installed_version(phone, app.package) == wanted:
                self._add(f"{prefix}:app", FIXED, f"installed {app.package} {app.version_name}",
                          "sign in to the app if it asks")
                return
        found = f"{installed[0]} ({installed[1]})" if installed else "not installed"
        hint = ("run with --fix to install it" if phone.is_emulator
                else "install the version in app.toml on the phone")
        self._add(f"{prefix}:app", FAIL,
                  f"{app.package}: {found}; app.toml wants {app.version_name} "
                  f"({app.version_code})", hint)

    def _check_components(self, phone: Phone, prefix: str, vendor: Vendor) -> None:
        """Packages analysed with the app (app.toml [[components]]). They
        update on their own, so a different version is recorded, not a
        reason to stop: the analysed code may then be stale."""
        for component in vendor.app.components:
            name = f"{prefix}:component:{component.package}"
            installed = self._installed_version(phone, component.package)
            if installed is None:
                self._add(name, FAIL, f"{component.package} is not installed")
                continue
            matches = (installed[0] == component.version_name
                       and component.version_code in (None, installed[1]))
            if matches:
                self._add(name, OK, f"{component.version_name} ({installed[1]})")
            else:
                self._add(name, WARN,
                          f"{installed[0]} ({installed[1]}) on the phone; the analysed code is "
                          f"from {component.version_name}",
                          f"pull its analysed modules again and update vendors/{vendor.name}/"
                          "app.toml and the notes")

    def _check_frida(self, phone: Phone, prefix: str) -> None:
        status = self._frida_ctl("status", phone)
        if status.startswith("running ") and not status.endswith(" not"):
            self._add(f"{prefix}:frida", OK, f"frida-server {status.split()[-1]}")
            return
        if self.fix:
            self._frida_ctl("start", phone)
            status = self._frida_ctl("status", phone)
            if status.startswith("running ") and "not" not in status:
                self._add(f"{prefix}:frida", FIXED, f"started frida-server {status.split()[-1]}")
                return
        self._add(f"{prefix}:frida", FAIL, f"frida-server {status}",
                  f"toolbox/frida/bin/frida-server-ctl start {phone.adb_serial} (or --fix)")

    def _frida_ctl(self, action: str, phone: Phone) -> str:
        """Run toolbox/frida/bin/frida-server-ctl; return its last line."""
        script = toolbox_directory() / "frida" / "bin" / "frida-server-ctl"
        result = subprocess.run(
            [str(script), action, phone.adb_serial], capture_output=True, text=True,
            timeout=180, env={**os.environ, "MATTERLENS_ADB": self.adb.executable})
        lines = (result.stdout + result.stderr).strip().splitlines()
        return lines[-1] if lines else "status unknown"

    def _http_toolkit_vpn(self, phone: Phone) -> bool:
        services = self.adb.shell(phone.adb_serial,
                                  f"dumpsys activity services {HTTP_TOOLKIT_APP}")
        tun = self.adb.shell(phone.adb_serial, "ip -br addr show tun0 2>/dev/null || true")
        return "ProxyVpnService" in services and "tun0" in tun

    def _check_interception(self, phone: Phone, prefix: str) -> None:
        if self._http_toolkit_vpn(phone):
            self._add(f"{prefix}:interception", OK, "HTTP Toolkit VPN active")
            return
        detail = "HTTP Toolkit is not intercepting it"
        if self.fix:
            detail = self._intercept_on(phone)
            if self._http_toolkit_vpn(phone):
                self._add(f"{prefix}:interception", FIXED, "intercept on: HTTP Toolkit VPN active")
                return
        self._add(f"{prefix}:interception", FAIL, detail,
                  f"toolbox/http-toolkit/bin/intercept on {phone.adb_serial} (or --fix; first "
                  f'time: HTTP Toolkit\'s "Android Device via ADB", then "{phone.label}")')

    def _intercept_on(self, phone: Phone) -> str:
        command = [str(toolbox_directory() / "http-toolkit" / "bin" / "intercept"), "on",
                   phone.adb_serial, "--reason", "preflight"]
        result = subprocess.run(command, capture_output=True, text=True, timeout=240)
        lines = (result.stdout + result.stderr).strip().splitlines()
        return lines[-1] if lines else "intercept on failed"

    def _check_certificate(self, phone: Phone, prefix: str) -> None:
        """HTTP Toolkit's CA must be a system certificate, or apps reject the
        proxy. A person's first connection in HTTP Toolkit installs it; it may
        not survive a reboot."""
        name = f"{prefix}:certificate"
        if not HTTP_TOOLKIT_CA.is_file():
            self._add(name, NOT_CONFIGURED, f"no HTTP Toolkit CA at {HTTP_TOOLKIT_CA}")
            return
        expected = _certificate_digest(HTTP_TOOLKIT_CA.read_text())
        subject_hash = subprocess.run(["openssl", "x509", "-noout", "-subject_hash_old",
                                       "-in", str(HTTP_TOOLKIT_CA)],
                                      capture_output=True, text=True).stdout.strip()
        for store in ("/apex/com.android.conscrypt/cacerts", "/system/etc/security/cacerts"):
            if store not in self.adb.shell(phone.adb_serial, f"ls -d {store} 2>/dev/null || true"):
                continue                              # no conscrypt APEX before Android 14
            pem = self.adb.shell(phone.adb_serial, f"cat {store}/{subject_hash}.0 2>/dev/null || true")
            if expected and _certificate_digest(pem) == expected:
                self._add(name, OK, f"HTTP Toolkit CA in {store}")
            else:
                self._add(name, FAIL, f"HTTP Toolkit CA missing from {store}",
                          'a person reconnects the phone in HTTP Toolkit ("Android Device via '
                          f'ADB", then "{phone.label}"), which installs it as a system certificate')
            return
        self._add(name, FAIL, "no system certificate store found")

    def _check_http_toolkit_app(self) -> None:
        if _http_toolkit_running():
            self._add("interception:desktop", OK, "HTTP Toolkit is running")
            return
        if self.fix:
            subprocess.run(["open", "-a", "HTTP Toolkit"], capture_output=True)
            deadline = time.monotonic() + 120
            while time.monotonic() < deadline and not _http_toolkit_running():
                time.sleep(3)
            if _http_toolkit_running():
                time.sleep(10)                        # its proxy starts after the window
                self._add("interception:desktop", FIXED, "opened HTTP Toolkit")
                return
        self._add("interception:desktop", FAIL, "HTTP Toolkit is not running",
                  "open HTTP Toolkit (or --fix), then intercept the phones (toolbox/http-toolkit)")

    # -- analysis ----------------------------------------------------------

    def _check_jadx(self, vendor: Vendor) -> None:
        app = vendor.app
        wanted = (app.package, app.version_name, app.version_code)
        served = jadx_app()
        if served == wanted:
            self._add("jadx:project", OK, f"JADX-GUI serves {app.package} {app.version_name}")
            return
        launcher = toolbox_directory() / "jadx" / "bin" / "jadx-mcp-open"
        if self.fix and app.analysis_apk.is_file():
            if served is not None:
                subprocess.run([str(launcher), "--close"], capture_output=True, timeout=60)
                _wait_until(lambda: jadx_app() is None)
            subprocess.run([str(launcher), str(app.analysis_apk)],
                           capture_output=True, text=True, timeout=900)
            served = jadx_app()
            if served == wanted:
                self._add("jadx:project", FIXED, f"opened {app.analysis_apk.name}")
                return
        detail = (f"JADX-GUI serves {served[0]} {served[1]} ({served[2]}), not "
                  f"{app.package} {app.version_name} ({app.version_code})" if served
                  else "JADX-GUI is not serving a project")
        self._add("jadx:project", FAIL, detail,
                  f"toolbox/jadx/bin/jadx-mcp-open {vendor.app.analysis_apk} (or --fix)")

    def _check_decompiled(self, vendor: Vendor) -> None:
        target = decompile.decompiled_directory(vendor)
        if not vendor.app.analysis_apk.is_file():
            return                              # reported by the vendor checks
        if decompile.is_current(vendor):
            self._add("jadx:sources", OK, f"decompiled sources in {target}")
            return
        if self.fix:
            try:
                decompile.decompile(vendor)
                self._add("jadx:sources", FIXED, f"decompiled into {target}")
                return
            except (RuntimeError, subprocess.TimeoutExpired) as error:
                self._add("jadx:sources", FAIL, str(error))
                return
        self._add("jadx:sources", FAIL, f"no current decompiled sources in {target}",
                  "matterlens preflight <vendor> --fix (takes minutes for a large app)")

    # -- host network ------------------------------------------------------

    def _check_lan_ipv6(self) -> None:
        """Whether the host's LAN interface has a routable IPv6 address (a ULA
        or global prefix). Virtual devices run on the host, and some hubs
        reach a Matter device only over such an address: without one the hub
        never connects and the app shows the device offline. Recorded, not a
        reason to stop."""
        interface, addresses = lan_ipv6()
        if addresses:
            self._add("network:lan-ipv6", OK, f"{interface}: {', '.join(addresses)}")
        else:
            self._add("network:lan-ipv6", WARN,
                      f"no ULA or global IPv6 address on {interface or 'the LAN interface'}",
                      "hubs that reach Matter devices only over IPv6 (e.g. Xiaomi's) cannot "
                      "connect to virtual devices; their results will show the device offline")

    # -- report ------------------------------------------------------------

    def report(self) -> dict:
        return {
            "stage": self.stage,
            "vendor": self.vendor_name,
            "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "fix": self.fix,
            "passed": self.passed,
            "results": [asdict(result) for result in self.results],
        }

    def write_report(self, directory: Path) -> Path:
        directory.mkdir(parents=True, exist_ok=True)
        path = directory / "preflight-auto.json"
        path.write_text(json.dumps(self.report(), indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
        return path


def lan_ipv6() -> tuple[str | None, list[str]]:
    """The interface of the default IPv4 route and its routable IPv6 addresses
    (ULA fc00::/7 or global 2000::/3; not link-local)."""
    try:
        route = subprocess.run(["route", "-n", "get", "default"], capture_output=True,
                               text=True, timeout=10).stdout
        match = re.search(r"interface:\s*(\S+)", route)
        interface = match.group(1) if match else None
        if interface is None:
            return None, []
        config = subprocess.run(["ifconfig", interface], capture_output=True, text=True,
                                timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None, []
    addresses = [a for a in re.findall(r"inet6\s+([0-9a-fA-F:]+)", config)
                 if re.match(r"^(f[cd]|[23])[0-9a-f]*:", a.lower())]
    return interface, addresses


def jadx_app() -> tuple[str, str, int] | None:
    """(package, versionName, versionCode) of the APK that JADX-GUI currently
    serves, from its manifest, or None."""
    try:
        with urllib.request.urlopen(f"{JADX_PLUGIN}/manifest", timeout=30) as response:
            body = response.read().decode("utf-8", "replace")
    except (urllib.error.URLError, TimeoutError, OSError):
        return None
    fields = {key: re.search(rf'{key}=\\?"([^"\\]+)\\?"', body)
              for key in ("package", "android:versionName", "android:versionCode")}
    if not all(fields.values()) or not fields["android:versionCode"].group(1).isdigit():
        return None
    return (fields["package"].group(1), fields["android:versionName"].group(1),
            int(fields["android:versionCode"].group(1)))


def _port(phone: Phone) -> str:
    return phone.adb_serial.removeprefix("emulator-")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while chunk := handle.read(1 << 20):
            digest.update(chunk)
    return digest.hexdigest()


def _wait_until(condition, attempts: int = 30) -> None:
    for _ in range(attempts):
        if condition():
            return
        time.sleep(1)


HTTP_TOOLKIT_CA = Path.home() / "Library" / "Preferences" / "httptoolkit" / "ca.pem"


def _http_toolkit_running() -> bool:
    return subprocess.run(["pgrep", "-f", "HTTP Toolkit.app/Contents/MacOS"],
                          capture_output=True).returncode == 0


def _certificate_digest(pem: str) -> str | None:
    """SHA-256 of a PEM certificate's DER form, or None if it is not one."""
    result = subprocess.run(["openssl", "x509", "-outform", "DER"], input=pem.encode(),
                            capture_output=True)
    return hashlib.sha256(result.stdout).hexdigest() if result.returncode == 0 and result.stdout else None
