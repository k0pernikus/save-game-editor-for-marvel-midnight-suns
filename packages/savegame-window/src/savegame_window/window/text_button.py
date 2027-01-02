import wx


class TextButton(wx.Button):
    def __init__(self, parent: wx.Window, label: str) -> None:
        super().__init__(parent, label=label)
        self.plain_text = wx.NullColour
        look = wx.SystemSettings.GetAppearance()
        if look.IsDark():
            self.plain_text = wx.SystemSettings.GetColour(wx.SYS_COLOUR_BTNTEXT)
            self.SetForegroundColour(self.plain_text)
