from collections.abc import Callable
from pathlib import Path

import wx

from savegame_editor.save_folder.campaign_saves import (
    CampaignSave,
    ListedSave,
    UnreadableSave,
)

KEYS_THAT_MOVE = frozenset(
    {
        wx.WXK_UP,
        wx.WXK_DOWN,
        wx.WXK_HOME,
        wx.WXK_END,
        wx.WXK_PAGEUP,
        wx.WXK_PAGEDOWN,
    }
)


def _name(save: ListedSave) -> str:
    match save:
        case CampaignSave():
            return save.title
        case UnreadableSave():
            return f"{save.path.stem} (can't be read)"


def _label(save: ListedSave) -> str:
    written_at = save.written_at.astimezone()

    return f"{_name(save)}   {written_at:%Y-%m-%d %H:%M}"


class SaveChoice(wx.ComboBox):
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
        super().__init__(parent, style=wx.CB_READONLY)
        self.saves: list[ListedSave] = []
        self.when_picked = when_picked
        self.is_dropped = False
        self.Bind(wx.EVT_COMBOBOX, self._report)
        self.Bind(
            wx.EVT_COMBOBOX_DROPDOWN, lambda _: self._set_dropped(is_dropped=True)
        )
        self.Bind(
            wx.EVT_COMBOBOX_CLOSEUP, lambda _: self._set_dropped(is_dropped=False)
        )
        self.Bind(wx.EVT_CHAR_HOOK, self._drop_before_moving)
        self.Bind(wx.EVT_MOUSEWHEEL, self._keep_the_save)

    def _set_dropped(self, *, is_dropped: bool) -> None:
        self.is_dropped = is_dropped

    def _report(self, event: wx.CommandEvent) -> None:
        wx.CallAfter(self.when_picked, self.saves[event.GetSelection()])

    def _drop_before_moving(self, event: wx.KeyEvent) -> None:
        moves = not event.HasAnyModifiers() and event.GetKeyCode() in KEYS_THAT_MOVE
        if moves and not self.is_dropped:
            self.Popup()

            return

        event.Skip()

    def _keep_the_save(self, event: wx.MouseEvent) -> None:
        if self.is_dropped:
            event.Skip()

    def show(self, saves: list[ListedSave]) -> None:
        self.saves = saves
        self.Set([_label(save) for save in saves])

    def select(self, path: Path) -> None:
        for index, save in enumerate(self.saves):
            if save.path == path:
                self.SetSelection(index)
