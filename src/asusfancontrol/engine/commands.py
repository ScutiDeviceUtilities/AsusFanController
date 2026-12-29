"""Checks every command from the pipe before it reaches the engine."""

from __future__ import annotations

import json
import logging
from concurrent.futures import CancelledError, Future
from typing import Any, Callable, Protocol

from ..config import MAX_POLL_INTERVAL_MS, MAX_RPM, MIN_HIGHEST_RPM, MIN_POLL_INTERVAL_MS, MIN_RPM_SPAN
from ..lighting import CHECKS
from ..presets import builtin_presets
from .wire import encode_line

log = logging.getLogger(__name__)

MAX_SAVED_PRESETS = 30
MAX_NAME = 40
# Shorter than the 30 s after which a page gives up on its call.
REPLY_TIMEOUT_S = 15.0

Args = dict[str, Any]
State = dict[str, Any]


class CommandError(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


class BrokenLine(Exception):
    """The line is not a command at all; its client must be closed."""


class Engine(Protocol):
    def state(self) -> State: ...

    def stop(self) -> None: ...

    def submit(self, method: str, args: Args) -> Future: ...


def _bad(message: str) -> CommandError:
    return CommandError("bad_request", message)


def _whole(value: Any, low: int, high: int, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise _bad(f"{what} must be a whole number from {low} to {high}.")
    return value


def _fan_count(state: State) -> int:
    if not state["ready"]:
        raise CommandError("busy", "The fan driver is not ready yet.")
    return len(state["fans"])


def _no_args(_args: Args, _state: State) -> None:
    pass


def _mode(args: Args, _state: State) -> None:
    if args["mode"] not in ("automatic", "custom"):
        raise _bad("The mode must be automatic or custom.")


def _speed(args: Args, state: State) -> None:
    _whole(args["fan"], 0, _fan_count(state) - 1, "The fan")
    _whole(args["pct"], 0, 100, "The speed")


def _known_preset(args: Args, state: State) -> None:
    if not any(p["name"] == args["name"] for p in state["presets"]):
        raise _bad("There is no preset with this name.")


def _apply_preset(args: Args, state: State) -> None:
    _fan_count(state)
    _known_preset(args, state)


def _delete_preset(args: Args, state: State) -> None:
    _known_preset(args, state)
    if all(p["builtin"] for p in state["presets"] if p["name"] == args["name"]):
        raise _bad("A built-in preset cannot be deleted.")


def _save_preset(args: Args, state: State) -> None:
    name, speeds = args["name"], args["speeds"]
    # isprintable also refuses broken Unicode, which could not be saved.
    if not isinstance(name, str) or not name.strip() or len(name) > MAX_NAME or not name.isprintable():
        raise _bad(f"The name must have 1 to {MAX_NAME} characters.")
    if name.casefold() in {p.name.casefold() for p in builtin_presets(0)}:
        raise _bad("This name belongs to a built-in preset.")
    fans = _fan_count(state)
    if not isinstance(speeds, list) or len(speeds) != fans:
        raise _bad("A preset needs one speed per fan.")
    for speed in speeds:
        _whole(speed, 0, 100, "The speed")
    saved = {p["name"] for p in state["presets"] if not p["builtin"]}
    if name not in saved and len(saved) >= MAX_SAVED_PRESETS:
        raise _bad(f"At most {MAX_SAVED_PRESETS} presets can be saved.")


def _curve(args: Args, _state: State) -> None:
    points = args["points"]
    if not isinstance(points, list) or not 2 <= len(points) <= 20:
        raise _bad("The curve needs 2 to 20 points.")
    last = -1.0
    for point in points:
        if not isinstance(point, list) or len(point) != 2:
            raise _bad("A curve point is a temperature and a speed.")
        temp, speed = point
        # Written so that NaN is refused too.
        if isinstance(temp, bool) or not isinstance(temp, (int, float)) or not 0 <= temp <= 100:
            raise _bad("A curve temperature must be from 0 to 100.")
        if temp <= last:
            raise _bad("The curve temperatures must rise.")
        _whole(speed, 0, 100, "The speed")
        last = temp


def _poll(args: Args, _state: State) -> None:
    _whole(args["ms"], MIN_POLL_INTERVAL_MS, MAX_POLL_INTERVAL_MS, "The poll interval")


def _rpm_range(args: Args, _state: State) -> None:
    highest = _whole(args["highest"], MIN_HIGHEST_RPM, MAX_RPM, "The highest RPM")
    _whole(args["lowest"], 0, highest - MIN_RPM_SPAN, "The lowest RPM")


def _detect_rpm(args: Args, state: State) -> None:
    if not isinstance(args["on"], bool):
        raise _bad("on must be true or false.")
    _fan_count(state)


def _lighting(args: Args, _state: State) -> None:
    for name, (good, message) in CHECKS.items():
        if not good(args[name]):
            raise _bad(message)


# method: (argument names, check)
COMMANDS: dict[str, tuple[set[str], Callable[[Args, State], None]]] = {
    "state": (set(), _no_args),
    "report": (set(), _no_args),
    "stop": (set(), _no_args),
    "set_mode": ({"mode"}, _mode),
    "set_speed": ({"fan", "pct"}, _speed),
    "apply_preset": ({"name"}, _apply_preset),
    "delete_preset": ({"name"}, _delete_preset),
    "save_preset": ({"name", "speeds"}, _save_preset),
    "set_curve": ({"points"}, _curve),
    "set_poll": ({"ms"}, _poll),
    "set_rpm_range": ({"lowest", "highest"}, _rpm_range),
    "detect_rpm": ({"on"}, _detect_rpm),
    "set_lighting": (set(CHECKS), _lighting),
}


def run_command(engine: Engine, method: Any, args: Any) -> Any:
    """Check and run one command. Raises CommandError."""
    command = COMMANDS.get(method) if isinstance(method, str) else None
    if command is None:
        raise _bad("Unknown method.")
    names, check = command
    if not isinstance(args, dict) or set(args) != names:
        raise _bad("Wrong arguments for this method.")
    state = engine.state()
    check(args, state)
    # These two must work even while the engine thread waits for the driver.
    if method == "state":
        return state
    if method == "stop":
        engine.stop()
        return None

    future = engine.submit(method, args)
    try:
        return future.result(REPLY_TIMEOUT_S)
    except CancelledError:
        raise CommandError("offline", "The fan engine is stopping.") from None
    except TimeoutError:
        future.cancel()  # a change that comes true much later would surprise the user
        raise CommandError("busy", "The fan driver is not answering.") from None
    except Exception:  # noqa: BLE001 - details go to the log only
        log.exception("Command %s failed", method)
        raise CommandError("failed", "The fan engine could not do this.") from None


def handle_line(engine: Engine, line: bytes) -> bytes:
    """Answer one line from a client. Raises BrokenLine."""
    try:
        request = json.loads(line)
    except (ValueError, RecursionError):
        raise BrokenLine("not JSON") from None
    if not isinstance(request, dict):
        raise BrokenLine("not an object")
    call_id = request.get("id")
    if isinstance(call_id, bool) or not isinstance(call_id, int):
        raise BrokenLine("no call id")
    try:
        value = run_command(engine, request.get("method"), request.get("args", {}))
    except CommandError as exc:
        return encode_line({"id": call_id, "error": {"code": exc.code, "message": str(exc)}})
    return encode_line({"id": call_id, "ok": value})
