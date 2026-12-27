import json

import pytest

from asusfancontrol.aura import MAX_SEARCHES, AuraError, AuraKeyboard
from asusfancontrol.config import AppConfig, load_config, save_config
from asusfancontrol.gpu_sensor import GpuSensor
from asusfancontrol.keyboard_light import blended, dimmed, range_at
from asusfancontrol.light_worker import LightWorker
from asusfancontrol.lighting import DEFAULT_GAUGE, DEFAULT_RANGES, Lighting, saved_lighting

BLUE, GREEN, RED = (0, 0, 255), (0, 255, 0), (255, 0, 0)
RANGES = [[0, "#0000ff"], [50, "#00ff00"], [65, "#ff0000"]]
LIGHT = {"enabled": True, "source": "cpu", "transition": False, "brightness": 100, "own": True, "ranges": RANGES,
         "gauge": [[50, "#00ff00"], [70, "#ff0000"]]}


class FakeKeyboard:
    splits = False

    def __init__(self):
        self.calls, self.fails = [], False

    def light_up(self):
        if self.fails:
            raise AuraError("no light")
        self.calls.append("on")

    def paint(self, left, right):
        self.calls.append(left if left == right else (left, right))

    def release(self):
        self.calls.append("released")


class Rig:
    """The worker without its thread, with a fake clock."""

    def __init__(self):
        self.now = 0.0
        self.keyboard = FakeKeyboard()
        self.worker = LightWorker(self.keyboard, lambda: self.now)

    def follow(self, temp, gpu=None, gap=2.0, **values):
        self.now += gap
        self.worker.follow(Lighting(**{**LIGHT, **values}), temp, gpu)
        return self.worker.step()


def test_the_colour_follows_the_temperature():
    rig = Rig()
    for temp in (40, 41, 55, 90):
        rig.follow(temp)
    assert rig.keyboard.calls == ["on", BLUE, GREEN, RED]


def test_each_half_follows_its_chip_while_the_gpu_is_on():
    rig = Rig()
    rig.follow(40, 55, source="auto")
    rig.follow(55, 55, source="auto")
    rig.follow(55, 90, source="auto")
    rig.follow(90, None, source="auto")
    assert rig.keyboard.calls == ["on", (BLUE, GREEN), GREEN, (GREEN, RED), RED]


def test_one_chip_colours_both_halves_and_a_gpu_that_is_off_is_cold():
    rig = Rig()
    rig.follow(90, 55)
    rig.follow(90, 55, source="gpu")
    rig.follow(90, None, source="gpu")
    assert rig.keyboard.calls == ["on", RED, GREEN, BLUE]


def test_a_smooth_change_takes_one_second():
    rig = Rig()
    rig.follow(40, transition=True)
    assert rig.follow(55, transition=True) == pytest.approx(0.1)
    rig.now += 0.5
    rig.worker.step()
    assert rig.keyboard.calls[-1] == (0, 128, 128)
    rig.now += 0.5
    rig.worker.step()
    assert rig.keyboard.calls[-1] == GREEN


def test_a_changed_setting_shows_at_once():
    rig = Rig()
    rig.follow(40, transition=True)
    rig.follow(40, transition=True, brightness=50)
    rig.follow(60, transition=True, brightness=50, own=False)
    assert rig.keyboard.calls == ["on", BLUE, (0, 0, 128), (64, 64, 0)]


def test_armoury_crate_gets_the_keyboard_back_when_off():
    rig = Rig()
    rig.follow(40)
    rig.follow(40, enabled=False)
    rig.follow(90)
    assert rig.keyboard.calls == ["on", BLUE, "released", "on", RED]


def test_taken_again_after_sleep():
    rig = Rig()
    rig.follow(40)
    rig.follow(40, gap=60)
    assert rig.keyboard.calls == ["on", BLUE] * 2


def test_a_refused_colour_is_told_and_tried_again_later():
    rig = Rig()
    rig.keyboard.fails = True
    rig.follow(40)
    assert rig.worker.error == "no light"
    rig.keyboard.fails = False
    rig.follow(40)
    assert rig.keyboard.calls == []
    rig.follow(40, gap=20)
    rig.follow(40, gap=20)
    assert rig.keyboard.calls == ["on", BLUE] and rig.worker.error == ""


def test_the_thread_gives_the_keyboard_back_at_the_end():
    keyboard = FakeKeyboard()
    worker = LightWorker(keyboard)
    worker.start()
    worker.stop()
    assert keyboard.calls == ["released"]


