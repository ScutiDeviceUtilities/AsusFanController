import json
from concurrent.futures import Future

import pytest

from asusfancontrol.engine import commands
from asusfancontrol.engine.commands import BrokenLine, CommandError, handle_line, run_command


class FakeEngine:
    def __init__(self, ready=True, presets=()):
        self.ready, self.saved = ready, list(presets)
        self.sent, self.stopped = [], False
        self.result = lambda future: future.set_result(None)

    def state(self):
        presets = [{"name": "Silent", "speeds": [30, 30], "builtin": True}]
        presets += [{"name": n, "speeds": [1, 2], "builtin": False} for n in self.saved]
        return {"ready": self.ready, "fans": [{}, {}] if self.ready else [], "presets": presets}

    def stop(self):
        self.stopped = True

    def submit(self, method, args):
        self.sent.append((method, args))
        future = Future()
        self.result(future)
        return future


LIGHT = {"enabled": True, "source": "cpu", "transition": True, "brightness": 80, "own": False,
         "ranges": [[0, "#0050ff"], [50, "#00ff40"]], "gauge": [[40, "#00d060"], [90, "#ff0000"]]}
GOOD = [
    ("set_lighting", LIGHT),
    ("report", {}),
    ("set_mode", {"mode": "custom"}),
    ("set_speed", {"fan": 1, "pct": 0}),
    ("set_speed", {"fan": 0, "pct": 100}),
    ("apply_preset", {"name": "Silent"}),
    ("delete_preset", {"name": "Mine"}),
    ("save_preset", {"name": "Mine", "speeds": [0, 100]}),
    ("set_curve", {"points": [[0, 0], [60.5, 50], [100, 100]]}),
    ("set_poll", {"ms": 500}),
    ("set_rpm_range", {"lowest": 19500, "highest": 20000}),
    ("detect_rpm", {"on": True}),
]
BAD = [
    ("set_lighting", {"enabled": True}),
    ("set_lighting", {**LIGHT, "enabled": 1}),
    ("set_lighting", {**LIGHT, "source": ["cpu"]}),
    ("set_lighting", {**LIGHT, "brightness": 101}),
    ("set_lighting", {**LIGHT, "ranges": LIGHT["ranges"][:1]}),
    ("set_lighting", {**LIGHT, "ranges": [[n, "#0050ff"] for n in range(9)]}),
    ("set_lighting", {**LIGHT, "ranges": [[1, "#0050ff"], [50, "#00ff40"]]}),
    ("set_lighting", {**LIGHT, "ranges": [[0, "#0050ff"], [50, "#00ff401"]]}),
    ("set_lighting", {**LIGHT, "gauge": [[40, "#00d060"], [40, "#ff0000"]]}),
    ("set_lighting", {**LIGHT, "gauge": [[40, "#00d060"], [101, "#ff0000"]]}),
    ("nope", {}),
    (None, {}),
    ("set_mode", {"mode": "manual"}),
    ("set_mode", {"mode": ["custom"]}),
    ("set_mode", {}),
    ("set_mode", {"mode": "custom", "extra": 1}),
    ("set_mode", []),
    ("set_speed", {"fan": 2, "pct": 50}),
    ("set_speed", {"fan": -1, "pct": 50}),
    ("set_speed", {"fan": True, "pct": 50}),
    ("set_speed", {"fan": 0, "pct": 101}),
    ("set_speed", {"fan": 0, "pct": 50.0}),
    ("apply_preset", {"name": "Gone"}),
    ("delete_preset", {"name": "Silent"}),
    ("save_preset", {"name": "silent", "speeds": [1, 2]}),
    ("save_preset", {"name": " ", "speeds": [1, 2]}),
    ("save_preset", {"name": "x" * 41, "speeds": [1, 2]}),
    ("save_preset", {"name": "a\nb", "speeds": [1, 2]}),
    ("save_preset", {"name": "x", "speeds": [1]}),
    ("save_preset", {"name": "x", "speeds": [1, True]}),
    ("set_curve", {"points": [[50, 50]]}),
    ("set_curve", {"points": [[i, 50] for i in range(21)]}),
    ("set_curve", {"points": [[50, 50], [50, 60]]}),
    ("set_curve", {"points": [[0, 50], [101, 60]]}),
    ("set_curve", {"points": [[0, 50], [float("nan"), 60]]}),
    ("set_curve", {"points": [[0, 50], [10, 60.5]]}),
    ("set_curve", {"points": [[0, 50], 7]}),
    ("set_poll", {"ms": 499}),
    ("set_rpm_range", {"lowest": 0, "highest": 999}),
    ("set_rpm_range", {"lowest": 5600, "highest": 6000}),
    ("detect_rpm", {"on": 1}),
]


@pytest.mark.parametrize("method, args", GOOD)
def test_good_command_reaches_the_engine(method, args):
    engine = FakeEngine(presets=["Mine"])
    assert run_command(engine, method, args) is None
    assert engine.sent == [(method, args)]


@pytest.mark.parametrize("method, args", BAD)
def test_bad_command_never_reaches_the_engine(method, args):
    engine = FakeEngine(presets=["Mine"])
    with pytest.raises(CommandError) as error:
        run_command(engine, method, args)
    assert error.value.code == "bad_request" and engine.sent == []


def test_preset_limit_still_allows_replacing():
    engine = FakeEngine(presets=[f"p{i}" for i in range(30)])
    run_command(engine, "save_preset", {"name": "p3", "speeds": [1, 2]})
    with pytest.raises(CommandError):
        run_command(engine, "save_preset", {"name": "new", "speeds": [1, 2]})


def test_not_ready_is_busy_but_mode_works():
    engine = FakeEngine(ready=False)
    with pytest.raises(CommandError) as error:
        run_command(engine, "set_speed", {"fan": 0, "pct": 50})
    assert error.value.code == "busy"
    run_command(engine, "set_mode", {"mode": "automatic"})


def test_stop_does_not_wait_for_the_engine_thread():
    engine = FakeEngine()
    run_command(engine, "stop", {})
    assert engine.stopped and engine.sent == []


@pytest.mark.parametrize(
    "result, code",
    [
        (lambda f: f.cancel(), "offline"),
        (lambda f: f.set_exception(RuntimeError("secret detail")), "failed"),
        (lambda f: None, "busy"),
    ],
)
def test_engine_trouble_is_answered_without_details(monkeypatch, result, code):
    monkeypatch.setattr(commands, "REPLY_TIMEOUT_S", 0.01)
    engine = FakeEngine()
    engine.result = result
    line = b'{"id": 4, "method": "set_mode", "args": {"mode": "custom"}}'
    answer = json.loads(handle_line(engine, line))
    assert answer["id"] == 4 and answer["error"]["code"] == code
    assert "secret" not in answer["error"]["message"]


@pytest.mark.parametrize("line", [b"", b"x", b"[]", b"{}", b'{"id": true}', b'{"id": "1"}', b"\xff", b"[" * 9000])
def test_broken_line_closes_the_client(line):
    with pytest.raises(BrokenLine):
        handle_line(FakeEngine(), line)
