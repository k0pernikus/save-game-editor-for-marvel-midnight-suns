from dataclasses import dataclass

from savegame_editor.save_file.checksum import (
    checksum_bytes,
    read_checksums,
)
from savegame_editor.save_file.compressed_blocks import (
    CHUNK_SIZE,
    compress,
    decompress,
)
from savegame_editor.save_file.save_layout import (
    MAGIC_SIZE,
    TIME_MARKER_OFFSET,
    SaveFormatError,
    split_save,
)
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    int32_bytes,
)
from savegame_editor.unreal_format.property_tags import (
    Property,
    find_property,
    with_value,
)

RAW_SIZE_OFFSET = 16


@dataclass(frozen=True, slots=True)
class SaveFile:
    preamble: bytes
    header: bytes
    archive: bytes
    history: bytes


def _with_raw_size(header: bytes, raw_size: int) -> bytes:
    end = RAW_SIZE_OFFSET + INT32_SIZE

    return header[:RAW_SIZE_OFFSET] + int32_bytes(raw_size) + header[end:]


def _packed_history(archive: bytes) -> Property:
    return find_property(archive, "SerializedHistory", 0, numbered=False)


def _with_packed_history(archive: bytes, packed: bytes) -> bytes:
    value = int32_bytes(len(packed)) + packed

    return with_value(archive, _packed_history(archive), value)


def check_save(content: bytes) -> None:
    damaged = [
        checksum.part for checksum in read_checksums(content) if not checksum.matches
    ]
    if damaged:
        raise SaveFormatError(
            f"checksum mismatch, the save is damaged: {', '.join(damaged)}"
        )


def unpacked_save(content: bytes) -> SaveFile:
    parts = split_save(content)
    archive = decompress(parts.body)
    packed = _packed_history(archive)
    derived_size = TIME_MARKER_OFFSET - MAGIC_SIZE

    return SaveFile(
        preamble=parts.preamble[:MAGIC_SIZE]
        + bytes(derived_size)
        + parts.preamble[TIME_MARKER_OFFSET:],
        header=_with_raw_size(parts.header, 0),
        archive=_with_packed_history(archive, b""),
        history=decompress(archive[packed.value_offset + INT32_SIZE : packed.end]),
    )


def decode_save(content: bytes) -> SaveFile:
    check_save(content)

    return unpacked_save(content)


def encode_save(save: SaveFile) -> bytes:
    archive = _with_packed_history(save.archive, compress(save.history, CHUNK_SIZE))
    header = _with_raw_size(save.header, len(archive))
    body = compress(archive, len(archive))

    return b"".join(
        [
            save.preamble[:MAGIC_SIZE],
            int32_bytes(len(header)),
            checksum_bytes(header),
            checksum_bytes(body),
            save.preamble[TIME_MARKER_OFFSET:],
            header,
            body,
        ]
    )
