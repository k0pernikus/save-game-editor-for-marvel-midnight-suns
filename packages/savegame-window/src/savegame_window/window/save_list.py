from collections.abc import Callable
from pathlib import Path

import wx

from savegame_editor.save_folder.campaign_saves import ListedSave, is_readable
from savegame_window.editing.labels import OPEN_FILE, OPEN_SAVE
from savegame_window.window.focus import can_be_used
from savegame_window.window.headings import heading
from savegame_window.window.save_choice import save_date, save_name
from savegame_window.window.text_button import TextButton

GAP = 8
NAME_WIDTH = 420
DATE_WIDTH = 180


class SaveList(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                ListedSave,
            ],
            None,
        ],
        when_opening_a_file: Callable[[], None],
    ) -> None:
        super().__init__(parent)
        self.when_picked = when_picked
        self.saves: list[ListedSave] = []
        self.title = heading(self, "Saves")
        self.list = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.list.SetName("Saves")
        self.list.AppendColumn("Name", width=self.FromDIP(NAME_WIDTH))
        self.list.AppendColumn("Date", width=self.FromDIP(DATE_WIDTH))
        self.list.Bind(wx.EVT_LIST_ITEM_ACTIVATED, lambda _: self._pick())
        for changed in (wx.EVT_LIST_ITEM_SELECTED, wx.EVT_LIST_ITEM_DESELECTED):
            self.list.Bind(changed, lambda _: self._enable_button())

        self.button = TextButton(self, label=OPEN_SAVE)
        self.button.Bind(wx.EVT_BUTTON, lambda _: self._pick())
        self.open_file = TextButton(self, label=OPEN_FILE)
        self.open_file.SetToolTip("Ctrl+O")
        self.open_file.Bind(wx.EVT_BUTTON, lambda _: when_opening_a_file())
        gap = self.FromDIP(GAP)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        buttons.Add(self.open_file)
        buttons.AddStretchSpacer()
        buttons.Add(self.button)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.title, 0, wx.EXPAND | wx.BOTTOM, gap)
        layout.Add(self.list, 1, wx.EXPAND | wx.BOTTOM, gap)
        layout.Add(buttons, 0, wx.EXPAND)
        self.SetSizer(layout)

    @property
    def picked(self) -> list[ListedSave]:
        place = self.list.GetFirstSelected()

        return self.saves[place : place + 1]

    def _pick(self) -> None:
        for save in self.picked:
            wx.CallAfter(self.when_picked, save)

    def _enable_button(self) -> None:
        self.button.Enable(any(is_readable(save) for save in self.picked))

    def show(self, saves: list[ListedSave]) -> None:
        if saves == self.saves:
            return

        before = [save.path for save in self.picked if save != self.saves[0]]
        self.saves = saves
        self.list.Freeze()
        self.list.DeleteAllItems()
        for save in saves:
            self.list.Append(
                [
                    save_name(save),
                    save_date(save),
                ]
            )

        places = [place for place, save in enumerate(saves) if save.path in before]
        for place in (*places, 0)[:1]:
            self.list.Select(place)
            self.list.Focus(place)

        self.list.Thaw()
        self._enable_button()

    def select(self, path: Path) -> None:
        for place, save in enumerate(self.saves):
            if save.path == path:
                self.list.Select(place)
                self.list.Focus(place)

    def start(self) -> None:
        self.list.SetFocus()

    def use_letter(self) -> None:
        if can_be_used(self.button):
            self._pick()
