from collections.abc import Callable
from pathlib import Path

import wx

from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_window.editing.labels import CHOOSE_FOLDER, FOUND_SAVES
from savegame_window.window.headings import heading
from savegame_window.window.save_list import SaveList

GAP = 8
LIST_WIDTH = 380
NO_SAVES = "No saves found. Choose the folder they are in."


class SavePane(wx.Panel):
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
    ) -> None:
        super().__init__(parent)
        self.when_choosing = when_choosing
        gap = self.FromDIP(GAP)
        self.list = SaveList(self, when_picked)
        self.problem = wx.StaticText(self, label=NO_SAVES)
        self.reason = wx.StaticText(self, style=wx.ST_ELLIPSIZE_MIDDLE)
        self.choose = wx.Button(self, label=CHOOSE_FOLDER)
        self.choose.Bind(wx.EVT_BUTTON, lambda _: when_choosing())
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(heading(self, FOUND_SAVES), 0, wx.BOTTOM, gap)
        layout.Add(self.list, 1, wx.EXPAND)
        layout.Add(self.problem, 0, wx.BOTTOM, gap)
        layout.Add(self.reason, 0, wx.EXPAND | wx.BOTTOM, gap)
        layout.Add(self.choose)
        self.SetSizer(layout)
        self.SetMinSize(self.FromDIP(wx.Size(LIST_WIDTH, -1)))

    def _show_problem(self, *, is_wrong: bool) -> None:
        self.list.Show(not is_wrong)
        self.problem.Show(is_wrong)
        self.reason.Show(is_wrong)
        self.choose.Show(is_wrong)
        self.Layout()

    def show(self, saves: list[ListedSave]) -> None:
        self._show_problem(is_wrong=False)
        if saves != self.list.saves:
            self.list.show(saves)

    def show_none(self, reason: str) -> None:
        self.list.show([])
        self.reason.SetLabel(reason)
        self.reason.SetToolTip(reason)
        self._show_problem(is_wrong=True)

    def select(self, path: Path) -> None:
        self.list.select(path)

    def start(self) -> None:
        if self.list.IsShown():
            self.list.SetFocus()

            return

        self.choose.SetFocus()

    def use_letter(self) -> None:
        self.start()
        if self.choose.IsShown():
            self.when_choosing()
