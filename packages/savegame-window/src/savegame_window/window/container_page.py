from collections.abc import Callable
from typing import override

import wx

from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_window.editing.form import Form
from savegame_window.window.amount_page import GAP, AmountPage
from savegame_window.window.headings import section_heading

ABOUT_THE_CONTENT = (
    "The content will be randomly generated for the heroes in your roster "
    "and the regions you have unlocked."
)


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
        gap = self.FromDIP(GAP)
        footer = wx.BoxSizer(wx.HORIZONTAL)
        footer.Add(self.shuffle, 0, wx.ALIGN_CENTER_VERTICAL)
        footer.Add(self.note, 0, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, gap)
        layout = self.GetSizer()
        layout.Add(
            wx.StaticText(self, label=ABOUT_THE_CONTENT), 0, wx.LEFT | wx.RIGHT, gap
        )
        layout.Add(footer, 0, wx.ALL, gap)
        self._add_roster(layout)

    def _add_roster(self, layout: wx.Sizer) -> None:
        gap = self.FromDIP(GAP)
        self.heroes = {
            hero: wx.StaticText(self, label=hero) for hero in HERO_LABELS.values()
        }
        side = wx.BoxSizer(wx.VERTICAL)
        side.Add(section_heading(self, "Heroes in your roster"), 0, wx.TOP, gap)
        for name in self.heroes.values():
            side.Add(name, 0, wx.LEFT | wx.TOP, gap)

        body = wx.BoxSizer(wx.HORIZONTAL)
        layout.Detach(self.list)
        body.Add(self.list, 1, wx.EXPAND)
        body.Add(side, 0, wx.ALL, gap)
        layout.Insert(0, body, 1, wx.EXPAND)

    def show_roster(self, roster: tuple[str, ...]) -> None:
        for hero, name in self.heroes.items():
            name.Show(hero in roster)

        self.Layout()

    @override
    def show(self, form: Form) -> None:
        self.shuffle.Enable(form.can_shuffle)
        self.note.Show(form.contents == "shuffled")
        super().show(form)
