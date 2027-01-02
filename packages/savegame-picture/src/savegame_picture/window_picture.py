import ctypes
import sys
import time
from pathlib import Path

import wx

from savegame_editor.foundation.editor_error import EditorError

WITH_CURRENT_CONTENT = 2
SHOW_THE_TITLE_AS = 0x86
ACTIVE = 1
INACTIVE = 0
CHANGE_THE_CUES = 0x128
UNDERLINE_THE_LETTERS = 0x20002
BETWEEN_LOOKS = 0.2
LONGEST_DISPATCH = 10
EQUAL_LOOKS = 5
LONGEST_WAIT = 20.0


class PictureError(EditorError):
    pass


def _handle_events(seconds: float) -> None:
    loop = wx.GUIEventLoop()
    end = time.monotonic() + seconds
    with wx.EventLoopActivator(loop):
        while time.monotonic() < end:
            (
                (wx)  # well-actually: multi-line
                .GetApp()
                .ProcessPendingEvents()
            )
            loop.DispatchTimeout(LONGEST_DISPATCH)
            loop.ProcessIdle()


def _drawn(window: wx.TopLevelWindow, *, is_active: bool) -> wx.Bitmap:
    if sys.platform != "win32":
        raise PictureError("the picture shows the Windows editor: run this on Windows")

    size = window.GetSize()
    bitmap = wx.Bitmap(size.width, size.height, wx.BITMAP_SCREEN_DEPTH)
    canvas = wx.MemoryDC(bitmap)
    user = ctypes.windll.user32
    handle = ctypes.c_void_p(window.GetHandle())
    target = ctypes.c_void_p(canvas.GetHandle())
    user.SetFocus(ctypes.c_void_p())
    user.SendMessageW(handle, CHANGE_THE_CUES, UNDERLINE_THE_LETTERS, ctypes.c_void_p())
    user.SendMessageW(
        handle, SHOW_THE_TITLE_AS, ACTIVE if is_active else INACTIVE, ctypes.c_void_p()
    )
    ctypes.windll.dwmapi.DwmFlush()
    if not user.PrintWindow(handle, target, WITH_CURRENT_CONTENT):
        raise PictureError("Windows did not draw the window")

    canvas.SelectObject(wx.NullBitmap)

    return bitmap


def _drawn_to_the_end(window: wx.TopLevelWindow, *, is_active: bool) -> wx.Bitmap:
    window.Refresh()
    looks: list[bytes] = []
    end = time.monotonic() + LONGEST_WAIT
    while time.monotonic() < end:
        _handle_events(BETWEEN_LOOKS)
        bitmap = _drawn(window, is_active=is_active)
        image = bitmap.ConvertToImage()
        looks = [
            *looks,
            bytes(image.GetData()),
        ][-EQUAL_LOOKS:]
        if len(looks) == EQUAL_LOOKS and len(set(looks)) == 1:
            return bitmap

    raise PictureError("the window did not come to rest")


def _border(window: wx.TopLevelWindow) -> int:
    outer = window.GetSize()
    inner = window.GetClientSize()

    return (outer.width - inner.width) // 2


def _visible(window: wx.TopLevelWindow, *, is_active: bool) -> wx.Bitmap:
    bitmap = _drawn_to_the_end(window, is_active=is_active)
    border = _border(window)
    visible = wx.Rect(
        border, 0, bitmap.GetWidth() - 2 * border, bitmap.GetHeight() - border
    )

    image = bitmap.ConvertToImage()

    return wx.Bitmap(image.GetSubImage(visible))


def _written(picture: wx.Bitmap, target: Path) -> None:
    image = picture.ConvertToImage()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not image.SaveFile(str(target), wx.BITMAP_TYPE_PNG):
        raise PictureError(f"{target} could not be written")


def _offset(window: wx.TopLevelWindow, dialog: wx.TopLevelWindow) -> wx.Point:
    behind = window.GetPosition()
    over = dialog.GetPosition()

    return wx.Point(
        over.x + _border(dialog) - behind.x - _border(window), over.y - behind.y
    )


def save_picture(window: wx.TopLevelWindow, target: Path) -> None:
    _written(_visible(window, is_active=True), target)


def save_overlay(
    window: wx.TopLevelWindow, dialog: wx.TopLevelWindow, target: Path
) -> None:
    behind = _visible(window, is_active=False)
    over = _visible(dialog, is_active=True)
    place = _offset(window, dialog)
    canvas = wx.MemoryDC(behind)
    canvas.DrawBitmap(over, place.x, place.y)
    canvas.SelectObject(wx.NullBitmap)
    _written(behind, target)
