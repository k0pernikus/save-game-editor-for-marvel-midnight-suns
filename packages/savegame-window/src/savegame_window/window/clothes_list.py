from collections.abc import Callable

import wx

from savegame_editor.wardrobe.clothes import Piece
from savegame_window.editing.clothes_rows import ClothesRow

NAME_WIDTH = 180
KIND_WIDTH = 180
SOURCE_WIDTH = 350


class ClothesList(wx.ListCtrl):
    def __init__(
        self,
        parent: wx.Window,
        when_ticked: Callable[
            [
                Piece,
                bool,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.EnableCheckBoxes()
        self.rows: tuple[ClothesRow, ...] = ()
        self.when_ticked = when_ticked
        self.is_filling = False
        self.AppendColumn("Clothes", width=self.FromDIP(NAME_WIDTH))
        self.AppendColumn("Kind", width=self.FromDIP(KIND_WIDTH))
        self.AppendColumn("How to get it", width=self.FromDIP(SOURCE_WIDTH))
        self.Bind(wx.EVT_LIST_ITEM_CHECKED, self._report)
        self.Bind(wx.EVT_LIST_ITEM_UNCHECKED, self._report)

    def _report(self, event: wx.ListEvent) -> None:
        if self.is_filling:
            return

        number = event.GetIndex()
        row = self.rows[number]
        if row.is_locked:
            self._tick(number, is_ticked=row.is_ticked)

            return

        wx.CallAfter(self.when_ticked, row.piece, self.IsItemChecked(number))

    def _tick(self, number: int, *, is_ticked: bool) -> None:
        self.is_filling = True
        self.CheckItem(number, is_ticked)
        self.is_filling = False

    def _fill(self, rows: tuple[ClothesRow, ...]) -> None:
        gray = wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT)
        self.DeleteAllItems()
        for number, row in enumerate(rows):
            self.Append(
                [
                    row.piece.title,
                    row.kind,
                    row.source,
                ]
            )
            if row.is_locked:
                self.SetItemTextColour(number, gray)

    def show(self, rows: tuple[ClothesRow, ...]) -> None:
        shown = [(row.piece, row.source) for row in self.rows]
        self.Freeze()
        self.is_filling = True
        if [(row.piece, row.source) for row in rows] != shown:
            self._fill(rows)

        for number, row in enumerate(rows):
            if self.IsItemChecked(number) != row.is_ticked:
                self.CheckItem(number, row.is_ticked)

        self.is_filling = False
        self.rows = rows
        self.Thaw()
