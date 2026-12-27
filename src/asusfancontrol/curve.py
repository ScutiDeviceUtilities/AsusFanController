"""Temp-to-fan-speed curve interpolation and hunting-safe application."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

# A processor jumps by 30 C for a second or two. The average of this time decides, not one reading.
AVERAGE_S = 6.0
# The fans keep the highest speed that was wanted in this time.
HOLD_S = 30.0
# Then they slow down by at most MAX_STEP_DOWN at a time.
FALL_EVERY_S = 3.0
MAX_STEP_DOWN = 10


@dataclass
class FanCurve:
    """A set of (temp_celsius, speed_pct) breakpoints, linearly interpolated."""

    points: list[tuple[float, int]]

    def __post_init__(self) -> None:
        self.points = sorted(self.points, key=lambda p: p[0])

    def interpolate(self, temp: float) -> int:
        points = self.points
        if temp <= points[0][0]:
            return points[0][1]
        if temp >= points[-1][0]:
            return points[-1][1]

        for (t1, s1), (t2, s2) in zip(points, points[1:], strict=True):
            if t1 <= temp <= t2:
                if t1 == t2:
                    return s2
                ratio = (temp - t1) / (t2 - t1)
                return round(s1 + ratio * (s2 - s1))

        return points[-1][1]


class CurveController:
    """Follows the average temperature. Rises at once, and falls slowly after a hold. Counts seconds, not readings,
    so the read interval does not change how the fans behave. The percentage is the fan's real speed, so it never
    goes below `min_floor`, and lasting heat of `critical_temp` gives 100 % whatever the curve says."""

    def __init__(self, curve: FanCurve, min_floor: int = 20, hysteresis: int = 5, critical_temp: float = 90) -> None:
        self.curve = curve
        self.min_floor = min_floor
        self.hysteresis = hysteresis
        self.critical_temp = critical_temp
        self._last: int | None = None
        self._changed_at = 0.0
        self._temps: deque[tuple[float, float]] = deque()
        self._wanted: deque[tuple[float, int]] = deque()

    def next_speed(self, temp: float, now: float) -> int | None:
        """The new speed, or None when it stays."""
        _add(self._temps, now, temp, AVERAGE_S)
        average = sum(value for _, value in self._temps) / len(self._temps)
        wanted = 100 if average >= self.critical_temp else max(self.curve.interpolate(average), self.min_floor)
        _add(self._wanted, now, wanted, HOLD_S)
        target = max(value for _, value in self._wanted)
        if self._last is not None:
            # A small change is not worth it, except the last bit to full speed.
            if target == self._last or (abs(target - self._last) < self.hysteresis and target != 100):
                return None
            if target < self._last:
                if now - self._changed_at < FALL_EVERY_S:
                    return None
                target = max(target, self._last - MAX_STEP_DOWN)
        self._last, self._changed_at = target, now
        return target


def _add(values: deque, now: float, value: float, keep_s: float) -> None:
    values.append((now, value))
    while values[0][0] <= now - keep_s:
        values.popleft()
