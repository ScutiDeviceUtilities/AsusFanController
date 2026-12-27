"""The window's side of the engine pipe."""

from __future__ import annotations

import json
import logging
from typing import Any, Callable

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalSocket

from .engine.wire import PIPE_NAME, encode_line

log = logging.getLogger(__name__)

RECONNECT_MS = 2000
MAX_WAITING_CALLS = 32
MAX_BUFFER = 256 * 1024

# {"ok": value} or {"error": {"code": str, "message": str}}
Reply = dict[str, Any]


def _error(code: str, message: str) -> Reply:
    return {"error": {"code": code, "message": message}}


class EngineClient(QObject):
    connected_changed = Signal(bool)
    state_changed = Signal(object)  # EngineState

    def __init__(self, name: str = PIPE_NAME, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._name = name
        self._connected = False
        self._last_id = 0
        self._waiting: dict[int, Callable[[Reply], None]] = {}
        self._socket = QLocalSocket(self)
        self._socket.connected.connect(self._on_connected)
        self._socket.disconnected.connect(self._on_disconnected)
        self._socket.readyRead.connect(self._on_ready_read)
        self._timer = QTimer(self)
        self._timer.setInterval(RECONNECT_MS)
        self._timer.timeout.connect(self._connect)

    @property
    def connected(self) -> bool:
        return self._connected

    def start(self) -> None:
        self._timer.start()
        self._connect()

    def close(self) -> None:
        self._timer.stop()
        self._socket.abort()

    def call(self, method: str, args: dict[str, Any], on_reply: Callable[[Reply], None]) -> None:
        """on_reply is called exactly once, at once when the engine can't be asked."""
        if not self._connected:
            on_reply(_error("offline", "The fan engine is not running."))
            return
        if len(self._waiting) >= MAX_WAITING_CALLS:
            on_reply(_error("busy", "The fan engine is busy."))
            return
        self._last_id += 1
        self._waiting[self._last_id] = on_reply
        self._socket.write(encode_line({"id": self._last_id, "method": method, "args": args}))

    def _connect(self) -> None:
        if self._socket.state() == QLocalSocket.LocalSocketState.UnconnectedState:
            self._socket.connectToServer(self._name)

    def _on_connected(self) -> None:
        self._connected = True
        self.connected_changed.emit(True)
        self.call("state", {}, self._on_first_state)

    def _on_first_state(self, reply: Reply) -> None:
        if "ok" in reply:
            self.state_changed.emit(reply["ok"])

    def _on_disconnected(self) -> None:
        self._connected = False
        waiting, self._waiting = self._waiting, {}
        for on_reply in waiting.values():
            on_reply(_error("offline", "The fan engine stopped."))
        self.connected_changed.emit(False)

    def _on_ready_read(self) -> None:
        while self._socket.canReadLine():
            self._on_line(bytes(self._socket.readLine().data()))
        if self._socket.bytesAvailable() > MAX_BUFFER:
            log.warning("The engine sent a line that is too long")
            self._socket.abort()

    def _on_line(self, line: bytes) -> None:
        try:
            message = json.loads(line)
        except ValueError:
            message = None
        if not isinstance(message, dict):
            log.warning("The engine sent a broken line")
            return
        if message.get("event") == "state":
            self.state_changed.emit(message["data"])
            return
        on_reply = self._waiting.pop(message.get("id", 0), None)
        if on_reply is not None:
            on_reply({key: message[key] for key in ("ok", "error") if key in message})
