from collections.abc import Callable

import wx

from savegame_window.editing.labels import SAVE
from savegame_window.window.text_button import TextButton

REMINDER = wx.Colour(0, 103, 192)
ON_THE_REMINDER = wx.Colour(255, 255, 255)


class SaveButton(TextButton):
    def __init__(self, parent: wx.Window, save: Callable[[], None]) -> None:
        super().__init__(parent, SAVE)
        self.is_reminding = False
        font = self.GetFont()
        self.SetFont(font.Bold())
        self.SetToolTip("Write a new save and keep the original (Ctrl+S).")
        self.Bind(wx.EVT_BUTTON, lambda _: save())

    def remind(self, *, is_needed: bool) -> None:
        self.Enable(is_needed)
        if is_needed == self.is_reminding:
            return

        self.is_reminding = is_needed
        self.SetBackgroundColour(REMINDER if is_needed else wx.NullColour)
        self.SetForegroundColour(ON_THE_REMINDER if is_needed else self.plain_text)
