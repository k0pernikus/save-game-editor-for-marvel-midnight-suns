from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.containers.kits import ObjectId
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    int32_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import find_property

ID_TAG = b"".join(
    [
        string_bytes("ID"),
        int32_bytes(0),
        string_bytes("IntProperty"),
        int32_bytes(0),
        int32_bytes(INT32_SIZE),
        int32_bytes(0),
        b"\x00",
    ]
)


@dataclass(frozen=True, slots=True)
class FoundId:
    offset: int
    number: ObjectId


def id_property(object_id: ObjectId) -> bytes:
    return ID_TAG + int32_bytes(object_id) + string_bytes("None") + int32_bytes(0)


def ids_in(data: bytes) -> list[FoundId]:
    found: list[FoundId] = []
    at = data.find(ID_TAG)
    while at != -1:
        offset = at + len(ID_TAG)
        number = Reader(data, offset).int32()
        found.append(FoundId(offset=offset, number=ObjectId(number)))
        at = data.find(ID_TAG, offset)

    return found


def object_id_of(history: bytes, data_offset: int) -> ObjectId:
    found = find_property(history, "ObjectID", data_offset, numbered=True)

    return ids_in(history[found.value_offset : found.end])[0].number


def with_ids(data: bytes, new_ids: Mapping[ObjectId, ObjectId]) -> bytes:
    changed = bytearray(data)
    for found in ids_in(data):
        if found.number > 0:
            end = found.offset + INT32_SIZE
            changed[found.offset : end] = int32_bytes(new_ids[found.number])

    return bytes(changed)
