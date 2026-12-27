"""The newest state of the engine, for the pages and the tray."""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QObject, Signal

from .engine_client import EngineClient
from .gpu_sensor import GpuSensor
from .light_worker import LightWorker
from .lighting import Lighting


class FanState(QObject):
    changed = Signal()

    def __init__(self, client: EngineClient, gpu: GpuSensor, light: LightWorker, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._gpu, self._light = gpu, light
        self.engine: dict[str, Any] | None = None  # None while the engine is not running
        client.state_changed.connect(self._set)
        client.connected_changed.connect(lambda connected: None if connected else self._set(None))

    def _set(self, engine: dict[str, Any] | None) -> None:
        self.engine = engine and self._completed(engine)
        self.changed.emit()

    def _completed(self, engine: dict[str, Any]) -> dict[str, Any]:
        """With what this program knows itself: the engine reads no GPU and colours no keyboard."""
        gpu_temp, light = self._gpu.temp, Lighting(**engine["lighting"])
        if engine["temp"] is not None:
            # A GPU that is off counts as cold.
            self._light.follow(light, engine["temp"] if light.source == "cpu" else gpu_temp or 0)
        return {**engine, "gpuTemp": gpu_temp, "hasGpuSensor": self._gpu.found,
                "lighting": {**engine["lighting"], "error": self._light.error}}

    def view(self) -> dict[str, Any]:
        return {"engine": self.engine}
