from collections.abc import Callable

import wx

from savegame_editor.decks.card_stock import MOST_COPIES, with_amount
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_window.editing.card_rows import (
    CardFilter,
    CardRow,
    card_inventory,
    what_gets_lost,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import AMOUNT, ONLY_MISSING, UPGRADED_EFFECTS
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.card_tree import NO_CARD, CardActions, CardTree

GAP = 8
AMOUNT_WIDTH = 70
TEXT_HEIGHT = 34
WARNING = wx.Colour(224, 124, 0)


class CardPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                tuple[WantedDeck, ...],
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.decks: tuple[WantedDeck, ...] = ()
        self.search = wx.SearchCtrl(self)
        self.search.SetDescriptiveText("Search cards and effects (Ctrl+F)")
        self.search.ShowCancelButton(show=True)
        self.search.Bind(wx.EVT_TEXT, lambda _: self._show_cards())
        self.search.Bind(wx.EVT_SEARCH_CANCEL, lambda _: self.search.Clear())
        self.only_missing = wx.CheckBox(self, label=ONLY_MISSING)
        self.upgraded = wx.CheckBox(self, label=UPGRADED_EFFECTS)
        for box in (self.only_missing, self.upgraded):
            box.Bind(wx.EVT_CHECKBOX, lambda _: self._show_cards())

        self.tree = CardTree(
            self,
            CardActions(
                pick=self._show_picked, tick=self._tick, change=self._change_by
            ),
        )
        self.label = wx.StaticText(self, label=AMOUNT)
        self.amount = AmountField(
            self,
            FieldLimits(label="Amount", highest=MOST_COPIES, step=1),
            self._edit,
        )
        self.effect = wx.StaticText(self, style=wx.ST_NO_AUTORESIZE)
        self.lost = wx.StaticText(self)
        self.lost.SetForegroundColour(WARNING)
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        self.amount.SetMinSize(self.FromDIP(wx.Size(AMOUNT_WIDTH, -1)))
        self.effect.SetMinSize(self.FromDIP(wx.Size(-1, TEXT_HEIGHT)))
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.search, 1, middle | wx.RIGHT, 2 * gap)
        top.Add(self.only_missing, 0, middle | wx.RIGHT, 2 * gap)
        top.Add(self.upgraded, 0, middle)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.label, 0, middle | wx.RIGHT, gap)
        bottom.Add(self.amount, 0, middle | wx.RIGHT, 2 * gap)
        bottom.Add(self.effect, 1, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(top, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.tree, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, gap)
        layout.Add(self.lost, 0, wx.LEFT | wx.TOP, gap)
        layout.Add(bottom, 0, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(layout)

    def _with(self, rows: tuple[CardRow, ...], amount: int) -> tuple[WantedDeck, ...]:
        decks = {deck.recorded.hero: deck for deck in self.decks}
        for row in rows:
            decks[row.hero] = with_amount(decks[row.hero], row.stock.card, amount)

        return tuple(decks.values())

    def _change(self, rows: tuple[CardRow, ...], amount: int) -> None:
        decks = self._with(rows, amount)
        if decks == self.decks:
            self._show_cards()

            return

        self.when_changed(decks)

    def _tick(self, rows: tuple[CardRow, ...], is_ticked: bool) -> None:
        is_group = len(rows) > 1
        unfound = [row for row in rows if not row.stock.was_found]
        meant = [
            row for row in unfound if not is_group or not row.stock.card.is_legendary
        ]
        self._change(tuple(meant), 1 if is_ticked else 0)

    def _change_by(self, step: int) -> None:
        row = self.tree.picked
        if row is not NO_CARD and row.stock.is_found:
            self._change((row,), max(row.stock.amount + step, 0))

    def _edit(self) -> None:
        row = self.tree.picked
        is_usable = row is not NO_CARD and self.amount.IsEnabled()
        if is_usable and self.amount.amount != row.stock.amount:
            self._change((row,), self.amount.amount)

    def start(self) -> None:
        self.tree.start()

    def find(self) -> None:
        self.search.SetFocus()
        self.search.SelectAll()

    def _show_picked(self) -> None:
        row = self.tree.picked
        if row is NO_CARD:
            self.amount.Disable()
            self.effect.SetLabelText("")

            return

        self.amount.Enable(row.stock.is_found)
        self.amount.SetRange(row.stock.in_deck, MOST_COPIES)
        if self.amount.amount != row.stock.amount:
            self.amount.SetValue(row.stock.amount)

        self.effect.SetLabelText(row.about)

    def _show_cards(self) -> None:
        text = self.search.GetValue()
        wanted = CardFilter(
            text=text,
            only_missing=self.only_missing.GetValue(),
            shows_upgraded=self.upgraded.GetValue(),
        )
        self.tree.show(card_inventory(self.decks, wanted))
        if text.strip() or wanted.only_missing:
            self.tree.open_every_group()

        lost = what_gets_lost(self.decks)
        self.lost.SetLabelText(lost)
        self.lost.Show(bool(lost))
        self._show_picked()
        self.Layout()

    def show(self, form: Form) -> None:
        self.decks = form.decks
        self._show_cards()
