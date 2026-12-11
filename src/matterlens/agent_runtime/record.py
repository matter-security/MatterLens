"""Harness-neutral run record.

Layout of ``<run_directory>``::

    prompt.md          the task prompt, verbatim
    events.jsonl       normalized events, one JSON object per line (below)
    result.json        AgentResult summary
    attachments/       images returned by tools, referenced from events
    subagents/<id>/    events.jsonl (and attachments/) of each subagent the
                       agent started, in the same format
    harness/           everything harness-specific: raw event stream, stderr,
                       generated config, exported session (and subagent
                       sessions, if any), isolated state

Normalized event kinds (every event also has ``seq`` and ``ts_ms``)::

    text       {text}
    reasoning  {text}
    tool_call  {tool, call_id, status, input, output, duration_ms,
                images?: [path relative to the record],
                subagent?: id under subagents/}
    step       {finish_reason, usage}      one model request finished
    error      {message}
    compaction {trigger, pre_tokens?, post_tokens?, summary?}   the harness
               summarized the conversation to free context

Events are appended as they happen; a tool call appears once it has finished.
"""

from __future__ import annotations

import base64
import binascii
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from matterlens.agent_runtime.base import AgentResult, Usage

EVENT_KINDS = ("text", "reasoning", "tool_call", "step", "error", "compaction")


class RunRecorder:
    """Appends normalized events and keeps the running totals."""

    def __init__(self, run_directory: Path, harness: bool = True) -> None:
        self.run_directory = run_directory
        self.harness_directory = run_directory / "harness"
        (self.harness_directory if harness else run_directory).mkdir(parents=True, exist_ok=True)
        self._events = (run_directory / "events.jsonl").open("w", encoding="utf-8")
        self._seq = 0
        self.usage = Usage()
        self.steps = 0
        self.tool_calls = 0
        self.final_text = ""
        self.errors: list[str] = []

    def write_prompt(self, prompt: str) -> None:
        (self.run_directory / "prompt.md").write_text(prompt, encoding="utf-8")

    def save_image(self, data_url: str) -> str | None:
        """Store a ``data:image/...;base64,`` URL under attachments/; returns
        its path relative to the record, or None if it is not an image."""
        header, _, payload = data_url.partition(",")
        if not header.startswith("data:image/") or ";base64" not in header:
            return None
        extension = header[len("data:image/"):].split(";")[0].replace("jpeg", "jpg") or "bin"
        try:
            data = base64.b64decode(payload, validate=False)
        except (binascii.Error, ValueError):
            return None
        directory = self.run_directory / "attachments"
        directory.mkdir(exist_ok=True)
        name = f"{self._seq:05d}-{len(list(directory.iterdir()))}.{extension}"
        (directory / name).write_bytes(data)
        return f"attachments/{name}"

    def emit(self, kind: str, ts_ms: int | None, **fields: Any) -> None:
        if kind not in EVENT_KINDS:
            raise ValueError(f"unknown event kind: {kind}")
        if kind == "text":
            self.final_text = fields["text"]       # last text block wins
        elif kind == "tool_call":
            self.tool_calls += 1
        elif kind == "step":
            self.steps += 1
            self.usage += fields["usage"]
            fields["usage"] = asdict(fields["usage"])
        elif kind == "error":
            self.errors.append(fields["message"])
        event = {"seq": self._seq, "ts_ms": ts_ms, "kind": kind, **fields}
        self._events.write(json.dumps(event, ensure_ascii=False) + "\n")
        self._events.flush()
        self._seq += 1

    def close(self, result: AgentResult | None = None) -> None:
        self._events.close()
        if result is None:
            return
        (self.run_directory / "result.json").write_text(
            json.dumps(result.to_json(), indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
