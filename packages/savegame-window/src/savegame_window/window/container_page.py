from collections.abc import Callable
from typing import override

import wx

from savegame_editor.containers.regions import REGION_LABELS
from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import CategoryTitle, ResourceName
from savegame_window.editing.form import Form
from savegame_window.editing.labels import SHUFFLE
from savegame_window.editing.progress import Progress
from savegame_window.window.amount_page import GAP, AmountPage
from savegame_window.window.headings import section_heading

NAME_GAP = 6
ABOUT_THE_CONTENT = (
    "The content will be randomly generated for your roster and unlocked regions."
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
        self.shuffle = wx.Button(self, label=SHUFFLE)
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
        self._add_progress(layout)

    def _add_progress(self, layout: wx.Sizer) -> None:
        gap = self.FromDIP(GAP)
        side = wx.BoxSizer(wx.VERTICAL)
        side.Add(
            section_heading(self, "Unlocked regions"), 0, wx.TOP, self.FromDIP(2 * GAP)
        )
        self.regions = tuple(
            wx.StaticText(self, label=label) for label in REGION_LABELS.values()
        )
        for name in self.regions:
            side.Add(name, 0, wx.LEFT | wx.TOP, self.FromDIP(NAME_GAP))

        body = wx.BoxSizer(wx.HORIZONTAL)
        layout.Detach(self.list)
        body.Add(self.list, 1, wx.EXPAND)
        body.Add(side, 0, wx.LEFT | wx.RIGHT, gap)
        layout.Insert(0, body, 1, wx.EXPAND)

    def show_progress(self, progress: Progress) -> None:
        for name in self.regions:
            name.Show(name.GetLabel() in progress.regions)

        self.Layout()

    @override
    def show(self, form: Form) -> None:
        self.shuffle.Enable(form.can_shuffle)
        self.note.Show(form.contents == "shuffled")
        super().show(form)
