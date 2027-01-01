from collections.abc import Callable, Sequence
from dataclasses import dataclass

import wx

FIRST_COMMAND = wx.ID_HIGHEST + 1
NO_ARROW = sentinel("NO_ARROW")


@dataclass(frozen=True, slots=True)
class Shortcut:
    modifiers: int
    key: int
    action: Callable[[], None]


def with_key(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_NORMAL, key=key, action=action)


def with_shift(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_SHIFT, key=key, action=action)


def with_ctrl(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_CTRL, key=key, action=action)


def with_ctrl_shift(key: int, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_CTRL | wx.ACCEL_SHIFT, key=key, action=action)


def with_alt(letter: str, action: Callable[[], None]) -> Shortcut:
    return Shortcut(modifiers=wx.ACCEL_ALT, key=ord(letter), action=action)


def arrow_step(event: wx.KeyEvent) -> int | NO_ARROW:
    match event.GetModifiers(), event.GetKeyCode():
        case (
            wx.MOD_NONE,
            wx.WXK_RIGHT | wx.WXK_DOWN | wx.WXK_NUMPAD_RIGHT | wx.WXK_NUMPAD_DOWN,
        ):
            return 1
        case (
            wx.MOD_NONE,
            wx.WXK_LEFT | wx.WXK_UP | wx.WXK_NUMPAD_LEFT | wx.WXK_NUMPAD_UP,
        ):
            return -1
        case _:
            return NO_ARROW


type Pressable = wx.Button | wx.CheckBox


def click(control: Pressable) -> None:
    match control:
        case wx.CheckBox():
            event = wx.CommandEvent(wx.wxEVT_CHECKBOX, control.GetId())
            event.SetInt(not control.GetValue())
            control.Command(event)
        case _:
            control.Command(wx.CommandEvent(wx.wxEVT_BUTTON, control.GetId()))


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
