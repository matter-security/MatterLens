"""Tests for toolbox recipes, setup and doctor, against a temporary toolbox."""

import contextlib
import hashlib
import io
import json
import os
import tempfile
import textwrap
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from matterlens.tooling import (
    TOOLBOX_DIR_ENV,
    TOOLS_DIR_ENV,
    ToolError,
    agent_tools,
    load_tools,
    select,
)
from matterlens.tooling.check import check
from matterlens.tooling.install import install, is_current


class ToolingTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        root = Path(self._tmp.name)
        self.toolbox = root / "toolbox"
        self.tools_dir = root / "tools"
        self.toolbox.mkdir()
        patch = mock.patch.dict(os.environ, {TOOLBOX_DIR_ENV: str(self.toolbox),
                                             TOOLS_DIR_ENV: str(self.tools_dir)})
        patch.start()
        self.addCleanup(patch.stop)

        # A zip "release" with an executable script, served from a file:// URL.
        archive = root / "release.zip"
        with zipfile.ZipFile(archive, "w") as zf:
            info = zipfile.ZipInfo("bin/demo")
            info.external_attr = 0o755 << 16
            zf.writestr(info, "#!/bin/sh\necho demo 2.0\n")
        self.archive_url = archive.as_uri()
        self.archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()

    def recipe(self, name: str, text: str) -> None:
        folder = self.toolbox / name
        folder.mkdir()
        (folder / "tool.toml").write_text(textwrap.dedent(text), encoding="utf-8")

    def demo_recipe(self, sha: str | None = None) -> None:
        self.recipe("demo", f"""
            kind = "download"
            version = "2.0"
            agent_path = ["{{dir}}/bin"]

            [[install.artifacts]]
            url = "{self.archive_url}"
            sha256 = "{sha or self.archive_sha}"
            unpack = true

            [paths]
            executable = "{{dir}}/bin/demo"

            [check]
            command = ["{{executable}}"]
            expect = '^demo 2\\.0$'

            [mcp]
            command = ["{{executable}}", "serve"]
            """)

    def test_download_install_check_and_agent_access(self) -> None:
        self.demo_recipe()
        tools = load_tools()
        tool = tools["demo"]
        self.assertFalse(check(tool).ok)

        install(tool, log=lambda _: None)
        self.assertTrue(is_current(tool))
        self.assertEqual(Path(tool.path("executable")),
                         self.tools_dir / "demo" / "2.0" / "bin" / "demo")
        self.assertEqual(check(tool).detail, "demo 2.0")

        servers, path = agent_tools("demo")
        self.assertEqual(servers[0].command, (tool.path("executable"), "serve"))
        self.assertEqual(path, [self.tools_dir / "demo" / "2.0" / "bin"])

    def test_checksum_mismatch_leaves_nothing_installed(self) -> None:
        self.demo_recipe(sha="0" * 64)
        tool = load_tools()["demo"]
        with self.assertRaisesRegex(ToolError, "sha256 mismatch"):
            install(tool, log=lambda _: None)
        self.assertFalse(tool.installed)
        self.assertFalse((self.tools_dir / "demo" / "2.0").exists())

    def test_changed_recipe_is_no_longer_current(self) -> None:
        self.demo_recipe()
        install(load_tools()["demo"], log=lambda _: None)
        text = (self.toolbox / "demo" / "tool.toml").read_text()
        (self.toolbox / "demo" / "tool.toml").write_text(text.replace("unpack = true",
                                                                      "unpack = true\n# x"))
        self.assertTrue(is_current(load_tools()["demo"]))     # comments do not matter
        (self.toolbox / "demo" / "tool.toml").write_text(
            text.replace(self.archive_url, self.archive_url + "?v=2"))
        self.assertFalse(is_current(load_tools()["demo"]))

    def test_local_tool_needs_its_path_from_the_local_file(self) -> None:
        self.recipe("spec", """
            kind = "local"
            local = ["source"]
            [check]
            command = ["test", "-d", "{source}"]
            [mcp]
            command = ["run", "{source}"]
            """)
        result = check(load_tools()["spec"])
        self.assertFalse(result.ok)
        self.assertIn("toolbox.local.toml", result.detail)

        with mock.patch("matterlens.tooling.repository_root",
                        return_value=Path(self._tmp.name)):
            (Path(self._tmp.name) / "toolbox.local.toml").write_text(
                f'[spec.paths]\nsource = "{self._tmp.name}"\n')
            tool = load_tools()["spec"]
            self.assertTrue(check(tool).ok)
            self.assertEqual(tool.mcp_server().command, ("run", self._tmp.name))

    def test_requirements_come_first_and_unknown_names_fail(self) -> None:
        self.demo_recipe()
        self.recipe("uses-demo", """
            kind = "system"
            requires = ["demo"]
            [check]
            command = ["true"]
            """)
        tools = load_tools()
        self.assertEqual([t.name for t in select(tools, ["uses-demo"])], ["demo", "uses-demo"])
        with self.assertRaisesRegex(ToolError, "unknown tool"):
            select(tools, ["nope"])

    def test_stage_restriction(self) -> None:
        self.recipe("poc-only", """
            kind = "system"
            stages = ["validation"]
            [check]
            command = ["true"]
            [mcp]
            command = ["poc"]
            """)
        self.recipe("anywhere", """
            kind = "system"
            [check]
            command = ["true"]
            [mcp]
            command = ["any"]
            """)
        names = lambda servers: sorted(server.name for server in servers)
        self.assertEqual(names(agent_tools("all")[0]), ["anywhere", "poc-only"])
        self.assertEqual(names(agent_tools("all", "profile")[0]), ["anywhere"])
        self.assertEqual(names(agent_tools("all", "validation")[0]), ["anywhere", "poc-only"])
        with self.assertRaisesRegex(ToolError, "not available in the profile stage: poc-only"):
            agent_tools("anywhere,poc-only", "profile")

    def test_invalid_recipes_are_rejected(self) -> None:
        self.recipe("bad", """
            kind = "download"
            [check]
            command = ["true"]
            """)
        with self.assertRaisesRegex(ToolError, "must pin a version"):
            load_tools()

    def test_doctor_reports_each_tool(self) -> None:
        self.demo_recipe()
        from matterlens.cli import main
        output = io.StringIO()
        with contextlib.redirect_stdout(output), \
                mock.patch("matterlens.tooling.command.load_harnesses", return_value={}):
            code = main(["doctor"])
        self.assertEqual(code, 1)
        self.assertIn("FAIL demo", output.getvalue())
        self.assertIn("not installed", output.getvalue())


if __name__ == "__main__":
    unittest.main()
