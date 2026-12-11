"""``matterlens requests`` and ``matterlens answer``: the command-line side
of agent requests for a person."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matterlens
from matterlens.agent_runtime.base import McpServer
from matterlens.human import CANNOT, DONE, AlreadyAnswered, HumanQueue, HumanRequest
from matterlens.tooling import repository_root


def human_server(run_directory: Path, session: int, session_directory: str) -> McpServer:
    """The ``human`` MCP server for one session of a run; ``session_directory``
    is relative to the run."""
    source = Path(matterlens.__file__).resolve().parents[1]
    return McpServer(
        name="human",
        command=(sys.executable, "-m", "matterlens.human.server",
                 "--run-dir", str(run_directory), "--session", str(session),
                 "--session-dir", str(session_directory)),
        env={"PYTHONPATH": str(source)},
    )


def run_directories(workspace: Path | None = None) -> list[Path]:
    """Every run directory under the workspace that has asked a person something."""
    workspace = workspace or repository_root() / "workspace"
    runs = set()
    for kind in ("profiles", "models"):
        runs.update(path.parents[2] for path in workspace.glob(f"*/{kind}/*/human/requests/h*.json"))
        runs.update(path.parents[4]
                    for path in workspace.glob(f"*/{kind}/*/sessions/*/human/requests/h*.json"))
    return sorted(runs)


def describe(request: HumanRequest, run: Path | None = None) -> str:
    where = f"{run.parent.parent.name}/{run.name} " if run else ""
    session = f"session {request.session:02d}, " if request.session is not None else ""
    return (f"[{request.id}] {where}({session}{request.kind}, {request.created})\n"
            + "\n".join("    " + line for line in request.question.splitlines()))


def run_requests(args: argparse.Namespace) -> int:
    runs = [Path(args.run)] if args.run else run_directories()
    shown = 0
    for run in runs:
        queue = HumanQueue(run)
        for request in (queue.requests() if args.all else queue.pending()):
            answer = queue.answer_of(request.id)
            print(describe(request, run))
            if answer:
                print(f"    -> {answer.outcome} via {answer.via}: {answer.text}")
            shown += 1
    if not shown:
        print("no pending requests" if not args.all else "no requests")
    return 0


def run_answer(args: argparse.Namespace) -> int:
    runs = [Path(args.run)] if args.run else run_directories()
    matches = []
    for run in runs:
        queue = HumanQueue(run)
        for request_id in queue.resolve(args.request_id):
            if args.run or queue.answer_of(request_id) is None:
                matches.append((run, request_id))
    if not matches:
        print(f"no pending request {args.request_id}", file=sys.stderr)
        return 1
    if len(matches) > 1:
        print(f"{args.request_id} matches several pending requests; give the full id, "
              "or choose the run with --run:\n"
              + "\n".join(f"  {request_id}  {run}" for run, request_id in matches), file=sys.stderr)
        return 2
    run, request_id = matches[0]
    text = " ".join(args.text)
    try:
        answer = HumanQueue(run).answer(request_id, text,
                                        CANNOT if args.cannot else DONE, via=args.via)
    except AlreadyAnswered as error:
        print(error, file=sys.stderr)
        return 1
    print(f"{answer.request_id}: {answer.outcome} ({run})")
    return 0


def add_parsers(commands) -> None:
    requests = commands.add_parser("requests", help="List what agents have asked a person.")
    requests.add_argument("--all", action="store_true", help="Include answered requests.")
    requests.add_argument("--run", help="Only this run directory.")
    requests.set_defaults(handler=run_requests)

    answer = commands.add_parser("answer", help="Answer an agent's request for a person.")
    answer.add_argument("request_id", help="Request id, e.g. h20261123-204309, or its end "
                        "(204309) when that is unique.")
    answer.add_argument("text", nargs="*", help="The answer or a note on what was done.")
    answer.add_argument("--cannot", action="store_true",
                        help="The request could not be done; the text says why.")
    answer.add_argument("--via", default="cli",
                        help="Who is answering, for the record (default: cli; "
                             "e.g. claude-code when relayed).")
    answer.add_argument("--run", help="Run directory, when the id is pending in several runs.")
    answer.set_defaults(handler=run_answer)
