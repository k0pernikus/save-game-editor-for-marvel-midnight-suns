from dataclasses import dataclass
from struct import Struct

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.foundation.text_cut import cut_last

INT32_SIZE = 4
read_int32 = Struct("<i").unpack_from
INT64_SIZE = 8
MOST_DIGITS = 9


class UnrealFormatError(EditorError):
    pass


def int32_bytes(value: int) -> bytes:
    return value.to_bytes(INT32_SIZE, "little", signed=True)


def int64_bytes(value: int) -> bytes:
    return value.to_bytes(INT64_SIZE, "little", signed=True)


def string_bytes(text: str) -> bytes:
    if text.isascii():
        return int32_bytes(len(text) + 1) + text.encode("ascii") + b"\x00"

    wide = text.encode("utf-16-le") + b"\x00\x00"

    return int32_bytes(-(len(wide) // 2)) + wide


@dataclass(frozen=True, slots=True)
class StoredName:
    text: str
    number: int


def stored_name(name: str) -> StoredName:
    parts = cut_last(name, "_")
    is_number = parts.after.isascii() and parts.after.isdecimal()
    if not is_number or len(parts.after) > MOST_DIGITS:
        return StoredName(text=name, number=0)

    if str(int(parts.after)) != parts.after:
        return StoredName(text=name, number=0)

    return StoredName(text=parts.before, number=int(parts.after) + 1)


def name_bytes(name: str) -> bytes:
    stored = stored_name(name)

    return string_bytes(stored.text) + int32_bytes(stored.number)


def path_bytes(path: str) -> bytes:
    return int32_bytes(-1) + name_bytes(path) + int32_bytes(0)


@dataclass(frozen=True, slots=True)
class ActorPath:
    level: str
    actor: str


class Reader:
    def __init__(self, data: bytes, offset: int) -> None:
        self.data = data
        self.size = len(data)
        self.offset = offset

    def take(self, count: int) -> bytes:
        end = self.offset + count
        if count < 0 or end > self.size:
            raise UnrealFormatError(
                f"cannot read {count} bytes at offset {self.offset}"
            )

        taken = self.data[self.offset : end]
        self.offset = end

        return taken

    def skip(self, count: int) -> None:
        self.offset += count

    def int32(self) -> int:
        offset = self.offset
        if offset + INT32_SIZE > self.size:
            raise UnrealFormatError(f"cannot read a number at offset {offset}")

        self.offset = offset + INT32_SIZE

        return read_int32(self.data, offset)[0]

    def int64(self) -> int:
        return int.from_bytes(self.take(INT64_SIZE), "little", signed=True)

    def string(self) -> str:
        length = self.int32()
        if length == 0:
            return ""

        if length < 0:
            wide = self.take(-2 * length)

            return wide[:-2].decode("utf-16-le")

        start = self.offset
        end = start + length
        if end > self.size:
            raise UnrealFormatError(f"cannot read {length} bytes at offset {start}")

        self.offset = end

        return self.data[start : end - 1].decode("latin-1")

    def name(self, *, numbered: bool) -> str:
        text = self.string()
        number = self.int32() if numbered else 0
        if number > 0:
            return f"{text}_{number - 1}"

        return text

    def actor_path(self) -> ActorPath:
        level = self.name(numbered=True)

        return ActorPath(level=level, actor=self.string())

    def object_path(self) -> str:
        index = self.int32()
        if index != -1:
            return f"#{index}"

        path = self.name(numbered=True)
        subpath = self.string()
        if subpath:
            return f"{path}:{subpath}"

        return path
