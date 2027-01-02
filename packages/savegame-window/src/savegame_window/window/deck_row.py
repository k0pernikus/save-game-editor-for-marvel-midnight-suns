import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import wx

from savegame_editor.decks.card_catalogue import Card
from savegame_editor.decks.deck_rules import FITS
from savegame_editor.decks.wanted_deck import (
    WantedDeck,
    modification_choices,
    with_card,
    with_modification,
    with_upgrade,
)
from savegame_window.editing.card_menu import CardGroup, marked_title
from savegame_window.window.drawing import set_text, wrapped
from savegame_window.window.menu_button import MenuButton, menu_text

CARD_WIDTH = 165
MODIFICATION_WIDTH = 190
FILLS_SLOWLY = sys.platform == "win32"
WITHOUT_BONUS_TEXT = "The stronger version of this card."


@dataclass(frozen=True, slots=True)
class RowActions:
    deck: Callable[[], WantedDeck]
    menu: Callable[
        [
            int,
        ],
        tuple[CardGroup, ...],
    ]
    change: Callable[
        [
            WantedDeck,
        ],
        None,
    ]


class DeckRow:
    def __init__(self, parent: wx.Window, place: int, actions: RowActions) -> None:
        self.place = place
        self.actions = actions
        self.card = MenuButton(parent, self._card_menu)
        self.card.SetToolTip("Pick another card.")
        self.kind = wx.StaticText(parent)
        self.upgraded = wx.CheckBox(parent, label="")
        self.upgraded.SetName("Upgraded")
        self.modification = wx.ComboBox(parent, style=wx.CB_READONLY)
        self.effect = wx.StaticText(parent)
        self.described = ("", 0)
        self.cost = wx.StaticText(parent)
        self.gain = wx.StaticText(parent)
        self.is_filled = False
        self.card.SetMinSize(parent.FromDIP(wx.Size(CARD_WIDTH, -1)))
        self.modification.SetMinSize(parent.FromDIP(wx.Size(MODIFICATION_WIDTH, -1)))
        self.upgraded.Bind(wx.EVT_CHECKBOX, self._upgrade)
        self.modification.Bind(wx.EVT_COMBOBOX, self._modify)
        self.modification.Bind(wx.EVT_COMBOBOX_DROPDOWN, self._fill_when_used)
        self.modification.Bind(wx.EVT_SET_FOCUS, self._fill_when_used)

    @property
    def controls(self) -> Sequence[wx.Window]:
        return (
            self.card,
            self.kind,
            self.upgraded,
            self.modification,
            self.effect,
            self.cost,
            self.gain,
        )

    def show(self, wanted: WantedDeck) -> None:
        held = wanted.cards[self.place]
        self.card.show(marked_title(held.card))
        set_text(self.kind, held.card.kind)
        self.upgraded.SetValue(held.is_upgraded)
        self.upgraded.SetToolTip(held.card.bonus or WITHOUT_BONUS_TEXT)
        title = held.modification.title
        if self.is_filled or self.modification.GetStringSelection() != title:
            self.modification.Set(
                [
                    title,
                ]
            )
            self.modification.SetSelection(0)

        self.is_filled = False
        if not FILLS_SLOWLY or self.modification.HasFocus():
            self._fill()

    def describe(self, wanted: WantedDeck, width: int) -> None:
        held = wanted.cards[self.place]
        set_text(self.cost, str(held.heroism_cost))
        set_text(self.gain, str(held.heroism_gain))
        text = held.effect_text
        if (text, width) == self.described:
            return

        self.described = (text, width)
        lines = wrapped(self.effect, text, width)
        self.effect.SetLabelText(lines)

    def _fill(self) -> None:
        wanted = self.actions.deck()
        choices = modification_choices(wanted, self.place)
        self.modification.Freeze()
        self.modification.Set([choice.title for choice in choices])
        self.modification.SetSelection(
            choices.index(wanted.cards[self.place].modification)
        )
        self.modification.Thaw()
        self.is_filled = True

    def _fill_when_used(self, event: wx.Event) -> None:
        event.Skip()
        if not self.is_filled:
            self._fill()

    def _upgrade(self, event: wx.CommandEvent) -> None:
        wanted = with_upgrade(
            self.actions.deck(), self.place, is_upgraded=event.IsChecked()
        )
        self.actions.change(wanted)

    def _modify(self, event: wx.CommandEvent) -> None:
        wanted = self.actions.deck()
        picked = modification_choices(wanted, self.place)[event.GetSelection()]
        self.actions.change(with_modification(wanted, self.place, picked))

    def _pick(self, card: Card) -> None:
        wanted = with_card(self.actions.deck(), self.place, card)
        wx.CallAfter(self.actions.change, wanted)

    def _submenu(self, group: CardGroup) -> wx.Menu:
        menu = wx.Menu()
        for option in group.options:
            item = menu.AppendCheckItem(wx.ID_ANY, menu_text(option.line))
            item.Check(option.is_in_place)
            item.Enable(option.verdict is FITS)
            menu.Bind(wx.EVT_MENU, lambda _, card=option.card: self._pick(card), item)

        return menu

    def _card_menu(self) -> wx.Menu:
        menu = wx.Menu()
        for group in self.actions.menu(self.place):
            menu.AppendSubMenu(self._submenu(group), f"{group.kind}s")

        return menu
