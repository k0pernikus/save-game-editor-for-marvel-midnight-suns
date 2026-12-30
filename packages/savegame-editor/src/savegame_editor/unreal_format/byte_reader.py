from savegame_editor.foundation.editor_error import EditorError

INT32_SIZE = 4
INT64_SIZE = 8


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


class Reader:
    def __init__(self, data: bytes, offset: int) -> None:
        self.data = data
        self.offset = offset

    def take(self, count: int) -> bytes:
        end = self.offset + count
        if count < 0 or end > len(self.data):
            raise UnrealFormatError(
                f"cannot read {count} bytes at offset {self.offset}"
            )

        taken = self.data[self.offset : end]
        self.offset = end

        return taken

    def skip(self, count: int) -> None:
        self.offset += count

    def int32(self) -> int:
        return int.from_bytes(self.take(INT32_SIZE), "little", signed=True)

    def int64(self) -> int:
        return int.from_bytes(self.take(INT64_SIZE), "little", signed=True)

    def string(self) -> str:
        length = self.int32()
        if length == 0:
            return ""

        if length < 0:
            wide = self.take(-2 * length)

            return wide[:-2].decode("utf-16-le")

        narrow = self.take(length)

        return narrow[:-1].decode("latin-1")

    def name(self, *, numbered: bool) -> str:
        text = self.string()
        if numbered:
            self.skip(INT32_SIZE)

        return text

    def object_path(self) -> str:
        index = self.int32()
        if index != -1:
            return f"#{index}"

        path = self.name(numbered=True)
        subpath = self.string()
        if subpath:
            return f"{path}:{subpath}"

        return path
