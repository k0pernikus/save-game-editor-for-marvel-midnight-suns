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
HEROISM = 1


@dataclass(frozen=True, slots=True)
class StoredResource:
    start: int
    end: int
    value: bytes


def _stored_heroism(history: bytes, version: ObjectVersion) -> Iterator[StoredResource]:
    start = version.item.data_offset
    for found in version.fields:
        place = Reader(history, found.size_offset + INT32_SIZE).int32()
        if found.name == RESOURCES_FIELD and place == HEROISM:
            yield StoredResource(
                start=start,
                end=found.end,
                value=history[found.value_offset : found.end],
            )

        start = found.end


def heroism_in(history: bytes, version: ObjectVersion) -> Iterator[int]:
    for stored in _stored_heroism(history, version):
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


def heroism_edits(history: bytes, version: ObjectVersion, heroism: int) -> list[Edit]:
    end = version.fields[-1].end
    new = StoredResource(start=end, end=end, value=END_OF_STRUCT)
    stored = next(_stored_heroism(history, version), new)
    data = struct_property(
        RESOURCES_FIELD, RESOURCE_STRUCT, _with_amount(stored.value, heroism), HEROISM
    )
    size = stored.end - stored.start

    return [
        grown_object(history, version.item, len(data) - size),
        Edit(offset=stored.start, replaced=size, data=data),
    ]
