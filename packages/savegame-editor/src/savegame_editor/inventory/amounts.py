from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.inventory_versions import (
    inventory_versions,
)
from savegame_editor.inventory.object_table import (
    GameObject,
    InventoryError,
)
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    INT64_SIZE,
    Reader,
    int32_bytes,
    int64_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    Property,
    properties,
    with_value,
)


@dataclass(frozen=True, slots=True)
class Amount:
    offset: int
    value: int


@dataclass(frozen=True, slots=True)
class TemplateSet:
    owner: GameObject
    entries: Property


def _template_sets(history: bytes) -> list[TemplateSet]:
    return [
        TemplateSet(owner=version, entries=candidate)
        for version in inventory_versions(history)
        for candidate in properties(history, version.data_offset, numbered=True)
        if candidate.name == "TemplateSet"
    ]


def _recorded_amounts(history: bytes, entries: Property) -> dict[AssetPath, Amount]:
    reader = Reader(history, entries.value_offset)
    if reader.int32() != 0:
        raise InventoryError("inventories with removed entries are not supported")

    amounts: dict[AssetPath, Amount] = {}
    for _ in range(reader.int32()):
        path = AssetPath(reader.object_path())
        offset = reader.offset
        amounts[path] = Amount(offset=offset, value=reader.int32())

    if reader.offset != entries.end:
        raise InventoryError("the inventory map has an unexpected size")

    return amounts


def current_amounts(history: bytes) -> dict[AssetPath, Amount]:
    amounts: dict[AssetPath, Amount] = {}
    for template_set in reversed(_template_sets(history)):
        amounts |= _recorded_amounts(history, template_set.entries)

    return amounts


def _entry_bytes(path: AssetPath, value: int) -> bytes:
    return b"".join(
        [
            int32_bytes(-1),
            string_bytes(path),
            int32_bytes(0),
            int32_bytes(0),
            int32_bytes(value),
        ]
    )


def _with_added_entries(history: bytes, added: Mapping[AssetPath, int]) -> bytes:
    newest = _template_sets(history)[0]
    start = newest.entries.value_offset
    count_offset = start + INT32_SIZE
    count = Reader(history, count_offset).int32()
    entries = b"".join(_entry_bytes(path, value) for path, value in added.items())
    value = b"".join(
        [
            history[start:count_offset],
            int32_bytes(count + len(added)),
            history[count_offset + INT32_SIZE : newest.entries.end],
            entries,
        ]
    )
    grown = with_value(history, newest.entries, value)
    size_offset = newest.owner.data_offset - INT64_SIZE
    size = Reader(history, size_offset).int64()

    return b"".join(
        [
            grown[:size_offset],
            int64_bytes(size + len(entries)),
            grown[newest.owner.data_offset :],
        ]
    )


def with_amounts(history: bytes, wanted: Mapping[AssetPath, int]) -> bytes:
    amounts = current_amounts(history)
    edited = bytearray(history)
    for path in wanted.keys() & amounts.keys():
        offset = amounts[path].offset
        edited[offset : offset + INT32_SIZE] = int32_bytes(wanted[path])

    added = {path: value for path, value in wanted.items() if path not in amounts}
    if not added:
        return bytes(edited)

    return _with_added_entries(bytes(edited), added)
