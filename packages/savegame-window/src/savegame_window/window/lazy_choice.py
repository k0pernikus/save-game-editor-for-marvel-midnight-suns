import sys
from collections.abc import Callable
from dataclasses import dataclass

import wx

FILLS_SLOWLY = sys.platform == "win32"


@dataclass(frozen=True, slots=True)
class Offer:
    labels: list[str]
    selected: int


class LazyChoice(wx.ComboBox):
    def __init__(
        self,
        parent: wx.Window,
        offer: Callable[[], Offer],
        when_picked: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=wx.CB_READONLY)
        self.offer = offer
        self.when_picked = when_picked
        self.is_filled = False
        self.Bind(wx.EVT_COMBOBOX, self._pick)
        self.Bind(wx.EVT_COMBOBOX_DROPDOWN, self._fill_when_used)
        self.Bind(wx.EVT_SET_FOCUS, self._fill_when_used)
        self.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)

    def _pick(self, event: wx.CommandEvent) -> None:
        self.when_picked(event.GetSelection())

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        handler = parent.GetEventHandler()
        handler.ProcessEvent(event)

    def fill(self) -> None:
        offer = self.offer()
        self.Freeze()
        self.Set(offer.labels)
        self.SetSelection(offer.selected)
        self.Thaw()
        self.is_filled = True

    def _fill_when_used(self, event: wx.Event) -> None:
        event.Skip()
        if not self.is_filled:
            self.fill()

    def show(self, title: str) -> None:
        if self.is_filled or self.GetStringSelection() != title:
            self.Set(
                [
                    title,
                ]
            )
            self.SetSelection(0)

        self.is_filled = False
        if not FILLS_SLOWLY or self.HasFocus():
            self.fill()
