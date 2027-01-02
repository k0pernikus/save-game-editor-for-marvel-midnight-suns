from collections.abc import Callable
from dataclasses import dataclass

import wx
from wx import dataview

from savegame_window.editing.card_rows import CardRow, HeroCards

NARROWEST_EFFECT = 200
EFFECT = "Effect"
WIDTHS = {
    "Card": 205,
    "Type": 75,
    "Amount": 85,
    "In deck": 60,
    "Modification": 160,
    EFFECT: NARROWEST_EFFECT,
    "Heroism cost": 90,
    "Heroism gain": 90,
}
STEPS = {
    ord("+"): 1,
    wx.WXK_NUMPAD_ADD: 1,
    ord("-"): -1,
    wx.WXK_NUMPAD_SUBTRACT: -1,
}
NO_CARD = sentinel("NO_CARD")


@dataclass(frozen=True, slots=True)
class CardActions:
    pick: Callable[[], None]
    tick: Callable[
        [
            tuple[CardRow, ...],
            bool,
        ],
        None,
    ]
    change: Callable[
        [
            int,
        ],
        None,
    ]


@dataclass(frozen=True, slots=True)
class CardItem:
    item: dataview.TreeListItem
    key: str


class CardTree(dataview.TreeListCtrl):
    def __init__(self, parent: wx.Window, actions: CardActions) -> None:
        super().__init__(parent, style=dataview.TL_3STATE)
        self.actions = actions
        self.shown: tuple[HeroCards, ...] = ()
        self.groups: list[CardItem] = []
        self.cards: list[CardItem] = []
        for title, width in WIDTHS.items():
            self.AppendColumn(title, self.FromDIP(width))

        self.Bind(dataview.EVT_TREELIST_SELECTION_CHANGED, lambda _: actions.pick())
        self.Bind(dataview.EVT_TREELIST_ITEM_CHECKED, self._report)
        self.Bind(wx.EVT_CHAR_HOOK, self._change_by_key)
        self.Bind(wx.EVT_SIZE, self._fit_effects)

    def _fit_effects(self, event: wx.SizeEvent) -> None:
        event.Skip()
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        others = sum(width for title, width in WIDTHS.items() if title != EFFECT)
        room = self.GetClientSize()
        width = room.width - self.FromDIP(others) - 2 * scrollbar
        titles = list(WIDTHS)
        self.SetColumnWidth(
            titles.index(EFFECT), max(width, self.FromDIP(NARROWEST_EFFECT))
        )

    def _change_by_key(self, event: wx.KeyEvent) -> None:
        pressed = event.GetUnicodeKey() or event.GetKeyCode()
        if pressed not in STEPS:
            event.Skip()

            return

        self.actions.change(STEPS[pressed])

    def _rows_at(self, item: dataview.TreeListItem) -> tuple[CardRow, ...]:
        rows = {row.key: row for group in self.shown for row in group.rows}
        for known in self.cards:
            if known.item == item:
                return (rows[known.key],)

        for known, group in zip(self.groups, self.shown, strict=True):
            if known.item == item:
                return group.rows

        return ()

    def _report(self, event: dataview.TreeListEvent) -> None:
        item = event.GetItem()
        is_ticked = self.GetCheckedState(item) == wx.CHK_CHECKED
        wx.CallAfter(self.actions.tick, self._rows_at(item), is_ticked)

    @property
    def picked(self) -> CardRow | NO_CARD:
        rows = self._rows_at(self.GetSelection())
        if len(rows) != 1:
            return NO_CARD

        return rows[0]

    def _build(self, groups: tuple[HeroCards, ...]) -> None:
        self.DeleteAllItems()
        self.groups = []
        self.cards = []
        for group in groups:
            above = self.AppendItem(self.GetRootItem(), group.title)
            self.groups.append(CardItem(item=above, key=group.hero))
            for row in group.rows:
                item = self.AppendItem(above, row.texts[0])
                self.cards.append(CardItem(item=item, key=row.key))

    def open_every_group(self) -> None:
        for known in self.groups:
            self.Expand(known.item)

    def _set_text(self, item: dataview.TreeListItem, column: int, text: str) -> None:
        if self.GetItemText(item, column) != text:
            self.SetItemText(item, column, text)

    def _set_state(self, item: dataview.TreeListItem, state: int) -> None:
        if self.GetCheckedState(item) != state:
            self.CheckItem(item, state)

    def show(self, groups: tuple[HeroCards, ...]) -> None:
        keys = [row.key for group in groups for row in group.rows]
        self.Freeze()
        self.shown = groups
        if keys != [known.key for known in self.cards]:
            self._build(groups)

        rows = [row for group in groups for row in group.rows]
        for known, row in zip(self.cards, rows, strict=True):
            for column, text in enumerate(row.texts):
                self._set_text(known.item, column, text)

            is_found = row.stock.is_found
            self._set_state(
                known.item, wx.CHK_CHECKED if is_found else wx.CHK_UNCHECKED
            )

        for known, group in zip(self.groups, groups, strict=True):
            self._set_text(known.item, 2, f"{group.found} of {group.known} found")
            found = all(row.stock.is_found for row in group.rows)
            self._set_state(
                known.item, wx.CHK_CHECKED if found else wx.CHK_UNDETERMINED
            )

        self.Thaw()

    def start(self) -> None:
        self.SetFocus()
