import inspect
import json
from pathlib import Path

import pytest

from asusfancontrol.agents.api import mcp_methods
from asusfancontrol.app_api import build_methods
from asusfancontrol.history import History
from asusfancontrol.web.bridge import ApiError
from asusfancontrol.web.updates import update_methods

METHODS = Path(__file__).parents[1] / "frontend" / "src" / "api" / "methods.json"


class Fans:
    def view(self):
        return {"engine": None}


class Autostart:
    def __init__(self, fails=False):
        self.on, self.fails, self.writes = False, fails, 0

    def is_enabled(self):
        return self.on

    def set_enabled(self, enabled):
        if self.fails:
            raise PermissionError
        self.on, self.writes = enabled, self.writes + 1


def test_pages_and_app_know_the_same_methods():
    methods = build_methods(None, Fans(), History(), Autostart())
    methods |= update_methods(None, "", "") | mcp_methods(None, None, None)
    known = {name: list(inspect.signature(method).parameters) for name, method in methods.items()}
    assert known == json.loads(METHODS.read_text())


def test_autostart_is_written_only_when_it_changes():
    autostart = Autostart()
    methods = build_methods(None, Fans(), History(), autostart)
    methods["save_settings"](True)
    methods["save_settings"](True)
    assert methods["settings"]() == {"autostart": True} and autostart.writes == 1


def test_refused_autostart_is_told():
    with pytest.raises(ApiError, match="would not save"):
        build_methods(None, Fans(), History(), Autostart(fails=True))["save_settings"](True)
