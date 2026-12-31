from collections.abc import Sequence
from dataclasses import dataclass

from savegame_editor.containers.history_edits import (
    Edit,
    applied,
    grown_number,
    grown_object,
)
from savegame_editor.containers.kits import KitObject, ObjectId
from savegame_editor.containers.object_ids import (
    FoundId,
    id_property,
    ids_in,
    object_id_of,
)
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.inventory_versions import inventory_versions
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    OBJECT_COUNT_OFFSET,
    GameObject,
    InventoryError,
    read_objects,
)
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    int32_bytes,
    int64_bytes,
    name_bytes,
    path_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_bytes import (
    number_property,
    struct_property,
)
from savegame_editor.unreal_format.property_tags import (
    GUID_SIZE,
    Property,
    find_property,
    properties,
)

END_NAME = name_bytes("None")


@dataclass(frozen=True, slots=True)
class FrameStates:
    frame: int
    result: int
    states: Property
    results: Property
    element_size_offset: int


@dataclass(frozen=True, slots=True)
class NewObject:
    item: KitObject
    object_id: ObjectId
    data: bytes


@dataclass(frozen=True, slots=True)
class ListedGroup:
    template: AssetPath
    objects: tuple[NewObject, ...]


@dataclass(frozen=True, slots=True)
class Placement:
    objects: tuple[GameObject, ...]
    inventory: GameObject
    inventory_id: ObjectId
    frame_states: FrameStates
    counter: Property
    next_id: FoundId


def _table_end(history: bytes) -> int:
    reader = Reader(history, OBJECT_COUNT_OFFSET)
    for _ in range(reader.int32()):
        reader.string()
        reader.skip(4 * INT32_SIZE)

    return reader.offset


def _frame_of(history: bytes, index: int) -> int:
    reader = Reader(history, OBJECT_COUNT_OFFSET + INT32_SIZE)
    for _ in range(index):
        reader.string()
        reader.skip(4 * INT32_SIZE)

    reader.string()

    return reader.int32()


def _frame_states(
    history: bytes, objects: list[GameObject], inventory: int
) -> FrameStates:
    frame = _frame_of(history, inventory)
    results = find_property(
        history, "Results", objects[frame].data_offset, numbered=True
    )
    entry = _state_entry(
        object_id_of(history, objects[inventory].data_offset), inventory
    )
    reader = Reader(history, results.value_offset)
    count = reader.int32()
    reader.name(numbered=True)
    reader.name(numbered=True)
    element_size_offset = reader.offset
    reader.skip(2 * INT32_SIZE)
    reader.name(numbered=True)
    reader.skip(GUID_SIZE + 1)
    for result in range(count):
        found = list(properties(history, reader.offset, numbered=True))
        reader.offset = found[-1].end + len(END_NAME)
        holding = [
            state
            for state in found
            if state.name == "GameStates"
            and entry in history[state.value_offset : state.end]
        ]
        if holding:
            return FrameStates(
                frame=frame,
                result=result,
                states=holding[0],
                results=results,
                element_size_offset=element_size_offset,
            )

    raise InventoryError("the inventory is missing in the history of this save")


def _state_entry(object_id: ObjectId, index: int) -> bytes:
    return id_property(object_id) + int32_bytes(index)


def grown_map(
    history: bytes, target: Property, entries: bytes, count: int
) -> list[Edit]:
    if Reader(history, target.value_offset).int32() != 0:
        raise InventoryError("a list with removed entries cannot take a container")

    return [
        grown_number(history, target.size_offset, len(entries)),
        grown_number(history, target.value_offset + INT32_SIZE, count),
        Edit(offset=target.end, replaced=0, data=entries),
    ]


def owner_field(owner: ObjectId) -> bytes:
    return struct_property("OwnerID", "StateObjectID", id_property(owner))


def with_field(data: bytes, name: str, field: bytes, *, before: str) -> bytes:
    if name in {found.name for found in properties(data, 0, numbered=True)}:
        raise InventoryError(f"{name} is already set in a new object")

    at = data.index(name_bytes(before))

    return data[:at] + field + data[at:]


def _with_result_index(data: bytes, result: int) -> bytes:
    if result == 0:
        return data

    field = number_property("ResultIndex", result)

    return with_field(data, "ResultIndex", field, before="bReadOnly")


def placement(history: bytes) -> Placement:
    objects = read_objects(history)
    inventory = objects.index(inventory_versions(history)[-1])
    counter = find_property(
        history, "NextObjectID", objects[0].data_offset, numbered=True
    )

    return Placement(
        objects=tuple(objects),
        inventory=objects[inventory],
        inventory_id=object_id_of(history, objects[inventory].data_offset),
        frame_states=_frame_states(history, objects, inventory),
        counter=counter,
        next_id=ids_in(history[counter.value_offset : counter.end])[0],
    )


def added_object_edits(
    history: bytes, place: Placement, new: Sequence[NewObject]
) -> list[Edit]:
    target = place.frame_states
    objects = place.objects
    table = b"".join(
        string_bytes(entry.item.class_name)
        + int32_bytes(target.frame)
        + int32_bytes(0)
        + int32_bytes(entry.item.native_size)
        + int32_bytes(NO_PREVIOUS_VERSION)
        for entry in new
    )
    states = b"".join(
        _state_entry(entry.object_id, len(objects) + number)
        for number, entry in enumerate(new)
    )
    stored = [_with_result_index(entry.data, target.result) for entry in new]

    return [
        grown_number(history, OBJECT_COUNT_OFFSET, len(new)),
        Edit(offset=_table_end(history), replaced=0, data=table),
        grown_number(
            history, place.counter.value_offset + place.next_id.offset, len(new)
        ),
        grown_object(history, objects[target.frame], len(states)),
        grown_number(history, target.results.size_offset, len(states)),
        grown_number(history, target.element_size_offset, len(states)),
        *grown_map(history, target.states, states, len(new)),
        Edit(
            offset=len(history),
            replaced=0,
            data=b"".join(int64_bytes(len(data)) + data for data in stored),
        ),
    ]


def with_listed_groups(
    history: bytes, place: Placement, groups: Sequence[ListedGroup]
) -> bytes:
    owned = b"".join(
        id_property(group.objects[0].object_id) + path_bytes(group.template)
        for group in groups
    )
    owned_objects = find_property(
        history, "ObjectSet", place.inventory.data_offset, numbered=True
    )

    return applied(
        history,
        [
            *added_object_edits(
                history, place, [item for group in groups for item in group.objects]
            ),
            grown_object(history, place.inventory, len(owned)),
            *grown_map(history, owned_objects, owned, len(groups)),
        ],
    )
