from collections.abc import Iterable
from pathlib import Path

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.foundation.text_cut import cut

MANUAL_SAVE_PREFIX = "ManualSave_"
SAVE_SUFFIX = ".sav"


class SaveNameError(EditorError):
    pass


def matching_save(saves: Iterable[Path], text: str) -> Path:
    candidates = list(saves)
    exact = [save for save in candidates if cut(save.stem, "__").after == text]
    partial = [save for save in candidates if text.lower() in save.stem.lower()]
    found = exact or partial
    if len(found) != 1:
        names = ", ".join(save.stem for save in found)
        raise SaveNameError(f"{text!r} matches {len(found)} saves: {names}")

    return found[0]


def _slot_text(file_name: str) -> str:
    prefix = cut(file_name, MANUAL_SAVE_PREFIX)

    return cut(prefix.after, "_").before


def copy_file_name(existing: Iterable[str], name: str) -> str:
    slots = [_slot_text(file_name) for file_name in existing]
    numbers = [int(slot) for slot in slots if slot.isascii() and slot.isdigit()]
    slot = max(numbers, default=-1) + 1

    return f"{MANUAL_SAVE_PREFIX}{slot}__{name}{SAVE_SUFFIX}"
