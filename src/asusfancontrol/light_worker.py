"""Runs the keyboard light on its own thread, so a slow Armoury Crate stops neither the window nor the fans."""

from __future__ import annotations

import logging
import threading
import time
from typing import Callable, Protocol

from .keyboard_light import Keyboard, KeyboardLight
from .lighting import Lighting

log = logging.getLogger(__name__)

# Longer than the longest poll interval. After such a pause the PC slept or the engine was away.
GAP_S = 25.0
STOP_TIMEOUT_S = 3.0


class SharedKeyboard(Keyboard, Protocol):
    splits: bool

    def release(self) -> None: ...


class LightWorker:
    def __init__(self, keyboard: SharedKeyboard, clock: Callable[[], float] = time.monotonic) -> None:
        self._keyboard = keyboard
        self._clock = clock
        self._light = KeyboardLight(keyboard, clock)
        self._newest: tuple[Lighting, int, int | None, float] | None = None
        self._used: tuple[Lighting, int, int | None, float] | None = None
        self._wake = threading.Event()
        self._stopping = False
        self._thread = threading.Thread(target=self._run, name="keyboard light", daemon=True)

    @property
    def error(self) -> str:
        return self._light.error

    @property
    def splits(self) -> bool:
        """Whether the two halves can have their own colours."""
        return self._keyboard.splits

    # -- any thread --

    def follow(self, light: Lighting, cpu: int, gpu: int | None) -> None:
        self._newest = (light, cpu, gpu, self._clock())
        self._wake.set()

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stopping = True
        self._wake.set()
        self._thread.join(STOP_TIMEOUT_S)

    # -- its own thread --

    def step(self) -> float:
        """Take the newest temperatures and send the colours that are due. Returns the seconds until the next one."""
        newest, used = self._newest, self._used
        if newest is not None and newest is not used:
            light, cpu, gpu, at = newest
            if not light.enabled:
                self._light.off()
                self._keyboard.release()
            else:
                if used and at - used[3] > GAP_S:
                    self._light.renew()
                self._light.follow(light, cpu, gpu, changed=used is None or light != used[0])
            self._used = newest
        return self._light.step()

    def _run(self) -> None:
        import pythoncom  # type: ignore[import-untyped]

        pythoncom.CoInitialize()
        try:
            while not self._stopping:
                wait_s = self.step()
                pythoncom.PumpWaitingMessages()  # Windows expects it of a thread with COM
                self._wake.wait(min(wait_s, 1.0))
                self._wake.clear()
        except Exception:  # noqa: BLE001 - last stop of the thread
            log.exception("The keyboard light ended")
        finally:
            self._keyboard.release()
            pythoncom.CoUninitialize()
