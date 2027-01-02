from collections.abc import Collection, Mapping
from dataclasses import replace

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import id_property
from savegame_editor.containers.object_versions import ObjectVersion
from savegame_editor.inventory.object_table import NO_PREVIOUS_VERSION
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_ID,
    END_OF_STRUCT,
    changed_map_in,
    map_bytes,
    with_entries,
    without_entries,
)
from savegame_editor.unreal_format.property_bytes import (
    object_property,
    struct_property,
)

COLLECTION_FIELD = "ObjectSet"


def slot_entry(object_id: ObjectId, template: str) -> bytes:
    return b"".join(
        [
            struct_property("ItemId", "StateObjectID", id_property(object_id)),
            object_property("ItemTemplate", template),
            END_OF_STRUCT,
        ]
    )


def collection_fields(
    history: bytes,
    inventory: ObjectVersion,
    listed: Mapping[ObjectId, str],
    gone: Collection[ObjectId],
) -> Mapping[str, bytes]:
    if not listed and not gone:
        return {}

    current = changed_map_in(history, inventory.fields, COLLECTION_FIELD, BY_ID)
    changed = with_entries(
        without_entries(current, tuple(id_property(number) for number in gone)),
        {id_property(number): path_bytes(path) for number, path in listed.items()},
    )
    if inventory.item.previous_version == NO_PREVIOUS_VERSION:
        changed = replace(changed, removed=())

    return {
        COLLECTION_FIELD: map_bytes(COLLECTION_FIELD, changed),
    }
