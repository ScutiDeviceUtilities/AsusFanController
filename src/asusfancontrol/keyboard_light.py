"""Which colour the keyboard gets at a temperature, and when."""

from __future__ import annotations

import logging
import math
from typing import Callable, Protocol

from .lighting import Lighting

log = logging.getLogger(__name__)

Color = tuple[int, int, int]

FADE_S = 1.0
FRAME_S = 0.1
RETRY_S = 30.0
# Cooler than the start of a range by this much before it ends, so the colour does not flicker at the edge.
FALL_C = 2
# A smaller step of colour looks smooth without a fade, and saves many calls to Armoury Crate.
SMALL_STEP = 40


class Keyboard(Protocol):
    def light_up(self) -> None: ...

    def paint(self, left: Color, right: Color) -> None: ...


def range_at(ranges: list[tuple[int, str]], temp: int, last: int | None = None) -> int:
    found = max(index for index, (start, _) in enumerate(ranges) if temp >= start)
    if last is not None and last > found and temp > ranges[last][0] - FALL_C:
        return last
    return found


def dimmed(color: str, brightness: int) -> Color:
    red, green, blue = (round(part * brightness / 100) for part in bytes.fromhex(color[1:]))
    return red, green, blue


def mixed(start: Color, goal: Color, share: float) -> Color:
    red, green, blue = (round(a + (b - a) * share) for a, b in zip(start, goal, strict=True))
    return red, green, blue


def blended(colors: list[tuple[int, str]], temp: int, brightness: int) -> Color:
    """The colour of the gauges at a temperature."""
    for (low, cool), (high, warm) in zip(colors, colors[1:], strict=False):
        if temp < high:
            return mixed(dimmed(cool, brightness), dimmed(warm, brightness), max(0.0, (temp - low) / (high - low)))
    return dimmed(colors[-1][1], brightness)


def half_temps(source: str, cpu: int, gpu: int | None) -> tuple[int, int]:
    """The temperatures for the left and the right half."""
    if source == "auto":
        return cpu, cpu if gpu is None else gpu
    one = cpu if source == "cpu" else gpu or 0  # a GPU that is off counts as cold
    return one, one


class Half:
    """The colour of one half of the keyboard, and its way to the next one."""

    def __init__(self) -> None:
        self.shown: Color | None = None
        self.goal: Color | None = None
        self._range: int | None = None
        self._start: Color | None = None
        self._since = 0.0

    def renew(self, now: float) -> None:
        self.shown = None
        self._start = self.goal
        self._since = now

    def follow(self, light: Lighting, temp: int, now: float, changed: bool) -> None:
        if light.own:
            self._range = range_at(light.ranges, temp, None if changed else self._range)
            goal = dimmed(light.ranges[self._range][1], light.brightness)
        else:
            goal = blended(light.gauge, temp, light.brightness)
        if goal == self.goal:
            return
        self.goal = goal
        self._start = goal
        if light.transition and not changed and self.shown:
            step = max(abs(a - b) for a, b in zip(self.shown, goal, strict=True))
            if light.own or step > SMALL_STEP:
                self._start = self.shown
        self._since = now

    def due(self, now: float) -> Color | None:
        """The colour to send now. None when it is already there."""
        if self.goal is None or self._start is None or self.shown == self.goal:
            return None
        color = mixed(self._start, self.goal, min(1.0, (now - self._since) / FADE_S))
        return None if color == self.shown else color


class KeyboardLight:
    def __init__(self, keyboard: Keyboard, clock: Callable[[], float]) -> None:
        self._keyboard = keyboard
        self._clock = clock
        self.off()

    def off(self) -> None:
        """Leave the keyboard as it is."""
        self.error = ""
        self._halves = (Half(), Half())
        self.renew()

    def renew(self) -> None:
        """Send everything again: the keyboard may have forgotten it."""
        self._lit = False
        self._retry_at = self._clock()
        for half in self._halves:
            half.renew(self._retry_at)

    def follow(self, light: Lighting, cpu: int, gpu: int | None, changed: bool = False) -> None:
        """`changed`: the user changed a setting, which shows at once."""
        for half, temp in zip(self._halves, half_temps(light.source, cpu, gpu), strict=True):
            half.follow(light, temp, self._clock(), changed)

    def step(self) -> float:
        """Send the colours that are due. Returns the seconds until the next one."""
        if all(half.shown == half.goal for half in self._halves):
            return math.inf
        now = self._clock()
        if now < self._retry_at:
            return self._retry_at - now
        try:
            if not self._lit:
                self._keyboard.light_up()
                self._lit = True
            left, right = (half.due(now) or half.shown for half in self._halves)
            if left and right:
                self._keyboard.paint(left, right)
                self._halves[0].shown, self._halves[1].shown = left, right
        except Exception as error:  # noqa: BLE001 - the light must not end its thread
            if str(error) != self.error:
                log.error("Keyboard light: %s", error)
            self.renew()
            self.error = str(error)
            self._retry_at = now + RETRY_S
            return RETRY_S
        self.error = ""
        return math.inf if all(half.shown == half.goal for half in self._halves) else FRAME_S
