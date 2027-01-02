import pytest

from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    CombatBonus,
    read_combat_bonuses,
)
from savegame_window.editing.bonus_menu import bonus_menu

UNLISTED = CombatBonus(title="CombatBonus_New", effect="", path="/Game/New")


def _offered(recorded: CombatBonus) -> list[CombatBonus]:
    return [option.bonus for group in bonus_menu(recorded) for option in group.options]


@pytest.mark.unit
def test_every_combat_bonus_is_offered_once() -> None:
    assert _offered(WITHOUT_BONUS) == [
        WITHOUT_BONUS,
        *read_combat_bonuses(),
    ]


@pytest.mark.unit
def test_a_combat_bonus_missing_from_the_list_can_be_kept() -> None:
    assert _offered(UNLISTED)[-1] == UNLISTED


@pytest.mark.unit
def test_no_two_lines_of_the_menu_read_the_same() -> None:
    menu = bonus_menu(WITHOUT_BONUS)
    titles = [group.options[0].bonus.title for group in menu]
    repeated = [
        group.label
        for group in menu
        if len({option.label for option in group.options}) < len(group.options)
    ]

    assert sorted(set(titles)) == sorted(titles)
    assert repeated == []
