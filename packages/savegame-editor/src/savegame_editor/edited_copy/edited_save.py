from dataclasses import replace
from pathlib import Path
from random import SystemRandom

from savegame_editor.containers.container_totals import (
    with_container_totals,
    with_shuffled_containers,
)
from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.decks.misplaced_modifications import (
    with_repaired_modifications,
)
from savegame_editor.edited_copy.wanted_changes import WantedChanges
from savegame_editor.hero_stats.stat_edits import with_stats
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.resources.assignments import asset_amounts
from savegame_editor.resources.catalogue import CONTAINERS, RESOURCES
from savegame_editor.save_file.save_codec import (
    SaveFile,
    decode_save,
    encode_save,
)
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.save_file.save_title import SaveIdentity, identified


def _with_contents(history: bytes, wanted: WantedChanges) -> bytes:
    if wanted.contents == "kept":
        return history

    return with_shuffled_containers(
        history, [container.asset for container in CONTAINERS.resources]
    )


def _with_modifications(history: bytes, wanted: WantedChanges) -> bytes:
    if wanted.modifications == "kept":
        return history

    return with_repaired_modifications(history, SystemRandom())


def edited_save(
    original: SaveFile, wanted: WantedChanges, identity: SaveIdentity
) -> SaveFile:
    amounts = with_amounts(original.history, asset_amounts(RESOURCES, wanted.amounts))
    decks = with_decks(amounts, wanted.decks, SystemRandom())
    history = with_container_totals(
        _with_contents(
            _with_modifications(with_stats(decks, wanted.stats), wanted), wanted
        ),
        asset_amounts(CONTAINERS.resources, wanted.amounts),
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
