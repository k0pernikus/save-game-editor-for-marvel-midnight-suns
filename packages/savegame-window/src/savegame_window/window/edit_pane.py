from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.paintings.gallery import WantedGallery
from savegame_editor.resources.catalogue import AMOUNTS, COMBAT_ITEMS, CONTAINERS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_editor.room_upgrades.upgrade_catalogue import UpgradeRoom
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.wardrobe.wanted_wardrobe import WantedWardrobe
from savegame_window.editing.form import Form, changes
from savegame_window.editing.labels import (
    HEROES,
    PAINTINGS,
    PLENTY,
    PREVIEW,
    SAVE,
    UNDO,
    UNDO_ALL,
    letter,
    tab_title,
)
from savegame_window.editing.progress import Progress
from savegame_window.window.amount_page import AmountPage
from savegame_window.window.container_page import ContainerPage
from savegame_window.window.focus import can_be_used
from savegame_window.window.headings import heading
from savegame_window.window.hero_page import HeroActions, HeroPage
from savegame_window.window.painting_page import PaintingPage
from savegame_window.window.room_page import HuntersQuartersPage, RoomPage
from savegame_window.window.shortcuts import NO_ARROW, arrow_step, click

GAP = 8
OTHER_ROOMS: tuple[UpgradeRoom, ...] = ("Forge", "War Room", "Yard")
PICK_A_SAVE = "Pick a save on the left to see what is in it."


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
    offer_unfound_cards: Callable[[], None]
    upgrade_every_deck: Callable[[], None]
    plenty: Callable[[], None]
    shuffle: Callable[[], None]
    preview: Callable[[], None]
    undo: Callable[[], None]
    undo_all: Callable[[], None]
    save: Callable[[], None]


def _button(parent: wx.Window, label: str, action: Callable[[], None]) -> wx.Button:
    button = wx.Button(parent, label=label)
    button.Bind(wx.EVT_BUTTON, lambda _: action())

    return button


def _summary(count: int) -> str:
    if count == 1:
        return "1 change, not saved yet."

    return f"{count} changes, not saved yet."


