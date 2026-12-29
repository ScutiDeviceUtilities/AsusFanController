"""What an AI agent may ask of ASUS Fan Controller. Stopping the engine and the switches for agents are left out."""

# No `from __future__ import annotations` here: calls are checked against the type hints at run time.
from collections.abc import Callable
from typing import Literal

from .agents.tools import Category, Tool, Waiting
from .config import MIN_RPM_SPAN
from .fan_state import FanState
from .web.bridge import ApiError, Later

INSTRUCTIONS = (
    "ASUS Fan Controller sets the fans of this ASUS laptop. Mode automatic leaves them to the motherboard and is the "
    "safe choice; custom follows the user's temperature curve; manual holds fixed speeds. Low manual speeds under load "
    "make the laptop hot. Go back to automatic when you are done, unless the user wants the change to stay. "
    "Fans are numbered from 0. Speeds are in percent; 0 hands that fan to the motherboard."
)


def answered(later: Later, result: Callable[[], dict]) -> Waiting:
    """Waits for the engine's reply, then answers with the new state."""
    replies: list[dict] = []
    later.start(replies.append)

    def finish() -> dict:
        error = replies[0].get("error")
        if error:
            raise ApiError(error["code"], error["message"])
        return result()

    return Waiting(lambda: bool(replies), finish)


def build_tools(fans: FanState, methods: dict[str, Callable]) -> list[Category]:
    """`methods` are the checked methods of app_api."""

    def engine() -> dict:
        if fans.engine is None:
            raise ApiError("offline", "The fan engine is not running.")
        return fans.engine

    def get_fans() -> dict:
        now = engine()
        return {
            "ready": now["ready"], "message": now["error"], "mode": now["mode"], "preset": now["preset"],
            "cpu_temp_c": now["temp"], "gpu_temp_c": now["gpuTemp"], "too_hot_all_fans_at_full_speed": now["heatGuard"],
            "fans": [
                {"fan": number, "rpm": fan["rpm"], "percent": fan["pct"], "percent_is_estimated": fan["estimated"]}
                for number, fan in enumerate(now["fans"])
            ],
        }

    def get_fan_settings() -> dict:
        now = engine()
        return {
            "presets": [{"name": p["name"], "speeds": p["speeds"], "built_in": p["builtin"]} for p in now["presets"]],
            "curve_temp_c_and_percent": now["curve"], "poll_ms": now["pollMs"],
            "min_rpm": now["minRpm"], "max_rpm": now["maxRpm"],
        }

    def set_fan_mode(mode: Literal["automatic", "custom"]) -> Waiting:
        return answered(methods["set_mode"](mode), get_fans)

    def set_fan_speed(fan: int, percent: int) -> Waiting:
        return answered(methods["set_speed"](fan, percent), get_fans)

    def apply_fan_preset(name: str) -> Waiting:
        return answered(methods["apply_preset"](name), get_fans)

    def save_fan_preset(name: str, speeds: list[int]) -> Waiting:
        return answered(methods["save_preset"](name, speeds), get_fan_settings)

    def delete_fan_preset(name: str) -> Waiting:
        return answered(methods["delete_preset"](name), get_fan_settings)

    def set_fan_curve(points: list[list[int]]) -> Waiting:
        return answered(methods["set_curve"](points), get_fan_settings)

    def set_poll_interval(ms: int) -> Waiting:
        return answered(methods["set_poll"](ms), get_fan_settings)

    def set_max_rpm(rpm: int) -> Waiting:
        lowest = max(0, min(engine()["minRpm"], rpm - MIN_RPM_SPAN))
        return answered(methods["set_rpm_range"](lowest, rpm), get_fan_settings)

    return [
        Category("read", "Read", "See temperature, fans and settings. Changes nothing.", [
            Tool("get_fans", "Fans now", "Mode, CPU and GPU temperature, and speed of every fan. No GPU "
                 "temperature: the GPU is off or not from NVIDIA.", get_fans, True),
            Tool("get_fan_settings", "Settings", "Presets, temperature curve, poll interval, lowest and highest RPM.",
                 get_fan_settings, True),
        ], on=True),
        Category("control", "Control fans", "Change mode, speed and preset.", [
            Tool("set_fan_mode", "Set the mode", "automatic: the motherboard decides. custom: follows the saved "
                 "temperature curve.", set_fan_mode),
            Tool("set_fan_speed", "Set a speed", "Holds one fan at a percent from 0 to 100 and changes to manual mode. "
                 "At 90 C all fans go to full speed until it cools down.", set_fan_speed),
            Tool("apply_fan_preset", "Use a preset", "Holds all fans at the speeds of a preset, by its name in "
                 "get_fan_settings.", apply_fan_preset),
        ]),
        Category("presets", "Presets", "Save and delete presets.", [
            Tool("save_fan_preset", "Save a preset", "One speed in percent per fan. Replaces a saved preset with the "
                 "same name.", save_fan_preset),
            Tool("delete_fan_preset", "Delete a preset", "Built-in presets cannot be deleted.", delete_fan_preset),
        ]),
        Category("settings", "Curve and settings", "Change the curve, poll interval and highest RPM.", [
            Tool("set_fan_curve", "Set the curve", "2 to 20 points of [temperature in C, percent], temperatures rising "
                 "from 0 to 100. The hotter of CPU and GPU counts. Replaces the saved curve. Below 20 percent counts "
                 "as 20, and from 90 C it is 100.",
                 set_fan_curve),
            Tool("set_poll_interval", "Set the poll interval", "How often the engine reads the temperature, 500 to "
                 "10000 ms.", set_poll_interval),
            Tool("set_max_rpm", "Set the highest RPM", "End of the dial, also used to estimate percent. 1000 to 20000.",
                 set_max_rpm),
        ]),
    ]
