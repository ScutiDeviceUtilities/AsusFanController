"""The newest state of the engine, for the pages and the tray."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from .engine_client import EngineClient
from .light_worker import LightWorker
from .lighting import Lighting


class FanState(QObject):
    changed = Signal()

    def __init__(self, client: EngineClient, light: LightWorker, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._light = light
        self.engine: dict[str, Any] | None = None  # None while the engine is not running
        client.state_changed.connect(self._set)
        client.connected_changed.connect(lambda connected: None if connected else self._set(None))

    def _set(self, engine: dict[str, Any] | None) -> None:
        self.engine = engine and self._completed(engine)
        self.changed.emit()

    def _completed(self, engine: dict[str, Any]) -> dict[str, Any]:
        """The engine colours no keyboard, so this program adds what it knows of that."""
        light = Lighting(**engine["lighting"])
        if engine["temp"] is not None:
            self._light.follow(light, engine["temp"], engine["gpuTemp"])
        return {**engine, "lighting": {**engine["lighting"], "error": self._light.error, "splits": self._light.splits}}

    def view(self) -> dict[str, Any]:
        return {"engine": self.engine}
