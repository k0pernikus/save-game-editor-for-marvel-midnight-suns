from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.roster import HERO_LABELS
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
    CARDS_AND_STATS,
    CLOTHES,
    UPGRADE_DECK,
    UPGRADE_EVERY_DECK,
    enable_label,
    letter,
    tab_title,
)
from savegame_window.editing.tab_rows import next_enabled
from savegame_window.window.capped_sizer import CappedSizer
from savegame_window.window.deck_row import DeckRow, RowActions
from savegame_window.window.focus import focus_kept
from savegame_window.window.headings import section_heading
from savegame_window.window.shortcuts import NO_ARROW, arrow_step
from savegame_window.window.stat_panel import StatPanel
from savegame_window.window.tab_bar import TabBar
from savegame_window.window.wardrobe_panel import WardrobePanel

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
ABOUT_THE_TABS = (
    "Press the underlined letter here, or Alt+Shift and the letter anywhere."
    " Ctrl+Page Down and Ctrl+Page Up show the next and the previous hero."
)
DECK = "Deck"
NO_FULL_DECK = "No hero in this save has a full deck yet."
ALL_HEROES = tuple(HERO_LABELS)
VIEWS = [
    CARDS_AND_STATS,
    CLOTHES,
]
HERO_TAB_TITLES = [tab_title(label) for label in HERO_LABELS.values()]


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
        self.heroes = TabBar(self, self._pick_hero)
        self.heroes.SetToolTip(ABOUT_THE_TABS)
        self.heroes.Bind(wx.EVT_CHAR_HOOK, self._pick_by_key)
        self.views = TabBar(self, self._pick_view)
        self.views.Bind(wx.EVT_CHAR_HOOK, self._pick_view_by_arrow)
        self.view = 0
        self.wardrobe = WardrobePanel(self, actions.change_wardrobe)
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
        self.upgrade_every_deck = wx.Button(self, label=UPGRADE_EVERY_DECK)
        self.upgrade_every_deck.SetToolTip(
            "Upgrade the decks and spare cards of all your heroes."
        )
        self.upgrade_every_deck.Bind(
            wx.EVT_BUTTON, lambda _: actions.upgrade_every_deck()
        )
        self.enable = wx.Button(self, label=enable_label("cards"))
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
        padding.Add(self.deck_section, 0, wx.EXPAND | wx.ALL, gap)
        padding.Add(self.stats, 0, wx.EXPAND | wx.ALL, gap)
        self.list.SetSizer(padding)
        self.list.Bind(wx.EVT_SIZE, self._fit_descriptions)
        hero = wx.BoxSizer(wx.VERTICAL)
        hero.Add(self.list, 1, wx.EXPAND)
        self.content.SetSizer(hero)
        self.about = wx.StaticText(self, label=ABOUT_THE_SPARES)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.empty, 0, wx.ALL, gap)
        layout.Add(self.heroes, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.views, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        layout.Add(self.content, 1, wx.EXPAND)
        layout.Add(self.wardrobe, 1, wx.EXPAND)
        layout.Add(self.about, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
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

    def _pick_hero(self, number: int) -> None:
        self.hero = ALL_HEROES[number]
        with focus_kept(self.heroes.SetFocus):
            self.heroes.SetFocus()
            self.show(self.form)

    def _pick_view(self, number: int) -> None:
        self.view = number
        with focus_kept(self.views.SetFocus):
            self.views.SetFocus()
            self.show(self.form)

    def _pick_view_by_arrow(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if step is NO_ARROW:
            event.Skip()

            return

        self._pick_view(next_enabled(self.views.enabled, self.view, step))

    def _show_view(self) -> None:
        is_on_cards = self.view == 0
        self.views.show(VIEWS, self.view, (True,) * len(VIEWS))
        self.content.Show(is_on_cards)
        self.about.Show(is_on_cards)
        self.upgrade_every_deck.Show(is_on_cards)
        self.wardrobe.Show(not is_on_cards)

    def _letters(self) -> list[str]:
        return [letter(title) for title in self.heroes.titles]

    def _pick_by_key(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if self.heroes.HasFocus() and step is not NO_ARROW:
            self.move(step)

            return

        pressed = chr(event.GetKeyCode())
        is_letter = event.GetModifiers() == wx.MOD_NONE and self.heroes.HasFocus()
        if not (is_letter and pressed.isalpha()):
            event.Skip()

            return

        if self.has_hero(pressed):
            self.pick_letter(pressed)

    def _pickable_letters(self) -> list[str]:
        return [
            pickable
            for pickable, is_enabled in zip(
                self._letters(), self.heroes.enabled, strict=True
            )
            if is_enabled
        ]

    def has_hero(self, pressed: str) -> bool:
        return self.heroes.IsShown() and pressed in self._pickable_letters()

    def pick_letter(self, pressed: str) -> None:
        self._pick_hero(
            (self)  # well-actually: multi-line
            ._letters()
            .index(pressed),
        )

    def move(self, step: int) -> None:
        if self.form.decks:
            self._pick_hero(
                next_enabled(self.heroes.enabled, self.heroes.selected, step)
            )

    def start(self) -> None:
        self.heroes.SetFocus()

    def go_to_stats(self) -> None:
        if self.heroes.IsShown() and self.view != 0:
            self._pick_view(0)

        if self.heroes.IsShown() and self.stats.IsShown():
            self.stats.start()

    def go_to_clothes(self) -> None:
        if not self.heroes.IsShown():
            return

        self._pick_view(1)
        if self.hero in self.form.wardrobe.looks:
            self.wardrobe.start()

    def show(self, form: Form) -> None:
        self.form = form
        with_decks = {deck.recorded.hero for deck in form.decks}
        has_decks = bool(with_decks)
        self.empty.Show(not has_decks)
        self.heroes.Show(has_decks)
        self.views.Show(has_decks)
        if not has_decks:
            for part in (
                self.content,
                self.wardrobe,
                self.about,
                self.upgrade_every_deck,
                self.enable,
            ):
                part.Hide()

            self.Layout()

            return

        if self.hero not in with_decks:
            self.hero = next(hero for hero in ALL_HEROES if hero in with_decks)

        self.heroes.show(
            HERO_TAB_TITLES,
            ALL_HEROES.index(self.hero),
            tuple(hero in with_decks for hero in ALL_HEROES),
        )
        self._show_view()
        if self.view == 0:
            self._show_deck()
        self._show_wardrobe(form)

    def _show_wardrobe(self, form: Form) -> None:
        if self.view == 0:
            return

        self.enable.Hide()
        self.wardrobe.show(form.wardrobe, self.hero)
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

        self.upgrade_deck.Enable(not wanted.is_fully_upgraded)
        self.upgrade_every_deck.Enable(
            not all(deck.is_fully_upgraded for deck in self.form.decks)
        )
        is_offered = self.form.is_unfound_card_offered
        can_enable = has_unfound_cards(wanted) and not is_offered
        self.enable.Show(can_enable)
        self.list.FitInside()
        self.content.Layout()
        self.Layout()
