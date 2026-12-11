"""Command handlers for Ecosystem Behavior Profiling."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from matterlens.agent_runtime import get_runtime
from matterlens.android import Adb, AdbError
from matterlens.profiling.orchestrator import (
    STATE_FILE,
    TESTBED_STATE_FILE,
    ProfileRun,
    ProfileState,
    RunSettings,
    check_phases,
    new_run_name,
    now,
    unfinished_run,
)
from matterlens.profiling.preflight import FAIL, FIXED, NOT_CONFIGURED, OK, WARN, Preflight
from matterlens.profiling.skill import PHASES
from matterlens.testbed import Phone, Testbed, TestbedError, load_testbed
from matterlens.tooling import ToolError, agent_tools, load_tools, repository_root
from matterlens.vendors import Vendor, VendorError, load_vendor

_MARKS = {OK: "ok  ", FIXED: "fix ", FAIL: "FAIL", NOT_CONFIGURED: "n/a ", WARN: "warn"}


def run_preflight(args: argparse.Namespace) -> int:
    """Run the automated environment checks for profiling one vendor."""
    preflight = Preflight(args.vendor, Path(args.config), fix=args.fix)
    preflight.run()
    _print(preflight)
    if args.output:
        print(f"report: {preflight.write_report(Path(args.output))}", file=sys.stderr)
    return 0 if preflight.passed else 1


def run_profile(args: argparse.Namespace) -> int:
    """Profile one vendor: preflight, then the agent sessions of each phase."""
    try:
        vendor = load_vendor(args.vendor)
        testbed = load_testbed(Path(args.config), args.vendor)
        phases = check_phases(args.phases.split(",") if args.phases else list(PHASES))
    except (VendorError, TestbedError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2

    if args.print_prompt:
        try:
            values = session_values(vendor, testbed)
        except (ToolError, AdbError) as error:
            print(error, file=sys.stderr)
            return 2
        state = ProfileState(vendor=vendor.name, runtime=args.runtime, model=args.model,
                             reasoning_effort=args.reasoning_effort, phases=phases, created=now())
        preview_directory = repository_root() / "workspace" / vendor.name / "profiles" / "<run>"
        print(ProfileRun(preview_directory, state, None, values, RunSettings()).preview())
        return 0

    profiles = repository_root() / "workspace" / vendor.name / "profiles"
    if args.run:
        run_directory = profiles / args.run
    elif not args.new and (previous := unfinished_run(profiles)) is not None:
        run_directory = previous
    else:
        run_directory = profiles / new_run_name(args.model)

    if not (run_directory / TESTBED_STATE_FILE).is_file() and not vendor.testbed_state.is_file():
        print(f"Describe the testbed first: {vendor.testbed_state} "
              "(template: vendors/testbed-state.example.md).", file=sys.stderr)
        return 2

    if (run_directory / STATE_FILE).is_file():
        state = ProfileState.load(run_directory)
        if (state.runtime, state.model, state.reasoning_effort) != \
                (args.runtime, args.model, args.reasoning_effort):
            print(f"{run_directory.name} was run with {state.runtime} / {state.model} / "
                  f"effort {state.reasoning_effort}; resume it with the same settings, or "
                  "start a new run with --new.", file=sys.stderr)
            return 2
        if args.phases and phases != state.phases:
            try:
                added = add_phases(state, phases)
            except ValueError as error:
                print(f"{run_directory.name}: {error}", file=sys.stderr)
                return 2
            print(f"adding the phases {','.join(added)}", file=sys.stderr)
            state.save(run_directory)
        print(f"resuming {run_directory}", file=sys.stderr)
    else:
        run_directory.mkdir(parents=True, exist_ok=True)
        state = ProfileState(vendor=vendor.name, runtime=args.runtime, model=args.model,
                             reasoning_effort=args.reasoning_effort, phases=phases, created=now())
        state.save(run_directory)
        print(f"new profile run {run_directory}", file=sys.stderr)

    initial = run_directory / TESTBED_STATE_FILE
    if not initial.is_file():
        shutil.copyfile(vendor.testbed_state, initial)

    if not args.skip_preflight:
        preflight = Preflight(args.vendor, Path(args.config), fix=True)
        preflight.run()
        _print(preflight)
        preflight.write_report(run_directory)
        if not preflight.passed:
            print("Environment checks failed; fix the items marked FAIL, then rerun.",
                  file=sys.stderr)
            return 1

    try:
        mcp_servers, extra_path = agent_tools("all", "profile")
        values = session_values(vendor, testbed)
    except (ToolError, AdbError) as error:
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
    )
    run = ProfileRun(run_directory, state, get_runtime(args.runtime, config), values, settings,
                     note=args.note)
    try:
        return run.run()
    except KeyboardInterrupt:
        return 130


def add_phases(state: ProfileState, phases: list[str]) -> list[str]:
    """Extend a run's phases with the ones after its own (e.g. scenario-explore
    after a static-recon-only run); returns the added phases."""
    if phases[:len(state.phases)] != state.phases or len(phases) <= len(state.phases):
        raise ValueError(f"the run has the phases {','.join(state.phases)}; --phases may only "
                         "add phases after them")
    added = phases[len(state.phases):]
    state.phases = list(phases)
    return added


def session_values(vendor: Vendor, testbed: Testbed, adb: Adb | None = None) -> dict[str, str]:
    """Placeholder values of the profiling skill that come from the testbed
    and the vendor configuration."""
    adb = adb or Adb.locate()
    values = {
        "vendor": vendor.name,
        "app_package": vendor.app.package,
        "app_version": vendor.app.version_name,
        "notes_path": str(vendor.notes),
        "analysis_apk": str(vendor.app.analysis_apk),
        "apk_dir": str(vendor.app.local_dir),
        "frida_version": load_tools()["frida"].version or "",
        "repo": str(repository_root()),
    }
    for role, phone in testbed.phones.items():
        values[f"{role}_description"] = (f"an Android emulator (AVD `{phone.avd}`)" if phone.is_emulator
                                         else f"a physical phone ({phone.physical or 'model unknown'})")
        values[f"{role}_serial"] = phone.adb_serial
        values[f"{role}_mobile"] = phone.avd or phone.adb_serial
        values[f"{role}_model"] = _model(adb, phone)
    values["accounts"] = (
        "Owner and guest are the same phone, signed in to both accounts: act as one role at a "
        "time and switch the account in the app as the testbed state describes. Its storage and "
        "traffic hold both accounts' data; tell them apart before drawing a conclusion."
        if testbed.shared_phone else
        "The owner account is signed in on the owner phone, the guest account on the guest phone.")
    return values


def _model(adb: Adb, phone: Phone) -> str:
    try:
        model = adb.shell(phone.adb_serial, "getprop ro.product.model", timeout=15).strip()
        device = adb.shell(phone.adb_serial, "getprop ro.product.device", timeout=15).strip()
    except AdbError:
        return f"`{phone.physical or phone.avd or phone.adb_serial}`"
    return f"`{model}` (device name `{device}`)" if device and device != model else f"`{model}`"


def _print(preflight: Preflight) -> None:
    width = max(len(result.check) for result in preflight.results)
    for result in preflight.results:
        print(f"{_MARKS[result.status]} {result.check:<{width}}  {result.detail}", flush=True)
        if result.hint and result.status in (FAIL, WARN):
            print(f"     {'':<{width}}  -> {result.hint}", flush=True)
