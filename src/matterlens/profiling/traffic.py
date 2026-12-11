"""Records all traffic HTTP Toolkit captures during a session, as a HAR file.

The agent saves the requests it finds relevant as evidence, and clears the
capture now and then to attribute traffic to one phone. This recorder keeps
everything regardless: it polls HTTP Toolkit (through its MCP server, the
same interface the agent uses) every few seconds and appends each finished
exchange as one HAR entry to ``traffic.jsonl`` in the session's record; when
the session ends the lines become one ``traffic.har``. Exchanges that are
captured and cleared within one polling interval are missed.

Bodies are fetched as the text HTTP Toolkit returns, up to ``BODY_LIMIT``
characters each.
"""

from __future__ import annotations

import json
import subprocess
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Protocol

JSONL = "traffic.jsonl"
HAR = "traffic.har"
BODY_LIMIT = 2_000_000
PAGE = 200


class TrafficSource(Protocol):
    def list(self, offset: int, limit: int) -> tuple[int, list[dict]]: ...
    def outline(self, event_id: str) -> dict | None: ...
    def body(self, event_id: str, which: str) -> dict | None: ...
    def close(self) -> None: ...


class HttpToolkitSource:
    """A minimal MCP client of ``httptoolkit-server mcp``."""

    def __init__(self, command: tuple[str, ...]) -> None:
        self._process = subprocess.Popen(
            list(command), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self._id = 0
        self._request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                     "clientInfo": {"name": "matterlens-traffic", "version": "1"}})
        self._send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def _send(self, message: dict) -> None:
        assert self._process.stdin
        self._process.stdin.write(json.dumps(message) + "\n")
        self._process.stdin.flush()

    def _request(self, method: str, params: dict) -> dict:
        self._id += 1
        ident = self._id
        self._send({"jsonrpc": "2.0", "id": ident, "method": method, "params": params})
        assert self._process.stdout
        for line in self._process.stdout:
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                continue
            if message.get("id") == ident:
                if "error" in message:
                    raise RuntimeError(message["error"].get("message", "MCP error"))
                return message["result"]
        raise RuntimeError("HTTP Toolkit MCP server exited")

    def _tool(self, name: str, **arguments: Any) -> dict | None:
        result = self._request("tools/call", {"name": name, "arguments": arguments})
        try:
            data = json.loads(result["content"][0]["text"])
        except (KeyError, IndexError, json.JSONDecodeError):
            return None
        return data.get("data") if data.get("success") else None

    def list(self, offset: int, limit: int) -> tuple[int, list[dict]]:
        data = self._tool("events_list", offset=offset, limit=limit) or {}
        return int(data.get("total") or 0), list(data.get("events") or [])

    def outline(self, event_id: str) -> dict | None:
        return self._tool("events_get-outline", id=event_id)

    def body(self, event_id: str, which: str) -> dict | None:
        return self._tool(f"events_get-{which}-body", id=event_id, maxLength=BODY_LIMIT)

    def close(self) -> None:
        self._process.terminate()
        try:
            self._process.wait(5)
        except subprocess.TimeoutExpired:
            self._process.kill()


# --- HAR ---------------------------------------------------------------------------

def _headers(headers: dict | None) -> list[dict]:
    result = []
    for name, value in (headers or {}).items():
        for item in value if isinstance(value, list) else [value]:
            result.append({"name": name, "value": str(item)})
    return result


def _header(headers: dict | None, name: str) -> str:
    value = (headers or {}).get(name, "")
    return str(value[0] if isinstance(value, list) and value else value)


