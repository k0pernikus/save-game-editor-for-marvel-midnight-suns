import wx

from savegame_window.editing.change_list import Change

GAP = 12
NAME_WIDTH = 230
TEXT_WIDTH = 430
HEIGHT = 380
TEXT_COLUMN = 1


class PreviewDialog(wx.Dialog):
    def __init__(self, parent: wx.Window, changes: tuple[Change, ...]) -> None:
        super().__init__(
            parent,
            title="Preview",
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        gap = self.FromDIP(GAP)
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.AppendColumn("Change", width=self.FromDIP(NAME_WIDTH))
        self.list.AppendColumn("From -> To", width=self.FromDIP(TEXT_WIDTH))
        for change in changes:
            self.list.Append(
                [
                    change.what,
                    change.text,
                ]
            )

        self.list.SetColumnWidth(TEXT_COLUMN, wx.LIST_AUTOSIZE)
        needed = self.list.GetColumnWidth(TEXT_COLUMN)
        self.list.SetColumnWidth(TEXT_COLUMN, max(needed, self.FromDIP(TEXT_WIDTH)))
        size = self.FromDIP(wx.Size(NAME_WIDTH + TEXT_WIDTH, HEIGHT))
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        self.list.SetInitialSize(wx.Size(size.width + 2 * scrollbar, size.height))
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
