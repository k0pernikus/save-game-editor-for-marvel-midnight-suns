from collections.abc import Callable

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.owned_decks import CARDS_IN_A_DECK
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_window.editing.card_menu import (
    CardGroup,
    card_menu,
    deck_summary,
    has_unfound_cards,
)
from savegame_window.editing.form import Form
from savegame_window.window.deck_row import DeckRow, RowActions

GAP = 8
SCROLL_STEP = 16
COLUMNS = 4
ABOUT_THE_SPARES = (
    "A card you replace goes to your collection. Spare copies there are used first."
)


class HeroPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedDeck,
            ],
            None,
        ],
        when_offered: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.form = Form(rows=())
        self.hero: HeroName = PLAYER
        self.heroes = wx.Choice(self)
        self.heroes.Bind(wx.EVT_CHOICE, self._pick_hero)
        self.summary = wx.StaticText(self)
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        actions = RowActions(deck=self._deck, menu=self._menu, change=when_changed)
        self.rows = [
            DeckRow(self.list, place, actions) for place in range(CARDS_IN_A_DECK)
        ]
        self.enable = wx.Button(self, label="Enable cards not found yet")
        self.enable.Bind(wx.EVT_BUTTON, lambda _: when_offered())
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.heroes, 0, middle)
        top.Add(self.summary, 1, middle | wx.LEFT, 2 * gap)
        grid = wx.FlexGridSizer(COLUMNS, gap, 2 * gap)
        grid.AddGrowableCol(COLUMNS - 1)
        for row in self.rows:
            for control in row.controls:
                control.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
                last = control == row.modification
                grid.Add(control, 0, wx.EXPAND if last else middle)

        padding = wx.BoxSizer(wx.VERTICAL)
        padding.Add(grid, 0, wx.EXPAND | wx.ALL, gap)
        self.list.SetSizer(padding)
        about = wx.StaticText(self, label=ABOUT_THE_SPARES)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(top, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.list, 1, wx.EXPAND)
        layout.Add(about, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        layout.Add(self.enable, 0, wx.ALL, gap)
        self.SetSizer(layout)

    def _deck(self) -> WantedDeck:
        return next(deck for deck in self.form.decks if deck.recorded.hero == self.hero)

    def _menu(self, place: int) -> tuple[CardGroup, ...]:
        return card_menu(
            self._deck(), place, is_unfound_offered=self.form.is_unfound_card_offered
        )

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        (
            (self.list)  # well-actually: multi-line
            .GetEventHandler()
            .ProcessEvent(event)
        )

    def _pick_hero(self, event: wx.CommandEvent) -> None:
        self.hero = self.form.decks[event.GetSelection()].recorded.hero
        self.show(self.form)

    def show(self, form: Form) -> None:
        self.form = form
        heroes = [deck.recorded.hero for deck in form.decks]
        labels = [HERO_LABELS[hero] for hero in heroes]
        has_decks = bool(heroes)
        self.heroes.Show(has_decks)
        self.list.Show(has_decks)
        if not has_decks:
            self.summary.SetLabel("No hero in this save has a full deck yet.")
            self.enable.Hide()
            self.Layout()

            return

        if self.hero not in heroes:
            self.hero = heroes[0]

        if self.heroes.GetItems() != labels:
            self.heroes.Set(labels)

        self.heroes.SetSelection(heroes.index(self.hero))
        self._show_deck()

    def _show_deck(self) -> None:
        wanted = self._deck()
        self.summary.SetLabel(deck_summary(wanted))
        for row in self.rows:
            row.show(wanted)

        is_offered = self.form.is_unfound_card_offered
        can_enable = has_unfound_cards(wanted) and not is_offered
        self.enable.Show(can_enable)
        self.list.FitInside()
        self.Layout()
