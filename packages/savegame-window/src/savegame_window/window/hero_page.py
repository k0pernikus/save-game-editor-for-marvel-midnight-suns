from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.decks.owned_decks import CARDS_IN_A_DECK
from savegame_editor.decks.wanted_deck import WantedDeck, with_every_upgrade
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.card_menu import (
    CardGroup,
    card_menu,
    deck_summary,
    has_unfound_cards,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import (
    OFFER_UNFOUND,
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
)
from savegame_window.window.deck_row import DeckRow, RowActions
from savegame_window.window.drawing import drawn_at_once, set_text
from savegame_window.window.gear_panel import GearPanel
from savegame_window.window.headings import section_heading
from savegame_window.window.hero_list import HeroList
from savegame_window.window.stat_panel import StatPanel
from savegame_window.window.text_button import TextButton
from savegame_window.window.wears_panel import WearsPanel

GAP = 8
SCROLL_STEP = 16
HEADINGS = (
    "Card",
    "Type",
    "Upgraded",
    "Modification",
    "Effect",
    "Heroism\ncost",
    "Heroism\ngain",
)
EFFECT = HEADINGS.index("Effect")
NARROWEST_EFFECT = 160
ROW_GAP = 1
ROW_RESERVE = 2
SIDE_BY_SIDE = 820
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
    change_gear: Callable[
        [
            WantedGear,
        ],
        None,
    ]
    offer_collars: Callable[
        [
            bool,
        ],
        None,
    ]
    offer_unfound: Callable[
        [
            bool,
        ],
        None,
    ]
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
        self.fitted_width = 0
        self.had_decks = False
        self.fitted = wx.Size()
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
        self.upgrade_deck = TextButton(self.deck_box, label=UPGRADE_DECK)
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
        self.gear = GearPanel(self.list, actions.change_gear, actions.offer_collars)
        self.gear.Bind(wx.EVT_CHILD_FOCUS, self._scroll_to_focused)
        self.upgrade_every_deck = TextButton(self.deck_box, label=UPGRADE_EVERY_DECK)
        self.upgrade_every_deck.SetToolTip(
            "Upgrade the decks and spare cards of all your heroes."
        )
        self.upgrade_every_deck.Bind(
            wx.EVT_BUTTON, lambda _: actions.upgrade_every_deck()
        )
        self.offer = wx.CheckBox(self.deck_box, label=OFFER_UNFOUND)
        self.offer.Bind(
            wx.EVT_CHECKBOX, lambda event: actions.offer_unfound(event.IsChecked())
        )
        self.offer.MoveBeforeInTabOrder(self.upgrade_deck)
        self.upgrade_every_deck.MoveAfterInTabOrder(self.upgrade_deck)
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.summary, 1, middle)
        for control in (self.offer, self.upgrade_deck, self.upgrade_every_deck):
            top.Add(control, 0, middle | wx.LEFT, gap)

        self.grid = wx.FlexGridSizer(len(HEADINGS), self.FromDIP(ROW_GAP), 2 * gap)
        self.grid.AddGrowableCol(EFFECT)
        for title in HEADINGS:
            self.grid.Add(section_heading(self.deck_box, title), 0, wx.ALIGN_BOTTOM)

        self.struts: list[wx.SizerItem] = []
        for row in self.rows:
            for control in row.controls:
                control.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
                cell = wx.BoxSizer(wx.HORIZONTAL)
                if control == row.effect:
                    self.struts.append(cell.AddSpacer(0))

                cell.Add(control, 0, middle)
                self.grid.Add(cell, 0, middle)

        self.deck_section.Add(top, 0, wx.EXPAND | wx.ALL, gap)
        self.deck_section.Add(self.grid, 0, wx.EXPAND | wx.ALL, gap)
        self.below = wx.BoxSizer(wx.HORIZONTAL)
        self.below.Add(self.stats, 0, wx.EXPAND | wx.RIGHT, gap)
        self.below.Add(self.wears, 1, wx.EXPAND)
        padding = wx.BoxSizer(wx.VERTICAL)
        for part in (self.deck_section, self.gear, self.below):
            padding.Add(part, 0, wx.EXPAND | wx.RIGHT | wx.BOTTOM, gap)

        self.list.SetSizer(padding)
        self.list.Bind(wx.EVT_SIZE, self._fit_to_the_width)
        hero = wx.BoxSizer(wx.VERTICAL)
        hero.Add(self.list, 1, wx.EXPAND)
        self.content.SetSizer(hero)
        columns = wx.BoxSizer(wx.HORIZONTAL)
        columns.Add(self.heroes, 0, wx.RIGHT, gap)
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

    def start(self) -> None:
        self.heroes.start()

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
            with drawn_at_once(self.content):
                self._show_deck()

        if has_decks != self.had_decks:
            self.had_decks = has_decks
            self.Layout()
            self.content.Layout()

    def _effect_width(self) -> int:
        scrollbar = wx.SystemSettings.GetMetric(wx.SYS_VSCROLL_X, self)
        _, frame = self.deck_box.GetBordersForSizer()
        gap = self.FromDIP(GAP)
        others = [
            width
            for column, width in enumerate(self.grid.GetColWidths())
            if column != EFFECT
        ]
        gaps = (len(HEADINGS) - 1) * self.grid.GetHGap()
        taken = sum(others) + gaps + 4 * gap + 2 * frame + scrollbar
        room = self.list.GetSize()

        return max(room.width - taken, self.FromDIP(NARROWEST_EFFECT))

    def _row_height(self, width: int) -> int:
        effects = [card.effect_text for deck in self.form.decks for card in deck.cards]
        longest = self.GetTextExtent(max(effects, key=len))
        lines = longest.width // width + 1

        return lines * longest.height + self.FromDIP(ROW_RESERVE)

    def _describe(self) -> None:
        width = self._effect_width()
        height = self._row_height(width)
        for strut in self.struts:
            strut.SetMinSize(wx.Size(0, height))

        for row in self.rows:
            row.describe(self._deck(), width)

    def _end_heroes_at(self, bottom: int) -> None:
        room = self.list.GetSize()
        smallest = self.heroes.GetMinSize()
        wanted = wx.Size(smallest.width, min(bottom, room.height))
        if wanted.height == smallest.height:
            return

        self.heroes.SetMinSize(wanted)
        shown = self.heroes.GetSize()
        self.heroes.SetSize(wx.Size(shown.width, wanted.height))
        self.heroes.Layout()

    def _fit(self) -> None:
        layout = self.list.GetSizer()
        needed = layout.CalcMin()
        self._end_heroes_at(needed.height - self.FromDIP(GAP))
        if needed.height == self.fitted.height:
            self.list.Layout()

            return

        self.fitted = needed
        self.list.FitInside()

    def _fit_to_the_width(self, event: wx.SizeEvent) -> None:
        event.Skip()
        room = self.list.GetSize()
        if room.width == self.fitted_width:
            self._end_heroes_at(self.fitted.height - self.FromDIP(GAP))

            return

        self.fitted_width = room.width
        fits = room.width >= self.FromDIP(SIDE_BY_SIDE)
        self.below.SetOrientation(wx.HORIZONTAL if fits else wx.VERTICAL)
        if self.form.decks:
            self._describe()
            self._fit()

    def _show_deck(self) -> None:
        wanted = self._deck()
        set_text(self.summary, deck_summary(wanted))
        for row in self.rows:
            row.show(wanted)

        self._describe()
        has_stats = self.hero in {hero.recorded.hero for hero in self.form.stats}
        self.stats.Show(has_stats)
        if has_stats:
            self.stats.show(self._stats())

        has_gear = self.hero == PLAYER and bool(self.form.gear.current)
        self.gear.Show(has_gear)
        if has_gear:
            self.gear.show(self.form)

        is_dressed = self.hero in self.form.wardrobe.looks
        self.wears.Show(is_dressed)
        if is_dressed:
            self.wears.show(self.form.wardrobe, self.hero)

        self.upgrade_deck.Enable(not wanted.is_fully_upgraded)
        self.upgrade_every_deck.Enable(
            not all(deck.is_fully_upgraded for deck in self.form.decks)
        )
        self.offer.SetValue(self.form.is_unfound_card_offered)
        self.offer.Enable(any(has_unfound_cards(deck) for deck in self.form.decks))
        self._fit()
