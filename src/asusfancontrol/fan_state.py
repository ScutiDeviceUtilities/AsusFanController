"""The newest state of the engine, for the pages and the tray."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from .engine_client import EngineClient


class FanState(QObject):
    changed = Signal()

    def __init__(self, client: EngineClient, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.engine: dict[str, Any] | None = None  # None while the engine is not running
        client.state_changed.connect(self._set)
        client.connected_changed.connect(lambda connected: None if connected else self._set(None))

    def _set(self, engine: dict[str, Any] | None) -> None:
        self.engine = engine
        self.changed.emit()

    def view(self) -> dict[str, Any]:
        return {"engine": self.engine}
