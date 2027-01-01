from typing import Literal

import wx

type Answer = Literal["save", "drop", "stay"]
ANSWERS: dict[int, Answer] = {
    wx.ID_SAVE: "save",
    wx.ID_NO: "drop",
    wx.ID_CANCEL: "stay",
}


def ask_about_changes(parent: wx.Window, title: str, count: int) -> Answer:
    changes = "1 change" if count == 1 else f"{count} changes"
    style = wx.YES_NO | wx.CANCEL | wx.ICON_WARNING
    with wx.MessageDialog(parent, f"{changes} not saved yet.", title, style) as dialog:
        dialog.SetYesNoCancelLabels("&Save as new save", "&Don't save", "Cancel")
        picked = dialog.ShowModal()

    return ANSWERS[wx.ID_SAVE if picked == wx.ID_YES else picked]
