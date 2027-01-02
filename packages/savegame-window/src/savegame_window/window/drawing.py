import ctypes
import sys
from bisect import bisect_right
from collections.abc import Generator, Sequence
from contextlib import contextmanager

import wx

SET_REDRAW = 0x000B
REDRAW_EVERYTHING = 0x0001 | 0x0004 | 0x0080 | 0x0400


def _pause_drawing(window: wx.Window) -> None:
    if sys.platform == "win32":
        handle = ctypes.c_void_p(window.GetHandle())
        ctypes.windll.user32.SendMessageW(handle, SET_REDRAW, 0, 0)

        return

    window.Freeze()


def _draw_again(window: wx.Window) -> None:
    if sys.platform == "win32":
        handle = ctypes.c_void_p(window.GetHandle())
        ctypes.windll.user32.SendMessageW(handle, SET_REDRAW, 1, 0)
        ctypes.windll.user32.RedrawWindow(handle, None, None, REDRAW_EVERYTHING)

        return

    window.Thaw()


@contextmanager
def drawn_at_once(window: wx.Window) -> Generator[None]:
    if not window.IsShownOnScreen():
        yield

        return

    _pause_drawing(window)
    try:
        yield
    finally:
        _draw_again(window)


def set_text(control: wx.Control, text: str) -> None:
    if control.GetLabel() != text:
        control.SetLabel(text)


def _left_of(ends: Sequence[int], start: int) -> int:
    if start == 0:
        return 0

    return ends[start - 1]


def wrapped(window: wx.Window, text: str, width: int) -> str:
    canvas = wx.ClientDC(window)
    canvas.SetFont(window.GetFont())
    ends = canvas.GetPartialTextExtents(text)
    lines: list[str] = []
    start = 0
    while ends and ends[-1] - _left_of(ends, start) > width:
        fits = bisect_right(ends, _left_of(ends, start) + width, lo=start)
        cut = text.rfind(" ", start, fits + 1)
        if cut <= start:
            break

        lines.append(text[start:cut])
        start = cut + 1

    return "\n".join(
        [
            *lines,
            text[start:],
        ]
    )
