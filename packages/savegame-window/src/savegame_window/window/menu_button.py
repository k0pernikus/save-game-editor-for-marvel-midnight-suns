from collections.abc import Callable

import wx

from savegame_window.window.drawing import set_text

ARROW_SIZE = 16


def menu_text(text: str) -> str:
    return text.replace("&", "&&")


def _arrow(button: wx.Button) -> wx.BitmapBundle:
    side = button.FromDIP(ARROW_SIZE)
    bitmap = wx.Bitmap.FromRGBA(side, side)
    canvas = wx.MemoryDC(bitmap)
    drawing = wx.GraphicsContext.Create(canvas)
    drawing.SetPen(wx.Pen(button.GetForegroundColour(), button.FromDIP(1)))
    drawing.StrokeLine(side * 0.25, side * 0.375, side * 0.5, side * 0.625)
    drawing.StrokeLine(side * 0.5, side * 0.625, side * 0.75, side * 0.375)
    drawing.Flush()
    canvas.SelectObject(wx.NullBitmap)

    return wx.BitmapBundle.FromBitmap(bitmap)


class MenuButton(wx.Button):
    def __init__(self, parent: wx.Window, menu: Callable[[], wx.Menu]) -> None:
        super().__init__(parent, label=" ", style=wx.BU_LEFT)
        self.menu = menu
        self.SetBitmap(_arrow(self), wx.RIGHT)
        self.Bind(wx.EVT_BUTTON, lambda _: self._open())
        self.Bind(wx.EVT_CHAR_HOOK, self._open_like_a_dropdown)

    def show(self, text: str) -> None:
        set_text(self, menu_text(text))

    def _open_like_a_dropdown(self, event: wx.KeyEvent) -> None:
        match event.GetModifiers(), event.GetKeyCode():
            case (wx.MOD_ALT, wx.WXK_DOWN) | (wx.MOD_NONE, wx.WXK_F4):
                self._open()
            case _:
                event.Skip()

    def _open(self) -> None:
        menu = self.menu()
        size = self.GetSize()
        self.PopupMenu(menu, wx.Point(0, size.height))
        menu.Destroy()
