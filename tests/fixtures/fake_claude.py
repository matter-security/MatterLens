#!/usr/bin/env python3
"""Stand-in for the Claude Code CLI in `-p --output-format stream-json` mode,
emitting events in the 2.1.330 format.

The prompt selects the behavior: "HANG" never finishes, "LOGIN" fails as an
account that is not logged in; anything else runs a tool, a subagent with
its own tool call, and answers. The command line and selected environment are
written to $FAKE_CLAUDE_LOG when set, and a transcript to
$CLAUDE_CONFIG_DIR/projects/<cwd>/<session>.jsonl like the real CLI.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

SESSION = "11111111-2222-3333-4444-555555555555"
PNG = "iVBORw0KGgo="


def emit(**event: object) -> None:
    print(json.dumps({"session_id": SESSION, **event}), flush=True)


def assistant(message_id: str, blocks: list, parent=None, output_tokens: int = 5) -> None:
    for block in blocks:   # the real CLI repeats the message once per content block
        emit(type="assistant", parent_tool_use_id=parent, message={
            "id": message_id, "role": "assistant", "content": [block], "stop_reason": None,
            "usage": {"input_tokens": 3, "output_tokens": output_tokens,
                      "cache_read_input_tokens": 100, "cache_creation_input_tokens": 10}})


def tool_result(tool_id: str, content, parent=None, error=False) -> None:
    emit(type="user", parent_tool_use_id=parent, message={"role": "user", "content": [
        {"type": "tool_result", "tool_use_id": tool_id, "content": content, "is_error": error}]})


def main() -> int:
    args = sys.argv[1:]
    if args == ["--version"]:
        print("9.9.9 (Claude Code)")
        return 0
    prompt = sys.stdin.read()
    log = os.environ.get("FAKE_CLAUDE_LOG")
    if log:
        Path(log).write_text(json.dumps({
            "args": args, "cwd": os.getcwd(),
            "env": {k: os.environ.get(k) for k in (
                "CLAUDE_CONFIG_DIR", "ANTHROPIC_API_KEY", "ENABLE_TOOL_SEARCH",
                "CLAUDE_CODE_DISABLE_CLAUDE_MDS", "MATTERLENS_DEVICES_DIR")},
            "prompt": prompt}))
    emit(type="system", subtype="init", model="claude-opus-5-5", tools=["Bash"], mcp_servers=[])
    if "LOGIN" in prompt:
        emit(type="result", subtype="success", is_error=True, result="Not logged in · Please run /login",
             num_turns=0, total_cost_usd=0, usage={}, modelUsage={})
        return 1
    if "HANG" in prompt:
        time.sleep(60)
        return 0
    assistant("msg_1", [{"type": "thinking", "thinking": "plan it"},
                        {"type": "text", "text": "Looking."},
                        {"type": "tool_use", "id": "toolu_shot", "name": "mcp__mobile__screenshot",
                         "input": {"device": "owner"}}], output_tokens=40)
    tool_result("toolu_shot", [{"type": "text", "text": "a screen"},
                               {"type": "image", "source": {"type": "base64", "media_type": "image/png",
                                                            "data": PNG}}])
    assistant("msg_2", [{"type": "tool_use", "id": "toolu_task", "name": "Agent",
                         "input": {"description": "read code", "prompt": "find x"}}])
    assistant("msg_s1", [{"type": "text", "text": "sub looking"},
                         {"type": "tool_use", "id": "toolu_grep", "name": "Grep", "input": {"pattern": "x"}}],
              parent="toolu_task")
    tool_result("toolu_grep", "1 match", parent="toolu_task")
    tool_result("toolu_task", "found x")
    emit(type="system", subtype="compact_boundary",
         compact_metadata={"trigger": "auto", "pre_tokens": 180000, "post_tokens": 9000})
    assistant("msg_3", [{"type": "tool_use", "id": "toolu_bad", "name": "Bash", "input": {"command": "false"}}])
    tool_result("toolu_bad", "exit 1", error=True)
    assistant("msg_4", [{"type": "text", "text": "done"}])
    transcript_dir = Path(os.environ["CLAUDE_CONFIG_DIR"]) / "projects" / re.sub(r"[^A-Za-z0-9]", "-", os.getcwd())
    transcript_dir.mkdir(parents=True, exist_ok=True)
    (transcript_dir / f"{SESSION}.jsonl").write_text('{"type":"user"}\n')
    (transcript_dir / SESSION / "subagents").mkdir(parents=True, exist_ok=True)
    (transcript_dir / SESSION / "subagents" / "agent-1.jsonl").write_text('{"type":"assistant"}\n')
    emit(type="result", subtype="success", is_error=False, result="done", num_turns=4,
         total_cost_usd=0.5, usage={"input_tokens": 12},
         modelUsage={"claude-opus-5-5": {"inputTokens": 12, "outputTokens": 60, "thinkingTokens": 7,
                                         "cacheReadInputTokens": 400, "cacheCreationInputTokens": 40,
                                         "costUSD": 0.4},
                     "claude-haiku-5-5": {"inputTokens": 1, "outputTokens": 2, "costUSD": 0.1}})
    return 0


if __name__ == "__main__":
    sys.exit(main())
