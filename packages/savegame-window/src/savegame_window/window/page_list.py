from collections.abc import Callable, Mapping

import wx

from savegame_window.editing.pages import PAGE_GROUPS, PAGES
from savegame_window.window.shortcuts import NO_ARROW, arrow_step

LIST_WIDTH = 210
INDENT = 12
LOOK = (
    wx.TR_HIDE_ROOT
    | wx.TR_NO_BUTTONS
    | wx.TR_NO_LINES
    | wx.TR_FULL_ROW_HIGHLIGHT
    | wx.TR_SINGLE
)


class PageList(wx.TreeCtrl):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=LOOK)
        self.when_picked = when_picked
        self.items: list[wx.TreeItemId] = []
        self.SetName("Pages")
        self.SetMinSize(self.FromDIP(wx.Size(LIST_WIDTH, -1)))
        self.SetIndent(self.FromDIP(INDENT))
        root = self.AddRoot("")
        for group in PAGE_GROUPS:
            heading = self.AppendItem(root, group.title)
            self.SetItemBold(heading)
            for page in group.pages:
                self.items.append(self.AppendItem(heading, page))

        self.ExpandAll()
        self.Bind(wx.EVT_TREE_SEL_CHANGED, self._report)
        self.Bind(wx.EVT_TREE_ITEM_COLLAPSING, lambda event: event.Veto())
        self.Bind(wx.EVT_KEY_DOWN, self._skip_headings)

    @property
    def page(self) -> int:
        return self.items.index(self.GetSelection())

    def _report(self, event: wx.TreeEvent) -> None:
        item = event.GetItem()
        if item in self.items:
            self.when_picked(self.items.index(item))

            return

        first, _ = self.GetFirstChild(item)
        wx.CallAfter(self.SelectItem, first)

    def _skip_headings(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if step is NO_ARROW:
            event.Skip()

            return

        self.select(min(max(self.page + step, 0), len(self.items) - 1))

    def select(self, number: int) -> None:
        if self.GetSelection() != self.items[number]:
            self.SelectItem(self.items[number])

    def show_counts(self, counts: Mapping[str, int]) -> None:
        for item, page in zip(self.items, PAGES, strict=True):
            text = f"{page} ({counts[page]})" if counts[page] else page
            if self.GetItemText(item) != text:
                self.SetItemText(item, text)
