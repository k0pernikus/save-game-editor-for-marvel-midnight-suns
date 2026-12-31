import ctypes
import os
import sys
import traceback

ERROR = 0x10


def _show(problem: str) -> None:
    if sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(
            None, problem, "The savegame editor has stopped", ERROR
        )


def _run() -> None:
    from savegame_window.app import main

    main()


problem = ""
try:
    _run()
finally:
    if sys.exception():
        problem = traceback.format_exc()
        _show(problem)

    os._exit(bool(problem))
