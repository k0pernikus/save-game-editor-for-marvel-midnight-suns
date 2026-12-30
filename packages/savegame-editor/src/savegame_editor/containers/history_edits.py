from dataclasses import dataclass

from savegame_editor.inventory.object_table import GameObject
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    INT64_SIZE,
    Reader,
    int32_bytes,
    int64_bytes,
)


@dataclass(frozen=True, slots=True)
class Edit:
    offset: int
    replaced: int
    data: bytes


def grown_number(history: bytes, offset: int, growth: int) -> Edit:
    number = Reader(history, offset).int32()

    return Edit(offset=offset, replaced=INT32_SIZE, data=int32_bytes(number + growth))


def grown_object(history: bytes, item: GameObject, growth: int) -> Edit:
    offset = item.data_offset - INT64_SIZE
    size = Reader(history, offset).int64()

    return Edit(offset=offset, replaced=INT64_SIZE, data=int64_bytes(size + growth))


def applied(history: bytes, edits: list[Edit]) -> bytes:
    pieces: list[bytes] = []
    done = 0
    for edit in sorted(edits, key=lambda edit: edit.offset):
        pieces += [
            history[done : edit.offset],
            edit.data,
        ]
        done = edit.offset + edit.replaced

    return b"".join(pieces) + history[done:]
