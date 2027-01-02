from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import pairwise

import wx

from savegame_window.editing.painting_rows import TickRow
from savegame_window.window.headings import section_heading

GAP = 8
DETAIL_GAP = 4
ROWS_AT_ONCE = 2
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
        self.headings: dict[str, wx.StaticText] = {}
        self.described: dict[str, WrappedText] = {}
        self.SetSizer(wx.BoxSizer(wx.VERTICAL))
        self.Bind(wx.EVT_SIZE, self._fit_details)

    def _add_controls(self, row: TickRow) -> TickControls:
        box = wx.CheckBox(self, label=row.label.replace("&", "&&"))
        box.Bind(
            wx.EVT_CHECKBOX,
            lambda event: self.when_ticked(row.key, event.IsChecked()),
        )

        return TickControls(box=box, detail=wx.StaticText(self))

    def prepare(self, rows: tuple[TickRow, ...]) -> Iterator[None]:
        if all(row.key in self.controls for row in rows):
            return

        for count in range(ROWS_AT_ONCE, len(rows), ROWS_AT_ONCE):
            self.show(rows[:count])
            yield

    def _place(self, row: TickRow) -> wx.Sizer:
        controls = self.controls[row.key]
        controls.box.Show()
        controls.detail.Show(bool(row.detail))
        place = wx.BoxSizer(wx.VERTICAL)
        place.Add(controls.box)
        place.Add(controls.detail, 0, wx.LEFT, self.FromDIP(INDENT))

        return place

    def _heading(self, group: str) -> wx.StaticText:
        if group not in self.headings:
            self.headings[group] = section_heading(self, group)

        self.headings[group].Show()

        return self.headings[group]

    def _keep_tab_order(self, rows: tuple[TickRow, ...]) -> None:
        boxes = [self.controls[row.key].box for row in rows]
        for earlier, later in pairwise(boxes):
            later.MoveAfterInTabOrder(earlier)

    def _hide_others(self, rows: tuple[TickRow, ...], groups: list[str]) -> None:
        keys = {row.key for row in rows}
        for key, controls in self.controls.items():
            if key not in keys:
                controls.box.Hide()
                controls.detail.Hide()

        for group, heading in self.headings.items():
            heading.Show(len(groups) > 1 and group in groups)

    def _build(self, rows: tuple[TickRow, ...]) -> None:
        layout = self.GetSizer()
        layout.Clear()
        made = len(self.controls)
        for row in rows:
            if row.key not in self.controls:
                self.controls[row.key] = self._add_controls(row)

        gap = self.FromDIP(GAP)
        groups = list(dict.fromkeys(row.group for row in rows))
        for group in groups:
            if len(groups) > 1:
                layout.Add(self._heading(group), 0, wx.TOP | wx.BOTTOM, gap)

            grid = wx.FlexGridSizer(self.columns, gap, 2 * gap)
            for row in rows:
                if row.group == group:
                    grid.Add(self._place(row))

            layout.Add(grid, 0, wx.LEFT, gap)

        self._hide_others(rows, groups)
        if 0 < made < len(self.controls):
            self._keep_tab_order(rows)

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
