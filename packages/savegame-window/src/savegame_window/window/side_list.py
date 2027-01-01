from collections.abc import Callable

import wx

LIST_WIDTH = 150


class SideList(wx.ListBox):
    def __init__(
        self,
        parent: wx.Window,
        name: str,
        when_picked: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=wx.LB_SINGLE)
        self.titles: list[str] = []
        self.SetName(name)
        self.SetMinSize(self.FromDIP(wx.Size(LIST_WIDTH, -1)))
        self.Bind(wx.EVT_LISTBOX, lambda event: when_picked(event.GetSelection()))

    def show(self, titles: list[str], selected: int) -> None:
        if titles != self.titles:
            self.titles = titles
            self.Set(titles)

        if self.GetSelection() != selected:
            self.SetSelection(selected)
