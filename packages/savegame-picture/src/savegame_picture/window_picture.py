import ctypes
import sys
import time
from pathlib import Path

import wx

from savegame_editor.foundation.editor_error import EditorError

WITH_CURRENT_CONTENT = 2
SECONDS_TO_DRAW = 1.0
PAUSE = 0.01


class PictureError(EditorError):
    pass


def _finish_drawing() -> None:
    loop = wx.GUIEventLoop()
    end = time.monotonic() + SECONDS_TO_DRAW
    with wx.EventLoopActivator(loop):
        while time.monotonic() < end:
            (
                (wx)  # well-actually: multi-line
                .GetApp()
                .ProcessPendingEvents()
            )
            while loop.Pending():
                loop.Dispatch()

            loop.ProcessIdle()
            time.sleep(PAUSE)


def _drawn(window: wx.TopLevelWindow) -> wx.Bitmap:
    if sys.platform != "win32":
        raise PictureError("the picture shows the Windows editor: run this on Windows")

    size = window.GetSize()
    bitmap = wx.Bitmap(size.width, size.height, wx.BITMAP_SCREEN_DEPTH)
    canvas = wx.MemoryDC(bitmap)
    ctypes.windll.dwmapi.DwmFlush()
    handle = ctypes.c_void_p(window.GetHandle())
    target = ctypes.c_void_p(canvas.GetHandle())
    if not ctypes.windll.user32.PrintWindow(handle, target, WITH_CURRENT_CONTENT):
        raise PictureError("Windows did not draw the window")

    canvas.SelectObject(wx.NullBitmap)

    return bitmap


def save_picture(window: wx.TopLevelWindow, target: Path) -> None:
    window.Refresh()
    _finish_drawing()
    bitmap = _drawn(window)
    border = (
        (
            (window)  # well-actually: multi-line
            .GetSize()
            .width
        )
        - (
            (window)  # well-actually: multi-line
            .GetClientSize()
            .width
        )
    ) // 2
    visible = wx.Rect(
        border, 0, bitmap.GetWidth() - 2 * border, bitmap.GetHeight() - border
    )
    picture = bitmap.GetSubBitmap(visible)
    image = picture.ConvertToImage()
    target.parent.mkdir(parents=True, exist_ok=True)
    if not image.SaveFile(str(target), wx.BITMAP_TYPE_PNG):
        raise PictureError(f"{target} could not be written")
