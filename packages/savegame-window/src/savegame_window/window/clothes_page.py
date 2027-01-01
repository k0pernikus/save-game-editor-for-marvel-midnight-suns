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
from savegame_window.editing.clothes_rows import (
    ClothesFilter,
    clothes_groups,
    filtered_groups,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import ONLY_LOCKED, UNLOCK
from savegame_window.window.clothes_tree import ClothesTree

GAP = 8
GROUPS: dict[str, Group] = {
    "Everything except challenges and quests": "No challenges",
    "Everything": "Everything",
    "Only items you can earn": "Earned",
    "Only colors": "Colors",
}
ABOUT_THE_GROUPS: dict[Group, str] = {
    "No challenges": "Challenge and quest rewards stay locked.",
    "Everything": "This includes challenge and quest rewards.",
    "Earned": "Everything that chests do not contain, rewards included.",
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
        self.search = wx.SearchCtrl(self)
        self.search.SetDescriptiveText("Search (Ctrl+F)")
        self.search.ShowCancelButton(show=True)
        self.search.Bind(wx.EVT_TEXT, lambda _: self._show_clothes())
        self.search.Bind(wx.EVT_SEARCH_CANCEL, lambda _: self.search.Clear())
        self.only_locked = wx.CheckBox(self, label=ONLY_LOCKED)
        self.only_locked.Bind(wx.EVT_CHECKBOX, lambda _: self._show_clothes())
        self.nothing = wx.StaticText(self, label="Nothing found.")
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
        top = wx.BoxSizer(wx.HORIZONTAL)
        top.Add(self.search, 1, middle | wx.RIGHT, 2 * gap)
        top.Add(self.only_locked, 0, middle)
        bottom = wx.BoxSizer(wx.HORIZONTAL)
        bottom.Add(self.group, 0, middle | wx.RIGHT, gap)
        bottom.Add(self.unlock, 0, middle | wx.RIGHT, 2 * gap)
        bottom.Add(self.about, 1, middle)
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(top, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.TOP, gap)
        layout.Add(self.nothing, 0, wx.LEFT | wx.TOP, gap)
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

    def find(self) -> None:
        self.search.SetFocus()
        self.search.SelectAll()

    def switch_only_locked(self) -> None:
        self.only_locked.SetValue(not self.only_locked.GetValue())
        self._show_clothes()

    def _show_what_is_left(self) -> None:
        group = self._picked_group()
        left = len(pieces_to_unlock(self.wanted, self.wanted.heroes, group))
        self.unlock.Enable(left > 0)
        self.unlock.SetLabel(f"{UNLOCK} {left} items" if left else UNLOCK)
        self.about.SetLabel(
            ABOUT_THE_GROUPS[group] if left else "Nothing left to unlock."
        )
        self.Layout()

    def _show_clothes(self) -> None:
        text = self.search.GetValue()
        groups = filtered_groups(
            clothes_groups(self.wanted),
            ClothesFilter(text=text, leaves_out_owned=self.only_locked.GetValue()),
        )
        self.tree.show(groups)
        if text.strip():
            self.tree.open_every_group()

        self.nothing.Show(not groups)
        self.Layout()

    def show(self, form: Form) -> None:
        self.wanted = form.wardrobe
        self._show_clothes()
        self._show_what_is_left()
