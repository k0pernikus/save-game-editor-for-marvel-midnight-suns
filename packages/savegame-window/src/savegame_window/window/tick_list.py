from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_window.editing.painting_rows import TickRow
from savegame_window.window.headings import section_heading

GAP = 8
DETAIL_GAP = 4
INDENT = 20
NARROWEST_DETAIL = 200


@dataclass(frozen=True, slots=True)
class TickControls:
    box: wx.CheckBox
    detail: wx.StaticText


@dataclass(frozen=True, slots=True)
class WrappedText:
    text: str
    width: int


class TickList(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_ticked: Callable[
            [
                str,
                bool,
            ],
            None,
        ],
        columns: int = 1,
    ) -> None:
        super().__init__(parent)
        self.when_ticked = when_ticked
        self.columns = columns
        self.rows: tuple[TickRow, ...] = ()
        self.controls: dict[str, TickControls] = {}
        self.described: dict[str, WrappedText] = {}
        self.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.Bind(wx.EVT_SIZE, self._fit_details)

    def _add_row(self, row: TickRow) -> wx.Sizer:
        box = wx.CheckBox(self, label=row.label.replace("&", "&&"))
        box.Bind(
            wx.EVT_CHECKBOX,
            lambda event: self.when_ticked(row.key, event.IsChecked()),
        )
        detail = wx.StaticText(self, label=row.detail)
        detail.Show(bool(row.detail))
        self.controls[row.key] = TickControls(box=box, detail=detail)
        place = wx.BoxSizer(wx.VERTICAL)
        place.Add(box)
        place.Add(detail, 0, wx.LEFT, self.FromDIP(INDENT))

        return place

    def _build(self, rows: tuple[TickRow, ...]) -> None:
        layout = self.GetSizer()
        layout.Clear(delete_windows=True)
        self.controls = {}
        self.described = {}
        gap = self.FromDIP(GAP)
        groups = list(dict.fromkeys(row.group for row in rows))
        for group in groups:
            if len(groups) > 1:
                layout.Add(section_heading(self, group), 0, wx.TOP | wx.BOTTOM, gap)

            grid = wx.FlexGridSizer(self.columns, gap, 2 * gap)
            for row in rows:
                if row.group == group:
                    grid.Add(self._add_row(row))

            layout.Add(grid, 0, wx.LEFT, gap)

    def _detail_width(self) -> int:
        room = self.GetClientSize()
        taken = self.FromDIP(INDENT) + 2 * self.FromDIP(GAP)

        return max(room.width - taken, self.FromDIP(NARROWEST_DETAIL))

    def _show_details(self) -> None:
        width = self._detail_width()
        for row in self.rows:
            wanted = WrappedText(text=row.detail, width=width)
            if self.described.get(row.key) != wanted:
                self.described[row.key] = wanted
                detail = self.controls[row.key].detail
                detail.SetLabelText(row.detail)
                detail.Wrap(width)

    def _fit_details(self, event: wx.SizeEvent) -> None:
        event.Skip()
        self._show_details()
        self.Layout()

    def start(self) -> bool:
        for controls in self.controls.values():
            if controls.box.IsEnabled():
                controls.box.SetFocus()

                return True

        return False

    def show(self, rows: tuple[TickRow, ...]) -> None:
        known = [row.key for row in self.rows]
        self.rows = rows
        if [row.key for row in rows] != known:
            self._build(rows)

        for row in rows:
            box = self.controls[row.key].box
            box.SetValue(row.is_ticked)
            box.Enable(not row.is_locked)

        self._show_details()
        self.Layout()
