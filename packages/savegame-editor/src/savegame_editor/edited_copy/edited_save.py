from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.resources.assignments import asset_amounts
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.save_codec import (
    SaveFile,
    decode_save,
    encode_save,
)
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.save_file.save_title import renamed


def edited_save(
    original: SaveFile, wanted: Mapping[ResourceName, int], title: str, save_id: bytes
) -> SaveFile:
    history = with_amounts(original.history, asset_amounts(wanted))

    return renamed(replace(original, history=history), title, save_id)


def write_new_save(save: SaveFile, target: Path) -> bytes:
    content = encode_save(save)
    if decode_save(content) != save:
        raise SaveFormatError("the edited save does not decode to the intended content")

    with target.open("xb") as stream:
        stream.write(content)

    written = target.read_bytes()
    if written != content:
        raise SaveFormatError(f"{target} was not written correctly, delete it")

    return written
