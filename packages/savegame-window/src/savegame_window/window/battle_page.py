from collections.abc import Callable, Sequence

import wx

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleCard,
    BattleHand,
    Pile,
    PlacedCard,
    WantedHand,
    with_card_in,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import DISCARD, PUT_BACK, TAKE
from savegame_window.window.card_table import CardTable
from savegame_window.window.headings import section_heading

GAP = 8
LINES_HEIGHT = 32
OTHER_PILES: tuple[Pile, ...] = ("Draw pile", "Discards")


class BattlePage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedHand,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.hand: BattleHand = NO_BATTLE
        self.title = section_heading(self, "Hand")
        self.held = CardTable(self, "Hand", self._show_picked, shows_piles=False)
        self.others = CardTable(
            self, "Draw pile and discards", self._show_picked, shows_piles=True
        )
        self.discard = self._button(DISCARD, self.held, "Discards")
        self.put_back = self._button(PUT_BACK, self.held, "Draw pile")
        self.take = self._button(TAKE, self.others, "Hand")
        self.held_effect = wx.StaticText(self, style=wx.ST_NO_AUTORESIZE)
        self.other_effect = wx.StaticText(self, style=wx.ST_NO_AUTORESIZE)
        self.held.when_activated = lambda: self._move(self.held, "Discards")
        self.others.when_activated = lambda: self._move(self.others, "Hand")
        self.buttons = [
            self.discard,
            self.put_back,
            self.take,
        ]
        self._lay_out()

    def _button(self, label: str, source: CardTable, target: Pile) -> wx.Button:
        button = wx.Button(self, label=label)
        button.Bind(wx.EVT_BUTTON, lambda _: self._move(source, target))

        return button

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        below_the_hand = wx.BoxSizer(wx.HORIZONTAL)
        for button in (self.discard, self.put_back):
            below_the_hand.Add(button, 0, wx.RIGHT, gap)

        below_the_hand.Add(self.held_effect, 1, wx.EXPAND)
        below_the_others = wx.BoxSizer(wx.HORIZONTAL)
        below_the_others.Add(self.take, 0, wx.RIGHT, gap)
        below_the_others.Add(self.other_effect, 1, wx.EXPAND)
        lines = self.FromDIP(LINES_HEIGHT)
        for effect in (self.held_effect, self.other_effect):
            effect.SetMinSize(wx.Size(-1, lines))

        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.title, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.held, 1, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        layout.Add(below_the_hand, 0, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        layout.Add(
            section_heading(self, "Draw pile and discards"), 0, wx.LEFT | wx.BOTTOM, gap
        )
        layout.Add(self.others, 1, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        layout.Add(below_the_others, 0, wx.EXPAND | wx.LEFT, gap)
        self.SetSizer(layout)

    def _move(self, source: CardTable, target: Pile) -> None:
        hand = self.hand
        if hand is NO_BATTLE:
            return

        cards: Sequence[BattleCard] = source.picked
        for card in cards:
            hand = with_card_in(hand, card, target)

        if hand != self.hand:
            self.when_changed(hand)

    def _show_picked(self) -> None:
        for table, label in (
            (self.held, self.held_effect),
            (self.others, self.other_effect),
        ):
            texts = [card.effect for card in table.picked]
            label.SetLabelText(texts[0] if len(texts) == 1 else "")

        has_held = bool(self.held.picked)
        self.discard.Enable(has_held)
        self.put_back.Enable(has_held)
        has_room = self.hand is not NO_BATTLE and self.hand.has_room
        self.take.Enable(has_room and bool(self.others.picked))

    def start(self) -> None:
        self.held.start()

    def show(self, form: Form) -> None:
        self.hand = form.hand
        hand = form.hand
        if hand is NO_BATTLE:
            self.held.show([])
            self.others.show([])

            return

        held = hand.cards_in("Hand")
        self.title.SetLabel(f"Hand, {len(held)} of {hand.most_in_hand} cards")
        self.held.show([PlacedCard(card=card, pile="Hand") for card in held])
        self.others.show(
            [
                PlacedCard(card=card, pile=pile)
                for pile in OTHER_PILES
                for card in hand.cards_in(pile)
            ]
        )
        self._show_picked()
