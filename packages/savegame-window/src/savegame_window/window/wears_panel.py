from collections.abc import Callable

import wx

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.wardrobe.wanted_wardrobe import (
    GARMENTS,
    Garment,
    WantedWardrobe,
    wearable,
    with_worn,
)
from savegame_window.editing.clothes_rows import offered_title
from savegame_window.window.capped_sizer import CappedSizer
from savegame_window.window.lazy_choice import LazyChoice, Offer

GAP = 8
WIDEST_CHOICE = 480
WEARS = "Wears"


class WearsPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedWardrobe,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.wanted = WantedWardrobe()
        self.hero: HeroName = PLAYER
        gap = self.FromDIP(GAP)
        section = wx.StaticBoxSizer(wx.VERTICAL, self, WEARS)
        self.box = section.GetStaticBox()
        self.box.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.garments: dict[Garment, LazyChoice] = {}
        self.labels: dict[Garment, wx.StaticText] = {}
        self.grid = wx.FlexGridSizer(2, gap, 2 * gap)
        self.grid.AddGrowableCol(1)
        for garment in GARMENTS:
            self._add_garment(garment)

        section.Add(self.grid, 0, wx.EXPAND | wx.ALL, gap)
        self.SetSizer(section)

    def _add_garment(self, garment: Garment) -> None:
        label = wx.StaticText(self.box, label=garment)
        choice = LazyChoice(
            self.box,
            lambda: self._offer(garment),
            lambda number: self._wear(garment, number),
        )
        choice.SetName(garment)
        self.labels[garment] = label
        self.garments[garment] = choice
        self.grid.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
        self.grid.Add(CappedSizer(choice, self.FromDIP(WIDEST_CHOICE)), 0, wx.EXPAND)

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        handler = parent.GetEventHandler()
        handler.ProcessEvent(event)

    def _offer(self, garment: Garment) -> Offer:
        choices = wearable(self.wanted, self.hero, garment)
        look = self.wanted.looks[self.hero]
        worn = look.worn[garment]
        selected = choices.index(worn) if worn in choices else wx.NOT_FOUND

        return Offer(
            labels=[offered_title(self.wanted, piece) for piece in choices],
            selected=selected,
        )

    def _wear(self, garment: Garment, number: int) -> None:
        picked = wearable(self.wanted, self.hero, garment)[number]
        self.when_changed(with_worn(self.wanted, self.hero, garment, picked))

    def show(self, wanted: WantedWardrobe, hero: HeroName) -> None:
        self.wanted = wanted
        self.hero = hero
        worn = wanted.looks[hero].worn
        for garment, choice in self.garments.items():
            is_worn = garment in worn
            choice.Show(is_worn)
            self.labels[garment].Show(is_worn)
            if is_worn:
                choice.show(worn[garment].title)

        self.Layout()
