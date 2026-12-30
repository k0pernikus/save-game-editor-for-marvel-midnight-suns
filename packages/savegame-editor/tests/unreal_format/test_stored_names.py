import pytest

from savegame_editor.unreal_format.byte_reader import Reader, path_bytes


@pytest.mark.unit
@pytest.mark.parametrize(
    ("path", "stored"),
    [
        pytest.param(
            "/Game/Width_25.Width_25",
            b"\xff\xff\xff\xff\x15\x00\x00\x00/Game/Width_25.Width\x00"
            b"\x1a\x00\x00\x00\x00\x00\x00\x00",
            id="the game stores the last number apart, raised by one",
        ),
        pytest.param(
            "/Game/Op_02.Op_02",
            b"\xff\xff\xff\xff\x12\x00\x00\x00/Game/Op_02.Op_02\x00"
            b"\x00\x00\x00\x00\x00\x00\x00\x00",
            id="a leading zero stays in the text",
        ),
    ],
)
def test_a_name_ending_in_a_number(path: str, stored: bytes) -> None:
    assert path_bytes(path) == stored
    assert Reader(stored, 0).object_path() == path
