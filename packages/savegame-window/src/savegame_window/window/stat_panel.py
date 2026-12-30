from collections.abc import Callable
from dataclasses import dataclass, replace

import wx

from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    CombatBonus,
    read_combat_bonuses,
)
from savegame_editor.hero_stats.stat_rules import (
    CLOSEST_FRIENDSHIP,
    HIGHEST_LEVEL,
    MOST_BALANCE,
    NO_BALANCE,
    NO_FRIENDSHIP,
    STATS,
    Friendship,
    HeroStats,
    WantedStats,
    highest_level,
    points_needed,
    shown_value,
    with_balance,
    with_friendship,
    with_level,
    with_shown_value,
)
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.headings import section_heading

GAP = 8
ABOUT_THE_BONUS = "Works in the next mission of this hero and is then used up."
FIELD_WIDTH = 90
FIELDS_IN_A_ROW = 3
DARK, LIGHT = 0, 1
SIDES = ("Dark", "Light")
MOST_POINTS = 99
ABOUT_THE_LEVEL = (
    "A level set here may come without the rewards of the game. "
    "Fill up the points instead to level up in the game."
)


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


def _bonus_choices(wanted: WantedStats) -> list[CombatBonus]:
    choices = [
        WITHOUT_BONUS,
        *read_combat_bonuses(),
    ]
    if wanted.recorded.combat_bonus not in choices:
        choices.append(wanted.recorded.combat_bonus)

    return choices


def _bonus_label(bonus: CombatBonus) -> str:
    if not bonus.effect:
        return bonus.title

    return f"{bonus.title}: {bonus.effect}"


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
        self.friend_label = wx.StaticText(self, label="Friendship")
        self.friend_level = self._new_field(
            "Friendship", CLOSEST_FRIENDSHIP, self._edit_friend_level
        )
        self.friend_level.SetToolTip(ABOUT_THE_LEVEL)
        self.points_label = wx.StaticText(self, label="Points")
        self.points = self._new_field("Points", MOST_POINTS, self._edit_points)
        self.points_needed = wx.StaticText(self)
        middle = wx.ALIGN_CENTER_VERTICAL
        points = wx.BoxSizer(wx.HORIZONTAL)
        points.Add(self.points)
        points.Add(self.points_needed, 0, middle | wx.LEFT, gap)
        name = wx.BoxSizer(wx.HORIZONTAL)
        name.Add(self.balance_label)
        name.Add(self.friend_label)
        value = wx.BoxSizer(wx.HORIZONTAL)
        value.Add(self.side, 0, wx.RIGHT, gap)
        value.Add(self.balance)
        value.Add(self.friend_level)
        self.grid.Add(name, 0, middle)
        self.grid.Add(value, 0, middle)
        self.grid.Add(self.points_label, 0, middle)
        self.grid.Add(points, 0, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(section_heading(self, "Stats"), 0, wx.BOTTOM, gap)
        layout.Add(self.grid, 0, wx.EXPAND)
        bonus_label = wx.StaticText(self, label="Combat bonus")
        self.bonus = wx.Choice(self)
        self.bonus.SetToolTip(ABOUT_THE_BONUS)
        self.bonus.Bind(wx.EVT_CHOICE, self._edit_bonus)
        self.bonus.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        bonus = wx.BoxSizer(wx.HORIZONTAL)
        bonus.Add(bonus_label, 0, middle | wx.RIGHT, gap)
        bonus.Add(self.bonus, 1)
        layout.Add(bonus, 0, wx.EXPAND | wx.TOP, gap)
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

    def _edit_friend_level(self, value: int) -> None:
        wanted = self.wanted()
        friendship = wanted.current.friendship
        if friendship is not NO_FRIENDSHIP:
            self._change(
                with_friendship(
                    wanted.recorded,
                    wanted.current,
                    level=value,
                    points=friendship.points,
                )
            )

    def _edit_points(self, value: int) -> None:
        wanted = self.wanted()
        friendship = wanted.current.friendship
        if friendship is not NO_FRIENDSHIP:
            self._change(
                with_friendship(
                    wanted.recorded,
                    wanted.current,
                    level=friendship.level,
                    points=value,
                )
            )

    def _edit_bonus(self, event: wx.CommandEvent) -> None:
        stats = (
            (self)  # well-actually: multi-line
            .wanted()
            .current
        )
        picked = _bonus_choices(self.wanted())[event.GetSelection()]
        self._change(replace(stats, combat_bonus=picked))

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        (
            (parent)  # well-actually: multi-line
            .GetEventHandler()
            .ProcessEvent(event)
        )

    def _show_bonus(self, wanted: WantedStats) -> None:
        choices = _bonus_choices(wanted)
        labels = [_bonus_label(bonus) for bonus in choices]
        if self.bonus.GetItems() != labels:
            self.bonus.Set(labels)

        self.bonus.SetSelection(choices.index(wanted.current.combat_bonus))

    def _leave(self, event: wx.FocusEvent) -> None:
        event.Skip()
        wx.CallAfter(self._show_all)

    def _show_all(self) -> None:
        if self.IsShown():
            self.show(self.wanted())

    def _show_friendship(self, friendship: Friendship) -> None:
        _set_unless_typing(self.friend_level, friendship.level)
        _set_unless_typing(self.points, friendship.points)
        self.points_needed.SetLabel(f"of {points_needed(friendship.level)}")

    def _show_balance(self, value: int) -> None:
        if value != 0:
            self.side.SetSelection(LIGHT if value > 0 else DARK)

        _set_unless_typing(self.balance, abs(value))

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

        friendship = stats.friendship
        has_friendship = friendship is not NO_FRIENDSHIP
        for control in (
            self.friend_label,
            self.friend_level,
            self.points_label,
            self.points,
            self.points_needed,
        ):
            control.Show(has_friendship)

        if friendship is not NO_FRIENDSHIP:
            self._show_friendship(friendship)

        self._show_bonus(wanted)

        self.Layout()
