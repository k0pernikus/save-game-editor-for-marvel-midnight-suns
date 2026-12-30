from collections.abc import Mapping
from dataclasses import replace
from pathlib import Path

from savegame_editor.containers.container_totals import with_container_totals
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.resources.assignments import asset_amounts
from savegame_editor.resources.catalogue import CONTAINERS, RESOURCES
from savegame_editor.resources.resource import ResourceName
from savegame_editor.save_file.save_codec import (
    SaveFile,
    decode_save,
    encode_save,
)
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.save_file.save_title import SaveIdentity, identified


def edited_save(
    original: SaveFile, wanted: Mapping[ResourceName, int], identity: SaveIdentity
) -> SaveFile:
    amounts = with_amounts(original.history, asset_amounts(RESOURCES, wanted))
    history = with_container_totals(
        amounts, asset_amounts(CONTAINERS.resources, wanted)
    )

    return identified(replace(original, history=history), identity)


def write_new_save(save: SaveFile, target: Path) -> None:
    content = encode_save(save)
    if decode_save(content) != save:
        raise SaveFormatError("the edited save does not decode to the intended content")

    with target.open("xb") as stream:
        stream.write(content)

    if target.read_bytes() != content:
        raise SaveFormatError(f"{target} was not written correctly, delete it")
