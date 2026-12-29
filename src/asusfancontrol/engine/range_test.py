"""Measures the lowest and highest speed of the fans. Decides only; the engine moves them."""

from __future__ import annotations

from enum import StrEnum

from ..config import MAX_RPM, MIN_HIGHEST_RPM, MIN_RPM_SPAN

SETTLED_S = 8.0
SETTLED_RPM = 150


class Phase(StrEnum):
    LOWEST = "lowest"
    HIGHEST = "highest"


# Shortest and longest time in seconds. The firmware may hold a high speed for a while before it slows down.
LIMITS = {Phase.LOWEST: (30.0, 120.0), Phase.HIGHEST: (12.0, 30.0)}


class RangeTest:
    def __init__(self, targets: dict[int, int], now: float) -> None:
        self.targets = targets  # what the fans had before the test
        self.phase = Phase.LOWEST
        self._began = now
        self._samples: list[tuple[float, list[int]]] = []
        self._lowest = 0

    def add(self, rpms: list[int], now: float) -> bool:
        """True when the speeds of this phase are known."""
        self._samples = [one for one in self._samples if now - one[0] <= SETTLED_S] + [(now, rpms)]
        shortest, longest = LIMITS[self.phase]
        passed = now - self._began
        return passed >= longest or (passed >= shortest and self._settled())

    def speed_up(self, now: float) -> None:
        # A stopped fan rests at the start of the scale, so it does not count.
        self._lowest = min((rpm for rpm in self._seen() if rpm), default=0)
        self.phase = Phase.HIGHEST
        self._began = now
        self._samples = []

    def result(self) -> tuple[int, int] | None:
        """In whole hundreds. None when the fans did not get clearly faster."""
        lowest, highest = self._lowest // 100 * 100, -(-max(self._seen()) // 100) * 100
        if highest - lowest < MIN_RPM_SPAN or not MIN_HIGHEST_RPM <= highest <= MAX_RPM:
            return None
        return lowest, highest

    def _seen(self) -> list[int]:
        return [rpm for _, rpms in self._samples for rpm in rpms]

    def _settled(self) -> bool:
        return all(max(fan) - min(fan) <= SETTLED_RPM for fan in zip(*(rpms for _, rpms in self._samples), strict=True))
