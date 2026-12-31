from collections.abc import Collection, Mapping, Sequence

from small_history import (
    COLLECTION,
    END_OF_OBJECT,
    FIRST_INVENTORY,
    NEXT_ID,
    SmallObject,
    id_field,
    results,
    stored,
)

from savegame_editor.combat_items.item_edits import GEAR, item_like_the_example
from savegame_editor.combat_items.owned_items import GEAR_CLASS
from savegame_editor.containers.hero_maps import (
    EQUIPPED_FIELD,
    FOUND,
    FOUND_FIELD,
    OWNED,
    SLOTS,
)
from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import CARETAKER, ObjectId
from savegame_editor.containers.object_ids import id_property, ids_in, with_ids
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.resources.combat_items import ITEMS, ITEMS_BY_ASSET
from savegame_editor.unreal_format.byte_reader import name_bytes, path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_ID,
    BY_PATH,
    END_OF_STRUCT,
    ChangedMap,
    map_bytes,
)
from savegame_editor.unreal_format.property_bytes import struct_property

CARETAKER_ID = ObjectId(2)
FIRST_ITEM = 10
SEEN = FOUND.replace(OWNED, b"")


def asset_of(label: str) -> AssetPath:
    return next(item.resource.asset for item in ITEMS if item.resource.label == label)


def labels(amounts: Mapping[AssetPath, int]) -> dict[str, int]:
    return {
        ITEMS_BY_ASSET[asset].resource.label: amount
        for asset, amount in amounts.items()
        if amount
    }


def _gear(number: int, label: str, owner: ObjectId) -> SmallObject:
    item = item_like_the_example(ITEMS_BY_ASSET[asset_of(label)])
    linked = {found.number for found in ids_in(item.data) if found.number > 0}
    new_ids = dict.fromkeys(linked, owner) | {
        item.object_id: ObjectId(number),
    }

    return SmallObject(
        class_name=GEAR_CLASS, previous_version=-1, data=with_ids(item.data, new_ids)
    )


def _template_name(name: str) -> bytes:
    value = name_bytes(name)

    return b"".join(
        [
            name_bytes("TemplateName_DEBUG"),
            name_bytes("NameProperty"),
            len(value).to_bytes(4, "little"),
            bytes(4),
            b"\x00",
            value,
        ]
    )


def item_history(
    in_the_inventory: Sequence[str], carried: str, seen: Collection[str]
) -> bytes:
    numbers = {
        FIRST_ITEM + place: label for place, label in enumerate(in_the_inventory)
    }
    carried_id = FIRST_ITEM + len(in_the_inventory)
    slot = "EquipmentSlot_Item1"
    listed = ChangedMap(
        shape=BY_ID,
        entries={id_property(ObjectId(number)): path_bytes(GEAR) for number in numbers},
    )
    equipped = ChangedMap(
        shape=BY_PATH,
        entries={
            path_bytes(f"{SLOTS}/{slot}.{slot}"): struct_property(
                "ItemId", "StateObjectID", id_property(ObjectId(carried_id))
            )
            + END_OF_STRUCT,
        },
    )
    known = ChangedMap(
        shape=BY_PATH,
        entries={
            **{
                path_bytes(asset_of(label)): FOUND
                for label in (*in_the_inventory, carried)
            },
            **{path_bytes(asset_of(label)): SEEN for label in seen},
        },
    )

    return stored(
        [
            SmallObject(
                "/Script/TurnBasedCore.GameStateHistory",
                -1,
                id_field("NextObjectID", NEXT_ID) + END_OF_OBJECT,
            ),
            SmallObject(
                "/Script/TurnBasedCore.GameStateFrame",
                -1,
                results(
                    {
                        COLLECTION: FIRST_INVENTORY,
                    }
                )
                + END_OF_OBJECT,
            ),
            SmallObject(
                INVENTORY_CLASS,
                -1,
                id_field("ObjectID", COLLECTION)
                + map_bytes("ObjectSet", listed)
                + END_OF_OBJECT,
            ),
            SmallObject(
                HERO_CLASS,
                -1,
                id_field("ObjectID", CARETAKER_ID)
                + _template_name(CARETAKER)
                + map_bytes(EQUIPPED_FIELD, equipped)
                + map_bytes(FOUND_FIELD, known)
                + END_OF_OBJECT,
            ),
            *[_gear(number, label, COLLECTION) for number, label in numbers.items()],
            _gear(carried_id, carried, CARETAKER_ID),
        ]
    )
