from collections.abc import Generator
from contextlib import contextmanager

import wx


@contextmanager
def drawn_at_once(window: wx.Window) -> Generator[None]:
    window.Freeze()
    try:
        yield
    finally:
        window.Thaw()


def set_text(control: wx.Control, text: str) -> None:
    if control.GetLabel() != text:
        control.SetLabel(text)
