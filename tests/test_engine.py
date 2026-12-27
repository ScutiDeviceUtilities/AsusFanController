import json
import threading

import pytest

from asusfancontrol.engine.engine import FanEngine
from asusfancontrol.engine.heat_guard import HeatGuard
from asusfancontrol.fan_control import FanControlError


class FakeFans:
    def __init__(self, count=2, temp=50):
        self.count, self.temp = count, temp
        self.calls = []
        self.fail = set()  # names of driver calls that fail

    def _check(self, name):
        if name in self.fail:
            raise FanControlError(f"{name} failed")

    def get_fan_count(self):
        self._check("count")
        return self.count

    def get_cpu_temp(self):
        self._check("temp")
        return self.temp

    def get_fan_speeds(self):
        self._check("speeds")
        return [3150] * self.count

    def set_fan_speed(self, fan, pct):
        self._check("write")
        self.calls.append((fan, pct))

    def set_auto(self):
        self._check("auto")
        self.calls.append("auto")

    def report(self):
        return {"model": "ROG"}


class FakeGpu:
    found = True
    temp = None


class Rig:
    """An engine driven by hand with a fake clock."""

    def __init__(self, path, fans=None, **config):
        self.now = 0.0
        self.fans = fans or FakeFans()
        self.path = path / "config.json"
        if config:
            self.path.write_text(json.dumps(config))
        self.gpu = FakeGpu()
        self.engine = FanEngine(self.fans, self.gpu, self.path, lambda *_: None, clock=lambda: self.now)
        self.engine._connect()
        self.engine._load()
        self.engine.step()

    @property
    def state(self):
        return self.engine.state()

    def do(self, method, **args):
        future = self.engine.submit(method, args)
        self.engine.step()
        return future.result(0)

    def poll(self, times=1, temp=None, gap=2.0):
        if temp is not None:
            self.fans.temp = temp
        for _ in range(times):
            self.now += gap
            self.engine.step()

    def new_calls(self):
        calls, self.fans.calls = self.fans.calls, []
        return calls


@pytest.fixture
def rig(tmp_path):
    rig = Rig(tmp_path)
    rig.new_calls()
    return rig


class TestStartAndStop:
    def test_hands_fans_back_before_anything_else(self, tmp_path):
        rig = Rig(tmp_path, last_mode="custom", curve_points=[[40, 30], [80, 70]])
        assert rig.fans.calls[0] == "auto"
        assert rig.state["mode"] == "custom"
        assert rig.fans.calls[1:] == [(0, 40), (1, 40)]

    def test_saved_manual_mode_starts_as_automatic(self, tmp_path):
        rig = Rig(tmp_path, last_mode="manual")
        assert rig.state["mode"] == "automatic"
        assert rig.fans.calls == ["auto"]

    @pytest.mark.parametrize("text", ["{", "[]", '{"curve_points": [["a", 1]]}', '{"presets": 5}', "\x00"])
    def test_broken_config_still_starts(self, tmp_path, text):
        (tmp_path / "config.json").write_text(text)
        assert Rig(tmp_path).state["ready"]

    def _run(self, tmp_path, fans):
        engine = FanEngine(fans, FakeGpu(), tmp_path / "c.json", lambda *_: None)
        errors = []

        def run():
            try:
                engine.run()
            except Exception as exc:
                errors.append(exc)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        return engine, thread, errors

    def test_stop_hands_fans_back_last_and_cancels_later_calls(self, tmp_path):
        fans = FakeFans()
        engine, thread, errors = self._run(tmp_path, fans)
        engine.submit("set_speed", {"fan": 0, "pct": 30}).result(5)
        engine.stop()
        thread.join(5)
        assert not thread.is_alive() and not errors
        assert (0, 30) in fans.calls and fans.calls[-1] == "auto"
        assert engine.submit("set_mode", {"mode": "custom"}).cancelled()

    def test_stop_during_a_slow_driver_call(self, tmp_path):
        inside, release = threading.Event(), threading.Event()

        class SlowFans(FakeFans):
            def set_fan_speed(self, fan, pct):
                inside.set()
                release.wait(5)
                super().set_fan_speed(fan, pct)

        fans = SlowFans()
        engine, thread, _ = self._run(tmp_path, fans)
        engine.submit("set_speed", {"fan": 0, "pct": 30})
        assert inside.wait(5)
        engine.stop()
        release.set()
        thread.join(5)
        assert fans.calls[-1] == "auto"

    def test_crash_hands_fans_back(self, tmp_path, monkeypatch):
        fans = FakeFans()
        monkeypatch.setattr(FanEngine, "step", lambda _self: 1 / 0)
        _, thread, errors = self._run(tmp_path, fans)
        thread.join(5)
        assert isinstance(errors[0], ZeroDivisionError)
        assert fans.calls[-1] == "auto"

    def test_failed_hand_back_is_reported(self, tmp_path, monkeypatch):
        monkeypatch.setattr("asusfancontrol.engine.engine.time.sleep", lambda _s: None)
        fans = FakeFans()
        engine, thread, errors = self._run(tmp_path, fans)
        engine.submit("set_speed", {"fan": 0, "pct": 30}).result(5)
        fans.fail = {"auto"}
        engine.stop()
        thread.join(5)
        assert isinstance(errors[0], FanControlError)


