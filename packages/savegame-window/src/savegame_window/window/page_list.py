from collections.abc import Callable, Mapping

import wx

from savegame_window.editing.pages import PAGE_GROUPS, PAGES, PageGroup
from savegame_window.window.shortcuts import NO_ARROW, arrow_step
from savegame_window.window.unsaved_badge import unsaved_color

LIST_WIDTH = 180
INDENT = 12
LOOK = (
    wx.TR_HIDE_ROOT
    | wx.TR_NO_BUTTONS
    | wx.TR_NO_LINES
    | wx.TR_FULL_ROW_HIGHLIGHT
    | wx.TR_SINGLE
    | wx.BORDER_NONE
)


class PageList(wx.TreeCtrl):
    def __init__(
        self,
        parent: wx.Window,
        when_picked: Callable[
            [
                int,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent, style=LOOK)
        self.when_picked = when_picked
        self.items: list[wx.TreeItemId] = []
        self.reasons: dict[str, str] = {}
        self.counts: Mapping[str, int] = {}
        self.SetName("Pages")
        self.SetMinSize(self.FromDIP(wx.Size(LIST_WIDTH, -1)))
        self.SetIndent(self.FromDIP(INDENT))
        root = self.AddRoot("")
        self.headings: list[wx.TreeItemId] = []
        for group in PAGE_GROUPS:
            above = self._heading(root, group)
            self.headings.append(above)
            for page in group.pages:
                self.items.append(self.AppendItem(above, page))

        self.ExpandAll()
        self.Bind(wx.EVT_TREE_SEL_CHANGING, self._refuse_unusable)
        self.Bind(wx.EVT_TREE_SEL_CHANGED, self._report)
        self.Bind(wx.EVT_TREE_ITEM_COLLAPSING, lambda event: event.Veto())
        self.Bind(wx.EVT_KEY_DOWN, self._skip_headings)

    def _heading(self, root: wx.TreeItemId, group: PageGroup) -> wx.TreeItemId:
        heading = self.AppendItem(root, group.title)
        self.SetItemBold(heading)

        return heading

    @property
    def page(self) -> int:
        return self.items.index(self.GetSelection())

    def is_usable(self, number: int) -> bool:
        return PAGES[number] not in self.reasons

    def next_page(self, number: int, step: int) -> int:
        following = (number + step) % len(PAGES)
        if self.is_usable(following):
            return following

        return self.next_page(following, step)

    def _refuse_unusable(self, event: wx.TreeEvent) -> None:
        is_gone = not self
        if is_gone:
            return

        item = event.GetItem()
        if item in self.headings:
            event.Veto()
            self._pick_first_of(PAGE_GROUPS[self.headings.index(item)])

            return

        if item in self.items and not self.is_usable(self.items.index(item)):
            event.Veto()

    def _pick_first_of(self, group: PageGroup) -> None:
        numbers = [PAGES.index(page) for page in group.pages]
        for number in [number for number in numbers if self.is_usable(number)][:1]:
            wx.CallAfter(self.select, number)

    def _report(self, event: wx.TreeEvent) -> None:
        is_gone = not self
        if is_gone:
            return

        item = event.GetItem()
        if item in self.items:
            self.when_picked(self.items.index(item))

    def _skip_headings(self, event: wx.KeyEvent) -> None:
        step = arrow_step(event)
        if step is NO_ARROW:
            event.Skip()

            return

        following = self.next_page(self.page, step)
        if (following - self.page) * step > 0:
            self.select(following)

    def select(self, number: int) -> None:
        if self.GetSelection() != self.items[number]:
            self.SelectItem(self.items[number])

    def _text(self, page: str) -> str:
        if page in self.reasons:
            return f"{page} ({self.reasons[page]})"

        if self.counts.get(page, 0):
            return f"{page} ({self.counts[page]})"

        return page

    def _color(self, page: str) -> wx.Colour:
        if page in self.reasons:
            return wx.SystemSettings.GetColour(wx.SYS_COLOUR_GRAYTEXT)

        if self.counts.get(page, 0):
            return unsaved_color()

        return wx.SystemSettings.GetColour(wx.SYS_COLOUR_WINDOWTEXT)

    def _show_texts(self) -> None:
        for item, page in zip(self.items, PAGES, strict=True):
            text = self._text(page)
            if self.GetItemText(item) != text:
                self.SetItemText(item, text)
                self.SetItemTextColour(item, self._color(page))

    def show_counts(self, counts: Mapping[str, int]) -> None:
        self.counts = counts
        self._show_texts()

    def set_usable(self, page: str, reason: str, *, is_usable: bool) -> None:
        others = {known: why for known, why in self.reasons.items() if known != page}
        self.reasons = others
        if not is_usable:
            self.reasons = {
                **others,
                page: reason,
            }

        self._show_texts()
