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
    hung,
    owned_paintings,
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
from savegame_window.editing.tab_rows import next_enabled
from savegame_window.window.focus import focus_kept
from savegame_window.window.frame_list import FrameActions, FrameList
from savegame_window.window.shortcuts import NO_ARROW, arrow_step
from savegame_window.window.tab_bar import TabBar
from savegame_window.window.tick_list import TickList

GAP = 8
SCROLL_STEP = 16
INVENTORY = "Inventory"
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
ABOUT_THE_INVENTORY = "Here, the buttons for frames work on all rooms at once."
ABOUT_THE_FRAMES = "Paintings only repeat if there are more frames than paintings."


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
    frames = [frame for frame in gallery.usable_frames if frame.room in rooms]
    has_paintings = bool(owned_paintings(gallery))
    has_empty = any(frame.picture is EMPTY for frame in frames)
    buttons.fill.Enable(has_paintings and has_empty)
    buttons.shuffle.Enable(has_paintings and bool(frames))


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
        self.places = TabBar(self, self._pick_place)
        self.places.Bind(wx.EVT_CHAR_HOOK, self._pick_by_arrow)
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
        content.Add(self.paintings, 0, wx.EXPAND | wx.ALL, gap)
        content.Add(self.frames, 0, wx.EXPAND | wx.ALL, gap)
        self.list.SetSizer(content)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        for button in self.buttons:
            bottom.Add(button, 0, wx.RIGHT, gap)

        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.places, 0, wx.EXPAND | wx.ALL, gap)
        layout.Add(self.list, 1, wx.EXPAND)
        layout.Add(self.about, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        layout.Add(bottom, 0, wx.ALL, gap)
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

    def _pick_place(self, number: int) -> None:
        self.shown = number
        with focus_kept(self.places.SetFocus):
            self.places.SetFocus()
            self._show()
            self.list.Scroll(0, 0)

    def _pick_by_arrow(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if step is NO_ARROW:
            event.Skip()

            return

        self._pick_place(next_enabled(self.places.enabled, self.shown, step))

    def start(self) -> None:
        self.places.SetFocus()

    def _show(self) -> None:
        titles = [
            INVENTORY,
            *SHARED_ROOMS,
        ]
        self.places.show(titles, self.shown, (True,) * len(titles))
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
