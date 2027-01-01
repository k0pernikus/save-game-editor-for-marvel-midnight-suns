from collections.abc import Callable
from dataclasses import replace

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.wardrobe.clothes import Piece
from savegame_editor.wardrobe.wanted_wardrobe import (
    GARMENTS,
    Garment,
    Group,
    WantedWardrobe,
    pieces_to_unlock,
    wearable,
    with_piece,
    with_unlocked,
    with_worn,
    without_piece,
)
from savegame_window.editing.clothes_rows import clothes_rows
from savegame_window.editing.labels import UNLOCK_CLOTHES
from savegame_window.window.capped_sizer import CappedSizer
from savegame_window.window.clothes_list import ClothesList
from savegame_window.window.headings import section_heading
from savegame_window.window.lazy_choice import LazyChoice, Offer

GAP = 8
WIDEST_CHOICE = 420
SCOPES = ("This hero", "Every hero")
NO_CLOTHES = "This save has no clothes for this hero yet."
PAY = "Pay the gloss too"
ABOUT_THE_GLOSS = (
    "Most clothes cost gloss once they are unlocked. Ticked, they are paid for."
)
ABOUT_THE_GROUPS: dict[Group, str] = {
    "Everything": "Everything except clothes of a DLC this save does not have.",
    "Findable": "What can be in caches and chests.",
    "Earned": "What you get for challenges, research, friendship and the story.",
    "Colors": "Colors of suits you have. Suits stay to be earned.",
}


class WardrobePanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedWardrobe,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.wanted = WantedWardrobe()
        self.hero: HeroName = PLAYER
        gap = self.FromDIP(GAP)
        self.empty = wx.StaticText(self, label=NO_CLOTHES)
        self.wears = section_heading(self, "Wears")
        self.unlock = section_heading(self, "Unlock")
        self.garments: dict[Garment, LazyChoice] = {}
        self.labels: dict[Garment, wx.StaticText] = {}
        self.grid = wx.FlexGridSizer(2, gap, 2 * gap)
        self.grid.AddGrowableCol(1)
        for garment in GARMENTS:
            self._add_garment(garment)

        self.scope = wx.Choice(self, choices=list(SCOPES))
        self.scope.SetName("Unlock for")
        self.scope.SetSelection(0)
        self.scope.Bind(wx.EVT_CHOICE, lambda _: self._enable_buttons())
        self.buttons = {
            group: self._button(group, label) for group, label in UNLOCK_CLOTHES.items()
        }
        self.pay = wx.CheckBox(self, label=PAY)
        self.pay.SetToolTip(ABOUT_THE_GLOSS)
        self.pay.Bind(wx.EVT_CHECKBOX, self._change_payment)
        self.list = ClothesList(self, self._tick)
        row = wx.BoxSizer(wx.HORIZONTAL)
        middle = wx.ALIGN_CENTER_VERTICAL
        row.Add(self.scope, 0, middle | wx.RIGHT, gap)
        for button in self.buttons.values():
            row.Add(button, 0, middle | wx.RIGHT, gap)

        row.Add(self.pay, 0, middle | wx.LEFT, gap)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.empty, 0, wx.ALL, gap)
        layout.Add(self.wears, 0, wx.LEFT | wx.TOP, gap)
        layout.Add(self.grid, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.unlock, 0, wx.LEFT | wx.TOP, gap)
        layout.Add(row, 0, wx.ALL, gap)
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.SetSizer(layout)

    def _add_garment(self, garment: Garment) -> None:
        label = wx.StaticText(self, label=garment)
        choice = LazyChoice(
            self,
            lambda: self._offer(garment),
            lambda number: self._wear(garment, number),
        )
        choice.SetName(garment)
        self.labels[garment] = label
        self.garments[garment] = choice
        self.grid.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.grid.Add(CappedSizer(choice, self.FromDIP(WIDEST_CHOICE)), 0, wx.EXPAND)

    def _button(self, group: Group, label: str) -> wx.Button:
        button = wx.Button(self, label=label)
        button.SetToolTip(ABOUT_THE_GROUPS[group])
        button.Bind(
            wx.EVT_BUTTON,
            lambda _: self.when_changed(
                with_unlocked(self.wanted, self._heroes(), group)
            ),
        )

        return button

    def _heroes(self) -> list[HeroName]:
        if self.scope.GetSelection() == 0:
            return [
                self.hero,
            ]

        return list(self.wanted.looks)

    def _worn(self, garment: Garment) -> Piece:
        return self.wanted.looks[self.hero].worn[garment]

    def _offer(self, garment: Garment) -> Offer:
        choices = wearable(self.wanted, self.hero, garment)
        worn = self._worn(garment)
        selected = choices.index(worn) if worn in choices else wx.NOT_FOUND

        return Offer(labels=[piece.title for piece in choices], selected=selected)

    def _wear(self, garment: Garment, number: int) -> None:
        picked = wearable(self.wanted, self.hero, garment)[number]
        self.when_changed(with_worn(self.wanted, self.hero, garment, picked))

    def _tick(self, piece: Piece, is_ticked: bool) -> None:
        change = with_piece if is_ticked else without_piece
        self.when_changed(change(self.wanted, piece))

    def _change_payment(self, event: wx.CommandEvent) -> None:
        self.when_changed(replace(self.wanted, pays_gloss=event.IsChecked()))

    def _enable_buttons(self) -> None:
        heroes = self._heroes()
        for group, button in self.buttons.items():
            button.Enable(bool(pieces_to_unlock(self.wanted, heroes, group)))

    def start(self) -> None:
        self.garments["Suit"].SetFocus()

    def show(self, wanted: WantedWardrobe, hero: HeroName) -> None:
        self.wanted = wanted
        self.hero = hero
        has_clothes = hero in wanted.looks
        for child in self.GetChildren():
            child.Show(has_clothes)

        self.empty.Show(not has_clothes)
        if has_clothes:
            self._show_clothes()

        self.Layout()

    def _show_clothes(self) -> None:
        worn = self.wanted.looks[self.hero].worn
        for garment, choice in self.garments.items():
            is_worn = garment in worn
            choice.Show(is_worn)
            self.labels[garment].Show(is_worn)
            if is_worn:
                choice.show(worn[garment].title)

        self.pay.SetValue(self.wanted.pays_gloss)
        self.list.show(clothes_rows(self.wanted, self.hero))
        self._enable_buttons()
