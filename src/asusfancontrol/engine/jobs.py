"""Hands work from any thread to the engine thread."""

from __future__ import annotations

import threading
from concurrent.futures import Future
from typing import Any, Callable


class JobQueue:
    def __init__(self) -> None:
        self._jobs: list[tuple[Future, Callable[[], Any]]] = []
        self._lock = threading.Lock()
        self._closed = False

    def add(self, job: Callable[[], Any]) -> Future:
        """The future is cancelled when the queue is closed before the job ran."""
        future: Future = Future()
        with self._lock:
            if self._closed:
                future.cancel()
            else:
                self._jobs.append((future, job))
        return future

    def run_all(self, before_reply: Callable[[], None]) -> bool:
        """Run what is waiting. before_reply is called once, before any future is resolved."""
        with self._lock:
            jobs, self._jobs = self._jobs, []
        done: list[tuple[Future, Any, Exception | None]] = []
        for future, job in jobs:
            if not future.set_running_or_notify_cancel():
                continue
            try:
                done.append((future, job(), None))
            except Exception as exc:  # noqa: BLE001 - goes to the caller
                done.append((future, None, exc))
        if done:
            before_reply()
        for future, value, error in done:
            if error is None:
                future.set_result(value)
            else:
                future.set_exception(error)
        return bool(done)

    def close(self) -> None:
        with self._lock:
            self._closed = True
            jobs, self._jobs = self._jobs, []
        for future, _ in jobs:
            future.cancel()
