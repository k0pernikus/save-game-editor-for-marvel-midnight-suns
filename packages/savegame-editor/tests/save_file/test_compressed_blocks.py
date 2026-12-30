import pytest
from save_assertions import assert_unpacked

from savegame_editor.save_file.compressed_blocks import (
    compress,
    decompress,
)


@pytest.mark.unit
@pytest.mark.parametrize(
    "block_size",
    [
        pytest.param(0x20000, id="many-blocks-of-one-chunk"),
        pytest.param(300_000, id="one-block-of-many-chunks"),
    ],
)
def test_data_longer_than_a_chunk_is_unpacked_whole(block_size: int) -> None:
    raw = bytes(range(256)) * 1100

    assert_unpacked(decompress(compress(raw, block_size)), raw)
