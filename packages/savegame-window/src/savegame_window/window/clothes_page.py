from collections.abc import Callable

import wx

from savegame_editor.wardrobe.clothes import Piece
from savegame_editor.wardrobe.wanted_wardrobe import (
    Group,
    WantedWardrobe,
    pieces_to_unlock,
    with_pieces,
    with_unlocked,
    without_pieces,
)
from savegame_window.editing.clothes_rows import clothes_groups
from savegame_window.editing.form import Form
from savegame_window.editing.labels import UNLOCK
from savegame_window.window.clothes_tree import ClothesTree

GAP = 8
GROUPS: dict[str, Group] = {
    "Everything except challenges and quests": "No challenges",
    "Everything": "Everything",
    "Only items you can find": "Findable",
    "Only items you can earn": "Earned",
    "Only colors": "Colors",
}
ABOUT_THE_GROUPS: dict[Group, str] = {
    "No challenges": "Challenge and quest rewards stay locked.",
    "Everything": "This includes challenge and quest rewards.",
    "Findable": "Items from caches and chests.",
    "Earned": "Items from challenges, research, friendship and the story.",
    "Colors": "Colors only, no suits.",
}


class ClothesPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedWardrobe,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.wanted = WantedWardrobe()
        self.tree = ClothesTree(self, self._tick)
        self.group = wx.Choice(self, choices=list(GROUPS))
        self.group.SetName("Unlock")
        self.group.SetSelection(0)
        self.group.Bind(wx.EVT_CHOICE, lambda _: self._show_what_is_left())
        self.unlock = wx.Button(self, label=UNLOCK)
        self.unlock.Bind(wx.EVT_BUTTON, lambda _: self._unlock())
        self.about = wx.StaticText(self)
        gap = self.FromDIP(GAP)
        middle = wx.ALIGN_CENTER_VERTICAL
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.group, 0, middle | wx.RIGHT, gap)
        bottom.Add(self.unlock, 0, middle | wx.RIGHT, 2 * gap)
        bottom.Add(self.about, 1, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.tree, 1, wx.EXPAND | wx.ALL, gap)
        layout.Add(bottom, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.SetSizer(layout)

    def _picked_group(self) -> Group:
        return GROUPS[self.group.GetStringSelection()]

    def _unlock(self) -> None:
        self.when_changed(
            with_unlocked(self.wanted, self.wanted.heroes, self._picked_group())
        )

    def _tick(self, pieces: list[Piece], is_ticked: bool) -> None:
        change = with_pieces if is_ticked else without_pieces
        changed = change(self.wanted, pieces)
        if changed == self.wanted:
            self._show_clothes()

            return

        self.when_changed(changed)

    def start(self) -> None:
        self.tree.start()

    def _show_what_is_left(self) -> None:
        group = self._picked_group()
        left = len(pieces_to_unlock(self.wanted, self.wanted.heroes, group))
        self.unlock.Enable(left > 0)
        count = f"Unlocks {left} items." if left else "Nothing left to unlock."
        self.about.SetLabel(f"{count} {ABOUT_THE_GROUPS[group]}")

    def _show_clothes(self) -> None:
        self.tree.show(clothes_groups(self.wanted))

    def show(self, form: Form) -> None:
        self.wanted = form.wardrobe
        self._show_clothes()
        self._show_what_is_left()
