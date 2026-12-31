import wx

from savegame_window.editing.change_list import Change

GAP = 12
COLUMNS = ("Change", "From", "To")
NARROWEST_COLUMN = 180
WIDEST_LIST = 1000
HEIGHT = 380


class PreviewDialog(wx.Dialog):
    def __init__(self, parent: wx.Window, changes: tuple[Change, ...]) -> None:
        super().__init__(
            parent,
            title="Preview",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        gap = self.FromDIP(GAP)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        for title in COLUMNS:
            self.list.AppendColumn(title)

        for change in changes:
            self.list.Append(
                [
                    change.what,
                    change.before,
                    change.after,
                ]
            )

        needed = sum(self._fitted_width(column) for column in range(len(COLUMNS)))
        largest = self.FromDIP(wx.Size(WIDEST_LIST, HEIGHT))
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        width = min(needed + 2 * scrollbar, largest.width)
        self.list.SetInitialSize(wx.Size(width, largest.height))
        about = wx.StaticText(self, label="Nothing is saved yet.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetDefault()
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(about, 1, wx.ALIGN_CENTER_VERTICAL)
        bottom.Add(close)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.list, 1, wx.EXPAND | wx.ALL, gap)
        layout.Add(bottom, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.SetSizerAndFit(layout)
        self.SetEscapeId(wx.ID_CANCEL)
        self.CentreOnParent()

    def _fitted_width(self, column: int) -> int:
        self.list.SetColumnWidth(column, wx.LIST_AUTOSIZE)
        width = max(self.list.GetColumnWidth(column), self.FromDIP(NARROWEST_COLUMN))
        self.list.SetColumnWidth(column, width)

        return width
