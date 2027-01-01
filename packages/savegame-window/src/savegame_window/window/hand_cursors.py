from collections.abc import Sequence
from dataclasses import dataclass

import wx

SIDE = 32
MIDDLE = 16
OUTLINE = 2.5


@dataclass(frozen=True, slots=True)
class Stroke:
    start: wx.RealPoint
    end: wx.RealPoint
    width: float


def _stroke(start: Sequence[float], end: Sequence[float], width: float) -> Stroke:
    return Stroke(start=wx.RealPoint(*start), end=wx.RealPoint(*end), width=width)


OPEN_HAND = (
    _stroke((11, 15), (9, 8), 3.5),
    _stroke((14.5, 14), (14, 5), 3.5),
    _stroke((18.5, 14), (19, 5.5), 3.5),
    _stroke((22, 15), (23.5, 8.5), 3.5),
    _stroke((10.5, 21), (6, 16), 3.5),
    _stroke((14, 18), (19.5, 18), 9),
    _stroke((15, 22), (18.5, 22), 9),
)
CLOSED_HAND = (
    _stroke((11, 15), (11, 12.5), 3.5),
    _stroke((14.5, 14), (14.5, 11), 3.5),
    _stroke((18.5, 14), (18.5, 11), 3.5),
    _stroke((22, 15), (22, 12.5), 3.5),
    _stroke((10.5, 21), (8.5, 17.5), 3.5),
    _stroke((14, 18), (19.5, 18), 9),
    _stroke((15, 22), (18.5, 22), 9),
)
KNUCKLES = tuple(
    _stroke((across, 12.5), (across, 15.5), 1) for across in (12.75, 16.5, 20.25)
)


def _draw(
    drawing: wx.GraphicsContext,
    strokes: Sequence[Stroke],
    color: wx.Colour,
    more: float,
) -> None:
    for stroke in strokes:
        pen = wx.GraphicsPenInfo(color, stroke.width + more)
        pen.Cap(wx.CAP_ROUND)
        drawing.SetPen(drawing.CreatePen(pen))
        drawing.StrokeLine(stroke.start.x, stroke.start.y, stroke.end.x, stroke.end.y)


def _cursor(
    window: wx.Window, hand: Sequence[Stroke], lines: Sequence[Stroke]
) -> wx.Cursor:
    side = window.FromDIP(SIDE)
    bitmap = wx.Bitmap.FromRGBA(side, side)
    canvas = wx.MemoryDC(bitmap)
    drawing = wx.GraphicsContext.Create(canvas)
    drawing.Scale(side / SIDE, side / SIDE)
    _draw(drawing, hand, wx.BLACK, OUTLINE)
    _draw(drawing, hand, wx.WHITE, 0)
    _draw(drawing, lines, wx.BLACK, 0)
    drawing.Flush()
    canvas.SelectObject(wx.NullBitmap)
    image = bitmap.ConvertToImage()
    for option in (wx.IMAGE_OPTION_CUR_HOTSPOT_X, wx.IMAGE_OPTION_CUR_HOTSPOT_Y):
        image.SetOption(option, window.FromDIP(MIDDLE))

    return wx.Cursor(image)


def open_hand(window: wx.Window) -> wx.Cursor:
    return _cursor(window, OPEN_HAND, ())


def closed_hand(window: wx.Window) -> wx.Cursor:
    return _cursor(window, CLOSED_HAND, KNUCKLES)
