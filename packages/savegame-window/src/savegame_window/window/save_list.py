from collections.abc import Callable
from pathlib import Path

import wx

from savegame_editor.save_folder.campaign_saves import (
    CampaignSave,
    ListedSave,
    UnreadableSave,
)

NAME_WIDTH = 240
DATE_WIDTH = 120


def _name(save: ListedSave) -> str:
    match save:
        case CampaignSave():
            return save.title
        case UnreadableSave():
            return f"{save.path.stem} (can't be read)"


class SaveList(wx.ListCtrl):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                ListedSave,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        self.saves: list[ListedSave] = []
        self.when_picked = when_picked
        self.AppendColumn("Save", width=self.FromDIP(NAME_WIDTH))
        self.AppendColumn("Date", width=self.FromDIP(DATE_WIDTH))
        self.Bind(wx.EVT_LIST_ITEM_SELECTED, self._report)

    def _report(self, event: wx.ListEvent) -> None:
        wx.CallAfter(self.when_picked, self.saves[event.GetIndex()])

    def show(self, saves: list[ListedSave]) -> None:
        self.saves = saves
        self.DeleteAllItems()
        for save in saves:
            written_at = save.written_at.astimezone()
            self.Append(
                [
                    _name(save),
                    f"{written_at:%Y-%m-%d %H:%M}",
                ]
            )

    def select(self, path: Path) -> None:
        for index, save in enumerate(self.saves):
            if save.path == path:
                self.Select(index)
                self.EnsureVisible(index)
