from collections.abc import Callable, Iterator

import wx

from savegame_editor.combat_items.equipment import WantedEquipment, with_equipped
from savegame_window.window.lazy_choice import LazyChoice, Offer

GAP = 8
CHOICE_WIDTH = 150


class EquipmentPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedEquipment,
            ],
            None,
        ],
        *,
        is_upright: bool,
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.equipment = WantedEquipment()
        self.choices: list[LazyChoice] = []
        side = wx.VERTICAL if is_upright else wx.HORIZONTAL
        self.section = wx.StaticBoxSizer(side, self, "Equipped items")
        self.SetSizer(self.section)

    def _offer(self, place: int) -> Offer:
        assets = [item.resource.asset for item in self.equipment.offered]

        return Offer(
            labels=[item.resource.label for item in self.equipment.offered],
            selected=assets.index(self.equipment.current[place].asset),
        )

    def _pick(self, place: int, number: int) -> None:
        picked = self.equipment.offered[number]
        self.when_changed(with_equipped(self.equipment, place, picked.resource.asset))

    def _add_choice(self, place: int) -> None:
        choice = LazyChoice(
            self.section.GetStaticBox(),
            lambda: self._offer(place),
            lambda number: self._pick(place, number),
        )
        choice.SetMinSize(self.FromDIP(wx.Size(CHOICE_WIDTH, -1)))
        choice.SetName(f"Equipped item {place + 1}")
        gap = self.FromDIP(GAP)
        self.section.Add(
            choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap // 2
        )
        self.choices.append(choice)

    def prepare(self, equipment: WantedEquipment) -> Iterator[None]:
        while len(self.choices) < len(equipment.current):
            self._add_choice(len(self.choices))
            yield

    def show(self, equipment: WantedEquipment) -> None:
        self.equipment = equipment
        for _ in self.prepare(equipment):
            pass

        for place, choice in enumerate(self.choices):
            is_used = place < len(equipment.current)
            choice.Show(is_used)
            if is_used:
                choice.show(equipment.current[place].label)

        self.Show(bool(equipment.current))
        self.Layout()
