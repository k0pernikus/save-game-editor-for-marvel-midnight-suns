from collections.abc import Iterable
from dataclasses import dataclass

from savegame_editor.foundation.text_cut import cut, cut_last
from savegame_editor.save_folder.save_names import (
    SAVE_SUFFIX,
    copy_file_name,
)

MODIFIED = "_modified"
NAME_WITHOUT_LETTERS = "save"
KEPT_SYMBOLS = frozenset("_-")


@dataclass(frozen=True, slots=True)
class CopyName:
    title: str
    file_name: str


def _is_number(text: str) -> bool:
    return text.isascii() and text.isdigit()


def _original_title(title: str) -> str:
    parts = cut_last(title, f"{MODIFIED}_")
    is_a_copy = parts.matched and _is_number(parts.after.replace("_", ""))

    return parts.before if is_a_copy else title


def _file_part(title: str) -> str:
    kept = [letter for letter in title if letter.isalnum() or letter in KEPT_SYMBOLS]

    return "".join(kept) or NAME_WITHOUT_LETTERS


def _copy_number(file_name: str, file_part: str) -> str:
    named = cut(file_name, "__")
    parts = cut_last(named.after.removesuffix(SAVE_SUFFIX), "_")
    if parts.before.lower() != file_part.lower():
        return ""

    return parts.after


def modified_copy_name(title: str, existing: Iterable[str]) -> CopyName:
    file_names = list(existing)
    numbered = f"{_original_title(title)}{MODIFIED}"
    file_part = _file_part(numbered)
    texts = [_copy_number(name, file_part) for name in file_names]
    numbers = [int(text) for text in texts if _is_number(text)]
    suffix = f"_{max(numbers, default=-1) + 1:03}"

    return CopyName(
        title=f"{numbered}{suffix}",
        file_name=copy_file_name(file_names, f"{file_part}{suffix}"),
    )
