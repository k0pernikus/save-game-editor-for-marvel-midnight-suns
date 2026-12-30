import pytest

from savegame_window.editing.tab_rows import TabPlace, tab_places


@pytest.mark.unit
@pytest.mark.parametrize(
    ("room", "second", "third"),
    [
        (160, TabPlace(0, 60), TabPlace(0, 110)),
        (159, TabPlace(0, 60), TabPlace(1, 0)),
        (100, TabPlace(0, 60), TabPlace(1, 0)),
        (99, TabPlace(1, 0), TabPlace(2, 0)),
        (10, TabPlace(1, 0), TabPlace(2, 0)),
    ],
)
def test_a_tab_moves_to_the_next_row_when_it_does_not_fit(
    room: int, second: TabPlace, third: TabPlace
) -> None:
    widths = [
        50,
        40,
        50,
    ]
    assert tab_places(widths, room, gap=10) == [
        TabPlace(0, 0),
        second,
        third,
    ]
