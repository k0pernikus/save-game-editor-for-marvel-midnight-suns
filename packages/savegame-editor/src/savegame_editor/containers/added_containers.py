from collections.abc import Collection, Iterator, Mapping
from dataclasses import dataclass
from random import Random

from savegame_editor.containers.history_edits import (
    Edit,
    applied,
    grown_number,
    grown_object,
)
from savegame_editor.containers.kits import PLAYER, HeroName, Kit, KitObject, ObjectId
from savegame_editor.containers.object_ids import (
    id_property,
    ids_in,
    object_id_of,
    with_ids,
)
from savegame_editor.containers.rolled_kits import rolled_kit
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
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    GUID_SIZE,
    Property,
    find_property,
    properties,
)

PLAYER_CLASS = "/Script/CodaGame.GameState_CodaPlayerCharacter"
HEADQUARTERS_CLASS = "/Script/CodaGame.GameState_HeroHeadquarters"
HERO_CLASS = "/Script/CodaGame.GameState_CodaCharacter"
END_NAME = string_bytes("None") + int32_bytes(0)
BEFORE_RESULT_INDEX = string_bytes("bReadOnly") + int32_bytes(0)
BEFORE_OWNER = string_bytes("MyTemplate") + int32_bytes(0)


@dataclass(frozen=True, slots=True)
class FrameStates:
    frame: int
    result: int
    states: Property
    results: Property
    element_size_offset: int


@dataclass(frozen=True, slots=True)
class Destination:
    owner: ObjectId
    heroes: Mapping[HeroName, ObjectId]
    result: int


@dataclass(frozen=True, slots=True)
class NewObject:
    item: KitObject
    object_id: ObjectId
    data: bytes


@dataclass(frozen=True, slots=True)
class NewContainer:
    template: AssetPath
    objects: tuple[NewObject, ...]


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


def _roster(history: bytes, objects: list[GameObject]) -> Collection[ObjectId]:
    rosters = [
        found
        for item in objects
        if item.class_name == HEADQUARTERS_CLASS
        for found in properties(history, item.data_offset, numbered=True)
        if found.name == "CharacterRoster"
    ]
    if not rosters:
        raise InventoryError("this save has no list of heroes yet")

    newest = rosters[-1]
    members = ids_in(history[newest.value_offset : newest.end])

    return {member.number for member in members}


def _hero_ids(history: bytes, objects: list[GameObject]) -> Mapping[HeroName, ObjectId]:
    roster = _roster(history, objects)
    first_versions = [
        item for item in objects if item.previous_version == NO_PREVIOUS_VERSION
    ]
    players = [item for item in first_versions if item.class_name == PLAYER_CLASS]
    heroes = {
        _template_name(history, item): object_id_of(history, item.data_offset)
        for item in first_versions
        if item.class_name == HERO_CLASS
    }
    recruited = {name: number for name, number in heroes.items() if number in roster}

    return recruited | {
        PLAYER: object_id_of(history, players[-1].data_offset),
    }


def _template_name(history: bytes, item: GameObject) -> HeroName:
    found = find_property(
        history, "TemplateName_DEBUG", item.data_offset, numbered=True
    )

    return HeroName(Reader(history, found.value_offset).string())


def _with_owner(data: bytes, owner: ObjectId) -> bytes:
    at = data.index(BEFORE_OWNER)
    value = id_property(owner)
    field = b"".join(
        [
            string_bytes("OwnerID"),
            int32_bytes(0),
            string_bytes("StructProperty"),
            int32_bytes(0),
            int32_bytes(len(value)),
            int32_bytes(0),
            string_bytes("StateObjectID"),
            int32_bytes(0),
            bytes(GUID_SIZE + 1),
            value,
        ]
    )

    return data[:at] + field + data[at:]


def _with_result_index(data: bytes, result: int) -> bytes:
    if result == 0:
        return data

    at = data.index(BEFORE_RESULT_INDEX)
    field = b"".join(
        [
            string_bytes("ResultIndex"),
            int32_bytes(0),
            string_bytes("IntProperty"),
            int32_bytes(0),
            int32_bytes(INT32_SIZE),
            int32_bytes(0),
            b"\x00",
            int32_bytes(result),
        ]
    )

    return data[:at] + field + data[at:]


