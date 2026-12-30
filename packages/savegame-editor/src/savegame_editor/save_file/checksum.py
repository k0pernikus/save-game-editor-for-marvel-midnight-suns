from dataclasses import dataclass
from typing import Literal

from savegame_editor.save_file.save_layout import (
    CHECKSUMS_OFFSET,
    split_save,
)

CHECKSUM_SIZE = 4
FNV_OFFSET_BASIS = 0x811C9DC5
FNV_PRIME = 0x01000193
LOW_32_BITS = 0xFFFFFFFF

type SavePart = Literal["header", "contents"]


@dataclass(frozen=True, slots=True)
class Checksum:
    part: SavePart
    stored: int
    computed: int

    @property
    def matches(self) -> bool:
        return self.stored == self.computed


def fnv1a_32(data: bytes) -> int:
    digest = FNV_OFFSET_BASIS
    for byte in data:
        digest = ((digest ^ byte) * FNV_PRIME) & LOW_32_BITS

    return digest


def checksum_bytes(data: bytes) -> bytes:
    return fnv1a_32(data).to_bytes(CHECKSUM_SIZE, "little")


def _stored_checksum(preamble: bytes, position: int) -> int:
    start = CHECKSUMS_OFFSET + position * CHECKSUM_SIZE

    return int.from_bytes(preamble[start : start + CHECKSUM_SIZE], "little")


def read_checksums(content: bytes) -> list[Checksum]:
    parts = split_save(content)

    return [
        Checksum(
            part="header",
            stored=_stored_checksum(parts.preamble, 0),
            computed=fnv1a_32(parts.header),
        ),
        Checksum(
            part="contents",
            stored=_stored_checksum(parts.preamble, 1),
            computed=fnv1a_32(parts.body),
        ),
    ]
