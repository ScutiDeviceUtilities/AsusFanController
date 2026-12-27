"""Manual-mode safety: full speed when the CPU gets too hot."""

from __future__ import annotations

HOT_C = 90
COOL_C = 80


class HeatGuard:
    def __init__(self) -> None:
        self.active = False

    def update(self, temp: float) -> bool:
        """True while the fans must run at 100 %."""
        self.active = temp >= HOT_C or (self.active and temp >= COOL_C)
        return self.active

    def reset(self) -> None:
        self.active = False
