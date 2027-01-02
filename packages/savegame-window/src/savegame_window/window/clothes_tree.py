from collections.abc import Callable
from dataclasses import dataclass

import wx
from wx import dataview

from savegame_editor.wardrobe.clothes import Piece
from savegame_window.editing.clothes_rows import ClothesGroup, ClothesRow

NAME_WIDTH = 250
SUIT_WIDTH = 150
SOURCE_WIDTH = 385


@dataclass(frozen=True, slots=True)
class GroupItem:
    item: dataview.TreeListItem
    path: str


@dataclass(frozen=True, slots=True)
class RowItem:
    item: dataview.TreeListItem
    path: str


def _state(group: ClothesGroup) -> int:
    if group.ticked == 0:
        return wx.CHK_UNCHECKED

    if group.ticked == len(group.every_row):
        return wx.CHK_CHECKED

    return wx.CHK_UNDETERMINED


class ClothesTree(dataview.TreeListCtrl):
    def __init__(
        self,
        parent: wx.Window,
        when_ticked: Callable[
            [
                list[Piece],
                bool,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=dataview.TL_3STATE)
        self.when_ticked = when_ticked
        self.known: list[str] = []
        self.groups: list[GroupItem] = []
        self.rows: list[RowItem] = []
        self.AppendColumn("Clothes", self.FromDIP(NAME_WIDTH))
        self.AppendColumn("Color for suit", self.FromDIP(SUIT_WIDTH))
        self.AppendColumn("Status", self.FromDIP(SOURCE_WIDTH))
        self.Bind(dataview.EVT_TREELIST_ITEM_CHECKED, self._report)
        self.Bind(dataview.EVT_TREELIST_ITEM_ACTIVATED, self._toggle)
        self.shown: dict[str, ClothesRow] = {}
        self.inside: dict[str, ClothesGroup] = {}

    def _report(self, event: dataview.TreeListEvent) -> None:
        item = event.GetItem()
        is_ticked = self.GetCheckedState(item) == wx.CHK_CHECKED
        wx.CallAfter(self.when_ticked, self._pieces_at(item), is_ticked)

    def _pieces_at(self, item: dataview.TreeListItem) -> list[Piece]:
        for known in self.rows:
            if known.item == item:
                return [
                    self.shown[known.path].piece,
                ]

        return [
            row.piece
            for group in self.groups
            if group.item == item
            for row in self.inside[group.path].every_row
        ]

    def _toggle(self, event: dataview.TreeListEvent) -> None:
        item = event.GetItem()
        if self.IsExpanded(item):
            self.Collapse(item)

            return

        self.Expand(item)

    def _add(
        self,
        parent: dataview.TreeListItem,
        group: ClothesGroup,
        above: str,
    ) -> None:
        path = f"{above}/{group.title}"
        item = self.AppendItem(parent, group.title)
        self.groups.append(GroupItem(item=item, path=path))
        for part in group.parts:
            self._add(item, part, path)

        for row in group.rows:
            line = self.AppendItem(item, row.title)
            self.SetItemText(line, 1, row.worn_with)
            self.rows.append(RowItem(item=line, path=row.piece.path))

    def _build(self, groups: tuple[ClothesGroup, ...]) -> None:
        self.DeleteAllItems()
        self.groups = []
        self.rows = []
        self.inside = {}
        for group in groups:
            self._add(self.GetRootItem(), group, "")

    def _remember(self, group: ClothesGroup, above: str) -> None:
        path = f"{above}/{group.title}"
        self.inside[path] = group
        for part in group.parts:
            self._remember(part, path)

    def open_group(self, title: str) -> None:
        for known in self.groups:
            if known.path == f"/{title}":
                self.Expand(known.item)

    def open_every_group(self) -> None:
        for known in self.groups:
            self.Expand(known.item)

    def start(self) -> None:
        self.SetFocus()

    def show(self, groups: tuple[ClothesGroup, ...]) -> None:
        rows = [row for group in groups for row in group.every_row]
        paths: list[str] = [row.piece.path for row in rows]
        self.Freeze()
        if paths != self.known:
            self._build(groups)
            self.shown = {}

        before = self.shown
        self.known = paths
        self.shown = {row.piece.path: row for row in rows}
        for group in groups:
            self._remember(group, "")

        for line in self.rows:
            row = self.shown[line.path]
            if before.get(line.path) != row:
                self.SetItemText(line.item, 2, row.source)

            self._tick(line.item, wx.CHK_CHECKED if row.is_ticked else wx.CHK_UNCHECKED)

        for known in self.groups:
            group = self.inside[known.path]
            self.SetItemText(
                known.item, 2, f"{group.ticked} of {len(group.every_row)} unlocked"
            )
            self._tick(known.item, _state(group))

        self.Thaw()

    def _tick(self, item: dataview.TreeListItem, state: int) -> None:
        if self.GetCheckedState(item) != state:
            self.CheckItem(item, state)
