from collections.abc import Callable, Iterator
from random import SystemRandom
from typing import override

import wx

from savegame_editor.containers.kits import ObjectId
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.paintings.gallery import (
    Picture,
    RoomTitle,
    WantedGallery,
    hung,
    with_empty_frames_filled,
    with_frames_shuffled,
)
from savegame_editor.room_upgrades.upgrade_catalogue import (
    ColoredPiece,
    RoomColor,
    UpgradeRoom,
    read_upgrades,
)
from savegame_editor.room_upgrades.wanted_upgrades import (
    OWN_ROOM,
    WantedUpgrades,
    with_available_upgrades_of,
    with_color,
    with_research,
    with_research_level,
    with_upgrade,
    without_research,
    without_upgrade,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import (
    BUILD_ALL,
    FILL_FRAMES,
    RESEARCH_LEVEL,
    SHUFFLE_FRAMES,
)
from savegame_window.editing.painting_rows import research_rows, upgrade_rows
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.focus import start_within
from savegame_window.window.frame_list import FrameActions, FrameList
from savegame_window.window.headings import section_heading
from savegame_window.window.painting_page import (
    FrameLabels,
    enable_frame_buttons,
    frame_buttons,
)
from savegame_window.window.text_button import TextButton
from savegame_window.window.tick_list import TickList

GAP = 8
SCROLL_STEP = 16
COLUMNS = 3
LEVEL_WIDTH = 70
HIGHEST_LEVEL = 15
NOT_YET = "This save has no upgrades for this room yet."
NO_FRAMES = "No frames"
PIECES: tuple[ColoredPiece, ...] = ("Bed", "Curtains")


def _colors_of(piece: ColoredPiece) -> list[RoomColor]:
    return [color for color in read_upgrades().colors if color.piece == piece]


class RoomPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        room: UpgradeRoom,
        when_changed: Callable[
            [
                WantedUpgrades,
            ],
            None,
        ],
        columns: int = 1,
    ) -> None:
        super().__init__(parent)
        self.room: UpgradeRoom = room
        self.when_changed = when_changed
        self.upgrades = WantedUpgrades()
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.empty = wx.StaticText(self.list, label=NOT_YET)
        self.ticks = TickList(self.list, self._tick, columns)
        self.build_all = TextButton(self, label=BUILD_ALL)
        self.build_all.Bind(
            wx.EVT_BUTTON,
            lambda _: when_changed(with_available_upgrades_of(self.upgrades, room)),
        )
        self.buttons = [
            self.build_all,
        ]
        gap = self.FromDIP(GAP)
        self.content = wx.BoxSizer(wx.VERTICAL)
        self.content.Add(self.empty, 0, wx.ALL, gap)
        self.content.Add(self.ticks, 0, wx.EXPAND | wx.ALL, gap)
        self.list.SetSizer(self.content)
        self.bottom = wx.BoxSizer(wx.HORIZONTAL)
        self.bottom.Add(self.build_all, 0, wx.RIGHT, gap)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.list, 1, wx.EXPAND)
        layout.Add(self.bottom, 0, wx.ALL, gap)
        self.SetSizer(layout)

    def _tick(self, key: str, is_ticked: bool) -> None:
        change = with_upgrade if is_ticked else without_upgrade
        self.when_changed(change(self.upgrades, AssetPath(key)))

    def start(self) -> None:
        start_within(self)

    def prepare(self, form: Form) -> Iterator[None]:
        for _ in self.ticks.prepare(upgrade_rows(form.upgrades, self.room)):
            self.list.Layout()
            yield

    def show(self, form: Form) -> None:
        self.upgrades = form.upgrades
        rows = upgrade_rows(form.upgrades, self.room)
        self.empty.Show(not rows)
        self.ticks.Show(bool(rows))
        self.ticks.show(rows)
        wanted = with_available_upgrades_of(form.upgrades, self.room)
        self.build_all.Enable(wanted != form.upgrades)
        self.list.FitInside()
        self.Layout()


