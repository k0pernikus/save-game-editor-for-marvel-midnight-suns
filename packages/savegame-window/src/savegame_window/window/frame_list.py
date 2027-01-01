import sys
from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.containers.kits import ObjectId
from savegame_editor.paintings.gallery import (
    Frame,
    Picture,
    RoomTitle,
    WantedGallery,
)
from savegame_window.editing.painting_rows import picture_choices, picture_title
from savegame_window.window.capped_sizer import CappedSizer

GAP = 8
WIDEST_CHOICE = 420
FILLS_SLOWLY = sys.platform == "win32"


@dataclass(frozen=True, slots=True)
class FrameActions:
    gallery: Callable[[], WantedGallery]
    hang: Callable[
        [
            ObjectId,
            Picture,
        ],
        None,
    ]


class FrameRow:
    def __init__(self, parent: wx.Window, frame: Frame, actions: FrameActions) -> None:
        self.frame = frame
        self.actions = actions
        self.is_filled = False
        self.label = wx.StaticText(parent)
        self.picture = wx.ComboBox(parent, style=wx.CB_READONLY)
        self.picture.Bind(wx.EVT_COMBOBOX, self._pick)
        self.picture.Bind(wx.EVT_COMBOBOX_DROPDOWN, self._fill_when_used)
        self.picture.Bind(wx.EVT_SET_FOCUS, self._fill_when_used)

    def show(self, frame: Frame) -> None:
        self.frame = frame
        self.label.SetLabel(frame.label)
        self.picture.SetName(frame.label)
        title = picture_title(frame.picture)
        if self.is_filled or self.picture.GetStringSelection() != title:
            self.picture.Set(
                [
                    title,
                ]
            )
            self.picture.SetSelection(0)

        self.is_filled = False
        if not FILLS_SLOWLY or self.picture.HasFocus():
            self._fill()

    def set_shown(self, *, is_shown: bool) -> None:
        self.label.Show(is_shown)
        self.picture.Show(is_shown)

    def _fill(self) -> None:
        choices = picture_choices(self.actions.gallery(), self.frame)
        pictures = [choice.picture for choice in choices]
        self.picture.Freeze()
        self.picture.Set([choice.label for choice in choices])
        self.picture.SetSelection(pictures.index(self.frame.picture))
        self.picture.Thaw()
        self.is_filled = True

    def _fill_when_used(self, event: wx.Event) -> None:
        event.Skip()
        if not self.is_filled:
            self._fill()

    def _pick(self, event: wx.CommandEvent) -> None:
        choices = picture_choices(self.actions.gallery(), self.frame)
        picked = choices[event.GetSelection()]
        self.actions.hang(self.frame.object_id, picked.picture)


class FrameList(wx.Panel):
    def __init__(self, parent: wx.Window, actions: FrameActions) -> None:
        super().__init__(parent)
        self.actions = actions
        self.frames: list[Frame] = []
        self.rows: list[FrameRow] = []
        gap = self.FromDIP(GAP)
        self.grid = wx.FlexGridSizer(2, gap, 2 * gap)
        self.grid.AddGrowableCol(1)
        self.SetSizer(self.grid)

    def _add_row(self, frame: Frame) -> None:
        row = FrameRow(self, frame, self.actions)
        row.picture.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.rows.append(row)
        self.grid.Add(row.label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.grid.Add(
            CappedSizer(row.picture, self.FromDIP(WIDEST_CHOICE)), 0, wx.EXPAND
        )

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        handler = parent.GetEventHandler()
        handler.ProcessEvent(event)

    def show(self, room: RoomTitle) -> None:
        gallery = self.actions.gallery()
        self.Freeze()
        self.frames = [frame for frame in gallery.usable_frames if frame.room == room]
        for frame in self.frames[len(self.rows) :]:
            self._add_row(frame)

        for number, row in enumerate(self.rows):
            row.set_shown(is_shown=number < len(self.frames))

        for row, frame in zip(self.rows, self.frames, strict=False):
            row.show(frame)

        self.Layout()
        self.Thaw()
