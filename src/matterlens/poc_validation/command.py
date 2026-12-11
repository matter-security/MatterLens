"""Command handler for PoC Validation."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from matterlens.agent_runtime import RUNTIME_NAMES, get_runtime
from matterlens.android import AdbError
from matterlens.formal_analysis.modeling import ModelingError
from matterlens.poc_validation.validation import (FINDINGS_FILE, ValidationRun, findings_model_run,
                                                   load_findings, model_run_of, prepare,
                                                   validations_directory)
from matterlens.profiling.command import _print, session_values
from matterlens.profiling.orchestrator import (STATE_FILE, TESTBED_STATE_FILE, ProfileState,
                                                RunSettings, new_run_name, now, unfinished_run)
from matterlens.profiling.preflight import Preflight
from matterlens.testbed import TestbedError, load_testbed
from matterlens.tooling import ToolError, agent_tools
from matterlens.vendors import VendorError, load_vendor

STAGE = "validation"


def run_validation(args: argparse.Namespace) -> int:
    """Validate a vendor's model-checking findings on the testbed, one session
    (or a few) per finding."""
    try:
        vendor = load_vendor(args.vendor)
        testbed = load_testbed(Path(args.config), args.vendor)
        validations = validations_directory(vendor.name)
        if args.run:
            run_directory = validations / args.run
        elif not args.new and (previous := unfinished_run(validations)) is not None:
            run_directory = previous
        else:
            run_directory = validations / new_run_name(args.model)
        resuming = (run_directory / STATE_FILE).is_file()
        model_run = model_run_of(run_directory) if resuming else \
            findings_model_run(vendor.name, args.model_run)
    except (VendorError, TestbedError, ModelingError) as error:
        print(error, file=sys.stderr)
        return 2
    skip = [item.strip() for item in (args.skip or "").split(",") if item.strip()]

    if resuming:
        state = ProfileState.load(run_directory)
        if (state.runtime, state.model, state.reasoning_effort) != \
                (args.runtime, args.model, args.reasoning_effort):
            print(f"{run_directory.name} was run with {state.runtime} / {state.model} / "
                  f"effort {state.reasoning_effort}; resume it with the same settings, or "
                  "start a new run with --new.", file=sys.stderr)
            return 2
        if skip:
            print("--skip applies when a run is created; ignored on resume", file=sys.stderr)
        findings = load_findings(run_directory)
    else:
        findings = json.loads((model_run / FINDINGS_FILE).read_text(encoding="utf-8"))
        if findings.get("status") == "in_progress":
            print(f"checking of {model_run.name} has not finished; let `matterlens check` "
                  "complete first", file=sys.stderr)
            return 2
        ids = [item["id"] for item in findings["findings"]]
        unknown = [item for item in skip if item not in ids]
        if unknown:
            print(f"no such finding(s): {', '.join(unknown)}; findings: {', '.join(ids)}",
                  file=sys.stderr)
            return 2
        phases = [item for item in ids if item not in skip]
        if not phases:
            print(f"no findings to validate in {model_run / FINDINGS_FILE}", file=sys.stderr)
            return 2
        state = ProfileState(vendor=vendor.name, runtime=args.runtime, model=args.model,
                             reasoning_effort=args.reasoning_effort, phases=phases, created=now())

    if not (run_directory / TESTBED_STATE_FILE).is_file() and not vendor.testbed_state.is_file():
        print(f"Describe the testbed first: {vendor.testbed_state} "
              "(template: vendors/testbed-state.example.md).", file=sys.stderr)
        return 2
    try:
        values = {**session_values(vendor, testbed), "model_dir": str(model_run),
                  "profile_dir": str(model_run / "profile")}
    except (ToolError, AdbError) as error:
        print(error, file=sys.stderr)
        return 2

    if args.print_prompt:
        print(ValidationRun(run_directory, state, None, values, RunSettings(), findings,
                            terminal=False).preview())
        return 0

    if resuming:
        print(f"resuming {run_directory}", file=sys.stderr)
    else:
        findings = prepare(run_directory, model_run, skip)
        state.save(run_directory)
        print(f"new validation run {run_directory} ({len(state.phases)} findings of "
              f"{model_run})", file=sys.stderr)
    initial = run_directory / TESTBED_STATE_FILE
    if not initial.is_file():
        shutil.copyfile(vendor.testbed_state, initial)

    if not args.skip_preflight:
        preflight = Preflight(args.vendor, Path(args.config), fix=True, stage=STAGE)
        preflight.run()
        _print(preflight)
        preflight.write_report(run_directory)
        if not preflight.passed:
            print("Environment checks failed; fix the items marked FAIL, then rerun.",
                  file=sys.stderr)
            return 1

    try:
        mcp_servers, extra_path = agent_tools("all", STAGE)
    except ToolError as error:
        print(error, file=sys.stderr)
        return 2
    config = None
    if args.runtime_config:
        config = json.loads(Path(args.runtime_config).read_text(encoding="utf-8"))
    traffic = next((server.command for server in mcp_servers
                    if server.name == "http-toolkit" and server.command), ())
    settings = RunSettings(
        mcp_servers=tuple(mcp_servers), extra_path=tuple(extra_path), traffic_command=traffic,
        session_timeout=args.session_timeout, max_sessions=args.max_sessions,
        phase_limits={item: args.sessions_per_finding for item in state.phases},
    )
    run = ValidationRun(run_directory, state, get_runtime(args.runtime, config), values, settings,
                        findings, note=args.note)
    try:
        return run.run()
    except KeyboardInterrupt:
        return 130


def add_parser(commands) -> None:
    validation = commands.add_parser(
        "validation", help="Validate the model-checking findings of a vendor on the testbed "
                           "(PoC validation; resumable).")
    validation.add_argument("vendor", help="Vendor folder under vendors/, e.g. xiaomi.")
    validation.add_argument("--model", required=True, help="Model id as the runtime names it.")
    validation.add_argument("--runtime", default="opencode", choices=RUNTIME_NAMES,
                            help="Agent runtime (default: opencode).")
    validation.add_argument("--reasoning-effort", help="Runtime-specific reasoning level.")
    validation.add_argument("--runtime-config",
                            help="JSON file with a fragment of the runtime's config (providers).")
    validation.add_argument("--config", default="testbed.local.toml",
                            help="Local testbed file (default: testbed.local.toml).")
    validation.add_argument("--model-run", help="Model run whose findings to validate "
                            "(default: the latest with model-checking findings).")
    validation.add_argument("--run", help="Run name under workspace/<vendor>/validations/ to "
                            "resume or create (default: resume the latest unfinished run).")
    validation.add_argument("--new", action="store_true", help="Start a new run.")
    validation.add_argument("--skip", help="Comma-separated finding ids not to validate "
                            "(when the run is created).")
    validation.add_argument("--sessions-per-finding", type=int, default=4,
                            help="Sessions per finding before moving on (default: 4).")
    validation.add_argument("--max-sessions", type=int, default=60,
                            help="Stop after this many sessions in total (default: 60).")
    validation.add_argument("--session-timeout", type=float, default=4 * 3600,
                            help="Wall-clock seconds per session (default: 14400).")
    validation.add_argument("--skip-preflight", action="store_true",
                            help="Do not run the environment checks first.")
    validation.add_argument("--note", help="A message for the next session, e.g. what a person "
                            "fixed on the testbed (told once).")
    validation.add_argument("--print-prompt", action="store_true",
                            help="Print the next session's prompt and exit (runs nothing).")
    validation.set_defaults(handler=run_validation)
