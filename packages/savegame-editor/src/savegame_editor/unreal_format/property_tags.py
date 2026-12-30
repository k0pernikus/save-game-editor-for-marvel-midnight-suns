from collections.abc import Iterator
from dataclasses import dataclass

from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    UnrealFormatError,
    int32_bytes,
)

END_OF_PROPERTIES = "None"
GUID_SIZE = 16
KINDS_WITHOUT_PARAMETERS = frozenset(
    {
        "DelegateProperty",
        "DoubleProperty",
        "FieldPathProperty",
        "FloatProperty",
        "Int16Property",
        "Int64Property",
        "Int8Property",
        "IntProperty",
        "InterfaceProperty",
        "LazyObjectProperty",
        "MulticastInlineDelegateProperty",
        "MulticastSparseDelegateProperty",
        "NameProperty",
        "ObjectProperty",
        "SoftObjectProperty",
        "StrProperty",
        "TextProperty",
        "UInt16Property",
        "UInt32Property",
        "UInt64Property",
        "WeakObjectProperty",
    }
)


@dataclass(frozen=True, slots=True)
class Property:
    name: str
    size_offset: int
    value_offset: int
    size: int

    @property
    def end(self) -> int:
        return self.value_offset + self.size


def _skip_type_parameters(reader: Reader, kind: str, *, numbered: bool) -> None:
    match kind:
        case "StructProperty":
            reader.name(numbered=numbered)
            reader.skip(GUID_SIZE)
        case "ArrayProperty" | "SetProperty" | "ByteProperty" | "EnumProperty":
            reader.name(numbered=numbered)
        case "MapProperty":
            reader.name(numbered=numbered)
            reader.name(numbered=numbered)
        case "BoolProperty":
            reader.skip(1)
        case _ if kind in KINDS_WITHOUT_PARAMETERS:
            pass
        case _:
            raise UnrealFormatError(
                f"unknown property type {kind!r} before offset {reader.offset}"
            )


def _read_property(reader: Reader, name: str, *, numbered: bool) -> Property:
    kind = reader.name(numbered=numbered)
    size_offset = reader.offset
    size = reader.int32()
    reader.skip(INT32_SIZE)
    _skip_type_parameters(reader, kind, numbered=numbered)
    if reader.take(1) != b"\x00":
        reader.skip(GUID_SIZE)

    return Property(
        name=name, size_offset=size_offset, value_offset=reader.offset, size=size
    )


def properties(data: bytes, start: int, *, numbered: bool) -> Iterator[Property]:
    reader = Reader(data, start)
    name = reader.name(numbered=numbered)
    while name != END_OF_PROPERTIES:
        found = _read_property(reader, name, numbered=numbered)
        yield found
        reader.skip(found.size)
        name = reader.name(numbered=numbered)


def find_property(data: bytes, name: str, start: int, *, numbered: bool) -> Property:
    for candidate in properties(data, start, numbered=numbered):
        if candidate.name == name:
            return candidate

    raise UnrealFormatError(f"property {name} is missing")


def with_value(data: bytes, target: Property, value: bytes) -> bytes:
    return b"".join(
        [
            data[: target.size_offset],
            int32_bytes(len(value)),
            data[target.size_offset + INT32_SIZE : target.value_offset],
            value,
            data[target.end :],
        ]
    )
