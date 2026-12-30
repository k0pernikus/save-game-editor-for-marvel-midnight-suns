from collections.abc import Callable
from dataclasses import dataclass

import wx


def _select_on_focus(child: wx.Window) -> None:
    match child:
        case wx.TextCtrl():
            child.Bind(wx.EVT_SET_FOCUS, lambda event: _select_all(event, child))


def _select_all(event: wx.FocusEvent, text: wx.TextCtrl) -> None:
    event.Skip()
    wx.CallAfter(text.SelectAll)


@dataclass(frozen=True, slots=True)
class FieldLimits:
    label: str
    highest: int
    step: int


class AmountField(wx.SpinCtrlDouble):
    def __init__(
        self, parent: wx.Window, limits: FieldLimits, when_changed: Callable[[], None]
    ) -> None:
        super().__init__(
            parent,
            min=0,
            max=limits.highest,
            inc=limits.step,
            name=limits.label,
        )
        self.highest = limits.highest
        self.SetDigits(0)
        self.Bind(wx.EVT_SPINCTRLDOUBLE, lambda _: when_changed())
        self.Bind(wx.EVT_TEXT, lambda _: when_changed())
        for child in self.GetChildren():
            _select_on_focus(child)

    @property
    def amount(self) -> int:
        text = self.GetTextValue()
        digits = text.replace(" ", "")
        if digits.isascii() and digits.isdigit():
            return min(int(digits), self.highest)

        return int(self.GetValue())