def _iso(ms: float | None) -> str:
    moment = datetime.fromtimestamp((ms or 0) / 1000, timezone.utc)
    return moment.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _object(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def har_entry(outline: dict, request_body: dict | None, response_body: dict | None) -> dict:
    request = _object(outline.get("request"))
    response = _object(outline.get("response"))     # the string "aborted" for an aborted request
    timing = _object(outline.get("timing"))
    start, end = timing.get("startTimestamp"), timing.get("responseSentTimestamp")
    total = round(end - start, 3) if start is not None and end is not None else -1
    url = request.get("url") or outline.get("url") or ""
    query = []
    if "?" in url:
        from urllib.parse import parse_qsl
        query = [{"name": k, "value": v} for k, v in parse_qsl(url.split("?", 1)[1], keep_blank_values=True)]
    entry: dict[str, Any] = {
        "startedDateTime": _iso(timing.get("startTime") or outline.get("timestamp")),
        "time": total,
        "request": {
            "method": request.get("method") or outline.get("method"),
            "url": url,
            "httpVersion": f"HTTP/{request.get('httpVersion') or outline.get('httpVersion') or '1.1'}",
            "headers": _headers(request.get("headers")),
            "queryString": query,
            "cookies": [],
            "headersSize": -1,
            "bodySize": request.get("bodySize", -1),
        },
        "response": {
            "status": response.get("statusCode", 0),
            "statusText": response.get("statusMessage", ""),
            "httpVersion": f"HTTP/{outline.get('httpVersion') or '1.1'}",
            "headers": _headers(response.get("headers")),
            "cookies": [],
            "content": {"size": response.get("bodySize", 0),
                        "mimeType": _header(response.get("headers"), "content-type")},
            "redirectURL": _header(response.get("headers"), "location"),
            "headersSize": -1,
            "bodySize": response.get("bodySize", -1),
        },
        "cache": {},
        "timings": {"send": 0, "wait": total, "receive": 0},
        "_id": outline.get("id"),
        "_source": outline.get("source"),
    }
    request_body, response_body = _object(request_body), _object(response_body)
    if request_body.get("body"):
        entry["request"]["postData"] = {
            "mimeType": _header(request.get("headers"), "content-type"),
            "text": request_body["body"]}
        if request_body.get("isTruncated"):
            entry["request"]["postData"]["_truncated"] = True
    if response_body.get("body") is not None:
        entry["response"]["content"]["text"] = response_body["body"]
        if response_body.get("isTruncated"):
            entry["response"]["content"]["_truncated"] = True
    if not response:
        entry["_incomplete"] = True                 # no response (yet, or aborted)
        if isinstance(outline.get("response"), str):
            entry["_response"] = outline["response"]
    return entry


def write_har(directory: Path) -> Path | None:
    """Turn ``traffic.jsonl`` into ``traffic.har`` (merging with an existing
    one, e.g. when an interrupted session's lines are recovered)."""
    lines = directory / JSONL
    har = directory / HAR
    if not lines.is_file():
        return har if har.is_file() else None
    entries = []
    if har.is_file():
        try:
            entries = json.loads(har.read_text(encoding="utf-8"))["log"]["entries"]
        except (OSError, ValueError, KeyError):
            entries = []
    with lines.open(encoding="utf-8") as stream:
        for line in stream:
            try:
                entries.append(json.loads(line))
            except json.JSONDecodeError:
                continue                          # a line cut off by a crash
    entries.sort(key=lambda e: e.get("startedDateTime", ""))
    document = {"log": {"version": "1.2",
                        "creator": {"name": "MatterLens (from HTTP Toolkit)", "version": "1"},
                        "entries": entries}}
    temporary = har.with_suffix(".har.tmp")
    temporary.write_text(json.dumps(document, ensure_ascii=False), encoding="utf-8")
    temporary.replace(har)
    lines.unlink()
    return har


# --- recorder ----------------------------------------------------------------------

class TrafficRecorder:
    """Polls a TrafficSource in a thread and appends new exchanges."""

    def __init__(self, source: TrafficSource, directory: Path, interval: float = 2.0) -> None:
        self.source = source
        self.directory = directory
        self.interval = interval
        self.recorded = 0
        self.error: str | None = None
        self._seen: set[str] = set()
        self._waiting: dict[str, float] = {}        # id -> first seen, still without response
        self._offset = 0                            # events listed so far
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> TrafficRecorder:
        # What was captured before the session is not part of it.
        try:
            total, _ = self.source.list(0, 1)
            _, events = self.source.list(max(0, total - PAGE), PAGE)
            self._seen.update(e["id"] for e in events if "id" in e)
            self._offset = total
        except Exception as error:                   # HTTP Toolkit not reachable
            self.error = str(error)
        self._thread.start()
        return self

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=60)
        try:
            self.poll(final=True)
        except Exception as error:
            self.error = self.error or str(error)
        self.source.close()

    def _run(self) -> None:
        while not self._stop.wait(self.interval):
            try:
                self.poll()
            except Exception as error:               # keep recording on a bad poll
                self.error = str(error)

    def poll(self, final: bool = False) -> None:
        """Record exchanges captured since the last poll. Events are listed
        oldest first, so new ones come after the previous total; a smaller
        total means the capture was cleared and listing starts over."""
        total, _ = self.source.list(0, 1)
        start = self._offset if total >= self._offset else 0
        new: dict[str, dict] = {}
        for offset in range(max(0, start - PAGE // 4), total, PAGE):
            _, events = self.source.list(offset, PAGE)
            for event in events:
                ident = event.get("id")
                if ident and ident not in self._seen and ident not in self._waiting:
                    new[ident] = event
        self._offset = total
        pending = [*self._waiting, *new]
        if not pending:
            return
        self.directory.mkdir(parents=True, exist_ok=True)
        with (self.directory / JSONL).open("a", encoding="utf-8") as stream:
            for ident in pending:
                event = new.get(ident) or {}
                if event.get("type") not in (None, "http"):
                    self._seen.add(ident)
                    continue
                outline = self.source.outline(ident)
                if outline is None:                  # cleared meanwhile
                    self._seen.add(ident)
                    self._waiting.pop(ident, None)
                    continue
                if not outline.get("response") and not final:
                    first = self._waiting.setdefault(ident, time.monotonic())
                    if time.monotonic() - first < 120:
                        continue                     # wait for the response
                try:
                    has_response = isinstance(outline.get("response"), dict)
                    entry = har_entry(outline, self.source.body(ident, "request"),
                                      self.source.body(ident, "response") if has_response else None)
                except Exception as error:            # never let one exchange stop the rest
                    self.error = f"{ident}: {error}"
                    entry = {"_id": ident, "_error": str(error), "startedDateTime": "",
                             "request": {"url": str(outline.get("url", ""))}}
                stream.write(json.dumps(entry, ensure_ascii=False) + "\n")
                stream.flush()
                self._seen.add(ident)
                self._waiting.pop(ident, None)
                self.recorded += 1
