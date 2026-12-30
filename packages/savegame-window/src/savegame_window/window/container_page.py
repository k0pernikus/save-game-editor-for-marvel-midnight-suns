from collections.abc import Callable
from typing import override

import wx

from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_window.editing.form import Form
from savegame_window.window.amount_page import GAP, AmountPage


class ContainerPage(AmountPage):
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
        when_shuffled: Callable[[], None],
    ) -> None:
        super().__init__(parent, CONTAINERS.title, when_edited, when_enabled)
        self.shuffle = wx.Button(self, label="Shuffle contents")
        self.shuffle.Bind(wx.EVT_BUTTON, lambda _: when_shuffled())
        self.note = wx.StaticText(self, label="You get new contents when you save.")
        self.roster: tuple[str, ...] = ()
        self.heroes = wx.StaticText(self)
        gap = self.FromDIP(GAP)
        footer = wx.BoxSizer(wx.HORIZONTAL)
        footer.Add(self.shuffle, 0, wx.ALIGN_CENTER_VERTICAL)
        footer.Add(self.note, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, gap)
        layout = self.GetSizer()
        layout.Add(self.heroes, 0, wx.LEFT | wx.RIGHT | wx.TOP, gap)
        layout.Add(footer, 0, wx.ALL, gap)
        self.Bind(wx.EVT_SIZE, self._fit_heroes)

    def show_roster(self, roster: tuple[str, ...]) -> None:
        self.roster = roster
        self._wrap_heroes()

    def _fit_heroes(self, event: wx.SizeEvent) -> None:
        self._wrap_heroes()
        event.Skip()

    def _wrap_heroes(self) -> None:
        size = self.GetClientSize()
        names = ", ".join(self.roster)
        self.heroes.SetLabelText(f"Heroes in your roster: {names}")
        self.heroes.Wrap(size.width - 2 * self.FromDIP(GAP))
        self.Layout()

    @override
    def show(self, form: Form) -> None:
        self.shuffle.Enable(form.can_shuffle)
        self.note.Show(form.contents == "shuffled")
        super().show(form)
