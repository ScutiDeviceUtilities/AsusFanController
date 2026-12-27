"""Start with Windows, with a stand-in for the registry."""
import sys
from contextlib import nullcontext

import pytest

from asusfancontrol import autostart, main


class Registry:
    HKEY_CURRENT_USER = KEY_SET_VALUE = REG_SZ = 1

    def __init__(self):
        self.values = {}

    def OpenKey(self, *_):
        return nullcontext()

    def CreateKeyEx(self, *_):
        return nullcontext()

    def QueryValueEx(self, _key, name):
        if name not in self.values:
            raise FileNotFoundError
        return self.values[name], 1

    def SetValueEx(self, _key, name, _reserved, _kind, value):
        self.values[name] = value

    def DeleteValue(self, _key, name):
        if self.values.pop(name, None) is None:
            raise FileNotFoundError


@pytest.fixture
def registry(monkeypatch):
    registry = Registry()
    monkeypatch.setattr(autostart, "winreg", registry)
    return registry


def test_on_and_off(registry, monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Program Files\AsusFanController\AsusFanController.exe")
    assert not autostart.is_enabled()
    autostart.set_enabled(False)  # nothing to delete is fine
    autostart.set_enabled(True)
    assert registry.values == {
        "AsusFanController": r'"C:\Program Files\AsusFanController\AsusFanController.exe" --minimized'
    }
    assert autostart.is_enabled()
    autostart.set_enabled(False)
    assert not autostart.is_enabled()


def test_installer_step_ends_without_a_window(registry, monkeypatch):
    monkeypatch.setattr(main, "run_window", lambda: pytest.fail("opened the window"))
    monkeypatch.setattr(sys, "argv", ["app", "--enable-autostart"])
    assert main.main() == 0 and autostart.is_enabled()

    def refuse(*_args):
        raise PermissionError

    monkeypatch.setattr(registry, "SetValueEx", refuse, raising=False)
    assert main.main() == 1
