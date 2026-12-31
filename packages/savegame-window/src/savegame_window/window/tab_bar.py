from collections.abc import Callable

import wx

from savegame_window.editing.labels import without_letter
from savegame_window.editing.tab_rows import tab_places

GAP = 4
SIDE = 8
ABOVE = 4
ROUNDING = 3


class TabBar(wx.Control):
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
        super().__init__(parent, style=wx.BORDER_NONE)
        self.SetBackgroundStyle(wx.BG_STYLE_PAINT)
        self.titles: list[str] = []
        self.enabled: tuple[bool, ...] = ()
        self.selected = 0
        self.pick = pick
        self.tabs: list[wx.Rect] = []
        self.Bind(wx.EVT_PAINT, self._paint)
        self.Bind(wx.EVT_SIZE, self._fit)
        self.Bind(wx.EVT_LEFT_DOWN, self._click)
        self.Bind(wx.EVT_SET_FOCUS, self._redraw)
        self.Bind(wx.EVT_KILL_FOCUS, self._redraw)

    def show(self, titles: list[str], selected: int, enabled: tuple[bool, ...]) -> None:
        self.selected = selected
        self.enabled = enabled
        if titles != self.titles:
            self.titles = titles
            self._place_tabs()

        self.Refresh()

    def _place_tabs(self) -> None:
        side = self.FromDIP(SIDE)
        gap = self.FromDIP(GAP)
        height = self.GetCharHeight() + 2 * self.FromDIP(ABOVE)
        widths = [
            (
                (self)  # well-actually: multi-line
                .GetTextExtent(without_letter(title))
                .width
            )
            + 2 * side
            for title in self.titles
        ]
        room = (
            (self)  # well-actually: multi-line
            .GetClientSize()
            .width
        )
        places = tab_places(widths, room, gap)
        self.tabs = [
            wx.Rect(place.left, place.row * (height + gap), width, height)
            for place, width in zip(places, widths, strict=True)
        ]
        needed = max((tab.GetBottom() + 1 for tab in self.tabs), default=height)
        if (
            (self)  # well-actually: multi-line
            .GetMinSize()
            .height
        ) != needed:
            self.SetMinSize(wx.Size(-1, needed))
            wx.CallAfter(self._make_room)

    def _make_room(self) -> None:
        if self:
            parent = self.GetParent()
            parent.Layout()

    def _fit(self, event: wx.SizeEvent) -> None:
        event.Skip()
        self._place_tabs()
        self.Refresh()

    def _redraw(self, event: wx.FocusEvent) -> None:
        event.Skip()
        self.Refresh()

    def _click(self, event: wx.MouseEvent) -> None:
        self.SetFocus()
        for number, tab in enumerate(self.tabs):
            if not tab.Contains(event.GetPosition()):
                continue

            if self.enabled[number]:
                self.pick(number)

            return

    def _paint(self, _: wx.PaintEvent) -> None:
        canvas = wx.AutoBufferedPaintDC(self)
        canvas.SetBackground(wx.Brush(self.GetBackgroundColour()))
        canvas.Clear()
        canvas.SetFont(self.GetFont())
        for number, title in enumerate(self.titles):
            self._draw_tab(canvas, number, title)

    def _draw_tab(self, canvas: wx.DC, number: int, title: str) -> None:
        colour = wx.SystemSettings.GetColour
        tab = self.tabs[number]
        text = colour(wx.SYS_COLOUR_WINDOWTEXT)
        if not self.enabled[number]:
            text = colour(wx.SYS_COLOUR_GRAYTEXT)

        canvas.SetPen(wx.Pen(colour(wx.SYS_COLOUR_GRAYTEXT)))
        canvas.SetBrush(wx.TRANSPARENT_BRUSH)
        if number == self.selected:
            text = colour(wx.SYS_COLOUR_HIGHLIGHTTEXT)
            canvas.SetPen(wx.Pen(colour(wx.SYS_COLOUR_HIGHLIGHT)))
            canvas.SetBrush(wx.Brush(colour(wx.SYS_COLOUR_HIGHLIGHT)))

        canvas.DrawRoundedRectangle(tab, self.FromDIP(ROUNDING))
        canvas.SetTextForeground(text)
        canvas.DrawLabel(without_letter(title), tab, wx.ALIGN_CENTER, title.index("&"))
        if number == self.selected and self.HasFocus():
            renderer = wx.RendererNative.Get()
            inside = wx.Rect(*tab.Get())
            inside.Deflate(self.FromDIP(2))
            renderer.DrawFocusRect(self, canvas, inside)
