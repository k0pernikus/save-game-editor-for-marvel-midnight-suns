from collections.abc import Mapping
from dataclasses import dataclass

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.unreal_format.byte_reader import (
    int32_bytes,
    int64_bytes,
    string_bytes,
)

INVENTORY_CLASS = "/Script/CodaGame.GameState_CodaInventory"
PLAYER = 79


@dataclass(frozen=True, slots=True)
class Version:
    previous: int
    amounts: Mapping[AssetPath, int]
    owner: int = PLAYER


def _name(text: str) -> bytes:
    return string_bytes(text) + int32_bytes(0)


def _entry(path: AssetPath, amount: int) -> bytes:
    return int32_bytes(-1) + _name(path) + int32_bytes(0) + int32_bytes(amount)


def _inventory(version: Version) -> bytes:
    entries = b"".join(_entry(path, value) for path, value in version.amounts.items())
    amounts = int32_bytes(0) + int32_bytes(len(version.amounts)) + entries

    return b"".join(
        [
            _name("TemplateSet"),
            _name("MapProperty"),
            int32_bytes(len(amounts)),
            int32_bytes(0),
            _name("ObjectProperty"),
            _name("IntProperty"),
            b"\x00",
            amounts,
            _name("ObjectID"),
            _name("IntProperty"),
            int32_bytes(4),
            int32_bytes(0),
            b"\x00",
            int32_bytes(version.owner),
            _name("None"),
        ]
    )


def _table_entry(version: Version) -> bytes:
    unused = int32_bytes(0) * 3

    return string_bytes(INVENTORY_CLASS) + unused + int32_bytes(version.previous)


def history_of(*versions: Version) -> bytes:
    objects = [_inventory(version) for version in versions]

    return b"".join(
        [
            int32_bytes(522),
            int32_bytes(5),
            int32_bytes(len(versions)),
            *[_table_entry(version) for version in versions],
            *[int64_bytes(len(item)) + item for item in objects],
        ]
    )


def assert_history(actual_history: bytes, *expected_versions: Version) -> None:
    expected_history = history_of(*expected_versions)
    assert actual_history == expected_history, (
        f"expected a history of {expected_versions}, got {actual_history!r}"
    )
