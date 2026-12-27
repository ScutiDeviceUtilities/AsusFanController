import json
import subprocess
import sys
import threading
import time
import uuid

import pytest

from asusfancontrol.engine.__main__ import stop_engine
from asusfancontrol.engine.commands import BrokenLine
from asusfancontrol.engine.pipe_server import PipeServer
from asusfancontrol.engine.win_pipe import open_client_pipe
from asusfancontrol.engine_client import EngineClient

STATE = {"mode": "automatic"}


def answer(line):
    try:
        request = json.loads(line)
    except ValueError:
        raise BrokenLine("not JSON") from None
    return json.dumps({"id": request["id"], "ok": STATE if request["method"] == "state" else None}).encode() + b"\n"


def ask(pipe, call_id=1):
    pipe.write(b'{"id": %d, "method": "state"}\n' % call_id, 2000)
    data = b""
    while b"\n" not in data:
        data += pipe.read()
    return json.loads(data.split(b"\n")[0])


@pytest.fixture
def name():
    return f"AsusFanTest-{uuid.uuid4().hex}"


@pytest.fixture
def server(name):
    server = PipeServer(name)
    server.start(answer)
    yield server
    server.close()


@pytest.fixture
def connect(name, server):
    pipes = []

    def connect():
        pipes.append(open_client_pipe(name, 3))
        return pipes[-1]

    yield connect
    for pipe in pipes:
        pipe.close()


def test_two_clients_get_answers_and_events(server, connect):
    first, second = connect(), connect()
    assert ask(first)["ok"] == ask(second)["ok"] == STATE
    server.broadcast("state", {"mode": "custom"})
    for pipe in (first, second):
        assert json.loads(pipe.read()) == {"event": "state", "data": {"mode": "custom"}}


def test_name_can_be_taken_only_once(name, server):
    with pytest.raises(OSError):
        PipeServer(name)


@pytest.mark.parametrize("line", [b"nonsense\n", b"x" * 17000])
def test_bad_client_is_closed_alone(connect, line):
    good, bad = connect(), connect()
    bad.write(line, 2000)
    with pytest.raises(OSError):
        while bad.read():
            pass
    assert ask(good)["ok"] == STATE


def test_client_that_never_reads_does_not_delay_others(server, connect):
    connect()
    good = connect()
    assert ask(good)["ok"] == STATE
    started = time.monotonic()
    for _ in range(100):
        server.broadcast("state", {"filler": "x" * 10000})
    assert time.monotonic() - started < 1
    data = b""
    while data.count(b"\n") < 1:
        data += good.read()


def test_window_client_reconnects(name, qtbot):
    server = PipeServer(name)
    server.start(answer)
    client = EngineClient(name)
    client._timer.setInterval(50)
    states, replies = [], []
    client.state_changed.connect(states.append)
    try:
        with qtbot.waitSignal(client.state_changed, timeout=3000):
            client.start()
        client.call("set_mode", {"mode": "custom"}, replies.append)
        qtbot.waitUntil(lambda: replies == [{"ok": None}], timeout=3000)
        server.close()
        qtbot.waitUntil(lambda: not client.connected, timeout=3000)
        client.call("state", {}, replies.append)
        assert replies[-1]["error"]["code"] == "offline"
        server = PipeServer(name)
        server.start(answer)
        qtbot.waitUntil(lambda: client.connected and len(states) >= 2, timeout=5000)
    finally:
        client.close()
        server.close()


def test_stop_without_an_engine(name):
    assert stop_engine(name, 1) == 0


ENGINE = """
import sys
import threading
from functools import partial
from pathlib import Path
from asusfancontrol.engine.commands import handle_line
from asusfancontrol.engine.engine import FanEngine
from asusfancontrol.engine.pipe_server import PipeServer

class Fans:
    ending = False
    def get_fan_count(self): return 2
    def get_cpu_temp(self): return 50
    def get_fan_speeds(self): return [1, 2]
    def set_fan_speed(self, fan, pct): pass
    def report(self): return {}
    def set_auto(self):
        if self.ending and sys.argv[3] == "bad": raise OSError("no")

class Gpu:
    found, temp = False, None

fans = Fans()
server = PipeServer(sys.argv[1])
engine = FanEngine(fans, Gpu(), Path(sys.argv[2]), server.broadcast)
server.start(partial(handle_line, engine))
print("up", flush=True)
# The first hand-back must work, or the engine never counts as ready.
threading.Timer(0.5, setattr, (fans, "ending", True)).start()
try:
    engine.run()
finally:
    server.close()
"""


@pytest.mark.parametrize("kind, code", [("good", 0), ("bad", 1)])
def test_stop_reports_whether_the_fans_were_handed_back(name, tmp_path, kind, code):
    process = subprocess.Popen(
        [sys.executable, "-c", ENGINE, name, str(tmp_path / "c.json"), kind],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd="src",
    )
    try:
        assert process.stdout.readline().strip() == b"up"
        time.sleep(1)
        assert stop_engine(name, 8) == code
    finally:
        process.kill()
        process.wait()
        process.stdout.close()


def test_engine_package_needs_no_qt():
    code = "import asusfancontrol.engine.__main__, sys; sys.exit(any('PySide6' in m for m in sys.modules))"
    assert subprocess.run([sys.executable, "-c", code], cwd="src").returncode == 0


def test_close_ends_all_threads(name):
    server = PipeServer(name)
    server.start(answer)
    pipe = open_client_pipe(name, 3)
    server.close()
    pipe.close()
    assert not [t for t in threading.enumerate() if t.name.startswith("pipe-") and t.is_alive()]
