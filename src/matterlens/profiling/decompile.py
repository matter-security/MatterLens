"""Decompiled copies of a vendor's analysis APK, made once and shared by runs.

``<APK directory>/decompiled/`` holds

    jadx/sources/   Java from the jadx CLI (``--show-bad-code``), for rg/grep
    jadx/resources/ decoded resources and AndroidManifest.xml
    smali/          smali from APKEditor, for code jadx cannot decompile
    source.json     which APK (sha256) and which tool versions made them

so that agents search code on disk instead of through the JADX MCP server,
which times out on searches across large apps.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from matterlens.tooling import load_tools
from matterlens.vendors import Vendor

MARKER = "source.json"


def decompiled_directory(vendor: Vendor) -> Path:
    return vendor.app.analysis_apk.parent / "decompiled"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def expected_source(vendor: Vendor) -> dict[str, str]:
    tools = load_tools()
    return {"apk": vendor.app.analysis_apk.name, "sha256": _sha256(vendor.app.analysis_apk),
            "jadx": tools["jadx"].version or "", "apkeditor": tools["apkeditor"].version or ""}


def is_current(vendor: Vendor) -> bool:
    marker = decompiled_directory(vendor) / MARKER
    try:
        return json.loads(marker.read_text(encoding="utf-8")) == expected_source(vendor)
    except (FileNotFoundError, json.JSONDecodeError):
        return False


def decompile(vendor: Vendor, threads: int = 6) -> None:
    """(Re)create the decompiled copies; takes minutes for a large app."""
    tools = load_tools()
    target = decompiled_directory(vendor)
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir(parents=True)
    apk = str(vendor.app.analysis_apk)
    # jadx exits non-zero when some methods fail to decompile; that is normal.
    subprocess.run([tools["jadx"].path("executable"), "-d", str(target / "jadx"), "--show-bad-code",
                    "-j", str(threads), "--log-level", "error", apk],
                   capture_output=True, timeout=3 * 3600)
    subprocess.run([tools["apkeditor"].path("executable"), "d", "-i", apk, "-o",
                    str(target / "smali")], capture_output=True, timeout=3 * 3600)
    if not (target / "jadx" / "sources").is_dir():
        raise RuntimeError(f"jadx produced no sources in {target / 'jadx'}")
    (target / MARKER).write_text(json.dumps(expected_source(vendor), indent=2) + "\n",
                                 encoding="utf-8")
