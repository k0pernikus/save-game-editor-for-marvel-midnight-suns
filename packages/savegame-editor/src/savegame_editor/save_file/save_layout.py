from dataclasses import dataclass

from savegame_editor.foundation.editor_error import EditorError
from savegame_editor.unreal_format.byte_reader import Reader

MAGIC_SIZE = 4
CHECKSUMS_OFFSET = 8
TIME_MARKER_OFFSET = 16
TIME_MARKER = b"EMIT"
PREAMBLE_SIZE = 32


class SaveFormatError(EditorError):
    pass


@dataclass(frozen=True, slots=True)
class SaveParts:
    preamble: bytes
    header: bytes
    body: bytes


def split_save(content: bytes) -> SaveParts:
    marker_end = TIME_MARKER_OFFSET + len(TIME_MARKER)
    marker = content[TIME_MARKER_OFFSET:marker_end]
    if len(content) < PREAMBLE_SIZE or marker != TIME_MARKER:
        raise SaveFormatError("not a save of this game")

    body_offset = PREAMBLE_SIZE + Reader(content, MAGIC_SIZE).int32()

    return SaveParts(
        preamble=content[:PREAMBLE_SIZE],
        header=content[PREAMBLE_SIZE:body_offset],
        body=content[body_offset:],
    )
