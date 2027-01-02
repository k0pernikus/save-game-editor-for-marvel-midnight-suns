from collections.abc import Callable
from pathlib import Path

import wx

from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_window.editing.labels import (
    BACK_TO_SAVES,
    CHOOSE_FOLDER,
    OPEN_FILE,
    OPENED_SAVE,
)
from savegame_window.window.save_choice import SaveChoice
from savegame_window.window.text_button import TextButton
from savegame_window.window.unsaved_badge import UnsavedBadge

GAP = 8
CHOICE_WIDTH = 420
NO_SAVES = "No saves found. Choose the folder they are in."


class SaveBar(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                ListedSave,
            ],
            None,
        ],
        when_choosing: Callable[[], None],
        when_going_back: Callable[[], None],
        when_opening_a_file: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.when_choosing = when_choosing
        gap = self.FromDIP(GAP)
        self.back = TextButton(self, label=BACK_TO_SAVES)
        self.back.SetToolTip("Ctrl+W")
        self.back.Bind(wx.EVT_BUTTON, lambda _: when_going_back())
        self.label = wx.StaticText(self, label=OPENED_SAVE)
        self.choice = SaveChoice(self, when_picked)
        self.choice.SetMinSize(self.FromDIP(wx.Size(CHOICE_WIDTH, -1)))
        self.unsaved = UnsavedBadge(self)
        self.problem = wx.StaticText(self, label=NO_SAVES)
        self.choose = TextButton(self, label=CHOOSE_FOLDER)
        self.choose.Bind(wx.EVT_BUTTON, lambda _: when_choosing())
        self.open_file = TextButton(self, label=OPEN_FILE)
        self.open_file.SetToolTip("Ctrl+O")
        self.open_file.Bind(wx.EVT_BUTTON, lambda _: when_opening_a_file())
        self.reason = wx.StaticText(self, style=wx.ST_ELLIPSIZE_MIDDLE)
        layout = wx.BoxSizer(wx.HORIZONTAL)
        middle = wx.ALIGN_CENTER_VERTICAL
        for control in (
            self.back,
            self.label,
            self.choice,
            self.unsaved,
            self.problem,
            self.choose,
            self.open_file,
        ):
            layout.Add(control, 0, middle | wx.RIGHT, gap)

        layout.Add(self.reason, 1, middle)
        self.SetSizer(layout)

    def _show_problem(self, *, is_wrong: bool) -> None:
        for control in (self.back, self.label, self.choice):
            control.Show(not is_wrong)

        for control in (self.problem, self.choose, self.open_file, self.reason):
            control.Show(is_wrong)

        self.Layout()

    def show_unsaved(self, count: int) -> None:
        self.unsaved.show(count)
        self.Layout()

    @property
    def saves(self) -> list[ListedSave]:
        return self.choice.saves

    def show(self, saves: list[ListedSave]) -> None:
        self._show_problem(is_wrong=False)
        if saves != self.saves:
            self.choice.show(saves)

    def show_none(self, reason: str) -> None:
        self.choice.show([])
        self.reason.SetLabel(reason)
        self.reason.SetToolTip(reason)
        self._show_problem(is_wrong=True)

    def select(self, path: Path) -> None:
        self.choice.select(path)

    def start(self) -> None:
        if self.choice.IsShown():
            self.choice.SetFocus()

            return

        self.choose.SetFocus()

    def use_letter(self) -> None:
        self.start()
        if self.choose.IsShown():
            self.when_choosing()
