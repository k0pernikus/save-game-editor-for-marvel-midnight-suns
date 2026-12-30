from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
    int32_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    GUID_SIZE,
    Property,
    properties,
)

END_NAME_SIZE = len(string_bytes("None") + int32_bytes(0))


def _sizes_in_elements(data: bytes, found: Property, position: int) -> list[int]:
    reader = Reader(data, found.value_offset)
    count = reader.int32()
    reader.name(numbered=True)
    reader.name(numbered=True)
    size_offset = reader.offset
    reader.skip(2 * INT32_SIZE)
    reader.name(numbered=True)
    reader.skip(GUID_SIZE + 1)
    for _ in range(count):
        fields = list(properties(data, reader.offset, numbered=True))
        end = fields[-1].end + END_NAME_SIZE
        if position < end:
            return [
                size_offset,
                *_sizes_around(data, reader.offset, position),
            ]

        reader.offset = end

    return [
        size_offset,
    ]


def _sizes_around(data: bytes, start: int, position: int) -> list[int]:
    for found in properties(data, start, numbered=True):
        if found.value_offset <= position < found.end:
            return [
                found.size_offset,
                *_sizes_inside(data, found, position),
            ]

    return []


def _sizes_inside(data: bytes, found: Property, position: int) -> list[int]:
    if found.kind == "StructProperty":
        return _sizes_around(data, found.value_offset, position)

    if found.kind == "ArrayProperty" and found.parameter == "StructProperty":
        return _sizes_in_elements(data, found, position)

    return []


def with_text(data: bytes, old: str, new: str) -> bytes:
    old_bytes, new_bytes = string_bytes(old), string_bytes(new)
    growth = len(new_bytes) - len(old_bytes)
    changed = data
    position = changed.find(old_bytes)
    while position != -1:
        resized = bytearray(changed)
        for offset in _sizes_around(changed, 0, position):
            size = Reader(changed, offset).int32()
            resized[offset : offset + INT32_SIZE] = int32_bytes(size + growth)

        resized[position : position + len(old_bytes)] = new_bytes
        changed = bytes(resized)
        position = changed.find(old_bytes, position + len(new_bytes))

    return changed
