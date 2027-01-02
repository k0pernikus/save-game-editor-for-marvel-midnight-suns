import ctypes
import sys
import threading
import traceback
from pathlib import Path

import wx

from savegame_editor.save_folder.document_folders import document_folders
from savegame_editor.save_folder.game_folder import default_game_folder
from savegame_window.editing.checksum_helper import start_helper
from savegame_window.version import running_version
from savegame_window.window.editor_window import TITLE, EditorWindow

SHARP_ON_EVERY_SCREEN = -4


def _show_crash(error: BaseException) -> None:
    report = "".join(traceback.format_exception(error))
    wx.MessageBox(
        f"Something went wrong, and the program has to close.\n\n{report}",
        f"{TITLE} has stopped",
        wx.OK | wx.ICON_ERROR,
    )
    wx.Exit()


def _show_background_crash(crash: threading.ExceptHookArgs) -> None:
    wx.CallAfter(_show_crash, crash.exc_value or RuntimeError(crash.exc_type.__name__))


def use_sharp_text() -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.SetProcessDpiAwarenessContext(
            ctypes.c_void_p(SHARP_ON_EVERY_SCREEN)
        )


def main() -> None:
    start_helper()
    use_sharp_text()
    app = wx.App()
    app.SetAppearance(wx.App.Appearance.System)
    sys.excepthook = lambda _kind, error, _trace: _show_crash(error)
    threading.excepthook = _show_background_crash
    window = EditorWindow(
        default_game_folder(document_folders(Path.home())),
        f"{TITLE} ({running_version()})",
    )
    window.Show()
    window.open_newest()
    app.MainLoop()