class TestDriverTrouble:
    @pytest.mark.parametrize("start", [("set_mode", {"mode": "custom"}), ("set_speed", {"fan": 0, "pct": 30})])
    def test_three_failed_polls_fall_back_to_automatic(self, rig, start):
        rig.do(start[0], **start[1])
        rig.fans.fail = {"temp"}
        rig.new_calls()
        rig.poll(2)
        assert rig.state["mode"] != "automatic" and "auto" not in rig.fans.calls
        rig.poll()
        assert rig.state["mode"] == "automatic" and rig.new_calls() == ["auto"]
        assert "switched to Automatic" in rig.state["error"]

    def test_fallback_retries_until_the_hand_back_works(self, rig):
        rig.do("set_speed", fan=0, pct=30)
        rig.fans.fail = {"temp", "auto"}
        rig.poll(5)
        rig.new_calls()
        rig.fans.fail = set()
        rig.poll()
        assert rig.new_calls() == ["auto"]

    @pytest.mark.parametrize("temp", [0, -1, 150, 2**40])
    def test_implausible_temperature_is_a_failure(self, rig, temp):
        rig.do("set_mode", mode="custom")
        rig.poll(3, temp=temp)
        assert rig.state["mode"] == "automatic"

    def test_one_good_poll_resets_the_count(self, rig):
        rig.do("set_mode", mode="custom")
        for _ in range(3):
            rig.fans.fail = {"temp"}
            rig.poll(2)
            rig.fans.fail = set()
            rig.poll()
        assert rig.state["mode"] == "custom" and rig.state["error"] == ""

    def test_failed_speed_write_is_sent_again(self, rig):
        rig.fans.fail = {"write"}
        rig.do("set_speed", fan=1, pct=40)
        rig.fans.fail = set()
        rig.new_calls()
        rig.engine.step()
        assert rig.new_calls() == [(1, 40)]

    def test_late_driver(self, tmp_path):
        fans = FakeFans()
        fans.fail = {"count"}
        rig = Rig(tmp_path, fans, last_mode="custom")
        assert not rig.state["ready"] and rig.state["error"]
        fans.fail = set()
        rig.poll(gap=5)
        assert rig.state["ready"] and rig.state["error"] == ""
        assert fans.calls[0] == "auto" and len(fans.calls) == 3


