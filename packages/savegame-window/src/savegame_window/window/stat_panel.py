from collections.abc import Callable
from dataclasses import dataclass, replace

import wx

from savegame_editor.hero_stats.combat_bonuses import (
    CombatBonus,
)
from savegame_editor.hero_stats.stat_rules import (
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
    with_friendship_points,
    with_level,
    with_shown_value,
)
from savegame_window.editing.balance_text import balance_text
from savegame_window.editing.bonus_menu import BonusOption, bonus_label, bonus_menu
from savegame_window.editing.labels import STATS as STATS_LABEL
from savegame_window.window.amount_field import AmountField, FieldLimits
from savegame_window.window.capped_sizer import CappedSizer
from savegame_window.window.drawing import set_text
from savegame_window.window.menu_button import MenuButton, menu_text

GAP = 8
ABOUT_THE_BONUS = "Works in the next mission of this hero and is then used up."
FIELD_WIDTH = 90
FIELDS_IN_A_ROW = 3
SLIDER_WIDTH = 220
WIDEST_BONUS = 480
NARROWEST_BONUS = 120
BALANCE_PAGE = 20
MOST_POINTS = 99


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


def _level_text(friendship: Friendship) -> str:
    if friendship.prestige == 0:
        return f"Level {friendship.level}"

    return f"Level {friendship.level}, prestige level {friendship.prestige}"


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
        section = wx.StaticBoxSizer(wx.VERTICAL, self, STATS_LABEL)
        self.box = section.GetStaticBox()
        self.box.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.grid = wx.FlexGridSizer(2 * FIELDS_IN_A_ROW, gap, gap)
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
        self.below = wx.FlexGridSizer(2, gap, gap)
        self.below.AddGrowableCol(1)
        self._add_balance()
        self._add_friendship()
        self._add_bonus()
        section.Add(self.grid, 0, wx.ALL, gap)
        section.Add(self.below, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.SetSizer(section)

    def _add_balance(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        self.balance_label = wx.StaticText(self.box, label="Balance")
        self.dark = wx.StaticText(self.box, label="Dark")
        self.balance = wx.Slider(
            self.box,
            minValue=-MOST_BALANCE,
            maxValue=MOST_BALANCE,
            size=self.FromDIP(wx.Size(SLIDER_WIDTH, -1)),
            style=wx.SL_HORIZONTAL | wx.SL_AUTOTICKS,
        )
        self.balance.SetName("Balance")
        self.balance.SetTickFreq(MOST_BALANCE)
        self.balance.SetPageSize(BALANCE_PAGE)
        self.balance.Bind(wx.EVT_SLIDER, self._edit_balance)
        self.balance.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.light = wx.StaticText(self.box, label="Light")
        self.balance_value = wx.StaticText(self.box)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self.dark, 0, middle)
        row.Add(self.balance, 0, middle)
        row.Add(self.light, 0, middle | wx.RIGHT, 2 * gap)
        row.Add(self.balance_value, 0, middle)
        self.below.Add(self.balance_label, 0, middle)
        self.below.Add(row, 0, middle)

    def _add_friendship(self) -> None:
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        self.friend_label = wx.StaticText(self.box, label="Friendship")
        self.friend_level = wx.StaticText(self.box)
        self.points = self._new_field("Points", MOST_POINTS, self._edit_points)
        self.points_needed = wx.StaticText(self.box)
        row = wx.BoxSizer(wx.HORIZONTAL)
        row.Add(self.friend_level, 0, middle | wx.RIGHT, 2 * gap)
        row.Add(self.points)
        row.Add(self.points_needed, 0, middle | wx.LEFT, gap)
        self.below.Add(self.friend_label, 0, middle)
        self.below.Add(row, 0, middle)

    def _add_bonus(self) -> None:
        label = wx.StaticText(self.box, label="Combat bonus")
        self.bonus = MenuButton(self.box, self._bonus_menu)
        self.bonus.SetName("Combat bonus")
        self.bonus.SetMinSize(self.FromDIP(wx.Size(NARROWEST_BONUS, -1)))
        self.bonus.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.bonus.SetToolTip(ABOUT_THE_BONUS)
        self.below.Add(label, 0, wx.ALIGN_CENTER_VERTICAL)
        bonus = CappedSizer(self.bonus, self.FromDIP(WIDEST_BONUS))
        self.below.Add(bonus, 0, wx.EXPAND)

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
        field = AmountField(self.box, limits, lambda: edit(field.amount))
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
        name = wx.StaticText(self.box, label=label)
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

    def _edit_balance(self, event: wx.CommandEvent) -> None:
        self._change(
            with_balance(
                (
                    (self)  # well-actually: multi-line
                    .wanted()
                    .current
                ),
                event.GetInt(),
            )
        )

    def _edit_points(self, value: int) -> None:
        wanted = self.wanted()
        self._change(with_friendship_points(wanted.recorded, wanted.current, value))

    def _add_bonus_item(self, menu: wx.Menu, option: BonusOption) -> None:
        wanted = self.wanted()
        item = menu.AppendCheckItem(wx.ID_ANY, menu_text(option.label))
        item.Check(option.bonus == wanted.current.combat_bonus)
        menu.Bind(wx.EVT_MENU, lambda _: self._pick_bonus(option.bonus), item)

    def _bonus_menu(self) -> wx.Menu:
        menu = wx.Menu()
        wanted = self.wanted()
        for group in bonus_menu(wanted.recorded.combat_bonus):
            target = wx.Menu() if group.has_choices else menu
            for option in group.options:
                self._add_bonus_item(target, option)

            if group.has_choices:
                menu.AppendSubMenu(target, menu_text(group.label))

        return menu

    def _pick_bonus(self, picked: CombatBonus) -> None:
        wanted = self.wanted()
        wx.CallAfter(self._change, replace(wanted.current, combat_bonus=picked))

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        (
            (parent)  # well-actually: multi-line
            .GetEventHandler()
            .ProcessEvent(event)
        )

    def _leave(self, event: wx.FocusEvent) -> None:
        event.Skip()
        wx.CallAfter(self._show_all)

    def _show_all(self) -> None:
        if self.IsShown():
            self.show(self.wanted())

    def _show_friendship(self, friendship: Friendship) -> None:
        set_text(self.friend_level, _level_text(friendship))
        _set_unless_typing(self.points, friendship.points)
        set_text(self.points_needed, f"of {points_needed(friendship.level)} points")

    def _show_balance(self, value: int) -> None:
        self.balance.SetValue(value)
        set_text(self.balance_value, balance_text(value))

    def start(self) -> None:
        self.level.SetFocus()

    def show(self, wanted: WantedStats) -> None:
        stats = wanted.current
        self.level.highest = highest_level(wanted.recorded)
        self.level.SetRange(0, self.level.highest)
        _set_unless_typing(self.level, stats.level)
        for entry in self.fields:
            _set_unless_typing(entry.field, entry.value(stats))

        balance = stats.balance
        has_balance = balance is not NO_BALANCE
        for control in (
            self.balance_label,
            self.dark,
            self.balance,
            self.light,
            self.balance_value,
        ):
            control.Show(has_balance)

        if balance is not NO_BALANCE:
            self._show_balance(balance.value)

        friendship = stats.friendship
        has_friendship = friendship is not NO_FRIENDSHIP
        for control in (
            self.friend_label,
            self.friend_level,
            self.points,
            self.points_needed,
        ):
            control.Show(has_friendship)

        if friendship is not NO_FRIENDSHIP:
            self._show_friendship(friendship)

        self.bonus.show(bonus_label(stats.combat_bonus))
        self.Layout()
