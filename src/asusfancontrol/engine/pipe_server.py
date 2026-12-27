"""Named pipe server: up to 4 clients, one JSON object per line.

A client can only harm its own connection. broadcast() never waits, so a stuck
client can't delay the engine.
"""

from __future__ import annotations

import logging
import threading
from collections import deque
from typing import Any, Callable

from .commands import BrokenLine
from .win_pipe import PipeEnd, create_server_pipes
from .wire import MAX_LINE, PIPE_NAME, encode_line

log = logging.getLogger(__name__)

MAX_CLIENTS = 4
MAX_QUEUED = 8
WRITE_TIMEOUT_MS = 10_000
# SYSTEM full; interactive users read and write; nobody else.
ACCESS = "D:(A;;GA;;;SY)(A;;GRGW;;;IU)"


class _Outbox:
    """Lines waiting for one client. A full box drops the oldest event, never a reply."""

    def __init__(self) -> None:
        self._lines: deque[tuple[bool, bytes]] = deque()  # (is an event, line)
        self._changed = threading.Condition()
        self._open = False

    def open(self) -> None:
        with self._changed:
            self._lines.clear()
            self._open = True

    def close(self) -> None:
        with self._changed:
            self._open = False
            self._changed.notify_all()

    def put_event(self, line: bytes) -> None:
        with self._changed:
            if self._open and self._make_room():
                self._lines.append((True, line))
                self._changed.notify_all()

    def put_reply(self, line: bytes) -> None:
        """Waits while the box is full of replies, so such a client is read no further."""
        with self._changed:
            while self._open and not self._make_room():
                self._changed.wait()
            if self._open:
                self._lines.append((False, line))
                self._changed.notify_all()

    def get(self) -> bytes | None:
        """The next line, or None once closed."""
        with self._changed:
            while self._open and not self._lines:
                self._changed.wait()
            if not self._open:
                return None
            line = self._lines.popleft()[1]
            self._changed.notify_all()
            return line

    def _make_room(self) -> bool:
        if len(self._lines) < MAX_QUEUED:
            return True
        for index, (is_event, _) in enumerate(self._lines):
            if is_event:
                del self._lines[index]
                return True
        return False


class _Slot:
    """Serves one client after another on one pipe instance."""

    def __init__(self, pipe: PipeEnd, handle_line: Callable[[bytes], bytes], stopping: threading.Event) -> None:
        self._pipe = pipe
        self._handle_line = handle_line
        self._stopping = stopping
        self.outbox = _Outbox()
        self.thread = threading.Thread(target=self._run, name="pipe-client", daemon=True)

    def stop(self) -> None:
        """Call after `stopping` is set."""
        self._pipe.abort()
        self.outbox.close()

    def _run(self) -> None:
        while True:
            self._pipe.reset()
            # After reset(): a stop() that came just before it must not be lost.
            if self._stopping.is_set():
                break
            try:
                self._pipe.connect()
            except OSError:
                self._pipe.disconnect()  # the client left at once, or the server stops
                self._stopping.wait(0.1)
                continue
            self._serve()
            self._pipe.disconnect()
        self._pipe.close()

    def _serve(self) -> None:
        self.outbox.open()
        writer = threading.Thread(target=self._write_lines, name="pipe-writer", daemon=True)
        writer.start()
        try:
            self._read_lines()
        except BrokenLine as exc:
            log.warning("Client closed: %s", exc)
        except OSError:
            pass  # the client left
        except Exception:  # noqa: BLE001 - one client must not end the others
            log.exception("Client closed after an unexpected error")
        finally:
            self.outbox.close()
            self._pipe.abort()
            writer.join()

    def _read_lines(self) -> None:
        data = b""
        while not self._stopping.is_set():
            data += self._pipe.read()
            *lines, data = data.split(b"\n")
            if any(len(line) > MAX_LINE for line in (*lines, data)):
                raise BrokenLine("line too long")
            for line in lines:
                self.outbox.put_reply(self._handle_line(line))

    def _write_lines(self) -> None:
        try:
            while (line := self.outbox.get()) is not None:
                self._pipe.write(line, WRITE_TIMEOUT_MS)
        except OSError:
            self.outbox.close()
            self._pipe.abort()  # wakes the reader too


class PipeServer:
    def __init__(self, name: str = PIPE_NAME) -> None:
        """Takes the name. Raises OSError when another engine has it."""
        self._pipes = create_server_pipes(name, ACCESS, MAX_CLIENTS)
        self._slots: list[_Slot] = []
        self._stopping = threading.Event()

    def start(self, handle_line: Callable[[bytes], bytes]) -> None:
        """handle_line runs on a client's own thread; BrokenLine closes that client."""
        self._slots = [_Slot(pipe, handle_line, self._stopping) for pipe in self._pipes]
        for slot in self._slots:
            slot.thread.start()

    def broadcast(self, event: str, data: dict[str, Any]) -> None:
        line = encode_line({"event": event, "data": data})
        for slot in self._slots:
            slot.outbox.put_event(line)

    def close(self) -> None:
        self._stopping.set()
        if not self._slots:
            for pipe in self._pipes:
                pipe.close()
            self._pipes = []
        for slot in self._slots:
            slot.stop()
        for slot in self._slots:
            slot.thread.join(2)
