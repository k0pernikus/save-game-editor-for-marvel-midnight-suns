from concurrent.futures import Executor, Future, InterpreterPoolExecutor
from functools import cache

from savegame_editor.save_file.save_codec import check_save
from savegame_editor.save_file.save_layout import split_save


@cache
def _helper() -> Executor:
    return InterpreterPoolExecutor(max_workers=1)


def start_helper() -> None:
    _helper().submit(split_save, b"")


def checked_beside(content: bytes) -> Future[None]:
    return _helper().submit(check_save, content)
