from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

import wx

from savegame_editor.battle.battle_hand import BattleCard, Pile
from savegame_window.window.hand_cursors import closed_hand, open_hand

DRAGGED_CARDS = "savegame-editor-battle-cards"
EFFECT = "Effect"
NARROWEST_EFFECT = 200
WIDTHS = {
    "Card": 175,
    "Hero": 185,
    EFFECT: NARROWEST_EFFECT,
    "Heroism cost": 90,
    "Heroism gain": 90,
}
NARROW = {
    "Card": 140,
    "Hero": 120,
    EFFECT: NARROWEST_EFFECT,
}
SEND_KEYS: Mapping[int, Pile] = {
    wx.WXK_UP: "Hand",
    wx.WXK_NUMPAD_UP: "Hand",
    wx.WXK_DOWN: "Draw pile",
    wx.WXK_NUMPAD_DOWN: "Draw pile",
}
SEND_LABELS: Mapping[Pile, str] = {
    "Hand": "To your &hand\tCtrl+Up",
    "Draw pile": "To the draw &pile\tCtrl+Down",
    "Played / Discarded": "To played / &discarded\tDel",
    "Exhausted": "E&xhaust\tShift+Del",
}


@dataclass(frozen=True, slots=True)
class TableActions:
    pick: Callable[[], None]
    send: Callable[
        [
            Pile,
        ],
        None,
    ]
    can_send: Callable[
        [
            Pile,
        ],
        bool,
    ]
    drag: Callable[[], None]
    is_dragged: Callable[[], bool]
    can_take: Callable[[], bool]
    take: Callable[[], None]


class CardDrop(wx.DropTarget):
    def __init__(self, actions: TableActions) -> None:
        super().__init__(wx.CustomDataObject(DRAGGED_CARDS))
        self.actions = actions

    def _answer(self) -> wx.DragResult:
        is_welcome = self.actions.can_take() or self.actions.is_dragged()

        return wx.DragMove if is_welcome else wx.DragNone

    def OnEnter(self, x: int, y: int, defResult: wx.DragResult | int) -> wx.DragResult:
        return self.OnDragOver(x, y, defResult)

    def OnDragOver(
        self, x: int, y: int, defResult: wx.DragResult | int
    ) -> wx.DragResult:
        return self._answer()

    def OnDrop(self, x: int, y: int) -> bool:
        return self.actions.can_take()

    def OnData(self, x: int, y: int, defResult: wx.DragResult | int) -> wx.DragResult:
        wx.CallAfter(self.actions.take)

        return self._answer()


class CardTable(wx.ListCtrl):
    def __init__(
        self,
        parent: wx.Window,
        pile: Pile,
        actions: TableActions,
        *,
        is_narrow: bool,
    ) -> None:
        super().__init__(parent, style=wx.LC_REPORT)
        self.widths = NARROW if is_narrow else WIDTHS
        self.pile: Pile = pile
        self.actions = actions
        self.cards: tuple[BattleCard, ...] = ()
        self.open_hand = open_hand(self)
        self.closed_hand = closed_hand(self)
        self.SetName(pile)
        for title, width in self.widths.items():
            self.AppendColumn(title, width=self.FromDIP(width))

        self.Bind(wx.EVT_SIZE, self._fit_effects)
        self.Bind(wx.EVT_LIST_ITEM_SELECTED, lambda _: actions.pick())
        self.Bind(wx.EVT_LIST_ITEM_DESELECTED, lambda _: actions.pick())
        self.Bind(wx.EVT_LIST_BEGIN_DRAG, lambda _: self._drag())
        self.SetDropTarget(CardDrop(actions))
        self.Bind(wx.EVT_MOTION, self._show_what_moves)
        self.Bind(wx.EVT_KEY_DOWN, self._send_by_key)
        self.Bind(wx.EVT_CONTEXT_MENU, lambda _: self._open_menu())

    def _send_by_key(self, event: wx.KeyEvent) -> None:
        match event.GetModifiers(), event.GetKeyCode():
            case (wx.MOD_CONTROL, key) if key in SEND_KEYS:
                self.actions.send(SEND_KEYS[key])
            case (wx.MOD_NONE, wx.WXK_DELETE | wx.WXK_NUMPAD_DELETE):
                self.actions.send("Played / Discarded")
            case (wx.MOD_SHIFT, wx.WXK_DELETE | wx.WXK_NUMPAD_DELETE):
                self.actions.send("Exhausted")
            case (wx.MOD_CONTROL, key) if key == ord("A"):
                for number in range(len(self.cards)):
                    self.Select(number)
            case _:
                event.Skip()

    def _show_what_moves(self, event: wx.MouseEvent) -> None:
        event.Skip()
        row, *_ = self.HitTest(event.GetPosition())
        self.SetCursor(wx.NullCursor if row == wx.NOT_FOUND else self.open_hand)

    def _drag(self) -> None:
        self.actions.drag()
        cards = wx.CustomDataObject(DRAGGED_CARDS)
        cards.SetData(self.pile.encode())
        source = wx.DropSource(self)
        source.SetData(cards)
        source.SetCursor(wx.DragMove, self.closed_hand)
        source.DoDragDrop(wx.Drag_DefaultMove)

    def _open_menu(self) -> None:
        if not self.picked:
            return

        menu = wx.Menu()
        for pile, label in SEND_LABELS.items():
            item = menu.Append(wx.ID_ANY, label)
            item.Enable(self.actions.can_send(pile))
            menu.Bind(
                wx.EVT_MENU,
                lambda _, pile=pile: wx.CallAfter(self.actions.send, pile),
                item,
            )

        self.PopupMenu(menu)
        menu.Destroy()

    def _fit_effects(self, event: wx.SizeEvent) -> None:
        event.Skip()
        others = sum(width for title, width in self.widths.items() if title != EFFECT)
        room = self.GetClientSize()
        width = max(room.width - self.FromDIP(others), self.FromDIP(NARROWEST_EFFECT))
        self.SetColumnWidth(list(self.widths).index(EFFECT), width)

    @property
    def picked(self) -> list[BattleCard]:
        return [
            card for number, card in enumerate(self.cards) if self.IsSelected(number)
        ]

    def pick_none(self) -> None:
        for number in range(len(self.cards)):
            if self.IsSelected(number):
                self.Select(number, on=False)

    def start(self) -> None:
        self.SetFocus()
        if self.cards and not self.picked:
            place = max(self.GetFocusedItem(), 0)
            self.Focus(place)
            self.Select(place)

    def show(self, cards: Sequence[BattleCard]) -> None:
        if tuple(cards) == self.cards:
            return

        place = self.GetFocusedItem()
        had_a_pick = bool(self.picked)
        self.cards = tuple(cards)
        self.Freeze()
        self.DeleteAllItems()
        for card in cards:
            texts = [
                card.title,
                card.owner,
                card.effect,
                card.heroism_cost,
                card.heroism_gain,
            ]
            self.Append(texts[: len(self.widths)])

        if cards and place != wx.NOT_FOUND:
            self.Focus(min(place, len(cards) - 1))
            self.Select(min(place, len(cards) - 1), on=had_a_pick)

        self.Thaw()
