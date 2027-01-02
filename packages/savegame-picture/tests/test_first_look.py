import pytest
import wx

from savegame_window.editing.pages import HEROES, OTHER_ROOMS, PAGES
from savegame_window.window.editor_window import EditorWindow
from savegame_window.window.side_list import SideList

MOST_AROUND_THE_LIST = 60


def _side_list(window: EditorWindow, title: str) -> SideList:
    window.editing.show_page(PAGES.index(title))
    wx.YieldIfNeeded()
    if title == HEROES:
        return window.editing.heroes.heroes

    return window.editing.other_rooms.places


def assert_fills_its_border(side: SideList) -> None:
    border = side.GetSize()
    names = side.list.GetSize()
    assert border.height - names.height < MOST_AROUND_THE_LIST


@pytest.mark.window
@pytest.mark.parametrize(
    "title",
    [
        HEROES,
        OTHER_ROOMS,
    ],
)
def test_the_names_are_there_on_the_first_visit(
    unprepared: EditorWindow, title: str
) -> None:
    assert_fills_its_border(_side_list(unprepared, title))


@pytest.mark.window
@pytest.mark.parametrize(
    "title",
    [
        HEROES,
        OTHER_ROOMS,
    ],
)
def test_the_names_are_there_on_a_prepared_page(
    prepared: EditorWindow, title: str
) -> None:
    assert_fills_its_border(_side_list(prepared, title))
