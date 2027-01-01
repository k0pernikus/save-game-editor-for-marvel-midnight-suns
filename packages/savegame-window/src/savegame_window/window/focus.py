from collections.abc import Callable, Generator
from contextlib import contextmanager

import wx

NO_FOCUS = sentinel("NO_FOCUS")


def focused_window() -> wx.Window | NO_FOCUS:
    focused = wx.Window.FindFocus()
    if not focused:
        return NO_FOCUS

    return focused


def can_be_used(window: wx.Window) -> bool:
    return window.IsEnabled() and window.IsShownOnScreen()


def start_within(window: wx.Window) -> bool:
    children = window.GetChildren()
    if children:
        return any(start_within(child) for child in children)

    if not window.CanAcceptFocusFromKeyboard() or not can_be_used(window):
        return False

    window.SetFocus()

    return True


def return_focus(earlier: wx.Window | NO_FOCUS, otherwise: Callable[[], None]) -> None:
    if earlier is NO_FOCUS:
        return

    if not can_be_used(earlier):
        otherwise()

        return

    if focused_window() != earlier:
        earlier.SetFocus()


@contextmanager
def focus_kept(otherwise: Callable[[], None]) -> Generator[None]:
    earlier = focused_window()
    yield
    return_focus(earlier, otherwise)
