"""The window program. It runs with the user's own rights; the engine does the work on the fans."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import autostart

FROZEN = getattr(sys, "frozen", False)
DEV_URL = "http://localhost:26512"
MCP_PORT = 26514
MCP_KEY = ("ASUS Fan Controller MCP", "key")  # its place in Windows Credential Manager


def app_folder() -> Path:
    return Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[2]  # type: ignore[attr-defined]


def pages_folder() -> Path:
    return app_folder() / "frontend" / "dist"


def data_folder() -> Path:
    """What the window keeps for this user. The engine's settings are elsewhere, see paths.py."""
    return Path(os.environ.get("LOCALAPPDATA", Path.home())) / "AsusFanController"


def run_window() -> int:
    import keyring
    from PySide6.QtCore import QSettings
    from PySide6.QtGui import QIcon
    from PySide6.QtNetwork import QNetworkAccessManager
    from PySide6.QtWidgets import QApplication

    from .agent_tools import INSTRUCTIONS, build_tools
    from .agents.api import Key, mcp_methods
    from .agents.runner import AsyncRunner
    from .agents.server import McpServer
    from .agents.tools import ToolBox
    from .app_api import build_methods
    from .aura import AuraKeyboard
    from .engine_client import EngineClient
    from .fan_state import FanState
    from .gpu_sensor import GpuSensor
    from .history import History
    from .instance import acquire_instance_lock, serve_instance, wake_running_instance
    from .light_worker import LightWorker
    from .logging_setup import setup_logging
    from .paths import assets_dir
    from .tray import NAME, Tray
    from .web.bridge import Bridge, Feed
    from .web.scheme import register_scheme
    from .web.updates import app_version, update_methods
    from .web.window import WebWindow

    if FROZEN:
        os.environ.pop("QTWEBENGINE_REMOTE_DEBUGGING", None)
    register_scheme()
    app = QApplication(sys.argv)
    app.setApplicationName(NAME)
    icon = QIcon(str(assets_dir() / "fan.png"))
    app.setWindowIcon(icon)
    app.setQuitOnLastWindowClosed(False)  # window hides to tray
    minimized = "--minimized" in sys.argv  # autostart keeps the window in the tray
    lock = acquire_instance_lock()
    if lock is None:
        wake_running_instance(show=not minimized)
        return 0

    setup_logging(data_folder() / "app.log")
    saved = QSettings(str(data_folder() / "window.ini"), QSettings.Format.IniFormat)
    client = EngineClient()
    gpu, light = GpuSensor(), LightWorker(AuraKeyboard())
    fans = FanState(client, gpu, light)
    history = History()
    fans.changed.connect(lambda: history.record(fans.engine))
    methods = build_methods(client, fans, history, autostart)
    box = ToolBox(
        build_tools(fans, methods), lambda: str(saved.value("mcp", "")), lambda text: saved.setValue("mcp", text)
    )
    key = Key(lambda: keyring.get_password(*MCP_KEY), lambda value: keyring.set_password(*MCP_KEY, value))
    mcp = McpServer("asusfancontroller", INSTRUCTIONS, box, key.read, AsyncRunner(), MCP_PORT)
    version = app_version(app_folder() / "pyproject.toml")
    updates = update_methods(QNetworkAccessManager(app), "AsusFanController", version)
    bridge = Bridge(methods | updates | mcp_methods(mcp, box, key))
    window = WebWindow(
        bridge,
        pages_folder(),
        data_folder() / "browser",
        lambda: str(saved.value("theme", "system")),
        dev_url=DEV_URL if "--dev" in sys.argv and not FROZEN else "",
    )
    window.setWindowTitle(NAME)
    window.theme_seen.connect(lambda theme: saved.setValue("theme", theme))
    feed = Feed(bridge, "state", fans.view, window)
    fans.changed.connect(feed.poke)
    window.visible_changed.connect(feed.set_active)
    window.visible_changed.connect(lambda visible: bridge.send("history", history.view()) if visible else None)
    mcp_feed = Feed(bridge, "mcp", bridge.methods["mcp"], window)
    mcp.changed.connect(mcp_feed.poke)
    window.visible_changed.connect(mcp_feed.set_active)
    tray = Tray(icon, window, client, fans)
    tray.show()
    serve_instance(window)
    gpu.start()
    light.start()
    client.start()
    mcp.follow_switch()
    if not minimized:
        window.show()
    code = app.exec()
    tray.hide()
    client.close()
    light.stop()  # gives the keyboard back to Armoury Crate
    window.drop_page()
    lock.unlock()
    return code


def main() -> int:
    if "--enable-autostart" in sys.argv:  # a step of the installer: save the user's choice, then end
        try:
            autostart.set_enabled(True)
        except OSError:
            return 1
        return 0
    return run_window()


if __name__ == "__main__":
    sys.exit(main())
