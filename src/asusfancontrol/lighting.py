"""What the user can choose for the keyboard light and the colours of the gauges."""

from __future__ import annotations

import re
from dataclasses import dataclass, field, fields
from typing import Any

SOURCES = ("cpu", "gpu", "auto")
# First temperature and colour of each range; the last one has no end.
DEFAULT_RANGES = [(0, "#0050ff"), (50, "#00ff40"), (65, "#ffd000"), (75, "#ff5000"), (85, "#ff0000")]
# Temperature at which each colour of the gauges is pure. In between they blend.
DEFAULT_GAUGE = [(50, "#00d060"), (65, "#ffc800"), (75, "#ff6a00"), (85, "#ff0000")]
MIN_RANGES, MAX_RANGES = 2, 8
MAX_START_C = 100

_COLOR = re.compile(r"#[0-9a-fA-F]{6}")


@dataclass
class Lighting:
    enabled: bool = False
    source: str = "cpu"
    transition: bool = True
    brightness: int = 100
    # False: the keyboard has the colours of the gauges, not its own ranges.
    own: bool = False
    ranges: list[tuple[int, str]] = field(default_factory=lambda: list(DEFAULT_RANGES))
    gauge: list[tuple[int, str]] = field(default_factory=lambda: list(DEFAULT_GAUGE))


def _whole(value: Any, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high


def _good_colors(value: Any) -> bool:
    if not isinstance(value, list) or not MIN_RANGES <= len(value) <= MAX_RANGES:
        return False
    if not all(isinstance(one, (list, tuple)) and len(one) == 2 for one in value):
        return False
    if not all(_whole(start, 0, MAX_START_C) and isinstance(color, str) and _COLOR.fullmatch(color)
               for start, color in value):
        return False
    starts = [start for start, _ in value]
    return all(low < high for low, high in zip(starts, starts[1:], strict=False))


def _good_ranges(value: Any) -> bool:
    return _good_colors(value) and value[0][0] == 0


CHECKS = {
    "enabled": (lambda value: isinstance(value, bool), "The light must be on or off."),
    "source": (lambda value: isinstance(value, str) and value in SOURCES, "The light follows cpu, gpu or auto."),
    "transition": (lambda value: isinstance(value, bool), "Smooth colour changes must be on or off."),
    "brightness": (lambda value: _whole(value, 0, 100), "The brightness must be a whole number from 0 to 100."),
    "own": (lambda value: isinstance(value, bool), "The keyboard has its own colours or those of the gauges."),
    "ranges": (_good_ranges, f"The light needs {MIN_RANGES} to {MAX_RANGES} ranges of a temperature and a colour. "
               f"The first starts at 0 and the others rise to at most {MAX_START_C}."),
    "gauge": (_good_colors, f"The gauges need {MIN_RANGES} to {MAX_RANGES} colours with rising temperatures from 0 to "
              f"{MAX_START_C}."),
}


def saved_lighting(data: Any) -> Lighting:
    """A wrong or missing value gives its default."""
    if not isinstance(data, dict):
        return Lighting()
    names = [one.name for one in fields(Lighting)]
    return Lighting(**{name: data[name] for name in names if name in data and CHECKS[name][0](data[name])})
