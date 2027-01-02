from collections.abc import Callable
from dataclasses import dataclass
from random import SystemRandom

import wx

from savegame_window.editing.form import Form
from savegame_window.editing.labels import ALSO_REWARDS, DO_ALL
from savegame_window.editing.quick_actions import (
    ACTION_GROUPS,
    Options,
    QuickAction,
    has_locked_rewards,
    what_is_left,
    with_actions,
)
from savegame_window.window.headings import section_heading
from savegame_window.window.text_button import TextButton

GAP = 8
ROW_GAP = 3
SCROLL_STEP = 16
COLUMNS = 3
NOTHING_LEFT = "nothing left to do"


@dataclass(frozen=True, slots=True)
class ActionRow:
    action: QuickAction
    box: wx.CheckBox
    about: wx.StaticText
    button: wx.Button


class QuickPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                Form,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.form = Form(rows=())
        self.do_all = TextButton(self, label=DO_ALL)
        self.do_all.Bind(wx.EVT_BUTTON, lambda _: self._do_all())
        self.rewards = wx.CheckBox(self, label=ALSO_REWARDS)
        self.rewards.Bind(wx.EVT_CHECKBOX, lambda _: self._show_what_is_left())
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        gap = self.FromDIP(GAP)
        self.grid = wx.FlexGridSizer(COLUMNS, self.FromDIP(ROW_GAP), 3 * gap)
        self.grid.AddGrowableCol(1)
        self.rows = [
            row
            for group in ACTION_GROUPS
            for row in self._add_group(group.title, group.actions)
        ]
        self.list.SetSizer(self.grid)
        self.buttons = [
            self.do_all,
        ]
        font = self.do_all.GetFont()
        self.do_all.SetFont(font.Bold())
        middle = wx.ALIGN_CENTER_VERTICAL
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.do_all, 0, middle | wx.RIGHT, 2 * gap)
        top.Add(self.rewards, 0, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(top, 0, wx.ALL, gap)
        layout.Add(self.list, 1, wx.EXPAND | wx.LEFT, gap)
        self.SetSizer(layout)

    def _add_group(
        self, title: str, actions: tuple[QuickAction, ...]
    ) -> list[ActionRow]:
        heading = section_heading(self.list, title)
        self.grid.Add(heading, 0, wx.TOP, self.FromDIP(GAP))
        for _ in range(COLUMNS - 1):
            self.grid.AddSpacer(0)

        return [self._add_row(action) for action in actions]

    def _add_row(self, action: QuickAction) -> ActionRow:
        middle = wx.ALIGN_CENTER_VERTICAL
        row = ActionRow(
            action=action,
            box=wx.CheckBox(self.list, label=action.title),
            about=wx.StaticText(self.list),
            button=TextButton(self.list, label=action.verb),
        )
        row.box.SetValue(action.is_ticked_at_first)
        row.box.Bind(wx.EVT_CHECKBOX, lambda _: self._enable_do_all())
        row.button.SetToolTip(action.title)
        row.button.Bind(wx.EVT_BUTTON, lambda _: self._do(action))
        self.grid.Add(row.box, 0, middle | wx.LEFT, self.FromDIP(GAP))
        self.grid.Add(row.about, 0, middle)
        self.grid.Add(row.button, 0, middle | wx.RIGHT, self.FromDIP(GAP))

        return row

    def _options(self) -> Options:
        return Options(random=SystemRandom(), includes_rewards=self.rewards.GetValue())

    def _do(self, action: QuickAction) -> None:
        self.when_changed(action.apply(self.form, self._options()))

    def _do_all(self) -> None:
        ticked = [row.action for row in self.rows if row.box.GetValue()]
        self.when_changed(with_actions(self.form, ticked, self._options()))

    def _enable_do_all(self) -> None:
        self.do_all.Enable(
            any(row.box.GetValue() and row.button.IsThisEnabled() for row in self.rows)
        )

    def _show_what_is_left(self) -> None:
        for row in self.rows:
            left = what_is_left(
                row.action, self.form, includes_rewards=self.rewards.GetValue()
            )
            row.about.SetLabel(left or NOTHING_LEFT)
            row.button.Enable(bool(left))

        self.rewards.Enable(has_locked_rewards(self.form))
        self._enable_do_all()
        self.list.FitInside()
        self.Layout()

    def start(self) -> None:
        usable = [
            button
            for button in (self.do_all, *[row.button for row in self.rows])
            if button.IsEnabled()
        ]
        for button in (*usable[:1], self.rewards)[:1]:
            button.SetFocus()

    def show(self, form: Form) -> None:
        self.form = form
        self._show_what_is_left()