class TestControl:
    def test_custom_curve_moves_all_fans(self, rig):
        rig.do("set_curve", points=[[40, 20], [80, 100]])
        rig.do("set_mode", mode="custom")
        assert rig.new_calls() == [(0, 40), (1, 40)]
        rig.poll(4, temp=70)
        assert rig.new_calls()[-2:] == [(0, 80), (1, 80)]

    def test_critical_temperature_overrides_a_quiet_curve(self, rig):
        rig.do("set_curve", points=[[0, 20], [100, 20]])
        rig.do("set_mode", mode="custom")
        rig.new_calls()
        rig.poll(4, temp=90)
        assert rig.new_calls() == [(0, 100), (1, 100)]

    def test_the_curve_follows_the_hotter_chip(self, rig):
        rig.do("set_curve", points=[[40, 20], [80, 100]])
        rig.gpu.temp = 70
        rig.do("set_mode", mode="custom")
        assert rig.new_calls() == [(0, 80), (1, 80)]
        assert (rig.state["temp"], rig.state["gpuTemp"]) == (50, 70)
        rig.gpu.temp = None  # asleep
        rig.poll(60)
        assert rig.new_calls()[-2:] == [(0, 40), (1, 40)]

    def test_the_heat_guard_ignores_the_gpu(self, rig):
        rig.do("apply_preset", name="Silent")
        rig.gpu.temp = 95
        rig.poll()
        assert not rig.state["heatGuard"]

    @pytest.mark.parametrize("start", [("set_mode", {"mode": "custom"}), ("apply_preset", {"name": "Balanced"})])
    def test_speeds_are_repeated_every_30_seconds(self, rig, start):
        rig.do("set_curve", points=[[0, 50], [100, 50]])
        rig.do(start[0], **start[1])
        rig.new_calls()
        rig.poll(14)
        assert rig.new_calls() == []
        rig.poll(2)
        assert rig.new_calls() == [(0, 50), (1, 50)]

    def test_a_repeat_keeps_the_heat_guard_and_leaves_automatic_alone(self, rig):
        rig.poll(40)
        assert rig.new_calls() == []
        rig.do("apply_preset", name="Silent")
        rig.poll(temp=95)
        rig.new_calls()
        rig.poll(10)
        assert rig.new_calls() == [(0, 100), (1, 100)]

    def test_only_the_newest_speed_is_sent(self, rig):
        for pct in (30, 40, 50):
            rig.engine.submit("set_speed", {"fan": 0, "pct": pct})
        rig.engine.step()
        assert rig.new_calls() == [(0, 50)]
        assert rig.state["mode"] == "manual"

    def test_automatic_drops_unsent_speeds(self, rig):
        rig.engine.submit("set_speed", {"fan": 0, "pct": 30})
        rig.engine.submit("set_mode", {"mode": "automatic"})
        rig.engine.step()
        assert rig.new_calls() == ["auto"]

    def test_heat_guard_holds_until_cool_then_restores(self, rig):
        rig.do("apply_preset", name="Silent")
        rig.new_calls()
        rig.poll(temp=90)
        assert rig.new_calls() == [(0, 100), (1, 100)] and rig.state["heatGuard"]
        rig.do("set_speed", fan=0, pct=45)
        rig.poll(temp=85)
        assert rig.new_calls() == [] and rig.state["heatGuard"]
        rig.poll(temp=79)
        assert rig.new_calls() == [(0, 45), (1, 30)] and not rig.state["heatGuard"]

    def test_heat_guard_gives_an_untouched_fan_back_to_the_ec(self, rig):
        rig.do("set_speed", fan=0, pct=30)
        rig.poll(temp=95)
        rig.new_calls()
        rig.poll(temp=60)
        assert rig.new_calls() == ["auto", (0, 30)]

    def test_manual_mode_chosen_while_hot_never_sends_the_low_speed(self, rig):
        rig.poll(temp=95)
        rig.new_calls()
        rig.do("apply_preset", name="Silent")
        assert rig.new_calls() == [(0, 100), (1, 100)]

    def test_speeds_are_sent_again_after_sleep(self, rig):
        rig.do("apply_preset", name="Balanced")
        rig.new_calls()
        rig.poll()
        assert rig.new_calls() == []
        rig.poll(gap=3600)
        assert rig.new_calls() == [(0, 50), (1, 50)]

    def test_state_estimates_only_unknown_speeds(self, rig):
        assert rig.state["fans"][0] == {"rpm": 3150, "pct": 50, "estimated": True}
        rig.do("set_speed", fan=0, pct=70)
        assert rig.state["fans"][0] == {"rpm": 3150, "pct": 70, "estimated": False}

    def test_report_is_answered(self, rig):
        assert rig.do("report") == {"model": "ROG"}

    def test_changes_survive_a_restart(self, rig, tmp_path):
        rig.do("save_preset", name="Mine", speeds=[35, 45])
        rig.do("set_curve", points=[[30, 25], [70, 90]])
        rig.do("set_mode", mode="custom")
        again = Rig(tmp_path).state
        assert again["mode"] == "custom" and again["curve"] == [[30, 25], [70, 90]]
        assert {"name": "Mine", "speeds": [35, 45], "builtin": False} in again["presets"]


def test_heat_guard_limits():
    guard = HeatGuard()
    assert [guard.update(t) for t in (89, 90, 80, 79, 85)] == [False, True, True, False, False]
