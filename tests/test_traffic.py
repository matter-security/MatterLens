"""Tests for recording HTTP Toolkit traffic as HAR (fake HTTP Toolkit)."""

import json
import tempfile
import unittest
from pathlib import Path

from matterlens.profiling.traffic import HAR, JSONL, TrafficRecorder, har_entry, write_har


def outline(ident, ts, response=True):
    data = {
        "id": ident, "type": "http", "method": "POST", "url": f"https://api.example/{ident}?a=1",
        "source": "Pixel", "timestamp": ts, "httpVersion": "1.1",
        "timing": {"startTime": ts, "startTimestamp": 10.0, "responseSentTimestamp": 12.5},
        "request": {"method": "POST", "url": f"https://api.example/{ident}?a=1", "httpVersion": "1.1",
                    "headers": {"content-type": "application/json", "x-list": ["1", "2"]},
                    "bodySize": 7},
    }
    if response:
        data["response"] = {"statusCode": 200, "statusMessage": "OK",
                            "headers": {"content-type": "text/plain"}, "bodySize": 2}
    return data


class FakeToolkit:
    def __init__(self) -> None:
        self.events = []          # outlines, oldest first
        self.closed = False

    def add(self, ident, response=True):
        self.events.append(outline(ident, 1_795_000_000_000 + len(self.events), response))

    def list(self, offset, limit):
        return len(self.events), [{"id": e["id"], "type": "http"} for e in self.events[offset:offset + limit]]

    def outline(self, ident):
        return next((e for e in self.events if e["id"] == ident), None)

    def body(self, ident, which):
        return {"body": "{\"q\":1}" if which == "request" else "ok", "isTruncated": False}

    def close(self):
        self.closed = True


class RecorderTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.directory = Path(self._tmp.name) / "sessions/02-x"

    def recorded(self):
        return [json.loads(line)["_id"] for line in (self.directory / JSONL).read_text().splitlines()]

    def test_records_new_exchanges_across_clears_and_waits_for_responses(self) -> None:
        toolkit = FakeToolkit()
        toolkit.add("before")
        recorder = TrafficRecorder(toolkit, self.directory, interval=3600)
        recorder.start()
        toolkit.add("a")
        toolkit.add("pending", response=False)
        recorder.poll()
        self.assertEqual(self.recorded(), ["a"])
        toolkit.events = []                       # the agent cleared the capture
        toolkit.add("b")
        recorder.poll()
        self.assertEqual(self.recorded(), ["a", "b"])   # "pending" was cleared unanswered
        for i in range(450):                      # a burst larger than one page
            toolkit.add(f"burst{i}")
        recorder.poll()
        self.assertEqual(len(self.recorded()), 452)
        toolkit.add("late", response=False)
        recorder.stop()                           # the final poll keeps it anyway
        self.assertEqual(self.recorded()[-1], "late")
        self.assertTrue(toolkit.closed)

        har = write_har(self.directory)
        self.assertEqual(har.name, HAR)
        self.assertFalse((self.directory / JSONL).exists())
        entries = json.loads(har.read_text())["log"]["entries"]
        self.assertEqual(len(entries), 453)
        self.assertTrue(entries[-1]["_incomplete"])

    def test_har_entry(self) -> None:
        entry = har_entry(outline("x", 1_795_000_000_000), {"body": "{}", "isTruncated": False},
                          {"body": "ok", "isTruncated": True})
        self.assertEqual(entry["request"]["queryString"], [{"name": "a", "value": "1"}])
        self.assertIn({"name": "x-list", "value": "2"}, entry["request"]["headers"])
        self.assertEqual(entry["request"]["postData"]["mimeType"], "application/json")
        self.assertEqual(entry["response"]["content"]["text"], "ok")
        self.assertTrue(entry["response"]["content"]["_truncated"])
        self.assertEqual(entry["time"], 2.5)
        self.assertTrue(entry["startedDateTime"].endswith("Z"))

    def test_aborted_exchange(self) -> None:
        aborted = {**outline("x", 1_795_000_000_000), "response": "aborted"}
        entry = har_entry(aborted, {"body": "{}"}, None)
        self.assertEqual((entry["_incomplete"], entry["_response"]), (True, "aborted"))
        self.assertEqual(entry["response"]["status"], 0)

    def test_lines_left_by_a_crash_are_merged(self) -> None:
        self.directory.mkdir(parents=True)
        (self.directory / JSONL).write_text(json.dumps({"_id": 1, "startedDateTime": "b"}) + "\n")
        write_har(self.directory)
        (self.directory / JSONL).write_text(json.dumps({"_id": 2, "startedDateTime": "a"}) + "\n{\"cut")
        entries = json.loads(write_har(self.directory).read_text())["log"]["entries"]
        self.assertEqual([e["_id"] for e in entries], [2, 1])


if __name__ == "__main__":
    unittest.main()
