from collections.abc import Sequence
from struct import pack

from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    int32_bytes,
    name_bytes,
    path_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import GUID_SIZE

WITHOUT_GUID = b"\x00"


def _tag(name: str, kind: str, size: int, parameters: bytes, place: int = 0) -> bytes:
    return b"".join(
        [
            name_bytes(name),
            name_bytes(kind),
            int32_bytes(size),
            int32_bytes(place),
            parameters,
            WITHOUT_GUID,
        ]
    )


def bool_property(name: str, *, value: bool) -> bytes:
    return _tag(
        name,
        "BoolProperty",
        0,
        bytes(
            [
                value,
            ]
        ),
    )


def flag_property(name: str) -> bytes:
    return bool_property(name, value=True)


def number_property(name: str, number: int) -> bytes:
    return _tag(name, "IntProperty", INT32_SIZE, b"") + int32_bytes(number)


def float_property(name: str, number: float) -> bytes:
    value = pack("<f", number)

    return _tag(name, "FloatProperty", len(value), b"") + value


def name_property(name: str, text: str) -> bytes:
    stored = name_bytes(text)

    return _tag(name, "NameProperty", len(stored), b"") + stored


def enum_property(name: str, enum: str, value: str) -> bytes:
    stored = name_bytes(f"{enum}::{value}")

    return _tag(name, "EnumProperty", len(stored), name_bytes(enum)) + stored


def object_property(name: str, path: str) -> bytes:
    value = path_bytes(path)

    return _tag(name, "ObjectProperty", len(value), b"") + value


def objects_property(name: str, paths: Sequence[str]) -> bytes:
    value = int32_bytes(len(paths)) + b"".join(path_bytes(path) for path in paths)

    return _tag(name, "ArrayProperty", len(value), name_bytes("ObjectProperty")) + value


def struct_property(name: str, struct: str, value: bytes, place: int = 0) -> bytes:
    parameters = name_bytes(struct) + bytes(GUID_SIZE)

    return _tag(name, "StructProperty", len(value), parameters, place) + value


def structs_property(name: str, struct: str, values: Sequence[bytes]) -> bytes:
    value = int32_bytes(len(values)) + struct_property(name, struct, b"".join(values))

    return _tag(name, "ArrayProperty", len(value), name_bytes("StructProperty")) + value


def actor_property(name: str, level: str, actor: str) -> bytes:
    value = name_bytes(level) + string_bytes(actor)

    return _tag(name, "SoftObjectProperty", len(value), b"") + value


def map_property(name: str, key_kind: str, value_kind: str, value: bytes) -> bytes:
    parameters = name_bytes(key_kind) + name_bytes(value_kind)

    return _tag(name, "MapProperty", len(value), parameters) + value
