"""Fakes shared by the orchestrator tests (profiling and modeling runs)."""

import json
import re
from pathlib import Path

from matterlens.agent_runtime.base import COMPLETED, FAILED, AgentResult, McpServer, Usage


class FakeRuntime:
    """Plays back one scripted end status per session."""

    name = "fake"

    def __init__(self, script: list) -> None:
        self.script = list(script)
        self.requests = []

    async def run(self, request):
        self.requests.append(request)
        step = self.script.pop(0)
        status, exit_code = COMPLETED, 0
        if callable(step):                    # does something during the session
            step = step(request)
        if step == "fail":
            status = FAILED
        elif step == "killed":
            status, exit_code = FAILED, -15
        elif step is not None:
            end_file = re.search(r"(sessions/[^\s`]+/end\.json)", request.prompt).group(1)
            (Path(request.working_directory) / end_file).write_text(json.dumps(step))
        return AgentResult(
            status=status, final_text="", harness="fake", harness_version="0", model=request.model,
            reasoning_effort=None, session_id=f"sid-{len(self.requests)}", exit_code=exit_code,
            duration_seconds=0.0, steps=1, tool_calls=0, usage=Usage(),
            error="boom" if status == FAILED else None)


def end(status, summary="", request=None, request_id=None):
    return {"status": status, "summary": summary, "human_request": request,
            "human_request_id": request_id}


def no_server(run_directory, session, session_directory):
    return McpServer(name="human", command=("true", str(session)))


class FakeDevices:
    """Stands in for the run's vdev devices."""

    def __init__(self, running=()):
        self.running_now = list(running)
        self.started = []

    def env(self):
        return {"MATTERLENS_DEVICES_DIR": "/run/devices"}

    def stop_all(self):
        stopped, self.running_now = self.running_now, []
        return stopped

    def start(self, names):
        self.started.extend(names)
        self.running_now.extend(n for n in names if n != "gone")
        return {"gone": "no longer exists"} if "gone" in names else {}
