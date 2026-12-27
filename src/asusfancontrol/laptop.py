"""Model and BIOS version, as Windows read them at boot."""

from __future__ import annotations

import winreg

_KEY = r"HARDWARE\DESCRIPTION\System\BIOS"


def _value(name: str) -> str:
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _KEY) as key:
            return str(winreg.QueryValueEx(key, name)[0]).strip()
    except OSError:
        return ""


def model_name() -> str:
    return f"{_value('SystemManufacturer')} {_value('SystemProductName')}".strip()


def bios_version() -> str:
    return _value("BIOSVersion")
