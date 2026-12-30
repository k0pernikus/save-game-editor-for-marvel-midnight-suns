import zlib

from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.unreal_format.byte_reader import (
    INT64_SIZE,
    Reader,
    int64_bytes,
)

BLOCK_TAG = 0x9E2A83C1
CHUNK_SIZE = 0x20000
ZLIB_LEVEL = 6


def _packed_size(reader: Reader) -> int:
    size = reader.int64()
    reader.skip(INT64_SIZE)

    return size


def _read_block(reader: Reader) -> bytes:
    start = reader.offset
    tag = reader.int64()
    chunk_size = reader.int64()
    if tag != BLOCK_TAG or chunk_size != CHUNK_SIZE:
        raise SaveFormatError(f"unknown compressed block at offset {start}")

    reader.skip(INT64_SIZE)
    chunk_count = -(-reader.int64() // chunk_size)
    packed_sizes = [_packed_size(reader) for _ in range(chunk_count)]

    return b"".join(zlib.decompress(reader.take(size)) for size in packed_sizes)


def decompress(data: bytes) -> bytes:
    reader = Reader(data, 0)
    blocks: list[bytes] = []
    while reader.offset < len(data):
        blocks.append(_read_block(reader))

    return b"".join(blocks)


def _pieces(raw: bytes, size: int) -> list[bytes]:
    return [raw[start : start + size] for start in range(0, len(raw), size)]


def _block_bytes(block: bytes) -> bytes:
    chunks = _pieces(block, CHUNK_SIZE)
    streams = [zlib.compress(chunk, ZLIB_LEVEL) for chunk in chunks]
    packed_size = sum(len(stream) for stream in streams)
    summary = [
        BLOCK_TAG,
        CHUNK_SIZE,
        packed_size,
        len(block),
    ]
    for stream, chunk in zip(streams, chunks, strict=True):
        summary += [
            len(stream),
            len(chunk),
        ]

    return b"".join(int64_bytes(number) for number in summary) + b"".join(streams)


def compress(raw: bytes, block_size: int) -> bytes:
    return b"".join(_block_bytes(block) for block in _pieces(raw, block_size))