def _new_container(
    template: AssetPath,
    kit: Kit,
    first_id: int,
    destination: Destination,
) -> NewContainer:
    own_ids = {
        item.object_id: ObjectId(first_id + number)
        for number, item in enumerate(kit.objects)
    }
    hero_ids = {number: destination.heroes[hero] for number, hero in kit.heroes.items()}

    moved = [with_ids(item.data, own_ids | hero_ids) for item in kit.objects]
    owned = [
        _with_owner(moved[0], destination.owner),
        *moved[1:],
    ]

    return NewContainer(
        template=template,
        objects=tuple(
            NewObject(
                item=item,
                object_id=own_ids[item.object_id],
                data=_with_result_index(data, destination.result),
            )
            for item, data in zip(kit.objects, owned, strict=True)
        ),
    )


def _new_containers(
    wanted: Mapping[AssetPath, int],
    next_id: int,
    destination: Destination,
    chance: Random,
) -> Iterator[NewContainer]:
    first_id = next_id
    for template, amount in wanted.items():
        for _ in range(amount):
            kit = rolled_kit(template, destination.heroes.keys(), chance)
            yield _new_container(template, kit, first_id, destination)
            first_id += len(kit.objects)


def _grown_map(
    history: bytes, target: Property, entries: bytes, count: int
) -> list[Edit]:
    if Reader(history, target.value_offset).int32() != 0:
        raise InventoryError("a list with removed entries cannot take a container")

    return [
        grown_number(history, target.size_offset, len(entries)),
        grown_number(history, target.value_offset + INT32_SIZE, count),
        Edit(offset=target.end, replaced=0, data=entries),
    ]


def with_containers(
    history: bytes, wanted: Mapping[AssetPath, int], chance: Random
) -> bytes:
    if not any(wanted.values()):
        return history

    objects = read_objects(history)
    inventory = objects.index(inventory_versions(history)[-1])
    place = _frame_states(history, objects, inventory)
    counter = find_property(
        history, "NextObjectID", objects[0].data_offset, numbered=True
    )
    next_id = ids_in(history[counter.value_offset : counter.end])[0]
    destination = Destination(
        owner=object_id_of(history, objects[inventory].data_offset),
        heroes=_hero_ids(history, objects),
        result=place.result,
    )
    added = list(_new_containers(wanted, next_id.number, destination, chance))
    new = [item for container in added for item in container.objects]
    table = b"".join(
        string_bytes(entry.item.class_name)
        + int32_bytes(place.frame)
        + int32_bytes(0)
        + int32_bytes(entry.item.native_size)
        + int32_bytes(NO_PREVIOUS_VERSION)
        for entry in new
    )
    states = b"".join(
        _state_entry(entry.object_id, len(objects) + number)
        for number, entry in enumerate(new)
    )
    owned = b"".join(
        id_property(container.objects[0].object_id)
        + int32_bytes(-1)
        + string_bytes(container.template)
        + int32_bytes(0)
        + int32_bytes(0)
        for container in added
    )
    owned_objects = find_property(
        history, "ObjectSet", objects[inventory].data_offset, numbered=True
    )

    return applied(
        history,
        [
            grown_number(history, OBJECT_COUNT_OFFSET, len(new)),
            Edit(offset=_table_end(history), replaced=0, data=table),
            grown_number(history, counter.value_offset + next_id.offset, len(new)),
            grown_object(history, objects[place.frame], len(states)),
            grown_number(history, place.results.size_offset, len(states)),
            grown_number(history, place.element_size_offset, len(states)),
            *_grown_map(history, place.states, states, len(new)),
            grown_object(history, objects[inventory], len(owned)),
            *_grown_map(history, owned_objects, owned, len(added)),
            Edit(
                offset=len(history),
                replaced=0,
                data=b"".join(
                    int64_bytes(len(entry.data)) + entry.data for entry in new
                ),
            ),
        ],
    )
