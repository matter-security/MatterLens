"""Tests for the profiling preflight, with a fake adb and a temporary vendor."""

import hashlib
import json
import subprocess
import tempfile
import textwrap
import unittest
from pathlib import Path
from unittest import mock

from matterlens.android import Adb, AdbError
from matterlens.profiling.preflight import FAIL, FIXED, OK, WARN, Preflight


class FakeAdb(Adb):
    """Answers the commands the preflight sends, per serial."""

    def __init__(self, phones: dict[str, dict]) -> None:
        super().__init__("adb")
        self.phones = phones
        self.installed: list[tuple] = []

    def state(self, serial):
        return self.phones[serial].get("state", "device") if serial in self.phones else None

    def shell(self, serial, command, timeout=60):
        phone = self.phones[serial]
        if command.startswith("ip -4 -br addr show wlan0"):
            return f"wlan0 UP {phone['lan']}\n" if phone.get("lan") else ""
        if command.startswith("(printf 'GET /generate_204"):
            return "HTTP/1.1 204 No Content\n" if phone.get("online") else ""
        if command.startswith("dumpsys activity services"):
            return "ServiceRecord{1 tech.httptoolkit.android.v1/.ProxyVpnService}\n" \
                if phone.get("vpn") else ""
        if command.startswith("ip -br addr show tun0"):
            return "tun0 UNKNOWN\n" if phone.get("vpn") else ""
        if command.startswith("ls -d /apex/com.android.conscrypt/cacerts"):
            return "/apex/com.android.conscrypt/cacerts\n"
        if command.startswith("cat /apex/com.android.conscrypt/cacerts/"):
            return phone.get("cert") or ""
        if command == "cmd wifi status":
            return f'Wifi is connected to "{phone["ssid"]}"\n' if phone.get("ssid") else ""
        if command.startswith("dumpsys package"):
            package = command.split()[-1]
            version = phone.get("packages", {}).get(package, phone.get("app"))
            return f"versionCode={version[1]} minSdk=24\n    versionName={version[0]}\n" \
                if version else ""
        raise AssertionError(f"unexpected command: {command}")

    def run(self, serial, *args, timeout=120):
        if args and args[0].startswith("install"):
            self.installed.append((serial, args))
            self.phones[serial]["app"] = ("1.0", 10)
            return "Success\n"
        raise AdbError(f"unexpected: {args}")


class PreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        apk_dir = self.root / "workspace" / "demo"
        apk_dir.mkdir(parents=True)
        (apk_dir / "base.apk").write_bytes(b"apk")
        digest = hashlib.sha256(b"apk").hexdigest()
        vendor = self.root / "vendors" / "demo"
        vendor.mkdir(parents=True)
        (vendor / "demo-notes.md").write_text("roles")
        (apk_dir / "testbed-state.md").write_text("guest is Administrator")
        (vendor / "app.toml").write_text(textwrap.dedent(f"""
            package = "com.demo"
            version_name = "1.0"
            version_code = 10
            local_dir = "workspace/demo"
            install = ["base.apk"]
            analysis_apk = "base.apk"
            [sha256]
            "base.apk" = "{digest}"
            [requirements]
            wifi_name_matches_hub = true
            """))
        self.testbed = self.root / "testbed.toml"
        self.testbed.write_text(textwrap.dedent("""
            [network]
            wifi_ssid = "Lab"
            [phones.owner]
            adb_serial = "emulator-5554"
            avd = "owner-avd"
            [phones.guest]
            adb_serial = "PHONE1"
            """))
        for target in ("matterlens.vendors.repository_root",):
            patch = mock.patch(target, return_value=self.root)
            patch.start()
            self.addCleanup(patch.stop)
        ca = self.root / "ca.pem"
        key = self.root / "ca.key"
        subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt",
                        "ec_paramgen_curve:prime256v1", "-nodes", "-keyout", str(key), "-out",
                        str(ca), "-subj", "/CN=Test CA", "-days", "1"], capture_output=True,
                       check=True)
        self.ca_pem = ca.read_text()
        patch = mock.patch("matterlens.profiling.preflight.HTTP_TOOLKIT_CA", ca)
        patch.start()
        self.addCleanup(patch.stop)
        patch = mock.patch("matterlens.profiling.preflight.load_tools", return_value={})
        patch.start()
        self.addCleanup(patch.stop)

    def healthy(self) -> dict:
        return {"lan": "192.168.3.10/24", "online": True, "ssid": "Lab", "app": ("1.0", 10),
                "frida": True, "vpn": True, "cert": self.ca_pem}

    def run_preflight(self, phones, fix=False, jadx=("com.demo", "1.0", 10), decompiled=True,
                      ipv6=("en0", ["fdbd:1::2"])):
        adb = FakeAdb(phones)
        preflight = Preflight("demo", self.testbed, fix=fix, adb=adb)

        def frida_ctl(action, phone):
            state = phones[phone.adb_serial]
            if action == "start":
                state["frida"] = True
            return "running 17.7.3" if state.get("frida") else "not running"

        def intercept_on(phone):
            phones[phone.adb_serial]["vpn"] = phones[phone.adb_serial].get("can_intercept", False)
            return "intercepted" if phones[phone.adb_serial]["vpn"] else "HTTP Toolkit is not running"

        with mock.patch("matterlens.profiling.preflight.jadx_app", return_value=jadx), \
                mock.patch("matterlens.profiling.preflight.lan_ipv6", return_value=ipv6), \
                mock.patch("matterlens.profiling.decompile.is_current", return_value=decompiled), \
                mock.patch("matterlens.profiling.decompile.decompile") as decompile, \
                mock.patch.object(preflight, "_frida_ctl", side_effect=frida_ctl), \
                mock.patch.object(preflight, "_check_http_toolkit_app"), \
                mock.patch.object(preflight, "_intercept_on", side_effect=intercept_on):
            preflight.run()
        self.decompile_calls = decompile.call_count
        return preflight, {r.check: r for r in preflight.results}, adb

    def test_healthy_testbed_passes(self) -> None:
        preflight, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()})
        self.assertTrue(preflight.passed)
        for name in ("vendor:config", "vendor:file:base.apk", "phone:owner:wifi-name",
                     "phone:guest:app", "jadx:project"):
            self.assertEqual(results[name].status, OK, name)
        self.assertEqual(results["phone:owner:frida"].status, OK)
        self.assertEqual(results["phone:owner:interception"].status, OK)

    def test_no_routable_ipv6_is_recorded_but_does_not_stop_the_run(self) -> None:
        preflight, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()}, ipv6=("en0", []))
        self.assertEqual(results["network:lan-ipv6"].status, WARN)
        self.assertTrue(preflight.passed)
        self.assertIn("network:lan-ipv6", json.dumps(preflight.report()))

    def test_vendor_can_use_one_phone_for_both_roles(self) -> None:
        with self.testbed.open("a") as f:
            f.write('[vendors.demo.phones.owner]\nadb_serial = "PHONE1"\n')
        preflight, results, _ = self.run_preflight({"PHONE1": self.healthy()})
        self.assertTrue(preflight.passed)
        self.assertEqual(results["phone:owner+guest:app"].status, OK)
        self.assertNotIn("phone:owner:adb", results)

    def test_decompiled_sources_are_made_on_fix(self) -> None:
        phones = {"emulator-5554": self.healthy(), "PHONE1": self.healthy()}
        _, results, _ = self.run_preflight(phones, decompiled=False)
        self.assertEqual(results["jadx:sources"].status, FAIL)
        self.assertEqual(self.decompile_calls, 0)
        _, results, _ = self.run_preflight(phones, fix=True, decompiled=False)
        self.assertEqual(results["jadx:sources"].status, FIXED)
        self.assertEqual(self.decompile_calls, 1)

    def test_problems_fail_with_hints(self) -> None:
        guest = dict(self.healthy(), ssid="Other", app=("0.9", 9), frida=False, vpn=False)
        preflight, results, _ = self.run_preflight(
            {"emulator-5554": {"state": "offline"}, "PHONE1": guest}, jadx=("com.other", "1.0", 10))
        self.assertFalse(preflight.passed)
        self.assertIn("avd.sh start owner-avd 5554 Lab", results["phone:owner:adb"].hint)
        self.assertNotIn("phone:owner:network", results)            # skipped when offline
        self.assertEqual(results["phone:guest:wifi-name"].status, FAIL)
        self.assertIn('"Other"', results["phone:guest:wifi-name"].detail)
        self.assertEqual(results["phone:guest:app"].status, FAIL)
        self.assertEqual(results["phone:guest:frida"].status, FAIL)
        self.assertIn("frida-server-ctl start PHONE1", results["phone:guest:frida"].hint)
        self.assertIn("serves com.other", results["jadx:project"].detail)
        self.assertEqual(results["phone:guest:interception"].status, FAIL)
        self.assertIn('"PHONE1"', results["phone:guest:interception"].hint)

    def test_fix_reconnects_interception_and_checks_the_certificate(self) -> None:
        owner = dict(self.healthy(), vpn=False, can_intercept=True)
        guest = dict(self.healthy(), cert="")
        _, results, _ = self.run_preflight({"emulator-5554": owner, "PHONE1": guest}, fix=True)
        self.assertEqual(results["phone:owner:interception"].status, FIXED)
        self.assertEqual(results["phone:owner:certificate"].status, OK)
        self.assertEqual(results["phone:guest:certificate"].status, FAIL)
        self.assertIn("Android Device via ADB", results["phone:guest:certificate"].hint)

    def test_vpn_without_traffic_points_at_http_toolkit(self) -> None:
        owner = dict(self.healthy(), online=False)
        _, results, _ = self.run_preflight({"emulator-5554": owner, "PHONE1": self.healthy()})
        self.assertEqual(results["phone:owner:network"].status, FAIL)
        self.assertIn("HTTP Toolkit's VPN is up", results["phone:owner:network"].hint)

    def test_fix_installs_on_emulator_only(self) -> None:
        owner = dict(self.healthy(), app=None, frida=False)
        guest = dict(self.healthy(), app=None)
        preflight, results, adb = self.run_preflight(
            {"emulator-5554": owner, "PHONE1": guest}, fix=True)
        self.assertEqual(results["phone:owner:frida"].status, FIXED)
        self.assertEqual(results["phone:owner:app"].status, FIXED)
        self.assertEqual(results["phone:guest:app"].status, FAIL)
        self.assertEqual([serial for serial, _ in adb.installed], ["emulator-5554"])

    def test_missing_vendor_documents_and_bad_checksum(self) -> None:
        (self.root / "vendors" / "demo" / "demo-notes.md").unlink()
        (self.root / "workspace" / "demo" / "base.apk").write_bytes(b"changed")
        (self.root / "workspace" / "demo" / "testbed-state.md").unlink()
        _, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()})
        self.assertEqual(results["vendor:demo-notes.md"].status, FAIL)
        self.assertEqual(results["vendor:testbed-state"].status, FAIL)
        self.assertEqual(results["vendor:file:base.apk"].status, FAIL)

    def test_jadx_serving_another_version_of_the_app_fails(self) -> None:
        preflight, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()},
            jadx=("com.demo", "0.9", 9))
        self.assertFalse(preflight.passed)
        self.assertIn("serves com.demo 0.9 (9), not com.demo 1.0 (10)",
                      results["jadx:project"].detail)

    def test_files_without_a_checksum_are_recorded(self) -> None:
        apk_dir = self.root / "workspace" / "demo"
        (apk_dir / "merged.apk").write_bytes(b"merged")
        (apk_dir / "module.apk").write_bytes(b"module")
        app = self.root / "vendors" / "demo" / "app.toml"
        app.write_text(app.read_text()
                       .replace('analysis_apk = "base.apk"', 'analysis_apk = "merged.apk"')
                       .replace("[requirements]", '"module.apk" = "0000"\n[requirements]'))
        preflight, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()})
        self.assertEqual(results["vendor:file:merged.apk"].status, WARN)
        self.assertIn("app.toml", results["vendor:file:merged.apk"].hint)
        self.assertEqual(results["vendor:file:module.apk"].status, FAIL)   # recorded: checked
        self.assertFalse(preflight.passed)

    def test_component_versions_are_compared_with_the_phone(self) -> None:
        app = self.root / "vendors" / "demo" / "app.toml"
        app.write_text(app.read_text() + textwrap.dedent("""
            [[components]]
            package = "com.google.android.gms"
            version_name = "26.45.31"
            """))
        owner = dict(self.healthy(), packages={"com.google.android.gms": ("26.45.31", 264531029)})
        guest = dict(self.healthy(), packages={"com.google.android.gms": ("26.47.12", 264712029)})
        preflight, results, _ = self.run_preflight({"emulator-5554": owner, "PHONE1": guest})
        self.assertEqual(results["phone:owner:component:com.google.android.gms"].status, OK)
        result = results["phone:guest:component:com.google.android.gms"]
        self.assertEqual(result.status, WARN)
        self.assertIn("26.47.12", result.detail)
        self.assertTrue(preflight.passed)

    def test_testbed_without_wifi_name_fails_for_vendors_that_need_it(self) -> None:
        self.testbed.write_text(self.testbed.read_text().replace('wifi_ssid = "Lab"', ""))
        _, results, _ = self.run_preflight(
            {"emulator-5554": self.healthy(), "PHONE1": self.healthy()})
        self.assertEqual(results["phone:owner:wifi-name"].status, FAIL)
        self.assertIn("wifi_ssid", results["phone:owner:wifi-name"].hint)


if __name__ == "__main__":
    unittest.main()