class EditPane(wx.Panel):
    def __init__(self, parent: wx.Window, actions: EditActions) -> None:
        super().__init__(parent)
        self.prompt = wx.StaticText(self, label=PICK_A_SAVE)
        self.editor = wx.Panel(self)
        self.title = heading(self.editor, "")
        self.plenty = _button(self.editor, PLENTY, actions.plenty)
        self.notebook = wx.Notebook(self.editor)
        self.notebook.Bind(wx.EVT_CHAR_HOOK, self._move_by_arrow)
        amounts = [
            self._add_page(category.title, actions)
            for category in (*AMOUNTS, COMBAT_ITEMS)
        ]
        self.containers = self._add_containers(actions)
        self.heroes = HeroPage(
            self.notebook,
            HeroActions(
                change_deck=actions.change_deck,
                change_stats=actions.change_stats,
                change_wardrobe=actions.change_wardrobe,
                offer_unfound=actions.offer_unfound_cards,
                upgrade_every_deck=actions.upgrade_every_deck,
            ),
        )
        self.notebook.AddPage(self.heroes, tab_title(HEROES))
        rooms = self._add_rooms(actions)
        page_colour = self.notebook.GetThemeBackgroundColour()
        if page_colour.IsOk():
            self.heroes.heroes.SetBackgroundColour(page_colour)
            self.heroes.views.SetBackgroundColour(page_colour)
            self.paintings.places.SetBackgroundColour(page_colour)

        self.pages = [
            *amounts,
            self.containers,
            self.heroes,
            self.paintings,
            *rooms,
        ]
        self.message = wx.StaticText(self.editor, style=wx.ST_ELLIPSIZE_END)
        self.preview = _button(self.editor, PREVIEW, actions.preview)
        self.undo = _button(self.editor, UNDO, actions.undo)
        self.undo.SetToolTip("Take back the last step (Ctrl+Z).")
        self.undo_all = _button(self.editor, UNDO_ALL, actions.undo_all)
        self.undo_all.SetToolTip("Take back everything that is not saved.")
        self.save = _button(self.editor, SAVE, actions.save)
        self.save.SetToolTip("Write a new save and keep the original (Ctrl+S).")
        self.buttons = [
            self.plenty,
            self.preview,
            self.undo,
            self.undo_all,
            self.save,
            *[page.enable for page in (*amounts, self.containers, self.heroes)],
            *[button for page in (self.paintings, *rooms) for button in page.buttons],
            self.containers.shuffle,
            self.heroes.upgrade_deck,
            self.heroes.upgrade_every_deck,
            *self.heroes.wardrobe.buttons.values(),
        ]
        font = self.save.GetFont()
        self.save.SetFont(font.Bold())
        self._lay_out()
        self.show_prompt(PICK_A_SAVE)

    def _add_page(self, category: CategoryTitle, actions: EditActions) -> AmountPage:
        page = AmountPage(self.notebook, category, actions.edit, actions.enable)
        self.notebook.AddPage(page, tab_title(category))

        return page

    def _add_containers(self, actions: EditActions) -> ContainerPage:
        page = ContainerPage(
            self.notebook, actions.edit, actions.enable, actions.shuffle
        )
        self.notebook.AddPage(page, tab_title(CONTAINERS.title))

        return page

    def _add_rooms(self, actions: EditActions) -> list[RoomPage]:
        self.paintings = PaintingPage(self.notebook, actions.change_gallery)
        self.notebook.AddPage(self.paintings, tab_title(PAINTINGS))
        rooms = [
            HuntersQuartersPage(
                self.notebook, actions.change_upgrades, actions.change_gallery
            ),
            *(
                RoomPage(self.notebook, room, actions.change_upgrades)
                for room in OTHER_ROOMS
            ),
        ]
        for page in rooms:
            self.notebook.AddPage(page, tab_title(page.room))

        return rooms

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.title, 1, middle)
        top.Add(self.plenty, 0, middle | wx.LEFT, gap)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.message, 1, middle)
        for button in (self.preview, self.undo, self.undo_all, self.save):
            bottom.Add(button, 0, middle | wx.LEFT, gap)

        editor = wx.BoxSizer(wx.VERTICAL)
        editor.Add(top, 0, wx.EXPAND | wx.BOTTOM, gap)
        editor.Add(self.notebook, 1, wx.EXPAND | wx.BOTTOM, gap)
        editor.Add(bottom, 0, wx.EXPAND)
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
        page = self.pages[self.notebook.GetSelection()]
        page.start()

    def go_to_tab(self, number: int) -> None:
        self.notebook.ChangeSelection(number)
        self.start()

    def move_tab(self, step: int) -> None:
        is_on_the_tabs = self.notebook.HasFocus()
        self.go_to_tab((self.notebook.GetSelection() + step) % len(self.pages))
        if is_on_the_tabs:
            self.notebook.SetFocus()

    def _move_by_arrow(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if not self.notebook.HasFocus() or step is NO_ARROW:
            event.Skip()

            return

        self.move_tab(step)

    def button_letters(self) -> set[str]:
        return {letter(button.GetLabel()) for button in self.buttons}

    def press_button(self, pressed: str) -> None:
        for button in self.buttons:
            is_meant = letter(button.GetLabel()) == pressed
            if is_meant and can_be_used(button):
                click(button)

                return

    def _is_on_heroes(self) -> bool:
        return self.notebook.GetCurrentPage() == self.heroes

    def go_to_hero(self, pressed: str) -> None:
        if not self.heroes.has_hero(pressed):
            return

        if not self._is_on_heroes():
            self.go_to_tab(self.pages.index(self.heroes))

        self.heroes.pick_letter(pressed)

    def move_hero(self, step: int) -> None:
        if self._is_on_heroes():
            self.heroes.move(step)

    def go_to_stats(self) -> None:
        if self._is_on_heroes():
            self.heroes.go_to_stats()

    def go_to_clothes(self) -> None:
        if self._is_on_heroes():
            self.heroes.go_to_clothes()

    def show_prompt(self, text: str) -> None:
        self.prompt.SetLabel(text)
        self._show_editor(is_open=False)

    def show_save(self, title: str, form: Form, progress: Progress) -> None:
        self.title.SetLabelText(f'"{title}"')
        self.containers.show_progress(progress)
        self.show_form(form)
        self._show_editor(is_open=True)

    def show_form(self, form: Form) -> None:
        for page in self.pages:
            page.show(form)

    def show_progress(
        self, form: Form, notice: str, *, is_busy: bool, can_undo: bool
    ) -> None:
        count = changes(form).count
        has_changes = count > 0
        self.message.SetLabel(_summary(count) if has_changes else notice)
        self.notebook.Enable(not is_busy)
        self.plenty.Enable(not is_busy)
        self.undo.Enable(can_undo and not is_busy)
        for button in (self.preview, self.undo_all, self.save):
            button.Enable(has_changes and not is_busy)

        self.editor.Layout()
