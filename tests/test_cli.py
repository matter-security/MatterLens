"""Tests for the MatterLens command-line interface."""

import unittest

from matterlens.cli import build_parser


class CliTests(unittest.TestCase):
    def setUp(self) -> None:
        self.parser = build_parser()

    def test_all_workflow_commands_are_available(self) -> None:
        cases = {
            "profile": [
                "profile",
                "xiaomi",
                "--config",
                "testbed.local.toml",
                "--runtime",
                "codex",
                "--model",
                "provider/model",
            ],
            "model": ["model", "xiaomi", "--runtime", "claude", "--model", "claude-opus-5-5"],
            "check": ["check", "xiaomi", "--once"],
            "preflight": ["preflight", "xiaomi", "--fix"],
            "setup": ["setup"],
            "agent": [
                "agent",
                "--runtime",
                "opencode",
                "--model",
                "provider/model",
                "--prompt-file",
                "prompt.md",
                "--workdir",
                "work",
                "--output",
                "runs/example",
            ],
            "validation": ["validation", "xiaomi", "--runtime", "claude", "--model",
                           "claude-opus-5-5"],
        }

        for command, argv in cases.items():
            with self.subTest(command=command):
                args = self.parser.parse_args(argv)
                self.assertEqual(args.command, command)
                self.assertTrue(callable(args.handler))

    def test_profile_selects_requested_runtime(self) -> None:
        args = self.parser.parse_args(
            [
                "profile",
                "xiaomi",
                "--config",
                "testbed.local.toml",
                "--runtime",
                "codex",
                "--model",
                "provider/model",
            ]
        )
        self.assertEqual(args.runtime, "codex")
        self.assertEqual(self.parser.parse_args(["profile", "xiaomi", "--model", "m"]).runtime,
                         "opencode")


if __name__ == "__main__":
    unittest.main()
