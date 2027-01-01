from collections.abc import Callable
from dataclasses import dataclass
from random import SystemRandom

import wx

from savegame_editor.containers.kits import ObjectId
from savegame_editor.paintings.gallery import (
    EMPTY,
    Picture,
    RoomTitle,
    WantedGallery,
    fillable_frames,
    hung,
    with_empty_frames_filled,
    with_every_painting,
    with_frames_shuffled,
    with_painting,
    without_painting,
)
from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.form import Form
from savegame_window.editing.labels import FILL_FRAMES, SHUFFLE_FRAMES, TICK_ALL
from savegame_window.editing.painting_rows import painting_rows
from savegame_window.window.frame_list import FrameActions, FrameList
from savegame_window.window.side_list import SideList
from savegame_window.window.tick_list import TickList

GAP = 8
SCROLL_STEP = 16
INVENTORY = "All paintings"
SHARED_ROOMS: tuple[RoomTitle, ...] = (
    "Common Room",
    "War Room",
    "Library",
    "Caretaker's Room",
    "Barracks",
)
EVERY_ROOM: tuple[RoomTitle, ...] = (
    *SHARED_ROOMS,
    "Hunter's Quarters",
)
ABOUT_THE_INVENTORY = (
    "Tick the paintings you want. The buttons for frames work on all rooms at once."
)
ABOUT_THE_FRAMES = (
    "Random paintings always fit the shape of the frame, and only repeat if you have "
    "too few of that shape."
)


@dataclass(frozen=True, slots=True)
class FrameButtons:
    fill: wx.Button
    shuffle: wx.Button


def frame_buttons(
    parent: wx.Window,
    fill: Callable[[], None],
    shuffle: Callable[[], None],
) -> FrameButtons:
    buttons = FrameButtons(
        fill=wx.Button(parent, label=FILL_FRAMES),
        shuffle=wx.Button(parent, label=SHUFFLE_FRAMES),
    )
    buttons.fill.SetToolTip("Hang random paintings of yours in the empty frames.")
    buttons.shuffle.SetToolTip("Hang a random painting of yours in every frame.")
    buttons.fill.Bind(wx.EVT_BUTTON, lambda _: fill())
    buttons.shuffle.Bind(wx.EVT_BUTTON, lambda _: shuffle())

    return buttons


def enable_frame_buttons(
    buttons: FrameButtons, gallery: WantedGallery, rooms: tuple[RoomTitle, ...]
) -> None:
    frames = fillable_frames(gallery, rooms)
    buttons.fill.Enable(any(frame.picture is EMPTY for frame in frames))
    buttons.shuffle.Enable(bool(frames))


class PaintingPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedGallery,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.gallery = WantedGallery()
        self.shown = 0
        self.places = SideList(self, "Rooms", self.go_to)
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.paintings = TickList(self.list, self._tick)
        self.frames = FrameList(
            self.list, FrameActions(gallery=lambda: self.gallery, hang=self._hang)
        )
        self.tick_all = wx.Button(self, label=TICK_ALL)
        self.tick_all.Bind(
            wx.EVT_BUTTON, lambda _: when_changed(with_every_painting(self.gallery))
        )
        self.frame_buttons = frame_buttons(self, self._fill, self._shuffle)
        self.about = wx.StaticText(self)
        self.buttons = [
            self.tick_all,
            self.frame_buttons.fill,
            self.frame_buttons.shuffle,
        ]
        self._lay_out()

    def _lay_out(self) -> None:
        gap = self.FromDIP(GAP)
        content = wx.BoxSizer(wx.VERTICAL)
        content.Add(self.paintings, 0, wx.EXPAND)
        content.Add(self.frames, 0, wx.EXPAND)
        self.list.SetSizer(content)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        for button in self.buttons:
            bottom.Add(button, 0, wx.RIGHT, gap)

        right = wx.BoxSizer(wx.VERTICAL)
        right.Add(self.list, 1, wx.EXPAND)
        right.Add(self.about, 0, wx.TOP | wx.BOTTOM, gap)
        right.Add(bottom)
        layout = wx.BoxSizer(wx.HORIZONTAL)
        layout.Add(self.places, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(right, 1, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(layout)

    def _rooms(self) -> tuple[RoomTitle, ...]:
        if self.shown == 0:
            return EVERY_ROOM

        return SHARED_ROOMS[self.shown - 1 : self.shown]

    def _fill(self) -> None:
        self.when_changed(
            with_empty_frames_filled(self.gallery, self._rooms(), SystemRandom())
        )

    def _shuffle(self) -> None:
        self.when_changed(
            with_frames_shuffled(self.gallery, self._rooms(), SystemRandom())
        )

    def _tick(self, key: str, is_ticked: bool) -> None:
        change = with_painting if is_ticked else without_painting
        self.when_changed(change(self.gallery, ResourceName(key)))

    def _hang(self, frame: ObjectId, picture: Picture) -> None:
        self.when_changed(hung(self.gallery, frame, picture))

    def go_to(self, number: int) -> None:
        self.shown = number
        self._show()
        self.list.Scroll(0, 0)

    def start(self) -> None:
        self.places.SetFocus()

    def _show(self) -> None:
        titles = [
            INVENTORY,
            *SHARED_ROOMS,
        ]
        self.places.show(titles, self.shown)
        is_inventory = self.shown == 0
        self.paintings.Show(is_inventory)
        self.frames.Show(not is_inventory)
        self.tick_all.Show(is_inventory)
        self.about.SetLabel(ABOUT_THE_INVENTORY if is_inventory else ABOUT_THE_FRAMES)
        rows = painting_rows(self.gallery)
        if is_inventory:
            self.paintings.show(rows)

        for room in self._rooms()[: 0 if is_inventory else 1]:
            self.frames.show(room)

        self.tick_all.Enable(not all(row.is_ticked for row in rows))
        enable_frame_buttons(self.frame_buttons, self.gallery, self._rooms())
        self.list.FitInside()
        self.Layout()

    def show(self, form: Form) -> None:
        self.gallery = form.gallery
        self._show()
