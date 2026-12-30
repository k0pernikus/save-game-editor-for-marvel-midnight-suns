from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.owned_decks import CARDS_IN_A_DECK
from savegame_editor.decks.wanted_deck import WantedDeck, with_every_upgrade
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_window.editing.card_menu import (
    CardGroup,
    card_menu,
    deck_summary,
    has_unfound_cards,
)
from savegame_window.editing.form import Form
from savegame_window.window.deck_row import DeckRow, RowActions
from savegame_window.window.headings import section_heading
from savegame_window.window.shared_tabs import SharedTabs
from savegame_window.window.stat_panel import StatPanel

GAP = 8
SCROLL_STEP = 16
HEADINGS = ("Card", "Type", "Upgrade", "Modification")
COLUMNS = len(HEADINGS)
NARROWEST_DESCRIPTION = 200
DESCRIPTION_GAP = 6
ABOUT_THE_SPARES = (
    "A card you replace goes to your collection. Spare copies there are used first."
)
NO_FULL_DECK = "No hero in this save has a full deck yet."


@dataclass(frozen=True, slots=True)
class HeroActions:
    change_deck: Callable[
        [
            WantedDeck,
        ],
        None,
    ]
    change_stats: Callable[
        [
            WantedStats,
        ],
        None,
    ]
    offer_unfound: Callable[[], None]
    upgrade_every_deck: Callable[[], None]


class HeroPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        actions: HeroActions,
    ) -> None:
        super().__init__(parent)
        self.form = Form(rows=())
        self.hero: HeroName = PLAYER
        self.empty = wx.StaticText(self, label=NO_FULL_DECK)
        self.heroes = SharedTabs(self, self._pick_hero)
        hero = self.heroes.content
        self.summary = wx.StaticText(hero)
        self.list = wx.ScrolledWindow(hero, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.upgrade_deck = wx.Button(hero, label="Upgrade all")
        self.upgrade_deck.SetToolTip(
            "Upgrade the deck of this hero and the spare cards."
        )
        self.upgrade_deck.Bind(
            wx.EVT_BUTTON,
            lambda _: actions.change_deck(with_every_upgrade(self._deck())),
        )
        row_actions = RowActions(
            deck=self._deck, menu=self._menu, change=actions.change_deck
        )
        self.rows = [
            DeckRow(self.list, place, row_actions) for place in range(CARDS_IN_A_DECK)
        ]
        self.stats = StatPanel(self.list, self._stats, actions.change_stats)
        self.enable = wx.Button(self, label="Enable cards not found yet")
        self.enable.Bind(wx.EVT_BUTTON, lambda _: actions.offer_unfound())
        self.upgrade_every_deck = wx.Button(self, label="Upgrade all cards")
        self.upgrade_every_deck.SetToolTip(
            "Upgrade the decks and spare cards of all your heroes."
        )
        self.upgrade_every_deck.Bind(
            wx.EVT_BUTTON, lambda _: actions.upgrade_every_deck()
        )
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.summary, 1, middle)
        top.Add(self.upgrade_deck, 0, middle | wx.LEFT, gap)
        grid = wx.GridBagSizer(self.FromDIP(DESCRIPTION_GAP), 2 * gap)
        for column, title in enumerate(HEADINGS):
            grid.Add(section_heading(self.list, title), wx.GBPosition(0, column))

        for number, row in enumerate(self.rows):
            line = 2 * number + 1
            for column, control in enumerate(row.controls):
                control.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
                last = control == row.modification
                grid.Add(
                    control,
                    wx.GBPosition(line, column),
                    flag=wx.EXPAND if last else middle,
                )

            grid.Add(
                row.description,
                wx.GBPosition(line + 1, 0),
                wx.GBSpan(1, COLUMNS),
                wx.BOTTOM,
                gap,
            )

        grid.AddGrowableCol(COLUMNS - 1)
        padding = wx.BoxSizer(wx.VERTICAL)
        padding.Add(grid, 0, wx.EXPAND | wx.ALL, gap)
        padding.Add(self.stats, 0, wx.EXPAND | wx.ALL, gap)
        self.list.SetSizer(padding)
        self.list.Bind(wx.EVT_SIZE, self._fit_descriptions)
        hero = wx.BoxSizer(wx.VERTICAL)
        hero.Add(top, 0, wx.EXPAND | wx.ALL, gap)
        hero.Add(self.list, 1, wx.EXPAND)
        self.heroes.content.SetSizer(hero)
        about = wx.StaticText(self, label=ABOUT_THE_SPARES)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.empty, 0, wx.ALL, gap)
        layout.Add(self.heroes, 1, wx.EXPAND | wx.ALL, gap)
        layout.Add(about, 0, wx.LEFT | wx.RIGHT, gap)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.upgrade_every_deck, 0, wx.RIGHT, gap)
        bottom.Add(self.enable)
        layout.Add(bottom, 0, wx.ALL, gap)
        self.SetSizer(layout)

    def _deck(self) -> WantedDeck:
        return next(deck for deck in self.form.decks if deck.recorded.hero == self.hero)

    def _stats(self) -> WantedStats:
        return next(hero for hero in self.form.stats if hero.recorded.hero == self.hero)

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

    def _pick_hero(self, number: int) -> None:
        self.hero = self.form.decks[number].recorded.hero
        self.show(self.form)

    def show(self, form: Form) -> None:
        self.form = form
        heroes = [deck.recorded.hero for deck in form.decks]
        labels = [HERO_LABELS[hero] for hero in heroes]
        has_decks = bool(heroes)
        self.empty.Show(not has_decks)
        self.heroes.Show(has_decks)
        self.upgrade_every_deck.Show(has_decks)
        if not has_decks:
            self.enable.Hide()
            self.Layout()

            return

        if self.hero not in heroes:
            self.hero = heroes[0]

        self.heroes.show(labels, heroes.index(self.hero))
        self._show_deck()

    def _description_width(self) -> int:
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        borders = 2 * self.FromDIP(GAP) + scrollbar
        available = (
            (self.list)  # well-actually: multi-line
            .GetSize()
            .width
        ) - borders

        return max(available, self.FromDIP(NARROWEST_DESCRIPTION))

    def _describe(self) -> None:
        width = self._description_width()
        for row in self.rows:
            row.describe(self._deck(), width)

        self.list.FitInside()

    def _fit_descriptions(self, event: wx.SizeEvent) -> None:
        event.Skip()
        if self.form.decks:
            self._describe()

    def _show_deck(self) -> None:
        wanted = self._deck()
        self.summary.SetLabel(deck_summary(wanted))
        for row in self.rows:
            row.show(wanted)

        self._describe()
        has_stats = self.hero in {hero.recorded.hero for hero in self.form.stats}
        self.stats.Show(has_stats)
        if has_stats:
            self.stats.show(self._stats())

        self.upgrade_deck.Enable(not wanted.is_fully_upgraded)
        self.upgrade_every_deck.Enable(
            not all(deck.is_fully_upgraded for deck in self.form.decks)
        )
        is_offered = self.form.is_unfound_card_offered
        can_enable = has_unfound_cards(wanted) and not is_offered
        self.enable.Show(can_enable)
        self.list.FitInside()
        self.heroes.content.Layout()
        self.Layout()
