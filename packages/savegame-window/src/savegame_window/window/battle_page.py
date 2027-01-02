from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, replace

import wx

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleCard,
    BattleHand,
    Pile,
    WantedHand,
    with_card_in,
    with_combo,
    with_special_card,
)
from savegame_editor.battle.battle_values import WantedValues
from savegame_editor.battle.hero_combos import (
    HeroCombo,
    combo_text,
    possible_combos,
)
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_window.editing.card_line import battle_card_line, special_card_line
from savegame_window.editing.form import Form
from savegame_window.editing.labels import (
    ADD_SPECIAL,
    DISCARD,
    EXHAUST,
    PUT_BACK,
    TAKE,
)
from savegame_window.editing.undo_history import A_STEP_OF_ITS_OWN, EditedField
from savegame_window.window.card_table import CardTable, TableActions
from savegame_window.window.equipment_panel import EquipmentPanel
from savegame_window.window.fight_panel import FightPanel
from savegame_window.window.headings import section_heading
from savegame_window.window.lazy_choice import LazyChoice, Offer
from savegame_window.window.text_button import TextButton

GAP = 8
LINES_HEIGHT = 32


HEIGHTS: Mapping[Pile, int] = {
    "Hand": 4,
    "Draw pile": 5,
    "Played / Discarded": 3,
    "Exhausted": 3,
}


@dataclass(frozen=True, slots=True)
class PileSection:
    title: wx.StaticText
    table: CardTable


def _effect_of(picked: Sequence[BattleCard]) -> str:
    if len(picked) != 1:
        return ""

    return battle_card_line(picked[0])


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
                EditedField,
            ],
            None,
        ],
        when_equipped: Callable[
            [
                WantedEquipment,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.hand: BattleHand = NO_BATTLE
        self.used: Pile = "Hand"
        self.dragged: Pile = "Hand"
        self.fight = FightPanel(self, self._change_values)
        self.equipment = EquipmentPanel(self, when_equipped, is_upright=True)
        self.special = LazyChoice(self, self._offer_special, self._pick_special)
        self.picked_special = 0
        self.special.SetName("Special card")
        self.add = TextButton(self, label=ADD_SPECIAL)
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
            "Played / Discarded": self._button(DISCARD, "Played / Discarded", "Del"),
            "Exhausted": self._button(EXHAUST, "Exhausted", "Shift+Del"),
        }
        self.combo = wx.Choice(self)
        self.combo.SetName("Heroes of the combo")
        self.combo.Bind(wx.EVT_CHOICE, lambda _: self._change_combo())
        self.combos: tuple[HeroCombo, ...] = ()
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
        button = TextButton(self, label=label)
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
        fight = wx.BoxSizer(wx.HORIZONTAL)
        fight.Add(self.fight, 1, wx.EXPAND | wx.RIGHT, gap)
        fight.Add(self.equipment, 0, wx.EXPAND)
        layout.Add(fight, 0, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        layout.Add(top, 0, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        for pile, section in self.sections.items():
            part = wx.BoxSizer(wx.VERTICAL)
            part.Add(section.title, 0, wx.EXPAND | wx.BOTTOM, gap // 2)
            part.Add(section.table, 1, wx.EXPAND)
            sides = wx.EXPAND | wx.LEFT | wx.BOTTOM
            layout.Add(part, HEIGHTS[pile], sides, gap)

        below = wx.BoxSizer(wx.HORIZONTAL)
        for button in self.senders.values():
            below.Add(button, 0, middle | wx.RIGHT, gap)

        self.effect.SetMinSize(self.FromDIP(wx.Size(-1, LINES_HEIGHT)))
        below.Add(self.combo, 0, middle | wx.RIGHT, gap)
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
            self.when_changed(hand, A_STEP_OF_ITS_OWN)

    def _add_special(self) -> None:
        if self.hand is not NO_BATTLE:
            picked = self.hand.offered[self.picked_special]
            self.when_changed(with_special_card(self.hand, picked), A_STEP_OF_ITS_OWN)

    def _offer_special(self) -> Offer:
        if self.hand is NO_BATTLE:
            return Offer(labels=[], selected=wx.NOT_FOUND)

        cards = self.hand.offered

        return Offer(
            labels=[special_card_line(card) for card in cards],
            selected=self.picked_special,
        )

    def _pick_special(self, number: int) -> None:
        self.picked_special = number

    def _change_values(self, values: WantedValues, field: str) -> None:
        if self.hand is not NO_BATTLE:
            self.when_changed(replace(self.hand, values=values), field)

    def _change_combo(self) -> None:
        if self.hand is not NO_BATTLE:
            picked = self.combos[self.combo.GetSelection()]
            self.when_changed(with_combo(self.hand, picked), A_STEP_OF_ITS_OWN)

    def _combos_of(self, picked: Sequence[BattleCard]) -> tuple[HeroCombo, ...]:
        if self.hand is NO_BATTLE or len(picked) != 1:
            return ()

        return tuple(
            possible
            for combo in self.hand.recorded_combos
            if combo.card == picked[0].object_id
            for possible in possible_combos(combo, self.hand.values.current)
        )

    def _show_combo(self, picked: Sequence[BattleCard]) -> None:
        self.combos = self._combos_of(picked)
        self.combo.Show(bool(self.combos))
        self.combo.Enable(len(self.combos) > 1)
        if self.hand is NO_BATTLE or not self.combos:
            return

        fight = self.hand.values.current
        self.combo.Set([combo_text(combo, fight) for combo in self.combos])
        for number, combo in enumerate(self.combos):
            if combo in self.hand.combos:
                self.combo.SetSelection(number)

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
        self._show_combo(picked)
        for pile, button in self.senders.items():
            button.Enable(self._can_send(self.used, pile))

        self.add.Enable(has_room)
        self.Layout()

    def start(self) -> None:
        self.sections["Hand"].table.start()

    def prepare(self, form: Form) -> Iterator[None]:
        if form.hand is not NO_BATTLE:
            yield from self.fight.prepare(form.hand.values)
            yield from self.equipment.prepare(form.equipment)

    def show(self, form: Form) -> None:
        earlier = self.hand
        self.hand = form.hand
        hand = form.hand
        if hand is NO_BATTLE:
            for section in self.sections.values():
                section.table.show([])

            return

        self.fight.show(hand.values)
        self.equipment.show(form.equipment)
        if earlier is NO_BATTLE or earlier.offered != hand.offered:
            self.picked_special = 0

        self.special.show(special_card_line(hand.offered[self.picked_special]))
        for pile, section in self.sections.items():
            section.title.SetLabel(_title(hand, pile))
            section.table.show(hand.cards_in(pile))

        self._show_picked()
