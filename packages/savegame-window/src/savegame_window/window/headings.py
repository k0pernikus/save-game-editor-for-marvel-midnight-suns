import wx

HEADING_SCALE = 1.25


def plain_text(label: str) -> str:
    return label.replace("&", "")


def section_heading(parent: wx.Window, text: str) -> wx.StaticText:
    label = wx.StaticText(parent, label=text)
    font = label.GetFont()
    label.SetFont(font.Bold())

    return label


def heading(parent: wx.Window, text: str) -> wx.StaticText:
    label = wx.StaticText(parent, label=text, style=wx.ST_NO_AUTORESIZE)
    font = label.GetFont()
    bold = font.Bold()
    label.SetFont(bold.Scaled(HEADING_SCALE))
    label.SetMinSize(label.GetBestSize())

    return label
