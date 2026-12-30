from collections.abc import Callable, Sequence
from dataclasses import dataclass

import wx

from savegame_window.window.focus import focused_window

FIRST_COMMAND = wx.ID_HIGHEST + 1
NO_ARROW = sentinel("NO_ARROW")


@dataclass(frozen=True, slots=True)
class Shortcut:
    modifiers: int
    key: int
    action: Callable[[], None]


def with_ctrl(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_CTRL, key=key, action=action)


def with_ctrl_shift(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_CTRL | wx.ACCEL_SHIFT, key=key, action=action)


def with_alt(letter: str, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_ALT, key=ord(letter), action=action)


def with_alt_shift(letter: str, action: Callable[[], None]) -> Shortcut:
    return Shortcut(
        modifiers=wx.ACCEL_ALT | wx.ACCEL_SHIFT, key=ord(letter), action=action
    )


def arrow_step(event: wx.KeyEvent) -> int | NO_ARROW:
    match event.GetModifiers(), event.GetKeyCode():
        case (wx.MOD_NONE, wx.WXK_RIGHT | wx.WXK_DOWN):
            return 1
        case (wx.MOD_NONE, wx.WXK_LEFT | wx.WXK_UP):
            return -1
        case _:
            return NO_ARROW


def click(button: wx.Button) -> None:
    button.Command(wx.CommandEvent(wx.wxEVT_BUTTON, button.GetId()))


def press_with_enter(event: wx.KeyEvent) -> None:
    focused = focused_window()
    match focused, event.GetKeyCode():
        case wx.Button(), wx.WXK_RETURN | wx.WXK_NUMPAD_ENTER:
            click(focused)
        case _:
            event.Skip()


def use_shortcuts(window: wx.Window, shortcuts: Sequence[Shortcut]) -> None:
    entries = []
    for command, shortcut in enumerate(shortcuts, start=FIRST_COMMAND):
        window.Bind(
            wx.EVT_MENU,
            lambda _, action=shortcut.action: action(),
            id=command,
        )
        entries.append(wx.AcceleratorEntry(shortcut.modifiers, shortcut.key, command))

    window.SetAcceleratorTable(wx.AcceleratorTable(entries))
