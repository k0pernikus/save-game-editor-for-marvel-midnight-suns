from collections.abc import Iterable, Mapping
from struct import unpack_from

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_ids import id_property
from savegame_editor.unreal_format.byte_reader import name_bytes
from savegame_editor.unreal_format.changed_map import (
    END_OF_STRUCT,
    ChangedMap,
    MapShape,
    map_bytes,
    read_changed_map,
)
from savegame_editor.unreal_format.property_bytes import (
    bool_property,
    enum_property,
    float_property,
    struct_property,
    structs_property,
)
from savegame_editor.unreal_format.property_tags import (
    Property,
    find_property,
    properties,
    with_value,
)

STATS_FIELD = "StatData"
STATS_STRUCT = "StatCapableData"
VALUES_FIELD = "StatValues"
BY_STAT = MapShape(key="EnumProperty", value="StructProperty")
HEALTH = name_bytes("ECharStatType::HP")
BLOCK = name_bytes("ECharStatType::Block")
NO_SOURCE = ObjectId(0)


def stat_entries(stat_data: bytes) -> Mapping[bytes, bytes]:
    found = find_property(stat_data, VALUES_FIELD, 0, numbered=True)

    return read_changed_map(stat_data, found, BY_STAT).entries


def _float_field(entry: bytes, name: str) -> Property:
    return find_property(entry, name, 0, numbered=True)


def number_in(entry: bytes, name: str) -> float:
    (number,) = unpack_from("<f", entry, _float_field(entry, name).value_offset)

    return float(number)


def _with_number(entry: bytes, name: str, number: float) -> bytes:
    found = _float_field(entry, name)
    stored = float_property(name, number)

    return with_value(entry, found, stored[-found.size :])


def health_entry(entry: bytes, health: float) -> bytes:
    return _with_number(entry, "CurrentValue", health)


def _block_sources(block: int) -> Iterable[bytes]:
    if block == 0:
        return ()

    change = b"".join(
        [
            struct_property("SourceID", "StateObjectID", id_property(NO_SOURCE)),
            float_property("StatAmount", block),
            enum_property("ModOp", "EStatModOp", "Addition"),
            bool_property("bAdjustCurrentValue", value=True),
            bool_property("bUseExactValue", value=False),
            END_OF_STRUCT,
        ]
    )

    return (change,)


def block_entry(entry: bytes, block: int) -> bytes:
    full = entry
    for name in ("CurrentValue", "MaxValue"):
        full = _with_number(full, name, block)

    sources = structs_property(
        "StatChanges", "StatChange", tuple(_block_sources(block))
    )
    start = 0
    for found in properties(full, 0, numbered=True):
        if found.name == "StatChanges":
            return full[:start] + sources + full[found.end :]

        start = found.end

    return full


def stats_property(entries: Mapping[bytes, bytes]) -> bytes:
    values = map_bytes(VALUES_FIELD, ChangedMap(shape=BY_STAT, entries=entries))

    return struct_property(STATS_FIELD, STATS_STRUCT, values + END_OF_STRUCT)
