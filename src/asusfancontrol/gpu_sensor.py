"""Temperature of an NVIDIA GPU, from the library of its driver.

Reading does not keep a sleeping GPU awake: it then answers 0. Only the start of the library wakes it for a moment.
"""

from __future__ import annotations

import ctypes
import logging
import threading
from typing import Callable

log = logging.getLogger(__name__)

READ_EVERY_S = 2.0
_SYSTEM32_ONLY = 0x800
_SENSOR_GPU = 0


def open_nvidia() -> Callable[[], int]:
    """Returns the call that reads the temperature. Raises OSError without an NVIDIA GPU."""
    nvml = ctypes.WinDLL("nvml.dll", winmode=_SYSTEM32_ONLY)
    device = ctypes.c_void_p()
    if nvml.nvmlInit_v2() or nvml.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(device)):
        raise OSError("the NVIDIA driver reports no GPU")

    def read() -> int:
        temp = ctypes.c_uint()
        failed = nvml.nvmlDeviceGetTemperature(device, _SENSOR_GPU, ctypes.byref(temp))
        return 0 if failed else temp.value

    return read


class GpuSensor:
    # shortcut: a driver update while the app runs ends the readings until the next start of the app.
    def __init__(self, open_reader: Callable[[], Callable[[], int]] = open_nvidia) -> None:
        self._open = open_reader
        self.found = False
        self.temp: int | None = None  # None: asleep or no GPU

    def start(self) -> None:
        # Its own thread: waking the GPU takes more than a second.
        threading.Thread(target=self._run, name="GPU sensor", daemon=True).start()

    def _run(self) -> None:
        try:
            read = self._open()
        except (OSError, AttributeError) as error:
            log.info("No GPU temperature: %s", error)
            return
        self.found = True
        pause = threading.Event()
        while True:
            self.temp = read() or None
            pause.wait(READ_EVERY_S)
