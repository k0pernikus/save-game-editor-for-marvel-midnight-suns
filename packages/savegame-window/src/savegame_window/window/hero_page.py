from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.decks.owned_decks import CARDS_IN_A_DECK
from savegame_editor.decks.wanted_deck import WantedDeck, with_every_upgrade
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.card_menu import (
    CardGroup,
    card_menu,
    deck_summary,
    has_unfound_cards,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import (
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
    enable_label,
)
from savegame_window.window.capped_sizer import CappedSizer
from savegame_window.window.deck_row import DeckRow, RowActions
from savegame_window.window.headings import section_heading
from savegame_window.window.hero_list import HeroList
from savegame_window.window.stat_panel import StatPanel
from savegame_window.window.wears_panel import WearsPanel

GAP = 8
SCROLL_STEP = 16
HEADINGS = ("Card", "Type", "Upgrade", "Modification")
COLUMNS = len(HEADINGS)
NARROWEST_DESCRIPTION = 200
DESCRIPTION_GAP = 6
WIDEST_MODIFICATION = 340
ABOUT_THE_SPARES = (
    "A card you replace goes to your collection. Spare copies there are used first."
)
DECK = "Deck"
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
    change_wardrobe: Callable[
        [
            WantedWardrobe,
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
        self.heroes = HeroList(self, self._pick)
        self.content = wx.Panel(self)
        hero = self.content
        self.list = wx.ScrolledWindow(hero, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.deck_section = wx.StaticBoxSizer(wx.VERTICAL, self.list, DECK)
        self.deck_box = self.deck_section.GetStaticBox()
        self.deck_box.Bind(wx.EVT_CHILD_FOCUS, self._scroll_to_focused)
        self.summary = wx.StaticText(self.deck_box)
        self.upgrade_deck = wx.Button(self.deck_box, label=UPGRADE_DECK)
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
            DeckRow(self.deck_box, place, row_actions)
            for place in range(CARDS_IN_A_DECK)
        ]
        self.stats = StatPanel(self.list, self._stats, actions.change_stats)
        self.stats.Bind(wx.EVT_CHILD_FOCUS, self._scroll_to_focused)
        self.wears = WearsPanel(self.list, actions.change_wardrobe)
        self.wears.Bind(wx.EVT_CHILD_FOCUS, self._scroll_to_focused)
        self.upgrade_every_deck = wx.Button(self.content, label=UPGRADE_EVERY_DECK)
        self.upgrade_every_deck.SetToolTip(
            "Upgrade the decks and spare cards of all your heroes."
        )
        self.upgrade_every_deck.Bind(
            wx.EVT_BUTTON, lambda _: actions.upgrade_every_deck()
        )
        self.enable = wx.Button(self.content, label=enable_label("cards"))
        self.enable.Bind(wx.EVT_BUTTON, lambda _: actions.offer_unfound())
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.summary, 1, middle)
        top.Add(self.upgrade_deck, 0, middle | wx.LEFT, gap)
        grid = wx.GridBagSizer(self.FromDIP(DESCRIPTION_GAP), 2 * gap)
        for column, title in enumerate(HEADINGS):
            grid.Add(section_heading(self.deck_box, title), wx.GBPosition(0, column))

        widest = self.FromDIP(WIDEST_MODIFICATION)
        for number, row in enumerate(self.rows):
            line = 2 * number + 1
            for control in row.controls:
                control.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)

            *others, modification = row.controls
            for column, control in enumerate(others):
                grid.Add(control, wx.GBPosition(line, column), flag=middle)

            grid.Add(
                CappedSizer(modification, widest),
                wx.GBPosition(line, COLUMNS - 1),
                flag=wx.EXPAND,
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
        self.deck_section.Add(top, 0, wx.EXPAND | wx.ALL, gap)
        self.deck_section.Add(grid, 0, wx.EXPAND | wx.ALL, gap)
        for part in (self.deck_section, self.stats, self.wears):
            padding.Add(part, 0, wx.EXPAND | wx.RIGHT | wx.BOTTOM, gap)

        self.list.SetSizer(padding)
        self.list.Bind(wx.EVT_SIZE, self._fit_descriptions)
        about = wx.StaticText(self.content, label=ABOUT_THE_SPARES)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.upgrade_every_deck, 0, wx.RIGHT, gap)
        bottom.Add(self.enable)
        hero = wx.BoxSizer(wx.VERTICAL)
        hero.Add(self.list, 1, wx.EXPAND)
        hero.Add(about, 0, wx.TOP | wx.BOTTOM, gap)
        hero.Add(bottom)
        self.content.SetSizer(hero)
        columns = wx.BoxSizer(wx.HORIZONTAL)
        columns.Add(self.heroes, 0, wx.EXPAND | wx.RIGHT, 2 * gap)
        columns.Add(self.content, 1, wx.EXPAND)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.empty, 0, wx.ALL, gap)
        layout.Add(columns, 1, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(layout)

    def _deck(self) -> WantedDeck:
        return next(deck for deck in self.form.decks if deck.recorded.hero == self.hero)

    def _stats(self) -> WantedStats:
        return next(hero for hero in self.form.stats if hero.recorded.hero == self.hero)

    def _menu(self, place: int) -> tuple[CardGroup, ...]:
        return card_menu(
            self._deck(), place, is_unfound_offered=self.form.is_unfound_card_offered
        )

    def _scroll_to_focused(self, event: wx.ChildFocusEvent) -> None:
        event.Skip()
        field = event.GetWindow()
        place = self.list.ScreenToClient(field.GetScreenPosition())
        size = field.GetSize()
        room = self.list.GetClientSize()
        step = self.FromDIP(SCROLL_STEP)
        above = min(place.y, 0)
        below = max(place.y + size.height - room.height, 0)
        lines = above // step - (-below // step)
        scrolled = self.list.GetScrollPos(wx.VERTICAL)
        self.list.Scroll(-1, scrolled + lines)

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        (
            (self.list)  # well-actually: multi-line
            .GetEventHandler()
            .ProcessEvent(event)
        )

    def _pick(self, hero: HeroName) -> None:
        self.hero = hero
        self.show(self.form)

    def move(self, step: int) -> None:
        if self.form.decks:
            self._pick(self.heroes.after(self.hero, step))

    def start(self) -> None:
        self.heroes.SetFocus()

    def go_to_stats(self) -> None:
        if self.heroes.IsShown() and self.stats.IsShown():
            self.stats.start()

    def show(self, form: Form) -> None:
        self.form = form
        with_decks = [deck.recorded.hero for deck in form.decks]
        has_decks = bool(with_decks)
        self.empty.Show(not has_decks)
        self.heroes.Show(has_decks)
        self.content.Show(has_decks)
        if has_decks:
            self.hero = self.hero if self.hero in with_decks else with_decks[0]
            self.heroes.show_heroes(with_decks, self.hero)
            self._show_deck()

        self.Layout()

    def _description_width(self) -> int:
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        _, frame = self.deck_box.GetBordersForSizer()
        borders = 4 * self.FromDIP(GAP) + 2 * frame + scrollbar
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

        is_dressed = self.hero in self.form.wardrobe.looks
        self.wears.Show(is_dressed)
        if is_dressed:
            self.wears.show(self.form.wardrobe, self.hero)

        self.upgrade_deck.Enable(not wanted.is_fully_upgraded)
        self.upgrade_every_deck.Enable(
            not all(deck.is_fully_upgraded for deck in self.form.decks)
        )
        is_offered = self.form.is_unfound_card_offered
        can_enable = has_unfound_cards(wanted) and not is_offered
        self.enable.Show(can_enable)
        self.list.FitInside()
        self.content.Layout()
