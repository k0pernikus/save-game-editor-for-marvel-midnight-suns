from collections.abc import Callable, Iterator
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
from savegame_window.window.lazy_choice import LazyChoice, Offer

GAP = 8
ROWS_AT_ONCE = 1
WIDEST_CHOICE = 420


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
        self.label = wx.StaticText(parent)
        self.picture = LazyChoice(parent, self._offer, self._pick)

    def _offer(self) -> Offer:
        choices = picture_choices(self.actions.gallery(), self.frame)
        pictures = [choice.picture for choice in choices]

        return Offer(
            labels=[choice.label for choice in choices],
            selected=pictures.index(self.frame.picture),
        )

    def _pick(self, number: int) -> None:
        picked = picture_choices(self.actions.gallery(), self.frame)[number]
        self.actions.hang(self.frame.object_id, picked.picture)

    def show(self, frame: Frame) -> None:
        self.frame = frame
        self.label.SetLabel(frame.label)
        self.picture.SetName(frame.label)
        self.picture.show(picture_title(frame.picture))

    def set_shown(self, *, is_shown: bool) -> None:
        self.label.Show(is_shown)
        self.picture.Show(is_shown)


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
        self.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)

    def _add_row(self, frame: Frame) -> None:
        row = FrameRow(self, frame, self.actions)
        self.rows.append(row)
        self.grid.Add(row.label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.grid.Add(
            CappedSizer(row.picture, self.FromDIP(WIDEST_CHOICE)), 0, wx.EXPAND
        )

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        handler = parent.GetEventHandler()
        handler.ProcessEvent(event)

    def prepare(self, gallery: WantedGallery, room: RoomTitle) -> Iterator[None]:
        frames = [frame for frame in gallery.usable_frames if frame.room == room]
        while len(self.rows) < len(frames):
            self._show_frames(frames[: len(self.rows) + ROWS_AT_ONCE])
            yield

    def show(self, room: RoomTitle) -> None:
        gallery = self.actions.gallery()
        self._show_frames(
            [frame for frame in gallery.usable_frames if frame.room == room]
        )

    def _show_frames(self, frames: list[Frame]) -> None:
        self.Freeze()
        self.frames = frames
        for frame in frames[len(self.rows) :]:
            self._add_row(frame)

        for number, row in enumerate(self.rows):
            row.set_shown(is_shown=number < len(frames))

        for row, frame in zip(self.rows, frames, strict=False):
            row.show(frame)

        self.Layout()
        self.Thaw()
