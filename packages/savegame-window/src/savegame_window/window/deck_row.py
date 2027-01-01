import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import wx

from savegame_editor.decks.card_catalogue import Card
from savegame_editor.decks.deck_rules import FITS
from savegame_editor.decks.owned_decks import NEW_CARD
from savegame_editor.decks.wanted_deck import (
    WantedDeck,
    modification_choices,
    with_card,
    with_modification,
    with_upgrade,
)
from savegame_window.editing.card_menu import CardGroup, marked_title

CARD_WIDTH = 165
ARROW_SIZE = 16
MODIFICATION_WIDTH = 190
FILLS_SLOWLY = sys.platform == "win32"
WITHOUT_BONUS_TEXT = "The stronger version of this card."
EARLY_LEGENDARY = "The game normally gives you this card in the hero's own challenge."


def _shown(text: str) -> str:
    return text.replace("&", "&&")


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


def _arrow(button: wx.Button) -> wx.BitmapBundle:
    side = button.FromDIP(ARROW_SIZE)
    bitmap = wx.Bitmap.FromRGBA(side, side)
    canvas = wx.MemoryDC(bitmap)
    drawing = wx.GraphicsContext.Create(canvas)
    drawing.SetPen(wx.Pen(button.GetForegroundColour(), button.FromDIP(1)))
    drawing.StrokeLine(side * 0.25, side * 0.375, side * 0.5, side * 0.625)
    drawing.StrokeLine(side * 0.5, side * 0.625, side * 0.75, side * 0.375)
    drawing.Flush()
    canvas.SelectObject(wx.NullBitmap)

    return wx.BitmapBundle.FromBitmap(bitmap)


class DeckRow:
    def __init__(self, parent: wx.Window, place: int, actions: RowActions) -> None:
        self.place = place
        self.actions = actions
        self.card = wx.Button(parent, label=" ", style=wx.BU_LEFT)
        self.card.SetBitmap(_arrow(self.card), wx.RIGHT)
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
        self.card.Bind(wx.EVT_BUTTON, lambda _: self._open_menu())
        self.card.Bind(wx.EVT_CHAR_HOOK, self._open_like_a_dropdown)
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
        is_early = held.object_id is NEW_CARD and held.card.is_legendary
        self.card.SetLabel(_shown(marked_title(held.card)))
        self.card.SetToolTip(EARLY_LEGENDARY if is_early else "Pick another card.")
        self.kind.SetLabel(held.card.kind)
        self.upgraded.SetValue(held.is_upgraded)
        self.upgraded.SetToolTip(held.card.bonus or WITHOUT_BONUS_TEXT)
        self.modification.Set(
            [
                held.modification.title,
            ]
        )
        self.modification.SetSelection(0)
        self.is_filled = False
        if not FILLS_SLOWLY or self.modification.HasFocus():
            self._fill()

    def describe(self, wanted: WantedDeck, width: int) -> None:
        held = wanted.cards[self.place]
        self.cost.SetLabel(str(held.heroism_cost))
        self.gain.SetLabel(str(held.heroism_gain))
        text = held.effect_text
        if (text, width) == self.described:
            return

        self.described = (text, width)
        self.effect.SetLabelText(text)
        self.effect.Wrap(width)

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
            item = menu.AppendCheckItem(wx.ID_ANY, _shown(option.label))
            item.Check(option.is_in_place)
            item.Enable(option.verdict is FITS)
            menu.Bind(wx.EVT_MENU, lambda _, card=option.card: self._pick(card), item)

        return menu

    def _open_like_a_dropdown(self, event: wx.KeyEvent) -> None:
        match event.GetModifiers(), event.GetKeyCode():
            case (wx.MOD_ALT, wx.WXK_DOWN) | (wx.MOD_NONE, wx.WXK_F4):
                self._open_menu()
            case _:
                event.Skip()

    def _open_menu(self) -> None:
        menu = wx.Menu()
        for group in self.actions.menu(self.place):
            menu.AppendSubMenu(self._submenu(group), f"{group.kind}s")

        self.card.PopupMenu(
            menu,
            wx.Point(
                0,
                (
                    (self.card)  # well-actually: multi-line
                    .GetSize()
                    .height
                ),
            ),
        )
        menu.Destroy()
