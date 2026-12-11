#!/usr/bin/env python3
"""Stand-in for the OpenCode CLI, emitting events in the 1.19.5 JSON format.

The prompt selects the behavior: "HANG" never finishes, "FAIL" reports an
error; anything else performs one tool call and answers.
"""

import json
import os
import sys
import time

SESSION = "ses_fake"


def emit(kind: str, **fields: object) -> None:
    print(json.dumps({"type": kind, "timestamp": 1000, "sessionID": SESSION, **fields}), flush=True)


def step_finish(reason: str, tokens_in: int, tokens_out: int, cache_read: int) -> None:
    emit("step_finish", part={
        "type": "step-finish", "reason": reason, "cost": 0.01,
        "tokens": {"input": tokens_in, "output": tokens_out, "reasoning": 2,
                   "cache": {"read": cache_read, "write": 0}},
    })


def main() -> int:
    args = sys.argv[1:]
    if args == ["--version"]:
        print("9.9.9-fake")
        return 0
    if args[:1] == ["export"]:
        print(json.dumps({"info": {"id": args[1]}, "messages": []}))
        return 0

    prompt = sys.stdin.read()          # blocks unless the adapter closes stdin
    workdir = args[args.index("--dir") + 1]
    with open(os.path.join(workdir, "seen.json"), "w", encoding="utf-8") as seen:
        json.dump({
            "args": args, "prompt": prompt,
            "config": json.load(open(os.environ["OPENCODE_CONFIG"], encoding="utf-8")),
            "env": {k: v for k, v in os.environ.items()
                    if k.startswith(("OPENCODE_", "XDG_"))},
        }, seen)

    if "HANG" in prompt:
        emit("step_start", part={"type": "step-start"})
        time.sleep(600)
        return 0
    if "FAIL" in prompt:
        emit("error", error={"name": "UnknownError", "data": {"message": "model not found"}})
        return 1

    emit("step_start", part={"type": "step-start"})
    emit("tool_use", part={
        "type": "tool", "tool": "read", "callID": "call_1",
        "state": {"status": "completed", "input": {"filePath": "note.txt"},
                  "output": "alpha beta", "time": {"start": 100, "end": 107}},
    })
    step_finish("tool-calls", 100, 10, 0)
    print("not json, must be ignored", flush=True)
    emit("step_start", part={"type": "step-start"})
    emit("reasoning", part={"type": "reasoning", "text": "thinking"})
    emit("text", part={"type": "text", "text": "done"})
    step_finish("stop", 20, 5, 90)
    return 0


if __name__ == "__main__":
    sys.exit(main())
