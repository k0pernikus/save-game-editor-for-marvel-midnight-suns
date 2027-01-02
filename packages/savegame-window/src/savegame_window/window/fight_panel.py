from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass

import wx

from savegame_editor.battle.battle_values import (
    FULL_HEALTH,
    MOST_BLOCK,
    MOST_OF,
    Count,
    Fighter,
    WantedValues,
    with_block,
    with_count,
    with_health,
)
from savegame_window.editing.labels import HEROISM
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.drawing import set_text

GAP = 8
FIELD_WIDTH = 70
BLOCK_STEP = 10
LABELS: Mapping[Count, str] = {
    "Heroism": HEROISM,
    "Card plays": "Card plays",
    "Moves": "Moves",
    "Redraws": "Redraws",
}


@dataclass(frozen=True, slots=True)
class FighterRow:
    name: wx.StaticText
    health_label: wx.StaticText
    health: AmountField
    block_label: wx.StaticText
    block: AmountField

    @property
    def controls(self) -> tuple[wx.Window, ...]:
        return (self.name, self.health_label, self.health, self.block_label, self.block)


@dataclass(frozen=True, slots=True)
class CountField:
    label: wx.StaticText
    field: AmountField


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
        self.rows: list[FighterRow] = []
        section = wx.StaticBoxSizer(wx.HORIZONTAL, self, "Heroes")
        self.box = section.GetStaticBox()
        self.counts = {count: self._add_count(count) for count in LABELS}
        self.grid = wx.FlexGridSizer(5, self.FromDIP(GAP) // 2, self.FromDIP(GAP))
        gap = self.FromDIP(GAP)
        numbers = wx.FlexGridSizer(4, gap // 2, gap)
        for entry in self.counts.values():
            numbers.Add(entry.label, 0, wx.ALIGN_CENTER_VERTICAL)
            numbers.Add(entry.field, 0, wx.ALIGN_CENTER_VERTICAL)

        section.Add(numbers, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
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

    def _add_count(self, count: Count) -> CountField:
        return CountField(
            label=wx.StaticText(self.box, label=LABELS[count]),
            field=self._field(count, MOST_OF[count], 1, lambda: self._edit(count)),
        )

    def _edit(self, count: Count) -> None:
        amount = self.counts[count].field.amount
        if amount != self.values.current.counts[count]:
            self.when_changed(with_count(self.values, count, amount), f"battle {count}")

    def _edit_health(self, place: int) -> None:
        fighter, field = self.values.current.fighters[place], self.rows[place].health
        if field.amount not in {
            0,
            fighter.percent,
        }:
            self.when_changed(
                with_health(self.values, fighter, field.amount),
                f"battle health {fighter.object_id}",
            )

    def _edit_block(self, place: int) -> None:
        fighter, field = self.values.current.fighters[place], self.rows[place].block
        if field.amount != fighter.block:
            self.when_changed(
                with_block(self.values, fighter, field.amount),
                f"battle block {fighter.object_id}",
            )

    def _add_row(self, place: int) -> None:
        row = FighterRow(
            name=wx.StaticText(self.box),
            health_label=wx.StaticText(self.box, label="Health %"),
            health=self._field(
                "Health in percent", FULL_HEALTH, 1, lambda: self._edit_health(place)
            ),
            block_label=wx.StaticText(self.box, label="Block"),
            block=self._field(
                "Block", MOST_BLOCK, BLOCK_STEP, lambda: self._edit_block(place)
            ),
        )
        for control in row.controls:
            self.grid.Add(control, 0, wx.ALIGN_CENTER_VERTICAL)

        self.rows.append(row)

    def prepare(self, values: WantedValues) -> Iterator[None]:
        while len(self.rows) < len(values.current.fighters):
            self._add_row(len(self.rows))
            yield

    def _show_rows(self, fighters: tuple[Fighter, ...]) -> None:
        for place, row in enumerate(self.rows):
            for control in row.controls:
                control.Show(place < len(fighters))

        for row, fighter in zip(self.rows, fighters, strict=False):
            set_text(row.name, fighter.name)
            row.health.SetName(f"{fighter.name}, Health in percent")
            row.block.SetName(f"{fighter.name}, Block")

    def show(self, values: WantedValues) -> None:
        fighters = values.current.fighters
        self.values = values
        for _ in self.prepare(values):
            pass

        self._show_rows(fighters)
        for count, amount in values.current.counts.items():
            if self.counts[count].field.amount != amount:
                self.counts[count].field.SetValue(amount)

        for row, fighter in zip(self.rows, fighters, strict=False):
            if row.health.amount != fighter.percent:
                row.health.SetValue(fighter.percent)

            if row.block.amount != fighter.block:
                row.block.SetValue(fighter.block)

            for field in (row.health, row.block):
                field.Enable(not fighter.is_knocked_out)
