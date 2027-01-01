from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.battle.battle_values import (
    FULL_HEALTH,
    MOST_BLOCK,
    MOST_HEROISM,
    Fighter,
    WantedValues,
    with_block,
    with_health,
    with_heroism,
)
from savegame_editor.containers.kits import ObjectId
from savegame_window.editing.labels import HEROISM
from savegame_window.window.amount_field import AmountField, FieldLimits

GAP = 8
FIELD_WIDTH = 70
BLOCK_STEP = 10


@dataclass(frozen=True, slots=True)
class FighterFields:
    health: AmountField
    block: AmountField


class FightPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedValues,
                str,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.values = WantedValues()
        self.fields: dict[ObjectId, FighterFields] = {}
        section = wx.StaticBoxSizer(wx.HORIZONTAL, self, "Heroes")
        self.box = section.GetStaticBox()
        self.label = wx.StaticText(self.box, label=HEROISM)
        self.heroism = self._field("Heroism", MOST_HEROISM, 1, self._edit_heroism)
        self.grid = wx.FlexGridSizer(5, self.FromDIP(GAP) // 2, self.FromDIP(GAP))
        gap = self.FromDIP(GAP)
        section.Add(self.label, 0, wx.ALL, gap)
        section.Add(self.heroism, 0, wx.TOP | wx.BOTTOM | wx.RIGHT, gap // 2)
        section.Add(self.grid, 1, wx.LEFT | wx.BOTTOM, 2 * gap)
        self.SetSizer(section)

    def _field(
        self, name: str, highest: int, step: int, edit: Callable[[], None]
    ) -> AmountField:
        field = AmountField(
            self.box, FieldLimits(label=name, highest=highest, step=step), edit
        )
        field.SetMinSize(self.FromDIP(wx.Size(FIELD_WIDTH, -1)))

        return field

    def _fighter(self, number: ObjectId) -> Fighter:
        return next(
            fighter
            for fighter in self.values.current.fighters
            if fighter.object_id == number
        )

    def _edit_heroism(self) -> None:
        if self.heroism.amount != self.values.current.heroism:
            self.when_changed(
                with_heroism(self.values, self.heroism.amount), "battle heroism"
            )

    def _edit_health(self, number: ObjectId) -> None:
        fighter, field = self._fighter(number), self.fields[number].health
        if field.amount not in {
            0,
            fighter.percent,
        }:
            self.when_changed(
                with_health(self.values, fighter, field.amount),
                f"battle health {number}",
            )

    def _edit_block(self, number: ObjectId) -> None:
        fighter, field = self._fighter(number), self.fields[number].block
        if field.amount != fighter.block:
            self.when_changed(
                with_block(self.values, fighter, field.amount),
                f"battle block {number}",
            )

    def _add_row(self, fighter: Fighter) -> None:
        number = fighter.object_id
        fields = FighterFields(
            health=self._field(
                f"{fighter.name}, Health in percent",
                FULL_HEALTH,
                1,
                lambda: self._edit_health(number),
            ),
            block=self._field(
                f"{fighter.name}, Block",
                MOST_BLOCK,
                BLOCK_STEP,
                lambda: self._edit_block(number),
            ),
        )
        middle = wx.ALIGN_CENTER_VERTICAL
        self.grid.Add(wx.StaticText(self.box, label=fighter.name), 0, middle)
        self.grid.Add(wx.StaticText(self.box, label="Health %"), 0, middle)
        self.grid.Add(fields.health, 0, middle)
        self.grid.Add(wx.StaticText(self.box, label="Block"), 0, middle)
        self.grid.Add(fields.block, 0, middle)
        self.fields[number] = fields

    def _build(self, fighters: tuple[Fighter, ...]) -> None:
        self.grid.Clear(delete_windows=True)
        self.fields = {}
        for fighter in fighters:
            self._add_row(fighter)

    def show(self, values: WantedValues) -> None:
        known = list(self.fields)
        fighters = values.current.fighters
        if [fighter.object_id for fighter in fighters] != known:
            self._build(fighters)

        self.values = values
        if self.heroism.amount != values.current.heroism:
            self.heroism.SetValue(values.current.heroism)

        for fighter in fighters:
            fields = self.fields[fighter.object_id]
            if fields.health.amount != fighter.percent:
                fields.health.SetValue(fighter.percent)

            if fields.block.amount != fighter.block:
                fields.block.SetValue(fighter.block)

            for field in (fields.health, fields.block):
                field.Enable(not fighter.is_knocked_out)
