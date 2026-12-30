from collections.abc import Callable
from dataclasses import dataclass

import wx

from savegame_editor.resources.assignments import MAX_AMOUNT
from savegame_editor.resources.resource import CategoryTitle, ResourceName, SectionTitle
from savegame_window.editing.form import Form, Row
from savegame_window.window.headings import section_heading

GAP = 8
FIELD_WIDTH = 130
SCROLL_STEP = 16
COLUMNS = 3


@dataclass(frozen=True, slots=True)
class RowControls:
    label: wx.StaticText
    field: wx.SpinCtrl
    note: wx.StaticText


class AmountPage(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        category: CategoryTitle,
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
    ) -> None:
        super().__init__(parent)
        self.category: CategoryTitle = category
        self.when_edited = when_edited
        self.controls: dict[ResourceName, RowControls] = {}
        self.sections: set[SectionTitle] = set()
        self.list = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self.list.SetScrollRate(0, self.FromDIP(SCROLL_STEP))
        self.grid = wx.FlexGridSizer(COLUMNS, self.FromDIP(GAP), self.FromDIP(2 * GAP))
        self.grid.AddGrowableCol(0)
        padding = wx.BoxSizer(wx.VERTICAL)
        padding.Add(self.grid, 1, wx.EXPAND | wx.ALL, self.FromDIP(GAP))
        self.list.SetSizer(padding)
        self.enable = wx.Button(self, label=f"Enable {category.lower()} not found yet")
        self.enable.Bind(wx.EVT_BUTTON, lambda _: when_enabled(category))
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(self.list, 1, wx.EXPAND)
        layout.Add(self.enable, 0, wx.ALL, self.FromDIP(GAP))
        self.SetSizer(layout)

    def _add_section(self, section: SectionTitle) -> None:
        self.sections.add(section)
        label = section_heading(self.list, section)
        self.grid.Add(label, 0, wx.TOP, self.FromDIP(GAP))
        for _ in range(COLUMNS - 1):
            self.grid.AddSpacer(0)

    def _add_row(self, row: Row) -> RowControls:
        if row.section not in self.sections:
            self._add_section(row.section)

        controls = RowControls(
            label=wx.StaticText(self.list, label=row.resource.label),
            field=wx.SpinCtrl(
                self.list,
                min=0,
                max=MAX_AMOUNT,
                name=f"{row.section}: {row.resource.label}",
            ),
            note=wx.StaticText(self.list, label="not found yet"),
        )
        needed = controls.field.GetBestSize()
        width = max(needed.width, self.FromDIP(FIELD_WIDTH))
        controls.field.SetMinSize(wx.Size(width, -1))
        controls.field.Bind(wx.EVT_SPINCTRL, lambda _: self._report(row.resource.name))
        controls.field.Bind(wx.EVT_TEXT, lambda _: self._report(row.resource.name))
        controls.field.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.grid.Add(
            controls.label, 1, wx.ALIGN_CENTER_VERTICAL | wx.LEFT, self.FromDIP(GAP)
        )
        self.grid.Add(controls.field, 0)
        self.grid.Add(
            controls.note, 0, wx.ALIGN_CENTER_VERTICAL | wx.RESERVE_SPACE_EVEN_IF_HIDDEN
        )

        return controls

    def _report(self, name: ResourceName) -> None:
        self.when_edited(name, self.controls[name].field.GetValue())

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        handler = self.list.GetEventHandler()
        handler.ProcessEvent(event)

    def show(self, form: Form) -> None:
        rows = form.rows_of(self.category)
        for row in rows:
            if row.resource.name not in self.controls:
                self.controls[row.resource.name] = self._add_row(row)

            controls = self.controls[row.resource.name]
            controls.label.Enable(row.enabled)
            controls.field.Enable(row.enabled)
            controls.note.Show(not row.enabled)
            if controls.field.GetValue() != row.value:
                controls.field.SetValue(row.value)

        self.enable.Show(not all(row.enabled for row in rows))
        self.list.Show(bool(rows))
        self.list.FitInside()
        self.Layout()
