import wx

from savegame_window.window.drawing import set_text

ORANGE = wx.Colour(255, 160, 40)
DARK_ORANGE = wx.Colour(170, 80, 0)
ON_ORANGE = wx.Colour(0, 0, 0)
SIDE_GAP = 8
EDGE_GAP = 3


def unsaved_color() -> wx.Colour:
    look = wx.SystemSettings.GetAppearance()

    return ORANGE if look.IsDark() else DARK_ORANGE


def _label(count: int) -> str:
    return f"UNSAVED: {count} {'change' if count == 1 else 'changes'}"


class UnsavedBadge(wx.Panel):
    def __init__(self, parent: wx.Window) -> None:
        super().__init__(parent)
        self.SetBackgroundColour(ORANGE)
        self.text = wx.StaticText(self)
        font = self.text.GetFont()
        self.text.SetFont(font.Bold())
        self.text.SetForegroundColour(ON_ORANGE)
        sides = wx.BoxSizer(wx.HORIZONTAL)
        sides.Add(self.text, 0, wx.LEFT | wx.RIGHT, self.FromDIP(SIDE_GAP))
        edges = wx.BoxSizer(wx.VERTICAL)
        edges.Add(sides, 0, wx.TOP | wx.BOTTOM, self.FromDIP(EDGE_GAP))
        self.SetSizer(edges)
        self.Hide()

    def show(self, count: int) -> None:
        if count > 0:
            set_text(self.text, _label(count))

        self.Show(count > 0)
