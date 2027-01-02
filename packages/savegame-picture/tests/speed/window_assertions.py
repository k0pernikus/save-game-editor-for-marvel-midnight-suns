from collections.abc import Iterator, Mapping
from dataclasses import dataclass

import wx

from savegame_window.window.editor_window import EditorWindow


@dataclass(frozen=True, slots=True)
class Place:
    control: int
    left: int
    top: int
    width: int
    height: int


def controls_below(window: wx.Window) -> Iterator[wx.Window]:
    for child in window.GetChildren():
        yield child
        yield from controls_below(child)


def handles_below(window: wx.Window) -> frozenset[int]:
    return frozenset(control.GetHandle() for control in controls_below(window))


def _place(control: wx.Window) -> Place:
    rect = control.GetRect()

    return Place(
        control=control.GetHandle(),
        left=rect.x,
        top=rect.y,
        width=rect.width,
        height=rect.height,
    )


def places_below(window: wx.Window) -> frozenset[Place]:
    return frozenset(_place(control) for control in controls_below(window))


def assert_nothing_made(before: frozenset[int], after: frozenset[int]) -> None:
    made = len(after - before)
    assert made == 0, f"{made} controls were made although all of them existed already"


def assert_within(actual: Mapping[str, int], most: int, what: str) -> None:
    beyond = {name: count for name, count in actual.items() if count > most}
    assert beyond == {}, f"{what} at most {most}, but: {beyond}"


def locked_out_of_view(window: EditorWindow) -> list[str]:
    shown = window.editing.book.GetCurrentPage()

    return [
        type(page).__name__
        for page in window.editing.pages
        if page != shown and not page.IsEnabled()
    ]
