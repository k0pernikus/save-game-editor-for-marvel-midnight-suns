from collections.abc import Callable, Sequence
from dataclasses import dataclass

import wx

from savegame_window.window.focus import NO_FOCUS, can_be_used, focused_window


@dataclass(frozen=True, slots=True)
class Area:
    window: wx.Window
    start: Callable[[], None]
    is_usable: Callable[[], bool]


def _holds_the_focus(area: Area) -> bool:
    focused = focused_window()
    if focused is NO_FOCUS:
        return False

    return focused == area.window or area.window.IsDescendant(focused)


def go_to_area(areas: Sequence[Area], step: int) -> None:
    usable = [area for area in areas if can_be_used(area.window) and area.is_usable()]
    if not usable:
        return

    places = [number for number, area in enumerate(usable) if _holds_the_focus(area)]
    here = next(iter(places), -step)
    usable[(here + step) % len(usable)].start()