def test_colours():
    assert [range_at(DEFAULT_RANGES, temp, 1) for temp in (50, 49, 48)] == [1, 1, 0]
    assert [blended(DEFAULT_GAUGE, temp, 100) for temp in (0, 100)] == [(0, 208, 96), RED]
    assert dimmed("#ff8000", 50) == (128, 64, 0)


def test_settings_are_kept_and_broken_ones_replaced(tmp_path):
    path = tmp_path / "config.json"
    save_config(path, AppConfig(lighting=Lighting(True, "gpu", False, 30, True, [tuple(one) for one in RANGES])))
    loaded = load_config(path).lighting
    assert (loaded.source, loaded.brightness, [list(one) for one in loaded.ranges]) == ("gpu", 30, RANGES)
    assert saved_lighting({"enabled": True, "source": [], "ranges": [[0, "red"]], "more": 1}) == Lighting(enabled=True)
    path.write_text(json.dumps({"lighting": 5}))
    assert load_config(path).lighting == Lighting()


class Light:
    color = 0


class Lights(list):
    """As the SDK's collections: called with a place, and with a Count."""

    @property
    def Count(self):
        return len(self)

    def __call__(self, at):
        return self[at]


class Device:
    Name = "Device"

    def __init__(self, kind, applied, count=2, width=2):
        self.Type, self.Width, self._applied = kind, width, applied
        self.Lights = Lights(Light() for _ in range(count))

    def Apply(self):
        self._applied.append((self.Type, [light.color for light in self.Lights]))


class Sdk:
    def __init__(self, *kinds):
        self.log = []
        self._devices = [Device(kind, self.log) for kind in kinds]

    def SwitchMode(self):
        self.log.append("taken")

    def Enumerate(self, kind):
        return self._devices

    def ReleaseControl(self, _reserved):
        self.log.append("released")


def test_only_keyboards_are_coloured_red_in_the_lowest_byte():
    sdk = Sdk(0x81001, 0x90000)  # a four-zone laptop keyboard and a mouse
    keyboard = AuraKeyboard(lambda: sdk)
    keyboard.light_up()
    keyboard.paint((1, 2, 3), (1, 2, 3))
    keyboard.release()
    keyboard.release()
    assert sdk.log == ["taken", (0x81001, [0x030201] * 2), "released"]


def test_a_laptop_keyboard_that_windows_dynamic_lighting_drives():
    sdk = Sdk()  # as on a TUF Gaming A16 (FA607NUG): one light
    sdk._devices = [Device(0xF7EFF, sdk.log, 1, 1)]
    keyboard = AuraKeyboard(lambda: sdk)
    keyboard.light_up()
    keyboard.paint((1, 2, 3), (4, 5, 6))
    assert sdk.log == ["taken", (0xF7EFF, [0x030201])]
    assert not keyboard.splits


@pytest.mark.parametrize(("count", "width", "shown"), [
    (4, 4, "LLRR"), (4, 0, "LLRR"), (4, 1, "LLRR"), (1, 1, "L"), (6, 3, "LLRLLR"), (8, 4, "LLRRLLRR"),
])
def test_the_right_half_is_found_in_every_row(count, width, shown):
    sdk = Sdk()
    sdk._devices = [Device(0x81000, sdk.log, count, width)]
    keyboard = AuraKeyboard(lambda: sdk)
    keyboard.light_up()
    keyboard.paint((1, 0, 0), (2, 0, 0))
    assert "".join("_LR"[color] for color in sdk.log[-1][1]) == shown
    keyboard.release()
    assert keyboard.splits == ("R" in shown)


def test_without_a_keyboard_the_other_lights_are_soon_left_alone():
    sdk = Sdk(0x90000)
    keyboard = AuraKeyboard(lambda: sdk)
    for _ in range(MAX_SEARCHES + 2):
        with pytest.raises(AuraError, match="offers no keyboard"):
            keyboard.light_up()
    assert sdk.log == ["taken", "released"] * MAX_SEARCHES


def test_without_armoury_crate():
    def missing():
        raise OSError("Invalid class string")

    with pytest.raises(AuraError, match="must be installed"):
        AuraKeyboard(missing).light_up()


def test_a_pc_without_an_nvidia_gpu():
    def missing():
        raise OSError("no nvml.dll")

    sensor = GpuSensor(missing, retry_s=0)
    sensor._run()
    assert (sensor.found, sensor.temp) == (False, None)


def test_an_nvidia_driver_that_starts_late():
    answers = [OSError("not ready"), OSError("not ready"), lambda: 61]

    def late():
        answer = answers.pop(0)
        if isinstance(answer, OSError):
            raise answer
        return answer

    read = GpuSensor(late, retry_s=0)._opened()
    assert read is not None and read() == 61
