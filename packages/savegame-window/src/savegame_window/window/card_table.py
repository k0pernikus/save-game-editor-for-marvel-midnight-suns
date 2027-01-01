from collections.abc import Callable, Sequence

import wx

from savegame_editor.battle.battle_hand import BattleCard, PlacedCard

EFFECT = "Effect"
PILE = "Pile"
NARROWEST_EFFECT = 200
WIDTHS = {
    "Card": 175,
    "Hero": 110,
    EFFECT: NARROWEST_EFFECT,
    "Heroism cost": 90,
    "Heroism gain": 90,
    PILE: 75,
}


class CardTable(wx.ListCtrl):
    def __init__(
        self,
        parent: wx.Window,
        name: str,
        when_picked: Callable[[], None],
        *,
        shows_piles: bool,
    ) -> None:
        super().__init__(parent, style=wx.LC_REPORT)
        self.SetName(name)
        self.rows: tuple[PlacedCard, ...] = ()
        self.when_activated: Callable[[], None] = when_picked
        self.titles = [title for title in WIDTHS if shows_piles or title != PILE]
        for title in self.titles:
            self.AppendColumn(title, width=self.FromDIP(WIDTHS[title]))

        self.Bind(wx.EVT_SIZE, self._fit_effects)

        self.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _: when_picked())
        self.Bind(wx.EVT_LIST_ITEM_DESELECTED, lambda _: when_picked())
        self.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _: self.when_activated())

    def _fit_effects(self, event: wx.SizeEvent) -> None:
        event.Skip()
        others = sum(WIDTHS[title] for title in self.titles if title != EFFECT)
        room = self.GetClientSize()
        width = max(room.width - self.FromDIP(others), self.FromDIP(NARROWEST_EFFECT))
        self.SetColumnWidth(self.titles.index(EFFECT), width)

    @property
    def picked(self) -> list[BattleCard]:
        return [
            row.card for number, row in enumerate(self.rows) if self.IsSelected(number)
        ]

    def start(self) -> None:
        self.SetFocus()
        if self.rows and self.GetFocusedItem() == wx.NOT_FOUND:
            self.Focus(0)
            self.Select(0)

    def show(self, rows: Sequence[PlacedCard]) -> None:
        if tuple(rows) == self.rows:
            return

        place = self.GetFocusedItem()
        self.rows = tuple(rows)
        self.Freeze()
        self.DeleteAllItems()
        for row in rows:
            card = row.card
            texts = [
                card.title,
                card.owner,
                card.effect,
                str(card.heroism_cost),
                str(card.heroism_gain),
                row.pile,
            ]
            self.Append(texts[: len(self.titles)])

        if rows and place != wx.NOT_FOUND:
            self.Focus(min(place, len(rows) - 1))
            self.Select(min(place, len(rows) - 1))

        self.Thaw()
