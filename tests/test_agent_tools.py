"""An agent's tools, through the bridge methods and a real pipe, to an engine with fake fans."""
import json
import threading
import uuid
from functools import partial

import pytest

from asusfancontrol.agent_tools import build_tools
from asusfancontrol.agents.tools import ToolBox, Waiting, input_schema
from asusfancontrol.app_api import build_methods
from asusfancontrol.engine.commands import COMMANDS, handle_line
from asusfancontrol.engine.engine import FanEngine
from asusfancontrol.engine.pipe_server import PipeServer
from asusfancontrol.engine_client import EngineClient
from asusfancontrol.fan_state import FanState
from asusfancontrol.history import History
from asusfancontrol.light_worker import LightWorker
from asusfancontrol.web.bridge import ApiError, Bridge
from test_engine import FakeFans, FakeGpu
from test_keyboard_light import LIGHT, FakeKeyboard


@pytest.fixture
def app(qtbot, tmp_path):
    name = f"AsusFanTest-{uuid.uuid4().hex}"
    server = PipeServer(name)
    gpu = FakeGpu()
    engine = FanEngine(FakeFans(), gpu, tmp_path / "config.json", server.broadcast)
    thread = threading.Thread(target=engine.run)
    thread.start()
    server.start(partial(handle_line, engine))
    client = EngineClient(name)
    app = type("App", (), {})()
    app.gpu, app.light = gpu, LightWorker(FakeKeyboard())
    app.qtbot, app.client, app.fans = qtbot, client, FanState(client, app.light)
    app.methods = build_methods(client, app.fans, History(), None)
    app.box = ToolBox(build_tools(app.fans, app.methods), lambda: "", lambda _text: None)
    client.start()
    qtbot.waitUntil(lambda: bool(app.fans.engine and app.fans.engine["ready"] and app.fans.engine["temp"]))
    yield app
    client.close()
    engine.stop()
    thread.join(10)
    server.close()


def call(app, tool, **arguments):
    app.box.set_enabled(True)
    for category in app.box.categories:
        app.box.set_category(category.id, True)
    answer = app.box.call(tool, arguments)
    if isinstance(answer, Waiting):
        app.qtbot.waitUntil(answer.done)
        answer = answer.result()
    json.dumps(answer)
    return answer


def test_only_reading_is_on_at_first(app):
    assert app.box.allowed() == []
    app.box.set_enabled(True)
    assert [tool.name for tool in app.box.allowed()] == ["get_fans", "get_fan_settings"]


def test_answers_show_the_state_after_the_change(app):
    assert call(app, "get_fans")["mode"] == "automatic"
    now = call(app, "set_fan_speed", fan=1, percent=70)
    assert (now["mode"], now["fans"][1]["percent"], now["fans"][1]["percent_is_estimated"]) == ("manual", 70, False)
    assert call(app, "apply_fan_preset", name="Silent")["preset"] == "Silent"
    assert call(app, "set_fan_mode", mode="custom")["mode"] == "custom"
    assert call(app, "set_fan_mode", mode="automatic")["mode"] == "automatic"


def test_the_gpu_temperature_and_the_light(app):
    app.gpu.temp = 71
    app.methods["set_lighting"](**LIGHT | {"source": "gpu"}).start(lambda _reply: None)
    app.qtbot.waitUntil(lambda: app.fans.engine["lighting"]["enabled"])
    app.qtbot.waitUntil(lambda: app.fans.engine["gpuTemp"] == 71)
    assert call(app, "get_fans")["gpu_temp_c"] == 71
    app.light.step()
    assert app.light._keyboard.calls == ["on", (255, 0, 0)] and app.fans.engine["lighting"]["error"] == ""


def test_settings_and_presets(app):
    saved = call(app, "save_fan_preset", name="Night", speeds=[30, 25])
    assert {"name": "Night", "speeds": [30, 25], "built_in": False} in saved["presets"]
    assert "Night" not in [p["name"] for p in call(app, "delete_fan_preset", name="Night")["presets"]]
    assert call(app, "set_fan_curve", points=[[30, 25], [70, 90]])["curve_temp_c_and_percent"] == [[30, 25], [70, 90]]
    assert call(app, "set_poll_interval", ms=1000)["poll_ms"] == 1000
    now = call(app, "set_max_rpm", rpm=3200)
    assert (now["min_rpm"], now["max_rpm"]) == (2700, 3200)


@pytest.mark.parametrize("tool, arguments", [
    ("set_fan_speed", {"fan": 2, "percent": 50}), ("set_fan_speed", {"fan": 0, "percent": 101}),
    ("set_fan_speed", {"fan": 0}), ("set_fan_mode", {"mode": "manual"}), ("delete_fan_preset", {"name": "Silent"}),
    ("set_fan_curve", {"points": [[70, 90], [30, 25]]}), ("set_poll_interval", {"ms": 1}),
])
def test_wrong_values_are_refused(app, tool, arguments):
    with pytest.raises(ApiError) as error:
        call(app, tool, **arguments)
    assert error.value.code == "bad_request"


def test_without_an_engine(app):
    app.client.close()
    app.qtbot.waitUntil(lambda: app.fans.engine is None)
    for tool, arguments in (("get_fans", {}), ("set_fan_mode", {"mode": "custom"})):
        with pytest.raises(ApiError, match="not running"):
            call(app, tool, **arguments)


def test_no_tool_or_page_can_stop_the_engine(app):
    assert set(COMMANDS) - set(app.methods) == {"stop"}
    tools = [tool for category in app.box.categories for tool in category.tools]
    assert not any("stop" in tool.name or "mcp" in tool.name for tool in tools)
    assert all(input_schema(tool.run)["type"] == "object" for tool in tools)


def test_the_page_gets_one_answer_after_the_engine_replied(app):
    bridge, replies = Bridge(app.methods), []
    bridge.reply.connect(lambda call_id, text: replies.append((call_id, json.loads(text))))
    bridge.call(1, "set_poll", '{"ms": 1500}')
    bridge.call(2, "set_poll", '{"ms": 1}')
    bridge.call(3, "stop", "{}")
    assert [call_id for call_id, _ in replies] == [3]
    app.qtbot.waitUntil(lambda: len(replies) == 3)
    answers = dict(replies)
    assert answers[1] == {"ok": None} and answers[2]["error"]["code"] == answers[3]["error"]["code"] == "bad_request"
