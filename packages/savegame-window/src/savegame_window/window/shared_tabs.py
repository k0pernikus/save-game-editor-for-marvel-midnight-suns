from collections.abc import Callable

import wx


class SharedTabs(wx.Notebook):
    def __init__(
        self,
        parent: wx.Window,
        pick: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=wx.NB_MULTILINE)
        self.content = wx.Panel(self)
        self.content.Hide()
        self.titles: list[str] = []
        self.pick = pick
        self.Bind(wx.EVT_NOTEBOOK_PAGE_CHANGED, self._pick_tab)

    def _pick_tab(self, event: wx.BookCtrlEvent) -> None:
        event.Skip()
        if event.GetEventObject() == self:
            self.pick(event.GetSelection())

    def _add_tabs(self, titles: list[str]) -> None:
        self.content.Hide()
        self.content.Reparent(self)
        self.DeleteAllPages()
        for title in titles:
            page = wx.Panel(self)
            page.SetSizer(wx.BoxSizer(wx.VERTICAL))
            self.AddPage(page, title)

        self.titles = titles

    def show(self, titles: list[str], selected: int) -> None:
        if titles != self.titles:
            self._add_tabs(titles)

        self.ChangeSelection(selected)
        page = self.GetPage(selected)
        if self.content.GetParent() == page:
            return

        sizer = self.content.GetContainingSizer()
        if sizer:
            sizer.Detach(self.content)

        self.content.Reparent(page)
        (
            (page)  # well-actually: multi-line
            .GetSizer()
            .Add(self.content, 1, wx.EXPAND)
        )
        self.content.Show()
        page.Layout()
