from collections.abc import Callable, Iterator
from dataclasses import dataclass
from time import perf_counter

import wx

from savegame_editor.battle.battle_hand import NO_BATTLE, WantedHand
from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.resources.catalogue import AMOUNTS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.form import Form, changes
from savegame_window.editing.labels import (
    AMOUNT,
    HEROES_LIST,
    HEROISM,
    PREVIEW,
    REDO,
    RESEARCH_LEVEL,
    ROOMS_LIST,
    STATS,
    UNDO,
    UNDO_ALL,
    letter,
)
from savegame_window.editing.pages import BATTLE_HAND, PAGES, change_counts
from savegame_window.editing.progress import Progress
from savegame_window.editing.undo_history import EditedField
from savegame_window.window.amount_page import AmountPage
from savegame_window.window.battle_page import BattlePage
from savegame_window.window.card_page import CardPage
from savegame_window.window.clothes_page import ClothesPage
from savegame_window.window.combat_item_page import CombatItemPage
from savegame_window.window.container_page import ContainerPage
from savegame_window.window.focus import can_be_used
from savegame_window.window.headings import heading
from savegame_window.window.hero_page import HeroActions, HeroPage
from savegame_window.window.page_list import PageList
from savegame_window.window.painting_page import AllPaintingsPage, OtherRoomsPage
from savegame_window.window.quick_page import QuickPage
from savegame_window.window.room_page import (
    ForgePage,
    OwnRoomPage,
    RoomPage,
)
from savegame_window.window.save_button import SaveButton
from savegame_window.window.shortcuts import Pressable, click
from savegame_window.window.text_button import TextButton

GAP = 8
PAUSE = 5
LONGEST_TURN = 0.03
NO_STEP_LEFT = sentinel("NO_STEP_LEFT")
PICK_A_SAVE = "Pick a save at the top to see what is in it."


@dataclass(frozen=True, slots=True)
class Field:
    label: str
    window: wx.Window
    start: Callable[[], None]


