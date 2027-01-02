from collections.abc import Callable

import wx

from savegame_editor.battle.battle_hand import NO_BATTLE
from savegame_editor.hunter_gear.gear_catalogue import (
    GEAR_SLOTS,
    GearSlot,
    HunterGear,
)
from savegame_editor.hunter_gear.wanted_gear import (
    WantedGear,
    offered_gear,
    with_worn_gear,
)
from savegame_window.editing.form import Form
from savegame_window.editing.labels import OFFER_COLLARS
from savegame_window.window.drawing import set_text
from savegame_window.window.lazy_choice import LazyChoice, Offer

GAP = 8
TITLE = "Collar and passive"
IN_BATTLE = "Collar and passive (in battle)"


class GearPanel(wx.Panel):
    def __init__(
        self,
        parent: wx.Window,
        when_changed: Callable[
            [
                WantedGear,
            ],
            None,
        ],
        offer_unearned: Callable[
            [
                bool,
            ],
            None,
        ],
    ) -> None:
        super().__init__(parent)
        self.when_changed = when_changed
        self.form = Form(rows=())
        gap = self.FromDIP(GAP)
        section = wx.StaticBoxSizer(wx.VERTICAL, self, TITLE)
        self.box = section.GetStaticBox()
        self.box.Bind(wx.EVT_MOUSEWHEEL, self._scroll_instead)
        self.offer = wx.CheckBox(self.box, label=OFFER_COLLARS)
        self.offer.Bind(
            wx.EVT_CHECKBOX, lambda event: offer_unearned(event.IsChecked())
        )
        self.labels: dict[GearSlot, wx.StaticText] = {}
        self.choices: dict[GearSlot, LazyChoice] = {}
        grid = wx.FlexGridSizer(2, gap, 2 * gap)
        grid.AddGrowableCol(1)
        for slot in GEAR_SLOTS.values():
            self._add_choice(grid, slot)

        section.Add(self.offer, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        section.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, gap)
        self.SetSizer(section)

    def _add_choice(self, grid: wx.FlexGridSizer, slot: GearSlot) -> None:
        self.labels[slot] = wx.StaticText(self.box, label=slot)
        self.choices[slot] = LazyChoice(
            self.box,
            lambda: self._offer(slot),
            lambda number: self._wear(slot, number),
        )
        self.choices[slot].SetName(slot)
        grid.Add(self.labels[slot], 0, wx.ALIGN_CENTER_VERTICAL)
        grid.Add(self.choices[slot], 0, wx.EXPAND)

    def _scroll_instead(self, event: wx.MouseEvent) -> None:
        parent = self.GetParent()
        handler = parent.GetEventHandler()
        handler.ProcessEvent(event)

    def _offered(self, slot: GearSlot) -> tuple[HunterGear, ...]:
        return offered_gear(
            self.form.gear,
            slot,
            is_unearned_offered=self.form.is_unearned_collar_offered,
        )

    def _text(self, gear: HunterGear) -> str:
        if self.form.gear.is_earned(gear):
            return f"{gear.title}: {gear.effect}"

        return f"{gear.title} (not earned yet): {gear.effect}"

    def _offer(self, slot: GearSlot) -> Offer:
        offered = self._offered(slot)

        return Offer(
            labels=[self._text(gear) for gear in offered],
            selected=offered.index(self.form.gear.current[slot]),
        )

    def _wear(self, slot: GearSlot, number: int) -> None:
        picked = self._offered(slot)[number]
        self.when_changed(with_worn_gear(self.form.gear, picked))

    def show(self, form: Form) -> None:
        self.form = form
        is_in_battle = form.hand is not NO_BATTLE
        set_text(self.box, IN_BATTLE if is_in_battle else TITLE)
        self.offer.SetValue(form.is_unearned_collar_offered)
        self.offer.Enable(form.gear.has_unearned_collars and not is_in_battle)
        self.offer.Show("Collar" in form.gear.current)
        for slot, choice in self.choices.items():
            is_worn = slot in form.gear.current
            choice.Show(is_worn)
            self.labels[slot].Show(is_worn)
            if is_worn:
                choice.show(self._text(form.gear.current[slot]))
                choice.Enable(not is_in_battle)

        self.Layout()
