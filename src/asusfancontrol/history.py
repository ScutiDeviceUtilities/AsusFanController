"""The readings of the last ten minutes, kept while the page is closed or minimized."""

from __future__ import annotations

import time
from collections import deque
from typing import Any, Callable

KEEP_S = 600
LEAST_S = 0.4  # the engine also reports every change; one reading per poll is enough


class History:
    def __init__(self, clock: Callable[[], float] = time.time) -> None:
        self._clock = clock
        self._readings: deque[dict[str, Any]] = deque()

    def record(self, engine: dict[str, Any] | None) -> None:
        now = self._clock()
        if self._readings and self._readings[-1]["at"] > now:
            self._readings.clear()  # the PC's clock was set back
        if engine is None or not engine["ready"] or engine["temp"] is None:
            return
        if self._readings and now - self._readings[-1]["at"] < LEAST_S:
            return
        rpms = [fan["rpm"] for fan in engine["fans"]]
        self._readings.append({"at": now, "temp": engine["temp"], "gpu": engine["gpuTemp"], "rpms": rpms})
        self._drop_old(now)

    def view(self) -> list[dict[str, Any]]:
        self._drop_old(self._clock())
        return list(self._readings)

    def _drop_old(self, now: float) -> None:
        while self._readings and self._readings[0]["at"] <= now - KEEP_S:
            self._readings.popleft()
