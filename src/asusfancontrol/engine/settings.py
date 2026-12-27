"""The engine's saved settings: presets, curve, poll interval, highest RPM."""

from __future__ import annotations

import logging
from pathlib import Path

from ..config import AppConfig, Mode, Preset, load_config, save_config
from ..curve import CurveController, FanCurve
from ..presets import builtin_presets

log = logging.getLogger(__name__)

HOTTEST_POINT_C = 150


def _usable_curve(points: list[tuple[float, int]]) -> list[tuple[float, int]]:
    """Saved points as numbers the driver accepts. Raises when they can't be."""
    curve = [(float(temp), round(speed)) for temp, speed in points]
    if not curve or not all(0 <= temp <= HOTTEST_POINT_C for temp, _ in curve):
        raise ValueError("unusable curve")
    return curve


class EngineSettings:
    def __init__(self, path: Path) -> None:
        self._path = path
        self.config = AppConfig.default()

    def load(self) -> None:
        """Never raises: a broken file gives the defaults."""
        try:
            config = load_config(self._path)
            config.presets = [p for p in config.presets if isinstance(p.name, str) and not p.builtin]
        except Exception:  # noqa: BLE001 - a broken file must not stop the engine
            log.exception("Config unreadable; using defaults")
            config = AppConfig.default()
        try:
            config.curve_points = _usable_curve(config.curve_points)
        except (TypeError, ValueError, OverflowError):
            log.warning("Saved curve unusable; using the default curve")
            config.curve_points = AppConfig.default().curve_points
        self.config = config

    def save(self, mode: Mode) -> bool:
        self.config.last_mode = mode
        try:
            save_config(self._path, self.config)
        except (OSError, ValueError):
            log.exception("Could not save the settings")
            return False
        return True

    def new_curve(self) -> CurveController:
        return CurveController(FanCurve(list(self.config.curve_points)))

    def presets(self, fan_count: int) -> list[Preset]:
        return builtin_presets(fan_count) + self.config.presets

    def put_preset(self, name: str, speeds: list[int]) -> None:
        self.drop_preset(name)
        self.config.presets.append(Preset(name=name, speeds=dict(enumerate(speeds))))

    def drop_preset(self, name: str) -> None:
        self.config.presets = [p for p in self.config.presets if p.name != name]
