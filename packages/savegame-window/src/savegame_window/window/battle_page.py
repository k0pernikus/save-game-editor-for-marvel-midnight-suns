from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import wx

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleCard,
    BattleHand,
    Pile,
    WantedHand,
    with_card_in,
    with_special_card,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import ADD_SPECIAL, DISCARD, PUT_BACK, TAKE
from savegame_window.window.card_table import CardTable, TableActions
from savegame_window.window.headings import section_heading

GAP = 8
LINES_HEIGHT = 32


HEIGHTS: Mapping[Pile, int] = {
    "Hand": 4,
    "Draw pile": 5,
    "Discards": 3,
}


@dataclass(frozen=True, slots=True)
class PileSection:
    title: wx.StaticText
    table: CardTable


def _effect_of(picked: Sequence[BattleCard]) -> str:
    if len(picked) != 1:
        return ""

    return f"{picked[0].title}: {picked[0].effect}"


def _title(hand: WantedHand, pile: Pile) -> str:
    count = len(hand.cards_in(pile))
    if pile == "Hand":
        return f"Hand, {count} of {hand.most_in_hand} cards"

    return f"{pile}, {count} {'card' if count == 1 else 'cards'}"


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
        self.used: Pile = "Hand"
        self.dragged: Pile = "Hand"
        self.special = wx.Choice(self)
        self.special.SetName("Special card")
        self.add = wx.Button(self, label=ADD_SPECIAL)
        self.add.Bind(wx.EVT_BUTTON, lambda _: self._add_special())
        self.sections = {
            pile: PileSection(
                title=section_heading(self, pile),
                table=self._add_table(pile),
            )
            for pile in HEIGHTS
        }
        self.senders: Mapping[Pile, wx.Button] = {
            "Hand": self._button(TAKE, "Hand", "Ctrl+Up"),
            "Draw pile": self._button(PUT_BACK, "Draw pile", "Ctrl+Down"),
            "Discards": self._button(DISCARD, "Discards", "Del"),
        }
        self.effect = wx.StaticText(self, style=wx.ST_NO_AUTORESIZE)
        self.buttons = [
            self.add,
            *self.senders.values(),
        ]
        self._lay_out()

    def _add_table(self, pile: Pile) -> CardTable:
        actions = TableActions(
            pick=lambda: self._use(pile),
            send=lambda target: self._send(pile, target),
            can_send=lambda target: self._can_send(pile, target),
            drag=lambda: self._start_dragging(pile),
            is_dragged=lambda: self.dragged == pile,
            can_take=lambda: self._can_send(self.dragged, pile),
            take=lambda: self._send(self.dragged, pile),
        )

        return CardTable(self, pile, actions)

    def _button(self, label: str, target: Pile, key: str) -> wx.Button:
        button = wx.Button(self, label=label)
        button.SetToolTip(key)
        button.Bind(wx.EVT_BUTTON, lambda _: self._send(self.used, target))

        return button

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.special, 1, middle | wx.RIGHT, gap)
        top.Add(self.add, 0, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(top, 0, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        for pile, section in self.sections.items():
            layout.Add(section.title, 0, wx.EXPAND | wx.LEFT, gap)
            layout.AddSpacer(gap // 2)
            layout.Add(
                section.table,
                HEIGHTS[pile],
                wx.EXPAND | wx.LEFT | wx.BOTTOM,
                gap,
            )

        below = wx.BoxSizer(wx.HORIZONTAL)
        for button in self.senders.values():
            below.Add(button, 0, middle | wx.RIGHT, gap)

        self.effect.SetMinSize(self.FromDIP(wx.Size(-1, LINES_HEIGHT)))
        below.Add(self.effect, 1, middle)
        layout.Add(below, 0, wx.EXPAND | wx.LEFT, gap)
        self.SetSizer(layout)

    def _start_dragging(self, pile: Pile) -> None:
        self.dragged = pile

    def _can_send(self, source: Pile, target: Pile) -> bool:
        count = len(self.sections[source].table.picked)
        if self.hand is NO_BATTLE or count == 0:
            return False

        return source != target and self.hand.has_room_for(count, target)

    def _send(self, source: Pile, target: Pile) -> None:
        hand = self.hand
        if hand is NO_BATTLE or not self._can_send(source, target):
            return

        for card in self.sections[source].table.picked:
            hand = with_card_in(hand, card, target)

        if hand != self.hand:
            self.when_changed(hand)

    def _add_special(self) -> None:
        if self.hand is not NO_BATTLE:
            picked = self.hand.offered[self.special.GetSelection()]
            self.when_changed(with_special_card(self.hand, picked))

    def _pick_none_outside(self, pile: Pile) -> None:
        for other, section in self.sections.items():
            if other != pile:
                section.table.pick_none()

    def _use(self, pile: Pile) -> None:
        if self.sections[pile].table.picked:
            self.used = pile
            self._pick_none_outside(pile)

        self._show_picked()

    def _show_picked(self) -> None:
        picked = self.sections[self.used].table.picked
        has_room = self.hand is not NO_BATTLE and self.hand.has_room
        self.effect.SetLabelText(_effect_of(picked))
        for pile, button in self.senders.items():
            button.Enable(self._can_send(self.used, pile))

        self.add.Enable(has_room)

    def start(self) -> None:
        self.sections["Hand"].table.start()

    def _show_offered(self, hand: WantedHand) -> None:
        labels = [
            f"{card.title} ({card.owner}): {card.effect}" for card in hand.offered
        ]
        if labels != self.special.GetStrings():
            self.special.Set(labels)
            self.special.SetSelection(0)

    def show(self, form: Form) -> None:
        self.hand = form.hand
        hand = form.hand
        if hand is NO_BATTLE:
            for section in self.sections.values():
                section.table.show([])

            return

        self._show_offered(hand)
        for pile, section in self.sections.items():
            section.title.SetLabel(_title(hand, pile))
            section.table.show(hand.cards_in(pile))

        self._show_picked()
