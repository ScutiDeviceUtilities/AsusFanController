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

    def paint(self, color: Color) -> None: ...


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


class KeyboardLight:
    def __init__(self, keyboard: Keyboard, clock: Callable[[], float]) -> None:
        self._keyboard = keyboard
        self._clock = clock
        self.error = ""
        self.off()

    def off(self) -> None:
        """Leave the keyboard as it is."""
        self.error = ""
        self._range: int | None = None
        self._goal: Color | None = None
        self.renew()

    def renew(self) -> None:
        """Send everything again: the keyboard may have forgotten it."""
        self._shown: Color | None = None
        self._start = self._goal
        self._since = self._retry_at = self._clock()

    def follow(self, light: Lighting, temp: int, changed: bool = False) -> None:
        """`changed`: the user changed a setting, which shows at once."""
        if light.own:
            self._range = range_at(light.ranges, temp, None if changed else self._range)
            goal = dimmed(light.ranges[self._range][1], light.brightness)
        else:
            goal = blended(light.gauge, temp, light.brightness)
        if goal == self._goal:
            return
        self._goal = goal
        self._start = goal
        if light.transition and not changed and self._shown:
            step = max(abs(a - b) for a, b in zip(self._shown, goal, strict=True))
            if light.own or step > SMALL_STEP:
                self._start = self._shown
        self._since = self._clock()

    def step(self) -> float:
        """Send the colour that is due. Returns the seconds until the next one."""
        if self._goal is None or self._start is None or self._shown == self._goal:
            return math.inf
        now = self._clock()
        if now < self._retry_at:
            return self._retry_at - now
        color = mixed(self._start, self._goal, min(1.0, (now - self._since) / FADE_S))
        try:
            if self._shown is None:
                self._keyboard.light_up()
            if color != self._shown:
                self._keyboard.paint(color)
        except Exception as error:  # noqa: BLE001 - the light must not end its thread
            if str(error) != self.error:
                log.error("Keyboard light: %s", error)
            self.renew()
            self.error = str(error)
            self._retry_at = now + RETRY_S
            return RETRY_S
        self._shown = color
        self.error = ""
        return math.inf if color == self._goal else FRAME_S
