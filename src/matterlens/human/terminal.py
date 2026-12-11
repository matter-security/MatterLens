"""Shows a run's requests for a person in the terminal running it, and takes
answers typed there. Answers go through the same files as every other
channel, so typing here, ``matterlens answer`` and the web interface are
interchangeable; the first answer wins."""

from __future__ import annotations

import sys
import threading

from matterlens.human import CANNOT, DONE, AlreadyAnswered, HumanQueue
from matterlens.human.command import describe

HELP = ("Type the answer and press Enter (start with '!' if it cannot be done), "
        "or use `matterlens answer {id} ...` / the web interface.")


class TerminalDesk:
    def __init__(self, queue: HumanQueue, interactive: bool | None = None,
                 poll: float = 1.0) -> None:
        self.queue = queue
        self.interactive = sys.stdin.isatty() if interactive is None else interactive
        self.poll = poll
        self._seen = {request.id for request in queue.requests()}
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []

    def __enter__(self) -> TerminalDesk:
        self._threads.append(threading.Thread(target=self._watch, daemon=True))
        if self.interactive:
            self._threads.append(threading.Thread(target=self._read, daemon=True))
        for thread in self._threads:
            thread.start()
        return self

    def __exit__(self, *_) -> None:
        self._stop.set()

    def announce(self, request) -> None:
        self._seen.add(request.id)
        print("\n=== The agent needs a person ===\n" + describe(request) + "\n"
              + HELP.format(id=request.id) + "\n", file=sys.stderr, flush=True)

    def _watch(self) -> None:
        while not self._stop.wait(self.poll):
            for request in self.queue.pending():
                if request.id not in self._seen:
                    self.announce(request)

    def _read(self) -> None:
        for line in sys.stdin:
            if self._stop.is_set():
                return
            line = line.strip()
            if not line:
                continue
            pending = self.queue.pending()
            if not pending:
                print("(no request is waiting for an answer)", file=sys.stderr, flush=True)
                continue
            request = pending[0]
            cannot = line.startswith("!")
            text = line[1:].strip() if cannot else line
            try:
                self.queue.answer(request.id, text, CANNOT if cannot else DONE, via="terminal")
                print(f"answered {request.id}", file=sys.stderr, flush=True)
            except AlreadyAnswered:
                print(f"{request.id} was already answered", file=sys.stderr, flush=True)
