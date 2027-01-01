from collections.abc import Callable

import wx

from savegame_editor.combat_items.equipment import WantedEquipment, with_equipped

GAP = 8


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
        self.choices: list[wx.Choice] = []
        side = wx.VERTICAL if is_upright else wx.HORIZONTAL
        self.section = wx.StaticBoxSizer(side, self, "Equipped items")
        self.SetSizer(self.section)

    def _pick(self, place: int) -> None:
        picked = self.equipment.offered[self.choices[place].GetSelection()]
        self.when_changed(with_equipped(self.equipment, place, picked.resource.asset))

    def _add_choice(self, place: int) -> None:
        choice = wx.Choice(self.section.GetStaticBox())
        choice.SetName(f"Equipped item {place + 1}")
        choice.Bind(wx.EVT_CHOICE, lambda _: self._pick(place))
        gap = self.FromDIP(GAP)
        self.section.Add(
            choice, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap // 2
        )
        self.choices.append(choice)

    def show(self, equipment: WantedEquipment) -> None:
        self.equipment = equipment
        for place in range(len(self.choices), len(equipment.current)):
            self._add_choice(place)

        labels = [item.resource.label for item in equipment.offered]
        assets = [item.resource.asset for item in equipment.offered]
        for place, choice in enumerate(self.choices):
            is_used = place < len(equipment.current)
            choice.Show(is_used)
            if choice.GetStrings() != labels:
                choice.Set(labels)

            if is_used:
                choice.SetSelection(assets.index(equipment.current[place].asset))

        self.Show(bool(equipment.current))
        self.Layout()
