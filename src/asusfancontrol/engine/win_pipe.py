"""One end of a Windows named pipe, with overlapped I/O through ctypes."""

from __future__ import annotations

import ctypes
import time
from ctypes import wintypes
from typing import Callable

ERROR_FILE_NOT_FOUND = 2
ERROR_PIPE_BUSY = 231
_ERROR_PIPE_CONNECTED = 535
_ERROR_IO_PENDING = 997

_PIPE_ACCESS_DUPLEX = 0x3
_FILE_FLAG_OVERLAPPED = 0x40000000
_FILE_FLAG_FIRST_PIPE_INSTANCE = 0x00080000
_PIPE_REJECT_REMOTE_CLIENTS = 0x8  # byte type, byte read mode and wait mode are all 0
_GENERIC_READ_WRITE = 0xC0000000
_OPEN_EXISTING = 3
# A fake server must not be able to act with the rights of the caller.
_SECURITY_SQOS_IDENTIFICATION = 0x00110000
_INVALID_HANDLE = ctypes.c_void_p(-1).value
_INFINITE = 0xFFFFFFFF
_BUFFER = 64 * 1024
_READ_CHUNK = 4096


class _Overlapped(ctypes.Structure):
    _fields_ = [
        ("Internal", ctypes.c_size_t),
        ("InternalHigh", ctypes.c_size_t),
        ("Offset", wintypes.DWORD),
        ("OffsetHigh", wintypes.DWORD),
        ("hEvent", wintypes.HANDLE),
    ]


class _SecurityAttributes(ctypes.Structure):
    _fields_ = [
        ("nLength", wintypes.DWORD),
        ("lpSecurityDescriptor", ctypes.c_void_p),
        ("bInheritHandle", wintypes.BOOL),
    ]


kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)

_LPOVERLAPPED = ctypes.POINTER(_Overlapped)
_LPDWORD = ctypes.POINTER(wintypes.DWORD)
_SIGNATURES: dict[str, tuple[type | None, list]] = {
    "CreateNamedPipeW": (wintypes.HANDLE, [wintypes.LPCWSTR, *[wintypes.DWORD] * 6, ctypes.c_void_p]),
    "ConnectNamedPipe": (wintypes.BOOL, [wintypes.HANDLE, _LPOVERLAPPED]),
    "DisconnectNamedPipe": (wintypes.BOOL, [wintypes.HANDLE]),
    "WaitNamedPipeW": (wintypes.BOOL, [wintypes.LPCWSTR, wintypes.DWORD]),
    "CreateFileW": (
        wintypes.HANDLE,
        [wintypes.LPCWSTR, *[wintypes.DWORD] * 2, ctypes.c_void_p, *[wintypes.DWORD] * 2, wintypes.HANDLE],
    ),
    "ReadFile": (wintypes.BOOL, [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, _LPDWORD, _LPOVERLAPPED]),
    "WriteFile": (wintypes.BOOL, [wintypes.HANDLE, ctypes.c_char_p, wintypes.DWORD, _LPDWORD, _LPOVERLAPPED]),
    "GetOverlappedResult": (wintypes.BOOL, [wintypes.HANDLE, _LPOVERLAPPED, _LPDWORD, wintypes.BOOL]),
    "CancelIoEx": (wintypes.BOOL, [wintypes.HANDLE, _LPOVERLAPPED]),
    "CreateEventW": (wintypes.HANDLE, [ctypes.c_void_p, wintypes.BOOL, wintypes.BOOL, wintypes.LPCWSTR]),
    "SetEvent": (wintypes.BOOL, [wintypes.HANDLE]),
    "ResetEvent": (wintypes.BOOL, [wintypes.HANDLE]),
    "WaitForMultipleObjects": (
        wintypes.DWORD,
        [wintypes.DWORD, ctypes.POINTER(wintypes.HANDLE), wintypes.BOOL, wintypes.DWORD],
    ),
    "CloseHandle": (wintypes.BOOL, [wintypes.HANDLE]),
    "LocalFree": (ctypes.c_void_p, [ctypes.c_void_p]),
}
for _name, (_result, _arguments) in _SIGNATURES.items():
    _function = getattr(kernel32, _name)
    _function.restype, _function.argtypes = _result, _arguments

_sddl_to_descriptor = _advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW
_sddl_to_descriptor.restype = wintypes.BOOL
_sddl_to_descriptor.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, ctypes.POINTER(ctypes.c_void_p), ctypes.c_void_p]


def _last_error() -> OSError:
    return ctypes.WinError(ctypes.get_last_error())


