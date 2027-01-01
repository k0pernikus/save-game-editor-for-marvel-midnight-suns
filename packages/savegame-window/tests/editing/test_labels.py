from collections import Counter

import pytest

from savegame_editor.containers.roster import HERO_LABELS
from savegame_editor.resources.catalogue import CATEGORIES
from savegame_editor.room_upgrades.upgrade_catalogue import ROOMS
from savegame_window.editing.labels import (
    ALWAYS_SHOWN,
    AMONG_THE_CLOTHES,
    CHOOSE_FOLDER,
    HERO_TITLES,
    HEROES,
    ON_THE_COMBAT_ITEMS_TAB,
    ON_THE_CONTAINERS_TAB,
    ON_THE_HEROES_TAB,
    ON_THE_PAINTINGS_TAB,
    ON_THE_ROOM_TABS,
    PAINTINGS,
    TAB_TITLES,
    enable_label,
    letter,
    without_letter,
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
        (*ALWAYS_SHOWN, *AMONG_THE_CLOTHES),
        (*ALWAYS_SHOWN, *ON_THE_PAINTINGS_TAB),
        (*ALWAYS_SHOWN, *ON_THE_ROOM_TABS),
        (*ALWAYS_SHOWN[1:], CHOOSE_FOLDER),
        HERO_TITLES,
    ],
)
def test_an_alt_letter_has_one_meaning_at_a_time(labels: tuple[str, ...]) -> None:
    assert_every_letter_is_used_once(labels)


@pytest.mark.unit
def test_every_hero_has_a_letter() -> None:
    named = [without_letter(title) for title in HERO_TITLES]
    assert named == list(HERO_LABELS.values())


@pytest.mark.unit
def test_every_tab_has_a_letter() -> None:
    named = [without_letter(title) for title in TAB_TITLES]
    categories = [category.title for category in CATEGORIES]
    assert named == [
        *categories,
        HEROES,
        PAINTINGS,
        *ROOMS,
    ]