@dataclass(frozen=True, slots=True)
class EditActions:
    edit: Callable[
        [
            ResourceName,
            int,
        ],
        None,
    ]
    enable: Callable[
        [
            CategoryTitle,
        ],
        None,
    ]
    change_deck: Callable[
        [
            WantedDeck,
        ],
        None,
    ]
    change_decks: Callable[
        [
            tuple[WantedDeck, ...],
        ],
        None,
    ]
    change_stats: Callable[
        [
            WantedStats,
        ],
        None,
    ]
    change_gallery: Callable[
        [
            WantedGallery,
        ],
        None,
    ]
    change_upgrades: Callable[
        [
            WantedUpgrades,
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
    offer_unearned_collars: Callable[
        [
            bool,
        ],
        None,
    ]
    change_equipment: Callable[
        [
            WantedEquipment,
        ],
        None,
    ]
    change_hand: Callable[
        [
            WantedHand,
            EditedField,
        ],
        None,
    ]
    offer_unfound_cards: Callable[
        [
            bool,
        ],
        None,
    ]
    upgrade_every_deck: Callable[[], None]
    change_form: Callable[
        [
            Form,
        ],
        None,
    ]
    shuffle: Callable[[], None]
    preview: Callable[[], None]
    undo: Callable[[], None]
    redo: Callable[[], None]
    undo_all: Callable[[], None]
    save: Callable[[], None]


@dataclass(frozen=True, slots=True)
class Steps:
    can_undo: bool = False
    can_redo: bool = False


def _button(parent: wx.Window, label: str, action: Callable[[], None]) -> wx.Button:
    button = TextButton(parent, label=label)
    button.Bind(wx.EVT_BUTTON, lambda _: action())

    return button


def _summary(count: int) -> str:
    if count == 1:
        return "1 change, not saved yet."

    return f"{count} changes, not saved yet."


def _message(count: int, notice: str, *, is_busy: bool) -> str:
    if is_busy:
        return "Saving..."

    if count == 0:
        return notice

    return _summary(count)


class EditPane(wx.Panel):
    def __init__(self, parent: wx.Window, actions: EditActions) -> None:
        super().__init__(parent)
        self.form = Form(rows=())
        self.outdated: frozenset[int] = frozenset()
        self.steps: Iterator[None] = iter(())
        self.pause = wx.Timer(self)
        self.Bind(wx.EVT_TIMER, lambda _: self._take_steps(), self.pause)
        self.prompt = wx.StaticText(self, label=PICK_A_SAVE)
        self.editor = wx.Panel(self)
        self.list = PageList(self.editor, self.show_page)
        self.list.Bind(wx.EVT_TREE_ITEM_ACTIVATED, lambda _: self.start())
        self.title = heading(self.editor, PAGES[0])
        self.book = wx.Simplebook(self.editor)
        amounts = [self._add_page(category.title, actions) for category in AMOUNTS]
        self.items = CombatItemPage(
            self.book, actions.edit, actions.enable, actions.change_equipment
        )
        self.containers = self._add_containers(actions)
        self.heroes = HeroPage(
            self.book,
            HeroActions(
                change_deck=actions.change_deck,
                change_stats=actions.change_stats,
                change_wardrobe=actions.change_wardrobe,
                change_gear=actions.change_gear,
                offer_collars=actions.offer_unearned_collars,
                offer_unfound=actions.offer_unfound_cards,
                upgrade_every_deck=actions.upgrade_every_deck,
            ),
        )
        self.cards = CardPage(self.book, actions.change_decks)
        self.clothes = ClothesPage(self.book, actions.change_wardrobe)
        self.battle = BattlePage(
            self.book, actions.change_hand, actions.change_equipment
        )
        self.forge = ForgePage(self.book, actions.change_upgrades)
        rooms = [
            self.forge,
            RoomPage(self.book, "War Room", actions.change_upgrades),
            RoomPage(self.book, "Yard", actions.change_upgrades),
        ]
        self.own_room = OwnRoomPage(
            self.book, actions.change_upgrades, actions.change_gallery
        )
        self.other_rooms = OtherRoomsPage(self.book, actions.change_gallery)
        self.paintings = AllPaintingsPage(self.book, actions.change_gallery)
        self.amount_pages = [
            *amounts,
            self.items,
            self.containers,
        ]
        self.quick = QuickPage(self.book, actions.change_form)
        self.pages = [
            self.quick,
            self.battle,
            self.items,
            *amounts,
            self.containers,
            self.heroes,
            self.cards,
            *rooms,
            self.clothes,
            self.own_room,
            self.other_rooms,
            self.paintings,
        ]
        for page, title in zip(self.pages, PAGES, strict=True):
            self.book.AddPage(page, title)

        self.bottom = wx.Panel(self.editor)
        self.message = wx.StaticText(self.bottom, style=wx.ST_ELLIPSIZE_END)
        self.preview = _button(self.bottom, PREVIEW, actions.preview)
        self.undo = _button(self.bottom, UNDO, actions.undo)
        self.undo.SetToolTip("Take back the last step (Ctrl+Z).")
        self.redo = _button(self.bottom, REDO, actions.redo)
        self.redo.SetToolTip("Do again what you took back (Ctrl+Y).")
        self.undo_all = _button(self.bottom, UNDO_ALL, actions.undo_all)
        self.undo_all.SetToolTip("Take back everything that is not saved.")
        self.save = SaveButton(self.bottom, actions.save)
        self.buttons: list[Pressable] = [
            self.preview,
            self.undo,
            self.redo,
            self.undo_all,
            self.save,
            *[page.enable for page in self.amount_pages],
            *[
                button
                for page in (
                    self.quick,
                    self.battle,
                    *rooms,
                    self.own_room,
                    self.other_rooms,
                    self.paintings,
                )
                for button in page.buttons
            ],
            self.containers.shuffle,
            self.heroes.offer,
            self.heroes.gear.offer,
            self.heroes.upgrade_deck,
            self.heroes.upgrade_every_deck,
            self.clothes.unlock,
            self.clothes.only_locked,
            self.cards.only_missing,
            self.cards.upgraded,
            self.quick.rewards,
        ]
        heroism = self.battle.fight.counts["Heroism"].field
        self.fields = (
            Field(HEROES_LIST, self.heroes.heroes, self.heroes.heroes.start),
            Field(STATS, self.heroes.stats, self.heroes.stats.start),
            Field(HEROISM, heroism, heroism.SetFocus),
            Field(AMOUNT, self.cards.amount, self.cards.amount.SetFocus),
            Field(ROOMS_LIST, self.other_rooms.places, self.other_rooms.places.start),
            Field(RESEARCH_LEVEL, self.forge.level, self.forge.level.SetFocus),
        )
        self.bottom_buttons = (
            self.preview,
            self.undo,
            self.redo,
            self.undo_all,
            self.save,
        )
        self._lay_out()
        self.show_prompt(PICK_A_SAVE)

    def _add_page(self, category: CategoryTitle, actions: EditActions) -> AmountPage:
        return AmountPage(self.book, category, actions.edit, actions.enable)

    def _add_containers(self, actions: EditActions) -> ContainerPage:
        return ContainerPage(self.book, actions.edit, actions.enable, actions.shuffle)

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.message, 1, middle)
        for button in self.bottom_buttons:
            bottom.Add(button, 0, middle | wx.LEFT, gap)

        self.bottom.SetSizer(bottom)
        page = wx.BoxSizer(wx.VERTICAL)
        page.Add(self.title, 0, wx.EXPAND | wx.LEFT | wx.BOTTOM, gap)
        page.Add(self.book, 1, wx.EXPAND)
        middle_row = wx.BoxSizer(wx.HORIZONTAL)
        middle_row.Add(self.list, 0, wx.EXPAND | wx.RIGHT, gap)
        middle_row.Add(page, 1, wx.EXPAND)
        editor = wx.BoxSizer(wx.VERTICAL)
        editor.Add(middle_row, 1, wx.EXPAND | wx.BOTTOM, gap)
        editor.Add(self.bottom, 0, wx.EXPAND)
        self.editor.SetSizer(editor)
        prompt = wx.BoxSizer(wx.VERTICAL)
        prompt.AddStretchSpacer()
        prompt.Add(self.prompt, 0, wx.ALIGN_CENTER_HORIZONTAL)
        prompt.AddStretchSpacer()
        self.prompt_space = prompt
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(prompt, 1, wx.EXPAND)
        layout.Add(self.editor, 1, wx.EXPAND)
        self.SetSizer(layout)

    def _show_editor(self, *, is_open: bool) -> None:
        layout = self.GetSizer()
        layout.Show(self.prompt_space, not is_open)
        layout.Show(self.editor, is_open)
        self.Layout()

    @property
    def is_open(self) -> bool:
        return self.editor.IsShown()

    def start(self) -> None:
        page = self.pages[self.book.GetSelection()]
        page.start()

    def show_page(self, number: int) -> None:
        if not self.list.is_usable(number):
            return

        is_on_the_list = self.list.HasFocus()
        self._fill(number)
        if self.book.GetSelection() != number:
            self.book.ChangeSelection(number)

        self.title.SetLabelText(PAGES[number])
        self.list.select(number)
        if is_on_the_list:
            self.list.SetFocus()

    def go_to_page(self, number: int) -> None:
        self.show_page(number)
        self.start()

    def move_page(self, step: int) -> None:
        is_on_the_list = self.list.HasFocus()
        self.go_to_page(self.list.next_page(self.book.GetSelection(), step))
        if is_on_the_list:
            self.list.SetFocus()

    def has_button_to_press(self) -> bool:
        return any(can_be_used(button) for button in self.bottom_buttons)

    def start_buttons(self) -> None:
        usable = [button for button in self.bottom_buttons if can_be_used(button)]
        usable[-1].SetFocus()

    def find(self) -> None:
        for page in (self.cards, self.clothes):
            if self.book.GetCurrentPage() == page:
                page.find()

    def button_letters(self) -> set[str]:
        labels = [
            *(button.GetLabel() for button in self.buttons),
            *(field.label for field in self.fields),
        ]

        return {letter(label) for label in labels}

    def use_letter(self, pressed: str) -> None:
        for button in self.buttons:
            is_meant = letter(button.GetLabel()) == pressed
            if is_meant and can_be_used(button):
                click(button)

                return

        for field in self.fields:
            if letter(field.label) == pressed and can_be_used(field.window):
                field.start()

                return

    def move_beside(self, step: int) -> None:
        for beside in (self.heroes.heroes, self.other_rooms.places):
            if can_be_used(beside):
                beside.move(step)

    def show_prompt(self, text: str) -> None:
        self.pause.Stop()
        self.steps = iter(())
        self.prompt.SetLabel(text)
        self._show_editor(is_open=False)

    def show_save(self, form: Form, progress: Progress) -> None:
        self.containers.show_progress(progress)
        self.show_form(form)
        self._show_editor(is_open=True)
        self.steps = self._prepare_pages()
        self.pause.StartOnce(PAUSE)

    def _mark_outdated(self, form: Form) -> None:
        self.form = form
        self.outdated = frozenset(range(len(self.pages)))

    def _fill(self, number: int) -> None:
        if number in self.outdated:
            self.outdated -= {
                number,
            }
            self.pages[number].show(self.form)

    def _steps_of(self, page: wx.Window) -> Iterator[None]:
        match page:
            case AmountPage() | BattlePage() | RoomPage():
                yield from page.prepare(self.form)
            case AllPaintingsPage() | OtherRoomsPage():
                yield from page.prepare(self.form)

    def _prepare_page(self, number: int) -> Iterator[None]:
        page = self.pages[number]
        page.SetSize(self.book.GetClientSize())
        yield
        steps = self._steps_of(page)
        while number in self.outdated and next(steps, NO_STEP_LEFT) is not NO_STEP_LEFT:
            yield

        self._fill(number)
        yield

    def _prepare_pages(self) -> Iterator[None]:
        for number in range(len(self.pages)):
            if number in self.outdated and self.list.is_usable(number):
                yield from self._prepare_page(number)

    def _take_steps(self) -> None:
        end = perf_counter() + LONGEST_TURN
        for _ in self.steps:
            if perf_counter() > end:
                self.pause.StartOnce(PAUSE)

                return

    def show_notes(self, form: Form) -> None:
        self._mark_outdated(form)
        shown = self.book.GetSelection()
        self.outdated -= {
            shown,
        }
        for page in self.amount_pages:
            if page == self.pages[shown]:
                page.show_notes(form)

    def show_form(self, form: Form) -> None:
        self._mark_outdated(form)
        is_in_battle = form.hand is not NO_BATTLE
        self.list.set_usable(BATTLE_HAND, "no battle", is_usable=is_in_battle)
        if not is_in_battle and self.book.GetCurrentPage() == self.battle:
            self.show_page(0)

        self._fill(self.book.GetSelection())

    def _lock(self, *, is_locked: bool) -> None:
        for part in (self.list, self.pages[self.book.GetSelection()]):
            if part.IsThisEnabled() == is_locked:
                part.Enable(not is_locked)

    def show_progress(
        self, form: Form, notice: str, *, is_busy: bool, steps: Steps
    ) -> None:
        count = changes(form).count
        has_changes = count > 0
        self.message.SetLabel(_message(count, notice, is_busy=is_busy))
        self._lock(is_locked=is_busy and self.is_open)
        self.list.show_counts(change_counts(form))
        self.undo.Enable(steps.can_undo and not is_busy)
        self.redo.Enable(steps.can_redo and not is_busy)
        for button in (self.preview, self.undo_all):
            button.Enable(has_changes and not is_busy)

        self.save.remind(is_needed=has_changes and not is_busy)
        self.bottom.Layout()
