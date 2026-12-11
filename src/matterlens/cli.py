"""Command-line interface for the MatterLens workflow."""

from __future__ import annotations

import argparse
from collections.abc import Sequence

from matterlens.agent_runtime import RUNTIME_NAMES
from matterlens.tooling import STAGES
from matterlens.agent_runtime.command import run_agent, run_login
from matterlens.formal_analysis.command import add_parsers as add_formal_parsers
from matterlens.human.command import add_parsers as add_human_parsers
from matterlens.ui.server import add_parser as add_ui_parser
from matterlens.poc_validation.command import add_parser as add_validation_parser
from matterlens.profiling.command import run_preflight, run_profile
from matterlens.tooling.command import run_doctor, run_setup


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="matterlens",
        description="Analyze security properties of vendor Matter ecosystems.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    profile = commands.add_parser(
        "profile", help="Profile a vendor ecosystem with agent sessions (resumable)."
    )
    profile.add_argument("vendor", help="Vendor folder under vendors/, e.g. xiaomi.")
    profile.add_argument("--model", required=True, help="Model id as the runtime names it.")
    profile.add_argument("--runtime", default="opencode", choices=RUNTIME_NAMES,
                         help="Agent runtime (default: opencode).")
    profile.add_argument("--reasoning-effort", help="Runtime-specific reasoning level.")
    profile.add_argument("--runtime-config",
                         help="JSON file with a fragment of the runtime's config (providers).")
    profile.add_argument("--config", default="testbed.local.toml",
                         help="Local testbed file (default: testbed.local.toml).")
    profile.add_argument("--run", help="Run name under workspace/<vendor>/profiles/ to resume "
                         "or create (default: resume the latest unfinished run).")
    profile.add_argument("--new", action="store_true", help="Start a new run.")
    profile.add_argument("--phases", help="Comma-separated phases for a new run "
                         "(default: static-recon,scenario-explore,boundary-explore,consolidation); "
                         "with --run, a longer list adds phases to that run.")
    profile.add_argument("--max-sessions", type=int, default=60,
                         help="Stop after this many sessions in total (default: 60).")
    profile.add_argument("--session-timeout", type=float, default=4 * 3600,
                         help="Wall-clock seconds per session (default: 14400).")
    profile.add_argument("--skip-preflight", action="store_true",
                         help="Do not run the environment checks first.")
    profile.add_argument("--note", help="A message for the next session, e.g. what a person "
                         "fixed on the testbed (told once).")
    profile.add_argument("--print-prompt", action="store_true",
                         help="Print the first session's prompt and exit (runs nothing).")
    profile.set_defaults(handler=run_profile)

    add_human_parsers(commands)
    add_ui_parser(commands)

    preflight = commands.add_parser(
        "preflight", help="Check the testbed before profiling a vendor."
    )
    preflight.add_argument("vendor", help="Vendor folder under vendors/, e.g. xiaomi.")
    preflight.add_argument("--config", default="testbed.local.toml",
                           help="Local testbed file (default: testbed.local.toml).")
    preflight.add_argument("--fix", action="store_true",
                           help="Repair what can be repaired automatically.")
    preflight.add_argument("--output", help="Directory to write preflight-auto.json to.")
    preflight.set_defaults(handler=run_preflight)

    add_formal_parsers(commands)

    add_validation_parser(commands)

    agent = commands.add_parser(
        "agent", help="Run one prompt with a chosen harness and model."
    )
    agent.add_argument("--runtime", required=True, choices=RUNTIME_NAMES, help="Agent runtime.")
    agent.add_argument("--model", required=True, help="Model id as the runtime names it.")
    agent.add_argument("--prompt-file", required=True, help="File containing the task prompt.")
    agent.add_argument("--workdir", required=True, help="Directory the agent works in.")
    agent.add_argument("--output", required=True, help="Directory for the run record.")
    agent.add_argument("--reasoning-effort", help="Runtime-specific reasoning level.")
    agent.add_argument(
        "--tools",
        help="Comma-separated toolbox tools to give the agent (MCP servers and PATH "
        "entries), or 'all'.",
    )
    agent.add_argument(
        "--stage", choices=STAGES, help="Only allow tools meant for this workflow stage."
    )
    agent.add_argument(
        "--runtime-config",
        help="JSON file with a fragment of the runtime's own config, e.g. provider endpoints.",
    )
    agent.add_argument("--timeout", type=float, help="Wall-clock budget in seconds.")
    agent.set_defaults(handler=run_agent)

    login = commands.add_parser(
        "login", help="Log in to a harness's MatterLens-only configuration (once)."
    )
    login.add_argument("runtime", choices=["claude"], help="Harness to log in to.")
    login.add_argument("--status", action="store_true", help="Only show whether it is logged in.")
    login.set_defaults(handler=run_login)

    setup = commands.add_parser(
        "setup", help="Install the pinned agent harnesses and toolbox tools."
    )
    setup.add_argument("tools", nargs="*", help="Names to install (default: all).")
    setup.add_argument("--force", action="store_true", help="Reinstall even if present.")
    setup.set_defaults(handler=run_setup)

    doctor = commands.add_parser(
        "doctor", help="Check that the agent harnesses and toolbox tools work."
    )
    doctor.add_argument("tools", nargs="*", help="Names to check (default: all).")
    doctor.set_defaults(handler=run_doctor)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return args.handler(args)
