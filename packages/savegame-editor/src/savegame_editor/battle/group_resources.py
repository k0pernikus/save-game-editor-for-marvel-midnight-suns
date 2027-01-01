from collections.abc import Iterator
from dataclasses import dataclass

from savegame_editor.containers.history_edits import Edit, grown_object
from savegame_editor.containers.object_versions import ObjectVersion
from savegame_editor.unreal_format.byte_reader import INT32_SIZE, Reader, int32_bytes
from savegame_editor.unreal_format.changed_map import END_OF_STRUCT
from savegame_editor.unreal_format.property_bytes import (
    number_property,
    struct_property,
)
from savegame_editor.unreal_format.property_tags import properties

RESOURCES_FIELD = "GroupResources"
RESOURCE_STRUCT = "CodaGroupResource"
AMOUNT_FIELD = "Amount"
ENERGY = 0
HEROISM = 1
MOVES_FIELD = "NumGroupFreeActionsAvailable"
REDRAWS_FIELD = "NumFreeDiscardsThisTurn"
EXTRA_REDRAWS_FIELD = "NumBonusFreeDiscards"


@dataclass(frozen=True, slots=True)
class StoredResource:
    start: int
    end: int
    value: bytes


def _stored(
    history: bytes, version: ObjectVersion, resource: int
) -> Iterator[StoredResource]:
    start = version.item.data_offset
    for found in version.fields:
        place = Reader(history, found.size_offset + INT32_SIZE).int32()
        if found.name == RESOURCES_FIELD and place == resource:
            yield StoredResource(
                start=start,
                end=found.end,
                value=history[found.value_offset : found.end],
            )

        start = found.end


def amounts_in(history: bytes, version: ObjectVersion, resource: int) -> Iterator[int]:
    for stored in _stored(history, version, resource):
        for field in properties(stored.value, 0, numbered=True):
            if field.name == AMOUNT_FIELD:
                yield Reader(stored.value, field.value_offset).int32()


def _with_amount(value: bytes, amount: int) -> bytes:
    for field in properties(value, 0, numbered=True):
        if field.name == AMOUNT_FIELD:
            before = value[: field.value_offset]

            return before + int32_bytes(amount) + value[field.end :]

    fields = value.removesuffix(END_OF_STRUCT)

    return fields + number_property(AMOUNT_FIELD, amount) + END_OF_STRUCT


def amount_edits(
    history: bytes, version: ObjectVersion, resource: int, amount: int
) -> list[Edit]:
    end = version.fields[-1].end
    new = StoredResource(start=end, end=end, value=END_OF_STRUCT)
    stored = next(_stored(history, version, resource), new)
    data = struct_property(
        RESOURCES_FIELD, RESOURCE_STRUCT, _with_amount(stored.value, amount), resource
    )
    size = stored.end - stored.start

    return [
        grown_object(history, version.item, len(data) - size),
        Edit(offset=stored.start, replaced=size, data=data),
    ]
