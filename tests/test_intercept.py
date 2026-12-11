"""Tests for toolbox/http-toolkit/bin/intercept (no phone needed)."""

import base64
import json
import unittest
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_loader
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "toolbox/http-toolkit/bin/intercept"


def load_intercept():
    loader = SourceFileLoader("intercept", str(SCRIPT))
    module = module_from_spec(spec_from_loader("intercept", loader))
    loader.exec_module(module)
    return module


class InterceptTests(unittest.TestCase):
    def test_activate_url_carries_what_http_toolkit_sends(self) -> None:
        intercept = load_intercept()
        url = intercept.activate_url({"httpProxyPort": 8001, "certFingerprint": "OV4m+/=",
                                      "externalNetworkAddresses": ["192.168.3.55"]})
        prefix = "https://android.httptoolkit.tech/connect/?data="
        self.assertTrue(url.startswith(prefix))
        data = url[len(prefix):].replace("-", "+", 1).replace("_", "/", 1)
        params = json.loads(base64.b64decode(data))
        self.assertEqual(params, {"addresses": ["10.0.2.2", "10.0.3.2", "192.168.3.55"],
                                  "port": 8001, "localTunnelPort": 8001, "enableSocks": False,
                                  "certFingerprint": "OV4m+/="})

    def test_switches_are_logged_when_asked(self) -> None:
        import os
        import tempfile
        intercept = load_intercept()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "interception.jsonl"
            os.environ[intercept.LOG_ENV] = str(path)
            try:
                intercept.log("SERIAL", "off", "ok", "device pages")
            finally:
                del os.environ[intercept.LOG_ENV]
            entry = json.loads(path.read_text())
            self.assertEqual((entry["phone"], entry["action"], entry["reason"]),
                             ("SERIAL", "off", "device pages"))


if __name__ == "__main__":
    unittest.main()
