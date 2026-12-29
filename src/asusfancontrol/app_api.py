"""What the pages may ask of the app: the bridge methods of ASUS Fan Controller."""

# No `from __future__ import annotations` here: the bridge checks calls against the type hints at run time.
import logging
from collections.abc import Callable
from functools import partial
from typing import Any, Literal

from .engine_client import EngineClient
from .fan_state import FanState
from .history import History
from .web.bridge import ApiError, Later

log = logging.getLogger(__name__)


def build_methods(client: EngineClient, fans: FanState, history: History, autostart: Any) -> dict[str, Callable]:
    """`autostart` is the module of that name or a stand-in. The engine checks the values itself."""

    def ask(method: str, **args: Any) -> Later:
        return Later(partial(client.call, method, args))

    def report() -> Later:
        return ask("report")

    def set_mode(mode: Literal["automatic", "custom"]) -> Later:
        return ask("set_mode", mode=mode)

    def set_speed(fan: int, pct: int) -> Later:
        return ask("set_speed", fan=fan, pct=pct)

    def apply_preset(name: str) -> Later:
        return ask("apply_preset", name=name)

    def save_preset(name: str, speeds: list[int]) -> Later:
        return ask("save_preset", name=name, speeds=speeds)

    def delete_preset(name: str) -> Later:
        return ask("delete_preset", name=name)

    def set_curve(points: list[list[float]]) -> Later:
        return ask("set_curve", points=points)

    def set_poll(ms: int) -> Later:
        return ask("set_poll", ms=ms)

    def set_rpm_range(lowest: int, highest: int) -> Later:
        return ask("set_rpm_range", lowest=lowest, highest=highest)

    def detect_rpm(on: bool) -> Later:
        return ask("detect_rpm", on=on)

    def set_lighting(enabled: bool, source: Literal["cpu", "gpu", "auto"], transition: bool, brightness: int,
                     own: bool, ranges: list[list], gauge: list[list]) -> Later:
        return ask("set_lighting", enabled=enabled, source=source, transition=transition, brightness=brightness,
                   own=own, ranges=ranges, gauge=gauge)

    def settings() -> dict:
        return {"autostart": autostart.is_enabled()}

    start_with_windows = autostart

    def save_settings(autostart: bool) -> None:
        if autostart == start_with_windows.is_enabled():
            return
        try:
            start_with_windows.set_enabled(autostart)
        except OSError as error:
            log.error("Start with Windows failed: %s", error)
            raise ApiError("failed", "Windows would not save this setting.") from None

    # `stop` is not here on purpose: only the installer ends the engine.
    return {
        "state": fans.view,
        "history": history.view,
        "report": report,
        "set_mode": set_mode,
        "set_speed": set_speed,
        "apply_preset": apply_preset,
        "save_preset": save_preset,
        "delete_preset": delete_preset,
        "set_curve": set_curve,
        "set_poll": set_poll,
        "set_rpm_range": set_rpm_range,
        "detect_rpm": detect_rpm,
        "set_lighting": set_lighting,
        "settings": settings,
        "save_settings": save_settings,
    }
