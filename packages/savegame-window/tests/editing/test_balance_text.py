import pytest

from savegame_window.editing.balance_text import balance_text


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "text"),
    [
        (-67, "Dark 67"),
        (-19, "Balanced, Dark 19"),
        (0, "Balanced"),
        (5, "Balanced, Light 5"),
        (200, "Light 200"),
    ],
)
def test_the_balance_reads_as_in_the_game(value: int, text: str) -> None:
    assert balance_text(value) == text
