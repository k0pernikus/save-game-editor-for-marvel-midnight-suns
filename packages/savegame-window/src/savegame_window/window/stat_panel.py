from collections.abc import Callable
from dataclasses import dataclass, replace

import wx

from savegame_editor.hero_stats.stat_rules import (
    HIGHEST_LEVEL,
    MOST_BALANCE,
    NO_BALANCE,
    STATS,
    HeroStats,
    WantedStats,
    highest_level,
    shown_value,
    with_balance,
    with_level,
    with_shown_value,
)
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.headings import section_heading

GAP = 8
FIELD_WIDTH = 90
FIELDS_IN_A_ROW = 3
DARK, LIGHT = 0, 1
SIDES = ("Dark", "Light")


@dataclass(frozen=True, slots=True)
class StatField:
    field: AmountField
    value: Callable[
        [
            HeroStats,
        ],
        int,
    ]


def _set_unless_typing(field: AmountField, value: int) -> None:
    focused = wx.Window.FindFocus()
    is_typing = bool(focused) and focused.GetParent() == field
    if not is_typing and field.amount != value:
        field.SetValue(value)


class StatPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        wanted: Callable[[], WantedStats],
        when_changed: Callable[
            [
                WantedStats,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.wanted = wanted
        self.when_changed = when_changed
        gap = self.FromDIP(GAP)
        self.grid = wx.FlexGridSizer(2 * FIELDS_IN_A_ROW, gap, gap)
        for column in range(1, 2 * FIELDS_IN_A_ROW, 2):
            self.grid.AddGrowableCol(column)

        self.level = self._add_field("Level", HIGHEST_LEVEL, self._edit_level)
        self.fields = [
            StatField(
                field=self._add_field(
                    stat.label,
                    stat.highest,
                    lambda value, stat=stat: self._change(
                        with_shown_value(
                            (
                                (self)  # well-actually: multi-line
                                .wanted()
                                .current
                            ),
                            stat,
                            value,
                        )
                    ),
                ),
                value=lambda stats, stat=stat: shown_value(stats, stat),
            )
            for stat in STATS
        ]
        self.balance_label = wx.StaticText(self, label="Balance")
        self.side = wx.Choice(self, choices=list(SIDES))
        self.side.SetSelection(DARK)
        self.side.Bind(wx.EVT_CHOICE, lambda _: self._edit_balance(self.balance.amount))
        self.balance = self._new_field("Balance", MOST_BALANCE, self._edit_balance)
        balance = wx.BoxSizer(wx.HORIZONTAL)
        balance.Add(self.side, 0, wx.RIGHT, gap)
        balance.Add(self.balance)
        middle = wx.ALIGN_CENTER_VERTICAL
        self.grid.Add(self.balance_label, 0, middle)
        self.grid.Add(balance, 0, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(section_heading(self, "Stats"), 0, wx.BOTTOM, gap)
        layout.Add(self.grid, 0, wx.EXPAND)
        self.SetSizer(layout)

    def _new_field(
        self,
        label: str,
        highest: int,
        edit: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> AmountField:
        limits = FieldLimits(label=label, highest=highest, step=1)
        field = AmountField(self, limits, lambda: edit(field.amount))
        field.SetMinSize(self.FromDIP(wx.Size(FIELD_WIDTH, -1)))
        for child in field.GetChildren():
            child.Bind(wx.EVT_KILL_FOCUS, self._leave)

        return field

    def _add_field(
        self,
        label: str,
        highest: int,
        edit: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> AmountField:
        name = wx.StaticText(self, label=label)
        field = self._new_field(label, highest, edit)
        middle = wx.ALIGN_CENTER_VERTICAL
        self.grid.Add(name, 0, middle)
        self.grid.Add(field, 0, middle)

        return field

    def _change(self, stats: HeroStats) -> None:
        wanted = self.wanted()
        if stats != wanted.current:
            self.when_changed(replace(wanted, current=stats))

    def _edit_level(self, value: int) -> None:
        wanted = self.wanted()
        self._change(with_level(wanted.recorded, wanted.current, value))

    def _edit_balance(self, value: int) -> None:
        signed = -value if self.side.GetSelection() == DARK else value
        self._change(
            with_balance(
                (
                    (self)  # well-actually: multi-line
                    .wanted()
                    .current
                ),
                signed,
            )
        )

    def _leave(self, event: wx.FocusEvent) -> None:
        event.Skip()
        wx.CallAfter(self._show_all)

    def _show_all(self) -> None:
        if self.IsShown():
            self.show(self.wanted())

    def _show_balance(self, value: int) -> None:
        _set_unless_typing(self.balance, abs(value))
        if value != 0:
            self.side.SetSelection(LIGHT if value > 0 else DARK)

    def show(self, wanted: WantedStats) -> None:
        stats = wanted.current
        self.level.highest = highest_level(wanted.recorded)
        self.level.SetRange(0, self.level.highest)
        _set_unless_typing(self.level, stats.level)
        for entry in self.fields:
            _set_unless_typing(entry.field, entry.value(stats))

        balance = stats.balance
        has_balance = balance is not NO_BALANCE
        for control in (self.balance_label, self.side, self.balance):
            control.Show(has_balance)

        if balance is not NO_BALANCE:
            self._show_balance(balance.value)

        self.Layout()
