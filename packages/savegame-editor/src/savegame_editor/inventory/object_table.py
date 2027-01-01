from dataclasses import dataclass
from functools import lru_cache

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    Reader,
)

OBJECT_COUNT_OFFSET = 8
SKIPPED_ENTRY_FIELDS = 3
REMEMBERED_TABLES = 2
NO_PREVIOUS_VERSION = -1


class InventoryError(EditorError):
    pass


@dataclass(frozen=True, slots=True)
class ObjectEntry:
    class_name: str
    previous_version: int


@dataclass(frozen=True, slots=True)
class GameObject:
    class_name: str
    previous_version: int
    data_offset: int


def _read_entry(reader: Reader) -> ObjectEntry:
    class_name = reader.string()
    reader.skip(SKIPPED_ENTRY_FIELDS * INT32_SIZE)

    return ObjectEntry(class_name=class_name, previous_version=reader.int32())


def _read_object(reader: Reader, entry: ObjectEntry) -> GameObject:
    size = reader.int64()
    data_offset = reader.offset
    reader.skip(size)

    return GameObject(
        class_name=entry.class_name,
        previous_version=entry.previous_version,
        data_offset=data_offset,
    )


@lru_cache(maxsize=REMEMBERED_TABLES)
def read_objects(history: bytes) -> tuple[GameObject, ...]:
    reader = Reader(history, OBJECT_COUNT_OFFSET)
    count = reader.int32()
    entries = [_read_entry(reader) for _ in range(count)]
    objects = tuple(_read_object(reader, entry) for entry in entries)
    if reader.offset != len(history):
        raise InventoryError("the object table does not cover the whole history")

    return objects
