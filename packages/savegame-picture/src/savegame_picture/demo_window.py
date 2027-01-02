from dataclasses import replace
from pathlib import Path

import wx

from savegame_editor.decks.wanted_deck import with_every_upgrade
from savegame_editor.hero_stats.stat_rules import with_level
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_picture.demo_clothes import DEMO_WARDROBE
from savegame_picture.demo_gear import DEMO_GEAR
from savegame_picture.demo_heroes import DEMO_DECKS, DEMO_STATS
from savegame_picture.demo_rooms import DEMO_GALLERY, DEMO_UPGRADES
from savegame_picture.demo_saves import CARRIED, DEMO_SAVES, OPENED, RECORDED
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_clothes,
    with_deck,
    with_gear,
    with_rooms,
    with_stats,
    with_value,
)
from savegame_window.editing.progress import Progress
from savegame_window.window.edit_pane import Steps
from savegame_window.window.editor_window import (
    TITLE,
    WINDOW_HEIGHT,
    WINDOW_WIDTH,
    EditorWindow,
)

OFF_SCREEN = wx.Point(-6000, 100)
PROGRESS = Progress(regions=("New York",))
LARGER_THAN_THE_SCREEN = wx.Size(4000, 4000)


def demo_form() -> Form:
    form = opened_form(RECORDED, CARRIED, DEMO_DECKS, DEMO_STATS)
    rooms = with_rooms(form, DEMO_GALLERY, DEMO_UPGRADES)

    return with_gear(with_clothes(rooms, DEMO_WARDROBE), DEMO_GEAR)


def changed_form() -> Form:
    form = demo_form()
    hero = form.stats[1]
    amounts = {
        "credits": 5000,
        "intel": 500,
        "blessed-blade": 5,
        "epic-gamma-coil": 3,
    }
    for name, amount in amounts.items():
        form = with_value(form, ResourceName(name), amount)

    leveled = with_level(hero.recorded, hero.current, 15)
    form = with_stats(form, replace(hero, current=leveled))

    return with_deck(form, with_every_upgrade(form.decks[1]))


def _leave_closed(_: ListedSave) -> None:
    return


def _keep_the_list(_: wx.ActivateEvent) -> None:
    return


def demo_window(form: Form) -> EditorWindow:
    window = EditorWindow(Path("no-saves-are-read"), TITLE)
    window.SetMaxSize(LARGER_THAN_THE_SCREEN)
    window.SetClientSize(window.FromDIP(wx.Size(WINDOW_WIDTH, WINDOW_HEIGHT)))
    window.Bind(wx.EVT_ACTIVATE, _keep_the_list)
    window.saves.choice.when_picked = _leave_closed
    window.saves.show(DEMO_SAVES)
    window.saves.select(OPENED.path)
    window.show_parts(is_starting=False, is_editing=True)
    window.editing.show_save(form, PROGRESS)
    window.editing.show_progress(form, "", is_busy=False, steps=Steps())
    window.SetPosition(OFF_SCREEN)
    window.ShowWithoutActivating()

    return window
