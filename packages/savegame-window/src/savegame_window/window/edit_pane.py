from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.hero_stats.stat_rules import WantedStats
from savegame_editor.resources.catalogue import AMOUNTS, CONTAINERS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_window.editing.form import Form, changes
from savegame_window.editing.progress import Progress
from savegame_window.window.amount_page import AmountPage
from savegame_window.window.container_page import ContainerPage
from savegame_window.window.headings import heading
from savegame_window.window.hero_page import HeroActions, HeroPage

GAP = 8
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
        self.plenty = _button(self.editor, "Give me plenty of each", actions.plenty)
        self.notebook = wx.Notebook(self.editor)
        amounts = [self._add_page(category.title, actions) for category in AMOUNTS]
        self.containers = self._add_containers(actions)
        self.heroes = HeroPage(
            self.notebook,
            HeroActions(
                change_deck=actions.change_deck,
                change_stats=actions.change_stats,
                offer_unfound=actions.offer_unfound_cards,
                upgrade_every_deck=actions.upgrade_every_deck,
            ),
        )
        self.notebook.AddPage(self.heroes, "Heroes")
        self.pages = [
            *amounts,
            self.containers,
            self.heroes,
        ]
        self.message = wx.StaticText(self.editor, style=wx.ST_ELLIPSIZE_END)
        self.preview = _button(self.editor, "Preview", actions.preview)
        self.undo = _button(self.editor, "Undo", actions.undo)
        self.undo.SetToolTip("Take back the last step (Ctrl+Z).")
        self.undo_all = _button(self.editor, "Undo all", actions.undo_all)
        self.undo_all.SetToolTip("Take back everything that is not saved.")
        self.save = _button(self.editor, "Save as new save", actions.save)
        font = self.save.GetFont()
        self.save.SetFont(font.Bold())
        self._lay_out()
        self.show_prompt(PICK_A_SAVE)

    def _add_page(self, category: CategoryTitle, actions: EditActions) -> AmountPage:
        page = AmountPage(self.notebook, category, actions.edit, actions.enable)
        self.notebook.AddPage(page, category)

        return page

    def _add_containers(self, actions: EditActions) -> ContainerPage:
        page = ContainerPage(
            self.notebook, actions.edit, actions.enable, actions.shuffle
        )
        self.notebook.AddPage(page, CONTAINERS.title)

        return page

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
