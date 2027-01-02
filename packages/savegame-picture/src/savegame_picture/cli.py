from pathlib import Path

import rich_click as click
import wx

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.resources.catalogue import COMBAT_ITEMS, CONTAINERS
from savegame_editor.room_upgrades.wanted_upgrades import OWN_ROOM
from savegame_picture.demo_battle import demo_battle, demo_equipment
from savegame_picture.demo_saves import DEMO_SAVES
from savegame_picture.demo_window import changed_form, demo_form, demo_window
from savegame_picture.window_picture import PictureError, save_overlay, save_picture
from savegame_window.app import use_sharp_text
from savegame_window.editing.change_list import change_list
from savegame_window.editing.form import changes, with_equipment, with_hand
from savegame_window.editing.pages import (
    BATTLE_HAND,
    CARDS,
    CLOTHES,
    HEROES,
    OTHER_ROOMS,
    PAGES,
    QUICK_ACTIONS,
)
from savegame_window.window.battle_page import BattlePage
from savegame_window.window.card_page import CardPage
from savegame_window.window.clothes_page import ClothesPage
from savegame_window.window.edit_pane import Steps
from savegame_window.window.editor_window import EditorWindow
from savegame_window.window.preview_dialog import PreviewDialog

FIRST_TAB = PAGES.index("Resources")
HEROES_TAB = PAGES.index(HEROES)
CLOTHES_TAB = PAGES.index(CLOTHES)
OWN_ROOM_TAB = PAGES.index(OWN_ROOM)
OTHER_ROOMS_TAB = PAGES.index(OTHER_ROOMS)
SECOND = 1
LOWEST_WINDOW = 600
FIRST_BATTLE_ID = 100
TAB_PICTURES = {
    PAGES.index(QUICK_ACTIONS): "window.png",
    FIRST_TAB: "resources.png",
    PAGES.index(COMBAT_ITEMS.title): "combat-items.png",
    PAGES.index(CONTAINERS.title): "containers.png",
    HEROES_TAB: "heroes.png",
}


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
    wanted = size.height + _missing_height(window, tab)
    window.SetSize(wx.Size(size.width, max(wanted, window.FromDIP(LOWEST_WINDOW))))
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
    form = changed_form()
    window.editing.show_form(form)
    window.editing.show_progress(
        form, "", is_busy=False, steps=Steps(can_undo=True, can_redo=False)
    )
    window.saves.show_unsaved(changes(form).count)
    _fit_to_the_tab(window, FIRST_TAB, name)
    dialog = PreviewDialog(window, change_list(form))
    _centre_over(window, dialog)
    dialog.ShowWithoutActivating()
    save_overlay(window, dialog, folder / name)
    dialog.Destroy()


def _draw_clothes(window: EditorWindow, folder: Path) -> None:
    window.editing.show_page(CLOTHES_TAB)
    for title in ("Legendary challenges", "Balance"):
        window.editing.clothes.tree.open_group(title)

    save_picture(window, folder / "clothes.png")


def _draw_cards(window: EditorWindow, folder: Path) -> None:
    window.editing.show_page(PAGES.index(CARDS))
    window.editing.cards.tree.open_every_group()
    save_picture(window, folder / "card-inventory.png")


def _draw_saves(window: EditorWindow, folder: Path) -> None:
    window.all_saves.show(DEMO_SAVES)
    window.show_parts(is_starting=True, is_editing=False)
    size = window.GetSize()
    window.SetSize(wx.Size(size.width, window.FromDIP(LOWEST_WINDOW)))
    save_picture(window, folder / "saves.png")
    window.show_parts(is_starting=False, is_editing=True)
    window.SetSize(size)


def _draw_battle(folder: Path) -> None:
    form = with_hand(demo_form(), demo_battle(FIRST_BATTLE_ID))
    window = demo_window(with_equipment(form, demo_equipment(FIRST_BATTLE_ID)))
    window.editing.show_page(PAGES.index(BATTLE_HAND))
    save_picture(window, folder / "battle.png")
    window.Destroy()


def _draw_rooms(window: EditorWindow, folder: Path) -> None:
    for tab, name in {
        OTHER_ROOMS_TAB: "paintings.png",
        OWN_ROOM_TAB: "hunters-quarters.png",
    }.items():
        _fit_to_the_tab(window, tab, name)
        save_picture(window, folder / name)


def _draw(folder: Path) -> None:
    window = demo_window(demo_form())
    _draw_saves(window, folder)
    _draw_clothes(window, folder)
    _draw_cards(window, folder)
    _draw_rooms(window, folder)
    for tab, name in TAB_PICTURES.items():
        _fit_to_the_tab(window, tab, name)
        save_picture(window, folder / name)

    _draw_preview(window, folder)
    window.Destroy()
    _draw_battle(folder)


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