class ForgePage(RoomPage):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedUpgrades,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, "Forge", when_changed)
        gap = self.FromDIP(GAP)
        label = wx.StaticText(self.list, label=RESEARCH_LEVEL)
        self.level = AmountField(
            self.list,
            FieldLimits(label="Research level", highest=HIGHEST_LEVEL, step=1),
            self._change_level,
        )
        self.level.SetMinSize(self.FromDIP(wx.Size(LEVEL_WIDTH, -1)))
        self.research = TickList(self.list, self._tick_research, COLUMNS)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, gap)
        row.Add(self.level, 0, wx.ALIGN_CENTER_VERTICAL)
        self.content.Add(section_heading(self.list, "Research"), 0, wx.LEFT, gap)
        self.content.Add(row, 0, wx.ALL, 2 * gap)
        self.content.Add(self.research, 0, wx.EXPAND | wx.ALL, gap)

    def _change_level(self) -> None:
        if self.level.amount != self.upgrades.level:
            self.when_changed(with_research_level(self.upgrades, self.level.amount))

    def _tick_research(self, key: str, is_ticked: bool) -> None:
        change = with_research if is_ticked else without_research
        for project in self.upgrades.projects:
            if project.research.name == key:
                self.when_changed(change(self.upgrades, project.research))

                return

    @override
    def prepare(self, form: Form) -> Iterator[None]:
        yield from super().prepare(form)
        for _ in self.research.prepare(research_rows(form.upgrades)):
            self.list.Layout()
            yield

    def show(self, form: Form) -> None:
        self.upgrades = form.upgrades
        highest = max(HIGHEST_LEVEL, form.upgrades.recorded_level)
        self.level.highest = highest
        self.level.SetRange(0, highest)
        if self.level.amount != form.upgrades.level:
            self.level.SetValue(form.upgrades.level)

        self.research.show(research_rows(form.upgrades))
        super().show(form)


class OwnRoomPage(RoomPage):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedUpgrades,
            ],
            None,
        ],
        when_hung: Callable[
            [
                WantedGallery,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, OWN_ROOM, when_changed, COLUMNS)
        self.rooms: tuple[RoomTitle, ...] = (OWN_ROOM,)
        self.when_hung = when_hung
        self.gallery = WantedGallery()
        self.colors = self._add_colors()
        gap = self.FromDIP(GAP)
        self.frames = FrameList(
            self.list, FrameActions(gallery=lambda: self.gallery, hang=self._hang)
        )
        self.no_frames = wx.StaticText(self.list, label=NO_FRAMES)
        self.content.Add(section_heading(self.list, "Paintings"), 0, wx.LEFT, gap)
        self.content.Add(self.no_frames, 0, wx.ALL, 2 * gap)
        self.content.Add(self.frames, 0, wx.EXPAND | wx.ALL, 2 * gap)
        labels = FrameLabels(fill=FILL_FRAMES, shuffle=SHUFFLE_FRAMES)
        self.frame_buttons = frame_buttons(self, labels, self._fill, self._shuffle)
        for button in (self.frame_buttons.fill, self.frame_buttons.shuffle):
            self.bottom.Add(button, 0, wx.RIGHT, gap)
            self.buttons.append(button)

    def _add_colors(self) -> dict[ColoredPiece, wx.Choice]:
        gap = self.FromDIP(GAP)
        choices = {piece: wx.Choice(self.list) for piece in PIECES}
        colors = wx.FlexGridSizer(2, gap, 2 * gap)
        for piece, choice in choices.items():
            choice.Set([color.title for color in _colors_of(piece)])
            choice.SetName(f"{piece} color")
            choice.Bind(
                wx.EVT_CHOICE, lambda event, piece=piece: self._pick_color(piece, event)
            )
            choice.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
            colors.Add(
                wx.StaticText(self.list, label=piece), 0, wx.ALIGN_CENTER_VERTICAL
            )
            colors.Add(choice)

        self.content.Add(section_heading(self.list, "Colors"), 0, wx.LEFT, gap)
        self.content.Add(colors, 0, wx.ALL, 2 * gap)

        return choices

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        handler = self.list.GetEventHandler()
        handler.ProcessEvent(event)

    def _pick_color(self, piece: ColoredPiece, event: wx.CommandEvent) -> None:
        picked = _colors_of(piece)[event.GetSelection()]
        self.when_changed(with_color(self.upgrades, picked))

    def _hang(self, frame: ObjectId, picture: Picture) -> None:
        self.when_hung(hung(self.gallery, frame, picture))

    def _fill(self) -> None:
        self.when_hung(
            with_empty_frames_filled(self.gallery, self.rooms, SystemRandom())
        )

    def _shuffle(self) -> None:
        self.when_hung(with_frames_shuffled(self.gallery, self.rooms, SystemRandom()))

    @override
    def prepare(self, form: Form) -> Iterator[None]:
        yield from super().prepare(form)
        for _ in self.frames.prepare(form.gallery, self.rooms[0]):
            self.list.Layout()
            yield

    def show(self, form: Form) -> None:
        self.gallery = form.gallery
        for piece, choice in self.colors.items():
            choice.Enable(piece in form.upgrades.colors)
            if piece in form.upgrades.colors:
                choice.SetSelection(
                    _colors_of(piece).index(form.upgrades.colors[piece])
                )

        self.frames.show(self.rooms[0])
        has_frames = bool(self.frames.frames)
        self.frames.Show(has_frames)
        self.no_frames.Show(not has_frames)
        enable_frame_buttons(self.frame_buttons, form.gallery, self.rooms)
        super().show(form)
