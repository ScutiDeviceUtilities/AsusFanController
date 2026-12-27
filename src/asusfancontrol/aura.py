"""Colours the laptop's keyboard through Armoury Crate's lighting service, with ASUS's Aura SDK.

Only the documented members of `aura.sdk.1`: Armoury Crate then knows who has the lights, pauses its own effect and
continues with it after ReleaseControl. The SDK is a library that Windows loads into this process, so it is used in the
window program and never in the fan engine.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from .keyboard_light import Color

log = logging.getLogger(__name__)

ALL_DEVICES = 0
# Type numbers of the SDK: 0x80000 and up are USB keyboards, 0x81000 and up those of laptops.
KEYBOARD, KIND = 0x80000, 0xFFFF0000
# A keyboard that Windows Dynamic Lighting drives. The SDK calls it "WindowsLighting_LED", with one light for all zones.
# shortcut: the SDK may give other Dynamic Lighting devices this number too; tell them apart when one turns up.
WINDOWS_KEYBOARD = 0xF7EFF
# Looking for a keyboard takes the lights from every Aura device for a moment, so it is not tried for ever.
MAX_SEARCHES = 3


def _on_right(at: int, count: int, width: int) -> bool:
    """The SDK lists the lights row by row, `width` in each. Zones without a usable width count from the left."""
    columns = width if 1 < width <= count else count
    return at % columns * 2 >= columns


class AuraError(Exception):
    """Why the keyboard can't be coloured, in words for the user."""


def _connect() -> Any:
    from win32com.client import dynamic  # type: ignore[import-untyped]

    return dynamic.Dispatch("aura.sdk.1")


class AuraKeyboard:
    """Every call must come from the same thread, which has COM started."""

    def __init__(self, connect: Callable[[], Any] = _connect) -> None:
        self._connect = connect
        self._sdk: Any = None
        self._keyboards: list[tuple[Any, list[tuple[Any, bool]]]] = []
        self._searches = 0
        self.splits = False  # known once the light has been on

    def light_up(self) -> None:
        """Take the lights from Armoury Crate and find the keyboard."""
        if self._searches >= MAX_SEARCHES:
            raise AuraError(self._not_found())
        self._let_go()
        try:
            self._sdk = self._connect()
        except Exception as error:  # noqa: BLE001 - COM raises its own kinds
            log.warning("Aura SDK: %s", error)
            raise AuraError("Armoury Crate does not answer. It must be installed and running.") from None
        self._sdk.SwitchMode()
        for device in self._sdk.Enumerate(ALL_DEVICES):
            log.info("Aura device: %s, type 0x%X", device.Name, device.Type)
            if device.Type & KIND == KEYBOARD or device.Type == WINDOWS_KEYBOARD:
                count, width = device.Lights.Count, device.Width
                log.info("Aura keyboard: %s lights in rows of %s", count, width)
                lights = [(device.Lights(at), _on_right(at, count, width)) for at in range(count)]
                self._keyboards.append((device, lights))
        if not self._keyboards:
            self._searches += 1
            self._let_go()
            raise AuraError(self._not_found())
        self._searches = 0
        self.splits = any(len({on_right for _, on_right in lights}) == 2 for _, lights in self._keyboards)

    def paint(self, left: Color, right: Color) -> None:
        for device, lights in self._keyboards:
            for light, on_right in lights:
                red, green, blue = right if on_right else left
                light.color = red | green << 8 | blue << 16
            device.Apply()

    def release(self) -> None:
        """Give the lights back to Armoury Crate."""
        self._searches = 0
        self._let_go()

    def _let_go(self) -> None:
        sdk, self._sdk, self._keyboards = self._sdk, None, []
        if sdk is not None:
            try:
                sdk.ReleaseControl(0)
            except Exception as error:  # noqa: BLE001 - the service may have ended
                log.warning("Aura SDK, giving the lights back: %s", error)

    @staticmethod
    def _not_found() -> str:
        return "Armoury Crate offers no keyboard to other apps on this laptop. Turn the light off and on to look again."
