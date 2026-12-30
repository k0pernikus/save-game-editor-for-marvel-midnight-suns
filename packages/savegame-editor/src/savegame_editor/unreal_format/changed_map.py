from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from typing import Literal

from savegame_editor.unreal_format.byte_reader import (
    Reader,
    UnrealFormatError,
    int32_bytes,
    name_bytes,
)
from savegame_editor.unreal_format.property_bytes import map_property
from savegame_editor.unreal_format.property_tags import (
    END_OF_PROPERTIES,
    Property,
    properties,
)

END_OF_STRUCT = name_bytes(END_OF_PROPERTIES)
PartKind = Literal["EnumProperty", "IntProperty", "ObjectProperty", "StructProperty"]


@dataclass(frozen=True, slots=True)
class MapShape:
    key: PartKind
    value: PartKind


BY_PATH = MapShape(key="ObjectProperty", value="StructProperty")
BY_CHOICE = MapShape(key="EnumProperty", value="IntProperty")
BY_ID = MapShape(key="StructProperty", value="ObjectProperty")


@dataclass(frozen=True, slots=True)
class ChangedMap:
    shape: MapShape
    removed: tuple[bytes, ...] = ()
    entries: Mapping[bytes, bytes] = field(default_factory=dict)


def _take_part(reader: Reader, kind: PartKind) -> bytes:
    start = reader.offset
    match kind:
        case "EnumProperty":
            reader.name(numbered=True)
        case "IntProperty":
            reader.int32()
        case "ObjectProperty":
            reader.object_path()
        case "StructProperty":
            inside = list(properties(reader.data, start, numbered=True))
            if inside:
                reader.offset = inside[-1].end

            reader.skip(len(END_OF_STRUCT))

    return reader.data[start : reader.offset]


def read_changed_map(data: bytes, found: Property, shape: MapShape) -> ChangedMap:
    reader = Reader(data, found.value_offset)
    removed = tuple(_take_part(reader, shape.key) for _ in range(reader.int32()))
    entries = {
        _take_part(reader, shape.key): _take_part(reader, shape.value)
        for _ in range(reader.int32())
    }
    if reader.offset != found.end:
        raise UnrealFormatError(f"the map {found.name} has an unexpected size")

    return ChangedMap(shape=shape, removed=removed, entries=entries)


def changed_map_in(
    data: bytes, fields: Iterable[Property], name: str, shape: MapShape
) -> ChangedMap:
    for found in fields:
        if found.name == name:
            return read_changed_map(data, found, shape)

    return ChangedMap(shape=shape)


def followed_by(earlier: ChangedMap, later: ChangedMap) -> ChangedMap:
    kept = {
        key: value for key, value in earlier.entries.items() if key not in later.removed
    }

    return replace(earlier, entries=kept | dict(later.entries))


def with_entries(changed: ChangedMap, added: Mapping[bytes, bytes]) -> ChangedMap:
    return replace(
        changed,
        removed=tuple(key for key in changed.removed if key not in added),
        entries=dict(changed.entries) | dict(added),
    )


def without_entries(changed: ChangedMap, gone: tuple[bytes, ...]) -> ChangedMap:
    already = [key for key in changed.removed if key not in gone]

    return replace(
        changed,
        removed=(*already, *gone),
        entries={
            key: value for key, value in changed.entries.items() if key not in gone
        },
    )


def map_bytes(name: str, changed: ChangedMap) -> bytes:
    value = b"".join(
        [
            int32_bytes(len(changed.removed)),
            *changed.removed,
            int32_bytes(len(changed.entries)),
            *[key + value for key, value in changed.entries.items()],
        ]
    )

    return map_property(name, changed.shape.key, changed.shape.value, value)
