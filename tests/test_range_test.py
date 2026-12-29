import json

import pytest

from asusfancontrol.config import load_config
from test_engine import FakeFans, Rig


class TurningFans(FakeFans):
    """Move by up to 500 RPM per reading, as real fans do not jump."""

    lowest, highest = [2630, 2710], [6510, 6640]

    def __init__(self):
        super().__init__()
        self.rpms, self.pcts = [4000, 4000], [0, 0]

    def set_auto(self):
        super().set_auto()
        self.pcts = [0, 0]

    def set_fan_speed(self, fan, pct):
        super().set_fan_speed(fan, pct)
        self.pcts[fan] = pct

    def get_fan_speeds(self):
        self._check("speeds")
        for fan, pct in enumerate(self.pcts):
            goal = self.highest[fan] if pct == 100 else self.lowest[fan]
            self.rpms[fan] += max(-500, min(500, goal - self.rpms[fan]))
        return list(self.rpms)


@pytest.fixture
def rig(tmp_path):
    return Rig(tmp_path, TurningFans())


def until_highest(rig):
    rig.do("detect_rpm", on=True)
    assert rig.state["detecting"] == "lowest"
    rig.poll(35, gap=1)
    assert rig.state["detecting"] == "highest" and rig.fans.pcts == [100, 100]


def test_finds_and_saves_the_range(rig):
    until_highest(rig)
    rig.poll(30, gap=1)
    assert (rig.state["detecting"], rig.state["minRpm"], rig.state["maxRpm"]) == (None, 2600, 6700)
    assert load_config(rig.path).min_fan_rpm == 2600
    assert rig.state["mode"] == "automatic" and rig.fans.calls[-1] == "auto"


def test_a_stopped_fan_does_not_count(rig):
    rig.fans.lowest = [0, 2710]
    until_highest(rig)
    rig.poll(30, gap=1)
    assert rig.state["minRpm"] == 2700


def test_fans_that_stay_the_same_keep_the_old_range(rig):
    rig.fans.highest = rig.fans.lowest
    until_highest(rig)
    rig.poll(30, gap=1)
    assert (rig.state["minRpm"], rig.state["maxRpm"]) == (3000, 6300)
    assert "could not be detected" in rig.state["error"]


def test_stop_gives_the_old_speeds_back(rig):
    rig.do("set_speed", fan=0, pct=40)
    until_highest(rig)
    rig.do("detect_rpm", on=False)
    assert rig.fans.pcts == [40, 0] and rig.state["mode"] == "manual"
    assert [fan["estimated"] for fan in rig.state["fans"]] == [False, True]


@pytest.mark.parametrize("change, pcts", [
    (("set_speed", {"fan": 1, "pct": 50}), [0, 50]),
    (("set_mode", {"mode": "automatic"}), [0, 0]),
    (("apply_preset", {"name": "Balanced"}), [50, 50]),
])
def test_a_change_by_the_user_ends_the_test(rig, change, pcts):
    until_highest(rig)
    rig.do(change[0], **change[1])
    assert rig.state["detecting"] is None and rig.fans.pcts == pcts


def test_the_curve_goes_on_after_the_test(rig):
    rig.do("set_curve", points=[[0, 50], [100, 50]])
    rig.do("set_mode", mode="custom")
    until_highest(rig)
    rig.poll(30, gap=1)
    assert rig.state["mode"] == "custom" and rig.fans.pcts == [50, 50]


@pytest.mark.parametrize("trouble", ["speeds", "sleep"])
def test_trouble_ends_full_speed(rig, trouble):
    until_highest(rig)
    if trouble == "speeds":
        rig.fans.fail = {"speeds"}
        rig.poll(3, gap=1)
    else:
        rig.poll(gap=3600)
    assert rig.state["detecting"] is None and rig.fans.pcts == [0, 0]
    assert "could not be detected" in rig.state["error"]


def test_lost_readings_in_manual_mode_go_straight_to_automatic(rig):
    rig.do("set_speed", fan=0, pct=20)
    until_highest(rig)
    rig.fans.fail = {"temp"}
    rig.poll(3, gap=1)
    assert rig.state["mode"] == "automatic" and rig.fans.pcts == [0, 0]


def test_a_hot_cpu_keeps_full_speed_after_the_test(rig):
    rig.do("set_speed", fan=0, pct=20)
    until_highest(rig)
    rig.fans.temp = 95
    while rig.state["detecting"]:
        rig.poll(gap=1)
    assert rig.state["heatGuard"] and rig.fans.pcts == [100, 100]


def test_the_test_starts_from_the_firmware_also_when_hot(rig):
    rig.do("set_speed", fan=0, pct=20)
    rig.poll(temp=95)
    assert rig.state["heatGuard"]
    rig.do("detect_rpm", on=True)
    assert rig.fans.pcts == [0, 0] and not rig.state["heatGuard"]
    rig.do("detect_rpm", on=False)
    assert rig.state["heatGuard"] and rig.fans.pcts == [100, 100]


@pytest.mark.parametrize("saved, lowest", [
    ({"max_fan_rpm": 7000}, 3000), ({"max_fan_rpm": 2500, "min_fan_rpm": 3000}, 2000), ({"min_fan_rpm": "x"}, 3000),
])
def test_the_lowest_speed_in_the_file_always_fits(tmp_path, saved, lowest):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(saved))
    assert load_config(path).min_fan_rpm == lowest