def _path(name: str) -> str:
    return rf"\\.\pipe\{name}"


def _new_event() -> int:
    event = kernel32.CreateEventW(None, True, False, None)
    if not event:
        raise _last_error()
    return event


class PipeEnd:
    """One thread may read while another writes. abort() ends both."""

    def __init__(self, handle: int) -> None:
        self.handle = handle
        self._aborted = _new_event()

    def abort(self) -> None:
        """End every running and later call until reset()."""
        kernel32.SetEvent(self._aborted)

    def reset(self) -> None:
        kernel32.ResetEvent(self._aborted)

    def connect(self) -> None:
        self._overlapped(lambda ov: kernel32.ConnectNamedPipe(self.handle, ov), _INFINITE)

    def disconnect(self) -> None:
        kernel32.DisconnectNamedPipe(self.handle)

    def read(self) -> bytes:
        buffer = ctypes.create_string_buffer(_READ_CHUNK)
        size = self._overlapped(lambda ov: kernel32.ReadFile(self.handle, buffer, _READ_CHUNK, None, ov), _INFINITE)
        return buffer.raw[:size]

    def write(self, data: bytes, timeout_ms: int) -> None:
        while data:
            sent = self._overlapped(
                lambda ov, part=data: kernel32.WriteFile(self.handle, part, len(part), None, ov), timeout_ms
            )
            data = data[sent:]

    def close(self) -> None:
        """Only after every other call on this pipe has returned."""
        kernel32.CloseHandle(self.handle)
        kernel32.CloseHandle(self._aborted)

    def _overlapped(self, start: Callable, timeout_ms: int) -> int:
        ov = _Overlapped()
        ov.hEvent = _new_event()
        try:
            if not start(ctypes.byref(ov)):
                error = ctypes.get_last_error()
                if error == _ERROR_PIPE_CONNECTED:
                    return 0
                if error != _ERROR_IO_PENDING:
                    raise ctypes.WinError(error)
                events = (wintypes.HANDLE * 2)(ov.hEvent, self._aborted)
                if kernel32.WaitForMultipleObjects(2, events, False, timeout_ms) != 0:
                    kernel32.CancelIoEx(self.handle, ctypes.byref(ov))
            # Waits for the end even after a cancel: Windows still owns ov and the buffer.
            size = wintypes.DWORD()
            if not kernel32.GetOverlappedResult(self.handle, ctypes.byref(ov), ctypes.byref(size), True):
                raise _last_error()
            return size.value
        finally:
            kernel32.CloseHandle(ov.hEvent)


def create_server_pipes(name: str, sddl: str, count: int) -> list[PipeEnd]:
    """All instances at once, so no other program can add one. Raises OSError if the name is taken."""
    descriptor = ctypes.c_void_p()
    if not _sddl_to_descriptor(sddl, 1, ctypes.byref(descriptor), None):
        raise _last_error()
    pipes: list[PipeEnd] = []
    try:
        security = _SecurityAttributes(ctypes.sizeof(_SecurityAttributes), descriptor, False)
        for index in range(count):
            first = 0 if index else _FILE_FLAG_FIRST_PIPE_INSTANCE
            handle = kernel32.CreateNamedPipeW(
                _path(name),
                _PIPE_ACCESS_DUPLEX | _FILE_FLAG_OVERLAPPED | first,
                _PIPE_REJECT_REMOTE_CLIENTS,
                count,
                _BUFFER,
                _BUFFER,
                0,
                ctypes.byref(security),
            )
            if handle == _INVALID_HANDLE:
                raise _last_error()
            pipes.append(PipeEnd(handle))
    except OSError:
        for pipe in pipes:
            pipe.close()
        raise
    finally:
        kernel32.LocalFree(descriptor)
    return pipes


def open_client_pipe(name: str, timeout_s: float) -> PipeEnd:
    """Raises FileNotFoundError when there is no server."""
    deadline = time.monotonic() + timeout_s
    while True:
        handle = kernel32.CreateFileW(
            _path(name),
            _GENERIC_READ_WRITE,
            0,
            None,
            _OPEN_EXISTING,
            _FILE_FLAG_OVERLAPPED | _SECURITY_SQOS_IDENTIFICATION,
            None,
        )
        if handle != _INVALID_HANDLE:
            return PipeEnd(handle)
        error = _last_error()
        left_ms = int((deadline - time.monotonic()) * 1000)
        if error.winerror != ERROR_PIPE_BUSY or left_ms <= 0:
            raise error
        kernel32.WaitNamedPipeW(_path(name), left_ms)
