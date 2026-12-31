from pathlib import Path

import rich_click as click
import wx

from savegame_editor.foundation.editor_error import EditorError
from savegame_picture.demo_saves import DEMO_SAVES, OPENED, RECORDED
from savegame_picture.window_picture import save_picture
from savegame_window.app import use_sharp_text
from savegame_window.editing.form import opened_form
from savegame_window.editing.progress import Progress
from savegame_window.window.editor_window import TITLE, EditorWindow

OFF_SCREEN = wx.Point(-6000, 100)
PROGRESS = Progress(
    heroes=("The Hunter", "Blade", "Captain Marvel"), regions=("New York",)
)


def _demo_window() -> EditorWindow:
    window = EditorWindow(Path("no-saves-are-read"), TITLE)
    form = opened_form(RECORDED, {}, [], [])
    window.saves.show(DEMO_SAVES)
    window.saves.select(OPENED.path)
    window.editing.show_save(OPENED.title, form, PROGRESS)
    window.editing.show_progress(
        form, "Your original save stays as it is.", is_busy=False, can_undo=False
    )
    window.SetPosition(OFF_SCREEN)
    window.ShowWithoutActivating()
    window.Update()

    return window


@click.command(help="Draw the picture of the editor for the README.")
@click.argument("target", type=click.Path(dir_okay=False, path_type=Path))
def cli(target: Path) -> None:
    use_sharp_text()
    app = wx.App()
    app.SetAppearance(wx.App.Appearance.Dark)
    window = _demo_window()
    try:
        save_picture(window, target)
    except EditorError as error:
        raise click.ClickException(str(error)) from error
    finally:
        window.Destroy()
