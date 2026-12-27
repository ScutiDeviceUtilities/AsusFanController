"""Tray icon: show the window, choose a mode or preset, quit."""

from __future__ import annotations

from typing import Any

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .engine_client import EngineClient, Reply
from .fan_state import FanState
from .web.window import WebWindow

NAME = "ASUS Fan Controller"
NOTICE_MS = 8000
MODES = (("automatic", "Automatic (Default)"), ("custom", "Automatic (Override)"))


class Tray(QSystemTrayIcon):
    def __init__(self, icon: QIcon, window: WebWindow, client: EngineClient, fans: FanState) -> None:
        super().__init__(icon, window)
        self._window = window
        self._client = client
        self._fans = fans
        self._menu = QMenu(window)
        self._presets = QMenu("Presets", self._menu)
        self._menu.aboutToShow.connect(self._fill)
        self._fill()  # an empty menu would not open at all
        self.setContextMenu(self._menu)
        self.setToolTip(NAME)
        self.activated.connect(self._pressed)

    def _pressed(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._window.show_window()

    def _fill(self) -> None:
        engine = self._fans.engine
        self._menu.clear()
        self._presets.clear()
        self._menu.addAction("Show").triggered.connect(lambda: self._window.show_window())
        self._menu.addSeparator()
        if engine is None:
            self._menu.addAction("Fan engine is not running").setEnabled(False)
        for mode, label in MODES:
            self._add(self._menu, label, bool(engine and engine["mode"] == mode), "set_mode", {"mode": mode})
        for preset in engine["presets"] if engine else ():
            name = preset["name"]
            active = bool(engine and engine["preset"] == name)
            self._add(self._presets, name.replace("&", "&&"), active, "apply_preset", {"name": name})
        self._presets.setEnabled(bool(engine and engine["ready"]))
        self._menu.addMenu(self._presets)
        self._menu.addSeparator()
        quit_action = self._menu.addAction("Quit (the engine keeps controlling the fans)")
        quit_action.triggered.connect(lambda: QApplication.quit())

    def _add(self, menu: QMenu, label: str, active: bool, method: str, args: dict[str, Any]) -> None:
        action = menu.addAction(label)
        action.setCheckable(True)
        action.setChecked(active)
        action.setEnabled(self._fans.engine is not None)
        action.triggered.connect(lambda: self._client.call(method, args, self._answered))

    def _answered(self, reply: Reply) -> None:
        if "error" in reply:
            self.showMessage(NAME, reply["error"]["message"], QSystemTrayIcon.MessageIcon.Warning, NOTICE_MS)
