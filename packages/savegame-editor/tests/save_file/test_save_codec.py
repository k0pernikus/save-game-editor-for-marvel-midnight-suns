import pytest
from save_assertions import assert_renamed, assert_save, save_titled

from savegame_editor.save_file.save_codec import (
    decode_save,
    encode_save,
)
from savegame_editor.save_file.save_layout import SaveFormatError
from savegame_editor.save_file.save_title import renamed

HEADER_BYTE = 0x20
LAST_CONTENTS_BYTE = -1


@pytest.mark.unit
def test_an_encoded_save_decodes_to_the_same_save() -> None:
    save = save_titled("Day 24", b"A" * 16)

    assert_save(decode_save(encode_save(save)), save)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("offset", "part"),
    [
        pytest.param(HEADER_BYTE, "header", id="header"),
        pytest.param(LAST_CONTENTS_BYTE, "contents", id="contents"),
    ],
)
def test_a_save_with_a_changed_byte_is_rejected(offset: int, part: str) -> None:
    content = bytearray(encode_save(save_titled("Day 24", b"A" * 16)))
    content[offset] ^= 1

    with pytest.raises(SaveFormatError, match=f"damaged: {part}$"):
        decode_save(bytes(content))


@pytest.mark.unit
def test_a_renamed_save_carries_a_name_that_is_not_english_and_its_own_id() -> None:
    title = "T\u00fcr 17 \u2013 \u591c"

    copy = renamed(save_titled("Day 24", b"A" * 16), title, b"B" * 16)

    assert_renamed(copy, title, b"B" * 16)
