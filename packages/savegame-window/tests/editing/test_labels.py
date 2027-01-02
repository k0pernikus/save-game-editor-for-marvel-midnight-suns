from collections import Counter

import pytest

from savegame_window.editing.labels import (
    ALWAYS_SHOWN,
    ON_THE_BATTLE_PAGE,
    ON_THE_CARD_PAGE,
    ON_THE_CLOTHES_TAB,
    ON_THE_COMBAT_ITEMS_TAB,
    ON_THE_CONTAINERS_TAB,
    ON_THE_FORGE_PAGE,
    ON_THE_HEROES_TAB,
    ON_THE_LIST_OF_SAVES,
    ON_THE_OTHER_ROOMS_PAGE,
    ON_THE_PAINTINGS_TAB,
    ON_THE_QUICK_PAGE,
    ON_THE_ROOM_TABS,
    WITHOUT_SAVES,
    enable_label,
    letter,
)


def assert_every_letter_is_used_once(labels: tuple[str, ...]) -> None:
    uses = Counter(letter(label) for label in labels)
    shared = [label for label in labels if uses[letter(label)] > 1]
    assert shared == []


@pytest.mark.unit
@pytest.mark.parametrize(
    "labels",
    [
        (*ALWAYS_SHOWN, enable_label("resources")),
        (*ALWAYS_SHOWN, *ON_THE_COMBAT_ITEMS_TAB),
        (*ALWAYS_SHOWN, *ON_THE_CONTAINERS_TAB),
        (*ALWAYS_SHOWN, *ON_THE_HEROES_TAB),
        (*ALWAYS_SHOWN, *ON_THE_CLOTHES_TAB),
        (*ALWAYS_SHOWN, *ON_THE_BATTLE_PAGE),
        (*ALWAYS_SHOWN, *ON_THE_CARD_PAGE),
        (*ALWAYS_SHOWN, *ON_THE_PAINTINGS_TAB),
        (*ALWAYS_SHOWN, *ON_THE_OTHER_ROOMS_PAGE),
        (*ALWAYS_SHOWN, *ON_THE_ROOM_TABS),
        (*ALWAYS_SHOWN, *ON_THE_FORGE_PAGE),
        (*ALWAYS_SHOWN, *ON_THE_QUICK_PAGE),
        ON_THE_LIST_OF_SAVES,
        WITHOUT_SAVES,
    ],
)
def test_an_alt_letter_has_one_meaning_at_a_time(labels: tuple[str, ...]) -> None:
    assert_every_letter_is_used_once(labels)
