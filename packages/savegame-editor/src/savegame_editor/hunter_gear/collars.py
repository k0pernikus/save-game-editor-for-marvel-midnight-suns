from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.containers.added_objects import (
    NewObject,
    owner_field,
    with_field,
)
from savegame_editor.containers.kits import ObjectId, read_kit
from savegame_editor.containers.nested_text import with_text
from savegame_editor.containers.object_ids import with_ids
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    int32_bytes,
    path_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import find_property, with_value

TEMPLATE_FIELD = "MyTemplate"
ABILITIES = "/Game/Coda/Templates/Abilities/Heroes/Hunter/Collars"
RARITY_PATH = "/Game/Coda/Templates/Items/Rarities"
CARDS_FIELD = "StatValues"
EXAMPLE = "Balanced"


@dataclass(frozen=True, slots=True)
class CollarKind:
    rarity: int
    cards_to_charge: int


KINDS: Mapping[str, CollarKind] = {
    "Balanced": CollarKind(rarity=1, cards_to_charge=4),
    "Ivory": CollarKind(rarity=1, cards_to_charge=3),
    "Obsidian": CollarKind(rarity=1, cards_to_charge=3),
    "Paragon": CollarKind(rarity=2, cards_to_charge=5),
    "Renegade": CollarKind(rarity=2, cards_to_charge=5),
    "Unity": CollarKind(rarity=2, cards_to_charge=3),
}


def _ability(kind: str) -> AssetPath:
    return asset_in(ABILITIES, asset=f"Passive_HR_HNTR_{kind}Collar")


def collar_bytes(collar: AssetPath) -> bytes:
    kind = cut_last(collar, "_").after
    rarity = asset_in(RARITY_PATH, asset=f"Rarity{KINDS[kind].rarity}")
    values = {
        "Rarity": path_bytes(rarity),
        TEMPLATE_FIELD: path_bytes(collar),
        "TemplateName_DEBUG": string_bytes(cut_last(collar, ".").after)
        + int32_bytes(0),
    }
    example = read_kit("Collar", "savegame_editor.hunter_gear").objects[0]
    data = with_text(example.data, _ability(EXAMPLE), _ability(kind))
    cards = find_property(data, CARDS_FIELD, 0, numbered=True)
    values[CARDS_FIELD] = data[
        cards.value_offset : cards.end - INT32_SIZE
    ] + int32_bytes(KINDS[kind].cards_to_charge)
    for name, value in values.items():
        data = with_value(data, find_property(data, name, 0, numbered=True), value)

    return data


def new_collar(collar: AssetPath, object_id: ObjectId, owner: ObjectId) -> NewObject:
    example = read_kit("Collar", "savegame_editor.hunter_gear").objects[0]
    data = with_field(
        with_ids(
            collar_bytes(collar),
            {
                example.object_id: object_id,
            },
        ),
        "OwnerID",
        owner_field(owner),
        before=TEMPLATE_FIELD,
    )

    return NewObject(item=example, object_id=object_id, data=data)
