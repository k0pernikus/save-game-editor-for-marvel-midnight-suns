from dataclasses import replace
from pathlib import Path

import rich_click as click
import wx

from savegame_editor.decks.wanted_deck import with_every_upgrade
from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.hero_stats.stat_rules import with_level
from savegame_editor.resources.catalogue import COMBAT_ITEMS, CONTAINERS
from savegame_editor.resources.resource import ResourceName
from savegame_editor.room_upgrades.wanted_upgrades import OWN_ROOM
from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_picture.demo_clothes import DEMO_WARDROBE
from savegame_picture.demo_heroes import DEMO_DECKS, DEMO_STATS
from savegame_picture.demo_rooms import DEMO_GALLERY, DEMO_UPGRADES
from savegame_picture.demo_saves import CARRIED, DEMO_SAVES, OPENED, RECORDED
from savegame_picture.window_picture import PictureError, save_overlay, save_picture
from savegame_window.app import use_sharp_text
from savegame_window.editing.change_list import change_list
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_clothes,
    with_deck,
    with_rooms,
    with_stats,
    with_value,
)
from savegame_window.editing.pages import CLOTHES, HEROES, OTHER_ROOMS, PAGES
from savegame_window.editing.progress import Progress
from savegame_window.window.battle_page import BattlePage
from savegame_window.window.card_page import CardPage
from savegame_window.window.clothes_page import ClothesPage
from savegame_window.window.edit_pane import Steps
from savegame_window.window.editor_window import TITLE, EditorWindow
from savegame_window.window.preview_dialog import PreviewDialog

OFF_SCREEN = wx.Point(-6000, 100)
PROGRESS = Progress(regions=("New York",))
FIRST_TAB = PAGES.index("Resources")
HEROES_TAB = PAGES.index(HEROES)
CLOTHES_TAB = PAGES.index(CLOTHES)
OWN_ROOM_TAB = PAGES.index(OWN_ROOM)
OTHER_ROOMS_TAB = PAGES.index(OTHER_ROOMS)
SECOND = 1
TAB_PICTURES = {
    FIRST_TAB: "window.png",
    PAGES.index(COMBAT_ITEMS.title): "combat-items.png",
    PAGES.index(CONTAINERS.title): "containers.png",
    HEROES_TAB: "heroes.png",
}
LARGER_THAN_THE_SCREEN = wx.Size(4000, 4000)


def _demo_form() -> Form:
    form = opened_form(RECORDED, CARRIED, DEMO_DECKS, DEMO_STATS)
    rooms = with_rooms(form, DEMO_GALLERY, DEMO_UPGRADES)

    return with_clothes(rooms, DEMO_WARDROBE)


def _changed_form() -> Form:
    form = _demo_form()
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


def _demo_window(form: Form) -> EditorWindow:
    window = EditorWindow(Path("no-saves-are-read"), TITLE)
    window.SetMaxSize(LARGER_THAN_THE_SCREEN)
    window.Bind(wx.EVT_ACTIVATE, _keep_the_list)
    window.saves.choice.when_picked = _leave_closed
    window.saves.show(DEMO_SAVES)
    window.saves.select(OPENED.path)
    window.editing.show_save(form, PROGRESS)
    window.editing.show_progress(form, "", is_busy=False, steps=Steps())
    window.SetPosition(OFF_SCREEN)
    window.ShowWithoutActivating()

    return window


def _tab_list(window: EditorWindow, tab: int) -> wx.ScrolledWindow:
    window.editing.show_page(tab)
    match window.editing.pages[tab]:
        case ClothesPage() | BattlePage() | CardPage():
            raise PictureError("the lists of this page scroll on their own")
        case page:
            return page.list


def _missing_height(window: EditorWindow, tab: int) -> int:
    content = _tab_list(window, tab)
    layout = content.GetSizer()
    wanted = layout.GetMinSize()
    shown = content.GetClientSize()

    return wanted.height - shown.height


def _hidden_height(window: EditorWindow, tab: int) -> int:
    content = _tab_list(window, tab)
    whole = content.GetVirtualSize()
    shown = content.GetClientSize()

    return whole.height - shown.height


def _fit_to_the_tab(window: EditorWindow, tab: int, name: str) -> None:
    size = window.GetSize()
    window.SetSize(wx.Size(size.width, size.height + _missing_height(window, tab)))
    if _hidden_height(window, tab) > 0:
        raise PictureError(f"the tab of {name} does not fit into its picture")


def _centre_over(window: EditorWindow, dialog: PreviewDialog) -> None:
    room = window.GetSize()
    size = dialog.GetSize()
    place = window.GetPosition()
    dialog.SetPosition(
        wx.Point(
            place.x + (room.width - size.width) // 2,
            place.y + (room.height - size.height) // 2,
        )
    )


def _draw_preview(window: EditorWindow, folder: Path) -> None:
    name = "preview.png"
    _fit_to_the_tab(window, FIRST_TAB, name)
    dialog = PreviewDialog(window, change_list(_changed_form()))
    _centre_over(window, dialog)
    dialog.ShowWithoutActivating()
    save_overlay(window, dialog, folder / name)
    dialog.Destroy()


def _draw_clothes(window: EditorWindow, folder: Path) -> None:
    window.editing.show_page(CLOTHES_TAB)
    for title in ("Legendary challenges", "Balance"):
        window.editing.clothes.tree.open_group(title)

    save_picture(window, folder / "clothes.png")


def _draw_rooms(window: EditorWindow, folder: Path) -> None:
    for tab, name in {
        OTHER_ROOMS_TAB: "paintings.png",
        OWN_ROOM_TAB: "hunters-quarters.png",
    }.items():
        _fit_to_the_tab(window, tab, name)
        save_picture(window, folder / name)


def _draw(folder: Path) -> None:
    window = _demo_window(_demo_form())
    _draw_clothes(window, folder)
    _draw_rooms(window, folder)
    for tab, name in TAB_PICTURES.items():
        _fit_to_the_tab(window, tab, name)
        save_picture(window, folder / name)

    _draw_preview(window, folder)
    window.Destroy()


@click.command(help="Draw the pictures of the editor.")
@click.argument("folder", type=click.Path(file_okay=False, path_type=Path))
def cli(folder: Path) -> None:
    use_sharp_text()
    app = wx.App()
    app.SetAppearance(wx.App.Appearance.Dark)
    try:
        _draw(folder)
    except EditorError as error:
        raise click.ClickException(str(error)) from error
