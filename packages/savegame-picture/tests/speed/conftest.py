from collections.abc import Iterator
from pathlib import Path

import pytest
import wx

from savegame_picture.demo_battle import demo_battle, demo_equipment
from savegame_picture.demo_window import demo_form, demo_window
from savegame_window.app import use_sharp_text
from savegame_window.editing.form import with_equipment, with_hand
from savegame_window.window.editor_window import TITLE, EditorWindow

FIRST_ID = 100


@pytest.fixture(scope="session")
def app() -> wx.App:
    use_sharp_text()

    return wx.App()


@pytest.fixture
def empty(app: wx.App) -> Iterator[EditorWindow]:
    opened = EditorWindow(Path("no-saves-are-read"), TITLE)
    yield opened
    opened.Destroy()
    app.ProcessPendingEvents()


def _opened() -> EditorWindow:
    form = with_hand(demo_form(), demo_battle(FIRST_ID))

    return demo_window(with_equipment(form, demo_equipment(FIRST_ID)))


@pytest.fixture
def unprepared(app: wx.App) -> Iterator[EditorWindow]:
    opened = _opened()
    yield opened
    opened.Destroy()
    app.ProcessPendingEvents()


@pytest.fixture(scope="module")
def prepared(app: wx.App) -> Iterator[EditorWindow]:
    opened = _opened()
    for _ in opened.editing.steps:
        pass

    yield opened
    opened.Destroy()
    app.ProcessPendingEvents()
