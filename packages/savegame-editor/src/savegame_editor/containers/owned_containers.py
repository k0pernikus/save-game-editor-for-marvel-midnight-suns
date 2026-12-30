from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from savegame_editor.containers.history_edits import (
    Edit,
    applied,
    grown_number,
    grown_object,
)
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.inventory_versions import inventory_versions
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    GameObject,
    read_objects,
)
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    int32_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import Property, properties

CONTAINER_CLASSES = (
    "/Script/CodaGame.GameState_Artifact",
    "/Script/CodaGame.GameState_EnemyLoot",
)
KEY_SIZE = len(id_property(ObjectId(0)))
REMOVED = b"".join(
    [
        string_bytes("bRemoved"),
        int32_bytes(0),
        string_bytes("BoolProperty"),
        int32_bytes(0),
        int32_bytes(0),
        int32_bytes(0),
        b"\x01\x00",
    ]
)


@dataclass(frozen=True, slots=True)
class ListEntry:
    inventory: GameObject
    entries: Property
    object_id: ObjectId
    template: AssetPath
    offset: int
    end: int


@dataclass(frozen=True, slots=True)
class OwnedContainer:
    entry: ListEntry
    newest: GameObject
    end_of_newest: int


def _read_key(reader: Reader) -> ObjectId:
    return ids_in(reader.take(KEY_SIZE))[0].number


def _read_entry(reader: Reader, inventory: GameObject, entries: Property) -> ListEntry:
    offset = reader.offset
    object_id = _read_key(reader)
    template = AssetPath(reader.object_path())

    return ListEntry(
        inventory=inventory,
        entries=entries,
        object_id=object_id,
        template=template,
        offset=offset,
        end=reader.offset,
    )


def _listed(history: bytes) -> Mapping[ObjectId, ListEntry]:
    listed: dict[ObjectId, ListEntry] = {}
    for inventory in reversed(inventory_versions(history)):
        for entries in properties(history, inventory.data_offset, numbered=True):
            if entries.name == "ObjectSet":
                reader = Reader(history, entries.value_offset)
                gone = {_read_key(reader) for _ in range(reader.int32())}
                new = [
                    _read_entry(reader, inventory, entries)
                    for _ in range(reader.int32())
                ]
                kept = {key: entry for key, entry in listed.items() if key not in gone}
                listed = kept | {entry.object_id: entry for entry in new}

    return listed


def owned_containers(history: bytes) -> list[OwnedContainer]:
    objects = read_objects(history)
    listed = _listed(history)
    names: dict[int, ObjectId] = {}
    newest: dict[ObjectId, OwnedContainer] = {}
    for index, item in enumerate(objects):
        if item.class_name not in CONTAINER_CLASSES:
            continue

        fields = list(properties(history, item.data_offset, numbered=True))
        object_id = _identity(history, item, fields, names)
        names[index] = object_id
        newest.pop(object_id, None)
        is_gone = any(field.name == "bRemoved" for field in fields)
        if object_id in listed and not is_gone:
            newest[object_id] = OwnedContainer(
                entry=listed[object_id], newest=item, end_of_newest=fields[-1].end
            )

    return list(newest.values())


def _identity(
    history: bytes,
    item: GameObject,
    fields: Iterable[Property],
    names: Mapping[int, ObjectId],
) -> ObjectId:
    if item.previous_version != NO_PREVIOUS_VERSION:
        return names[item.previous_version]

    found = next(field for field in fields if field.name == "ObjectID")

    return ids_in(history[found.value_offset : found.end])[0].number


def without_containers(history: bytes, unwanted: list[OwnedContainer]) -> bytes:
    lists = {owned.entry.entries: owned.entry.inventory for owned in unwanted}
    edits: list[Edit] = []
    for entries, inventory in lists.items():
        taken = [owned.entry for owned in unwanted if owned.entry.entries == entries]
        shrunk = -sum(entry.end - entry.offset for entry in taken)
        gone_keys = Reader(history, entries.value_offset).int32()
        count_offset = entries.value_offset + INT32_SIZE + gone_keys * KEY_SIZE
        edits += [
            grown_object(history, inventory, shrunk),
            grown_number(history, entries.size_offset, shrunk),
            grown_number(history, count_offset, -len(taken)),
            *[
                Edit(offset=entry.offset, replaced=entry.end - entry.offset, data=b"")
                for entry in taken
            ],
        ]

    for owned in unwanted:
        edits += [
            grown_object(history, owned.newest, len(REMOVED)),
            Edit(offset=owned.end_of_newest, replaced=0, data=REMOVED),
        ]

    return applied(history, edits)
