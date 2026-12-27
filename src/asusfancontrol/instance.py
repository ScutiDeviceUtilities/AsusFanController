"""One copy of the window program per user; a later start opens the window of the first."""

from __future__ import annotations

import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QLockFile
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from .web.window import WebWindow

INSTANCE_NAME = "AsusFanController-single-instance"
SHOW = b"show"
WAIT_MS = 500


def acquire_instance_lock(path: str | None = None) -> QLockFile | None:
    """The one lock every copy races for; None when another copy holds it. Keep the result alive while running."""
    lock = QLockFile(path or str(Path(tempfile.gettempdir()) / "AsusFanController.lock"))
    lock.setStaleLockTime(0)  # a lock is stale only when its process is gone, never because it is old
    return lock if lock.tryLock(0) else None


def notify_running_instance(name: str = INSTANCE_NAME, show: bool = True) -> bool:
    """Tell a copy that is already running to open its window. True when one answered."""
    socket = QLocalSocket()
    socket.connectToServer(name)
    if not socket.waitForConnected(WAIT_MS):
        return False
    if show:
        socket.write(SHOW)
        socket.waitForBytesWritten(WAIT_MS)
    socket.disconnectFromServer()
    return True


def wake_running_instance(show: bool) -> None:
    for _ in range(10):  # it may still be starting its server
        if notify_running_instance(show=show):
            return
        time.sleep(0.2)


def serve_instance(window: WebWindow, name: str = INSTANCE_NAME) -> QLocalServer | None:
    """Listen for later launches, and open the window when one asks."""
    server = QLocalServer(window)

    def connected() -> None:
        socket = server.nextPendingConnection()

        def read() -> None:
            if socket.readAll().data() == SHOW:
                window.show_window()

        socket.readyRead.connect(read)
        socket.disconnected.connect(socket.deleteLater)
        read()  # the client may have written and left before this slot ran

    server.newConnection.connect(connected)
    return server if server.listen(name) else None  # None: the name is taken
