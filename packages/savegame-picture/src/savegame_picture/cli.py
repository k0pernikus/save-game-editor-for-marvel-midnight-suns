from dataclasses import replace
from pathlib import Path

import rich_click as click
import wx

from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.decks.wanted_deck import with_every_upgrade
from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.hero_stats.stat_rules import with_level
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_folder.campaign_saves import ListedSave
from savegame_picture.demo_heroes import DEMO_DECKS, DEMO_STATS, HEROES
from savegame_picture.demo_saves import CARRIED, DEMO_SAVES, OPENED, RECORDED
from savegame_picture.window_picture import PictureError, save_picture
from savegame_window.app import use_sharp_text
from savegame_window.editing.change_list import change_list
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_deck,
    with_stats,
    with_value,
)
from savegame_window.editing.progress import Progress
from savegame_window.window.editor_window import TITLE, EditorWindow
from savegame_window.window.preview_dialog import PreviewDialog

OFF_SCREEN = wx.Point(-6000, 100)
PROGRESS = Progress(
    heroes=tuple(HERO_LABELS[hero] for hero in HEROES), regions=("New York",)
)
TAB_PICTURES = {
    0: "window.png",
    3: "combat-items.png",
    4: "containers.png",
    5: "heroes.png",
}
LARGER_THAN_THE_SCREEN = wx.Size(4000, 4000)


def _demo_form() -> Form:
    return opened_form(RECORDED, CARRIED, DEMO_DECKS, DEMO_STATS)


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
    window.saves.list.when_picked = _leave_closed
    window.saves.show(DEMO_SAVES)
    window.saves.select(OPENED.path)
    window.editing.show_save(OPENED.title, form, PROGRESS)
    window.editing.show_progress(
        form, "Your original save stays as it is.", is_busy=False, can_undo=False
    )
    window.SetPosition(OFF_SCREEN)
    window.ShowWithoutActivating()

    return window


def _hidden_height(window: EditorWindow, tab: int) -> int:
    window.editing.notebook.ChangeSelection(tab)
    content = window.editing.pages[tab].list
    whole = content.GetVirtualSize()
    shown = content.GetClientSize()

    return whole.height - shown.height


def _fit_the_largest_tab(window: EditorWindow) -> None:
    size = window.GetSize()
    hidden = max(_hidden_height(window, tab) for tab in TAB_PICTURES)
    window.SetSize(wx.Size(size.width, size.height + hidden))
    if any(_hidden_height(window, tab) > 0 for tab in TAB_PICTURES):
        raise PictureError("a tab does not fit into its picture")


def _draw_preview(window: EditorWindow, folder: Path) -> None:
    dialog = PreviewDialog(window, change_list(_changed_form()))
    dialog.SetMaxSize(LARGER_THAN_THE_SCREEN)
    dialog.SetSize(window.GetSize())
    dialog.SetPosition(OFF_SCREEN)
    dialog.ShowWithoutActivating()
    save_picture(dialog, folder / "preview.png")
    dialog.Destroy()


def _draw(folder: Path) -> None:
    window = _demo_window(_demo_form())
    _fit_the_largest_tab(window)
    for tab, name in TAB_PICTURES.items():
        window.editing.notebook.ChangeSelection(tab)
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
