from collections.abc import Callable

import wx

from savegame_window.window.headings import plain_text

LIST_WIDTH = 125
GAP = 8


class SideList(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        title: str,
        when_picked: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_picked = when_picked
        self.titles: list[str] = []
        section = wx.StaticBoxSizer(wx.VERTICAL, self, title)
        self.list = wx.ListBox(
            section.GetStaticBox(), style=wx.LB_SINGLE | wx.BORDER_NONE
        )
        self.list.SetName(plain_text(title))
        self.list.SetMinSize(self.FromDIP(wx.Size(LIST_WIDTH, -1)))
        self.list.Bind(wx.EVT_LISTBOX, lambda event: when_picked(event.GetSelection()))
        section.Add(self.list, 1, wx.EXPAND | wx.ALL, self.FromDIP(GAP))
        self.SetSizer(section)

    def start(self) -> None:
        self.list.SetFocus()

    def move(self, step: int) -> None:
        if self.titles:
            self.when_picked((self.list.GetSelection() + step) % len(self.titles))

    def show(self, titles: list[str], selected: int) -> None:
        if titles != self.titles:
            self.titles = titles
            self.list.Set(titles)

        if self.list.GetSelection() != selected:
            self.list.SetSelection(selected)
