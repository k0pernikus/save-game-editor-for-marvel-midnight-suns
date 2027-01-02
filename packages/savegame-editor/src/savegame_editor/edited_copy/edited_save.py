from dataclasses import replace
from pathlib import Path
from random import SystemRandom

from savegame_editor.battle.hand_edits import with_hand
from savegame_editor.combat_items.equipment import with_equipment
from savegame_editor.combat_items.item_edits import with_item_totals
from savegame_editor.containers.container_totals import (
    with_container_totals,
    with_shuffled_containers,
)
from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.edited_copy.wanted_changes import WantedChanges
from savegame_editor.hero_stats.stat_edits import with_stats
from savegame_editor.hunter_gear.gear_edits import with_hunter_gear
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.paintings.gallery_edits import with_gallery
from savegame_editor.resources.assignments import asset_amounts
from savegame_editor.resources.catalogue import COMBAT_ITEMS, CONTAINERS, RESOURCES
from savegame_editor.room_upgrades.upgrade_edits import with_upgrades
from savegame_editor.save_file.save_codec import (
    SaveFile,
    decode_save,
    encode_save,
)
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.save_file.save_title import SaveIdentity, identified
from savegame_editor.wardrobe.wardrobe_edits import with_wardrobe


def _with_containers(history: bytes, wanted: WantedChanges) -> bytes:
    totals = asset_amounts(CONTAINERS.resources, wanted.amounts)
    if wanted.contents == "kept":
        return with_container_totals(history, totals)

    kinds = [container.asset for container in CONTAINERS.resources]

    return with_shuffled_containers(history, kinds, totals)


def edited_save(
    original: SaveFile, wanted: WantedChanges, identity: SaveIdentity
) -> SaveFile:
    amounts = with_amounts(original.history, asset_amounts(RESOURCES, wanted.amounts))
    rooms = with_gallery(with_upgrades(amounts, wanted.upgrades), wanted.gallery)
    dressed = with_wardrobe(rooms, wanted.wardrobe)
    decks = with_decks(dressed, wanted.decks, SystemRandom())
    worn = with_hunter_gear(decks, wanted.gear)
    items = with_item_totals(
        with_stats(worn, wanted.stats),
        asset_amounts(COMBAT_ITEMS.resources, wanted.amounts),
    )
    equipped = with_equipment(items, wanted.equipment)
    history = with_hand(_with_containers(equipped, wanted), wanted.hand)

    return identified(replace(original, history=history), identity)


def write_new_save(save: SaveFile, target: Path) -> None:
    content = encode_save(save)
    if decode_save(content) != save:
        raise SaveFormatError("the edited save does not decode to the intended content")

    with target.open("xb") as stream:
        stream.write(content)

    if target.read_bytes() != content:
        raise SaveFormatError(f"{target} was not written correctly, delete it")
