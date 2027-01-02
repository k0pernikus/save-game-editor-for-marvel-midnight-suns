from collections.abc import Callable, Iterator
from typing import override

import wx

from savegame_editor.combat_items.equipment import WantedEquipment
from savegame_editor.resources.catalogue import COMBAT_ITEMS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_window.editing.form import Form
from savegame_window.window.amount_page import GAP, AmountPage
from savegame_window.window.equipment_panel import EquipmentPanel


class CombatItemPage(AmountPage):
    def __init__(
        self,
        parent: wx.Window,
        when_edited: Callable[
            [
                ResourceName,
                int,
            ],
            None,
        ],
        when_enabled: Callable[
            [
                CategoryTitle,
            ],
            None,
        ],
        when_equipped: Callable[
            [
                WantedEquipment,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, COMBAT_ITEMS.title, when_edited, when_enabled)
        self.equipment = EquipmentPanel(self, when_equipped, is_upright=False)
        self.equipment.MoveBeforeInTabOrder(self.list)
        layout = self.GetSizer()
        layout.Insert(
            0, self.equipment, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, self.FromDIP(GAP)
        )

    @override
    def prepare(self, form: Form) -> Iterator[None]:
        yield from self.equipment.prepare(form.equipment)
        yield from super().prepare(form)

    @override
    def show(self, form: Form) -> None:
        self.equipment.show(form.equipment)
        super().show(form)
