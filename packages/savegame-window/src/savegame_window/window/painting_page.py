from collections.abc import Callable, Iterator
from dataclasses import dataclass
from random import SystemRandom

import wx

from savegame_editor.containers.kits import ObjectId
from savegame_editor.paintings.gallery import (
    EMPTY,
    EVERY_ROOM,
    OTHER_ROOMS,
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
from savegame_window.editing.labels import (
    FILL_EVERY_ROOM,
    FILL_FRAMES,
    ROOMS_LIST,
    SHUFFLE_EVERY_ROOM,
    SHUFFLE_FRAMES,
    TICK_ALL,
)
from savegame_window.editing.painting_rows import painting_rows
from savegame_window.window.focus import start_within
from savegame_window.window.frame_list import FrameActions, FrameList
from savegame_window.window.side_list import SideList
from savegame_window.window.text_button import TextButton
from savegame_window.window.tick_list import TickList

GAP = 8
SCROLL_STEP = 16


@dataclass(frozen=True, slots=True)
class FrameButtons:
    fill: TextButton
    shuffle: TextButton


@dataclass(frozen=True, slots=True)
class FrameLabels:
    fill: str
    shuffle: str


def frame_buttons(
    parent: wx.Window,
    labels: FrameLabels,
    fill: Callable[[], None],
    shuffle: Callable[[], None],
) -> FrameButtons:
    buttons = FrameButtons(
        fill=TextButton(parent, label=labels.fill),
        shuffle=TextButton(parent, label=labels.shuffle),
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


class GalleryPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        labels: FrameLabels,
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
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.frame_buttons = frame_buttons(self, labels, self._fill, self._shuffle)
        self.buttons = [
            self.frame_buttons.fill,
            self.frame_buttons.shuffle,
        ]

    @property
    def rooms(self) -> tuple[RoomTitle, ...]:
        return EVERY_ROOM

    def _list_with_buttons(self, content: wx.Window) -> wx.Sizer:
        gap = self.FromDIP(GAP)
        inside = wx.BoxSizer(wx.VERTICAL)
        inside.Add(content, 0, wx.EXPAND)
        self.list.SetSizer(inside)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        for button in self.buttons:
            bottom.Add(button, 0, wx.RIGHT, gap)

        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.list, 1, wx.EXPAND | wx.BOTTOM, gap)
        layout.Add(bottom)

        return layout

    def _fill(self) -> None:
        self.when_changed(
            with_empty_frames_filled(self.gallery, self.rooms, SystemRandom())
        )

    def _shuffle(self) -> None:
        self.when_changed(
            with_frames_shuffled(self.gallery, self.rooms, SystemRandom())
        )

    def _show_buttons(self) -> None:
        enable_frame_buttons(self.frame_buttons, self.gallery, self.rooms)
        self.list.FitInside()
        self.Layout()


class AllPaintingsPage(GalleryPage):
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
        labels = FrameLabels(fill=FILL_EVERY_ROOM, shuffle=SHUFFLE_EVERY_ROOM)
        super().__init__(parent, labels, when_changed)
        self.paintings = TickList(self.list, self._tick)
        self.tick_all = TextButton(self, label=TICK_ALL)
        self.tick_all.MoveBeforeInTabOrder(self.frame_buttons.fill)
        self.tick_all.Bind(
            wx.EVT_BUTTON, lambda _: when_changed(with_every_painting(self.gallery))
        )
        self.buttons = [
            self.tick_all,
            *self.buttons,
        ]
        layout = wx.BoxSizer(wx.VERTICAL)
        content = self._list_with_buttons(self.paintings)
        layout.Add(content, 1, wx.EXPAND | wx.ALL, self.FromDIP(GAP))
        self.SetSizer(layout)

    def _tick(self, key: str, is_ticked: bool) -> None:
        change = with_painting if is_ticked else without_painting
        self.when_changed(change(self.gallery, ResourceName(key)))

    def start(self) -> None:
        start_within(self)

    def prepare(self, form: Form) -> Iterator[None]:
        for _ in self.paintings.prepare(painting_rows(form.gallery)):
            self.list.Layout()
            yield

    def show(self, form: Form) -> None:
        self.gallery = form.gallery
        rows = painting_rows(self.gallery)
        self.paintings.show(rows)
        self.tick_all.Enable(not all(row.is_ticked for row in rows))
        self._show_buttons()


class OtherRoomsPage(GalleryPage):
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
        labels = FrameLabels(fill=FILL_FRAMES, shuffle=SHUFFLE_FRAMES)
        super().__init__(parent, labels, when_changed)
        self.shown = 0
        self.places = SideList(self, ROOMS_LIST, self.go_to)
        self.places.MoveBeforeInTabOrder(self.list)
        self.frames = FrameList(
            self.list, FrameActions(gallery=lambda: self.gallery, hang=self._hang)
        )
        gap = self.FromDIP(GAP)
        layout = wx.BoxSizer(wx.HORIZONTAL)
        layout.Add(self.places, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self._list_with_buttons(self.frames), 1, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(layout)

    @property
    def rooms(self) -> tuple[RoomTitle, ...]:
        return (OTHER_ROOMS[self.shown],)

    def _hang(self, frame: ObjectId, picture: Picture) -> None:
        self.when_changed(hung(self.gallery, frame, picture))

    def go_to(self, number: int) -> None:
        self.shown = number
        self._show()
        self.list.Scroll(0, 0)

    def start(self) -> None:
        self.places.start()

    def _show(self) -> None:
        self.places.show(list(OTHER_ROOMS), self.shown)
        self.frames.show(OTHER_ROOMS[self.shown])
        self._show_buttons()

    def prepare(self, form: Form) -> Iterator[None]:
        for room in OTHER_ROOMS:
            for _ in self.frames.prepare(form.gallery, room):
                self.list.Layout()
                yield

    def show(self, form: Form) -> None:
        self.gallery = form.gallery
        self._show()
