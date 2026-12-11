"""Command handlers for Model Construction and Checking."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from matterlens.agent_runtime import RUNTIME_NAMES, get_runtime
from matterlens.formal_analysis import modeling
from matterlens.formal_analysis.modeling import (MODEL_PHASE_LIMITS, MODEL_PHASES, MODEL_TOOLS,
                                                  ModelingError, finished_profile, models_directory,
                                                  module_name, prepare, session_values,
                                                  write_library_diff)
from matterlens.profiling.orchestrator import (STATE_FILE, ProfileRun, ProfileState, RunSettings,
                                                check_phases, new_run_name, now, unfinished_run)
from matterlens.tooling import ToolError, agent_tools
from matterlens.vendors import VendorError, load_vendor


def run_model(args: argparse.Namespace) -> int:
    """Model one vendor from a profile: the agent sessions of each phase."""
    try:
        phases = check_phases(args.phases.split(",") if args.phases else list(MODEL_PHASES),
                              MODEL_PHASES)
        models = models_directory(args.vendor)
        if args.run:
            run_directory = models / args.run
        elif not args.new and (previous := unfinished_run(models)) is not None:
            run_directory = previous
        else:
            run_directory = models / new_run_name(args.model)
        resuming = (run_directory / STATE_FILE).is_file()
        profile = None if resuming else finished_profile(args.vendor, args.profile)
    except (ValueError, ModelingError) as error:
        print(error, file=sys.stderr)
        return 2

    values = session_values(args.vendor, run_directory)
    state = ProfileState(vendor=args.vendor, runtime=args.runtime, model=args.model,
                         reasoning_effort=args.reasoning_effort, phases=phases, created=now())
    if args.print_prompt:
        print(ProfileRun(run_directory, state, None, values, RunSettings(),
                         skill_directory=modeling.skill_directory()).preview())
        return 0

    if resuming:
        state = ProfileState.load(run_directory)
        if (state.runtime, state.model, state.reasoning_effort) != \
                (args.runtime, args.model, args.reasoning_effort):
            print(f"{run_directory.name} was run with {state.runtime} / {state.model} / "
                  f"effort {state.reasoning_effort}; resume it with the same settings, or "
                  "start a new run with --new.", file=sys.stderr)
            return 2
        print(f"resuming {run_directory}", file=sys.stderr)
    else:
        try:
            notes = load_vendor(args.vendor).notes
        except VendorError:
            notes = None
        prepare(run_directory, profile, notes)
        state.save(run_directory)
        print(f"new model run {run_directory} (profile {profile})", file=sys.stderr)

    try:
        mcp_servers, extra_path = agent_tools(MODEL_TOOLS, "model")
    except ToolError as error:
        print(error, file=sys.stderr)
        return 2
    config = None
    if args.runtime_config:
        config = json.loads(Path(args.runtime_config).read_text(encoding="utf-8"))
    settings = RunSettings(mcp_servers=tuple(mcp_servers), extra_path=tuple(extra_path),
                           session_timeout=args.session_timeout, max_sessions=args.max_sessions,
                           phase_limits=dict(MODEL_PHASE_LIMITS))
    run = ProfileRun(run_directory, state, get_runtime(args.runtime, config), values, settings,
                     skill_directory=modeling.skill_directory(), note=args.note)
    try:
        return run.run()
    except KeyboardInterrupt:
        return 130
    finally:
        if write_library_diff(run_directory):
            print(f"the agent changed its library copies: {run_directory / modeling.LIBRARY_DIFF}",
                  file=sys.stderr)


def model_run_for_check(vendor: str, name: str | None) -> Path:
    models = models_directory(vendor)
    if name:
        path = Path(name) if Path(name).is_absolute() else models / name
        if not path.is_dir():
            raise ModelingError(f"no model run {path}")
        return path
    module = module_name(vendor)
    runs = sorted((p for p in models.iterdir() if (p / f"{module}.tla").is_file()), reverse=True) \
        if models.is_dir() else []
    finished = [run for run in runs if (run / STATE_FILE).is_file()
                and ProfileState.load(run).phase is None]
    if finished or runs:
        return (finished or runs)[0]
    raise ModelingError(f"no model run with {module}.tla under {models}")


def run_check(args: argparse.Namespace) -> int:
    """Check a vendor model: the check matrix, then one agent repair per round
    until every property holds (``--once``: the check matrix only)."""
    from matterlens.formal_analysis.checking import FINDINGS, ModelChecking
    if not args.once and not args.model:
        print("give --model for the agent repairs, or --once to check without them",
              file=sys.stderr)
        return 2
    try:
        run_directory = model_run_for_check(args.vendor, args.run)
        module = run_directory / f"{module_name(args.vendor)}.tla"
        if not module.is_file() or not module.with_suffix(".cfg").is_file():
            raise ModelingError(f"{module} or its .cfg is missing")
        runtime, mcp_servers, extra_path = None, [], []
        if not args.once:
            mcp_servers, extra_path = agent_tools(MODEL_TOOLS, "check")
            runtime = get_runtime(args.runtime, None)
    except (ModelingError, ToolError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"checking {run_directory}", file=sys.stderr)
    checking = ModelChecking(args.vendor, run_directory, runtime, args.model,
                             reasoning_effort=args.reasoning_effort, mcp_servers=mcp_servers,
                             extra_path=extra_path, session_timeout=args.session_timeout,
                             check_timeout=args.timeout, jobs=args.jobs,
                             max_rounds=args.max_rounds)
    try:
        code = checking.run(once=args.once)
    except KeyboardInterrupt:
        return 130
    except (ToolError, OSError) as error:
        print(error, file=sys.stderr)
        return 2
    print(f"findings: {run_directory / (FINDINGS + '.md')}", file=sys.stderr)
    return code


def add_parsers(commands) -> None:
    model = commands.add_parser("model", help="Construct a formal model from a behavior profile.")
    model.add_argument("vendor", help="Vendor folder under vendors/, e.g. xiaomi.")
    model.add_argument("--model", required=True, help="Model id as the runtime names it.")
    model.add_argument("--runtime", default="opencode", choices=RUNTIME_NAMES,
                       help="Agent runtime (default: opencode).")
    model.add_argument("--reasoning-effort", help="Runtime-specific reasoning level.")
    model.add_argument("--runtime-config", help="JSON fragment of the harness's configuration.")
    model.add_argument("--profile", help="Profile run under workspace/<vendor>/profiles/ "
                                         "(default: the latest finished one).")
    model.add_argument("--run", help="Model run name under workspace/<vendor>/models/ to resume "
                                     "or create (default: resume the latest unfinished run).")
    model.add_argument("--new", action="store_true", help="Start a new run.")
    model.add_argument("--phases", help="Comma-separated phases for a new run "
                                        "(default: fact-mapping,model-construction).")
    model.add_argument("--max-sessions", type=int, default=20,
                       help="Stop after this many sessions in total (default: 20).")
    model.add_argument("--session-timeout", type=float, default=2 * 3600,
                       help="Wall-clock seconds per session (default: 7200).")
    model.add_argument("--note", help="A message for the next session (told once).")
    model.add_argument("--print-prompt", action="store_true",
                       help="Print the next session's prompt and exit (runs nothing).")
    model.set_defaults(handler=run_model)

    check = commands.add_parser("check", help="Check a vendor model with TLC, repairing one "
                                              "root cause per round with an agent.")
    check.add_argument("vendor", help="Vendor folder under vendors/, e.g. xiaomi.")
    check.add_argument("--model", help="Model id as the runtime names it (for the repairs).")
    check.add_argument("--runtime", default="opencode", choices=RUNTIME_NAMES,
                       help="Agent runtime (default: opencode).")
    check.add_argument("--reasoning-effort", help="Runtime-specific reasoning level.")
    check.add_argument("--once", action="store_true",
                       help="Only run the check matrix on the model, without repairs (no agent).")
    check.add_argument("--run", help="Model run under workspace/<vendor>/models/ "
                                     "(default: the latest finished one).")
    check.add_argument("--max-rounds", type=int, default=10,
                       help="Repair rounds before stopping (default: 10).")
    check.add_argument("--session-timeout", type=float, default=3600,
                       help="Wall-clock seconds per agent session (default: 3600).")
    check.add_argument("--timeout", type=float, default=600,
                       help="Seconds per TLC run (default: 600).")
    check.add_argument("--jobs", type=int, help="TLC runs at a time (default: half the cores).")
    check.set_defaults(handler=run_check)
