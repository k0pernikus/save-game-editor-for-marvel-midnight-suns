from random import Random

import pytest
from kit_assertions import assert_links_only_to_itself_and_heroes
from rolled_kit_assertions import (
    assert_contents_vary,
    assert_only_fitting_modifications,
    assert_only_heroes_of,
    assert_operations_ask_for,
    assert_readable_to_the_end,
)

from savegame_editor.containers.kits import PLAYER, HeroName, Kit
from savegame_editor.containers.loot import read_loot
from savegame_editor.containers.regions import NEW_YORK
from savegame_editor.containers.rolled_kits import rolled_kit
from savegame_editor.containers.stories import StoryProgress, dealt_operations
from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import Resource

SMALL_ROSTER = {
    PLAYER,
    HeroName("Character_HR_BLAD"),
    HeroName("Character_HR_CPTM"),
    HeroName("Character_HR_NICO"),
}
PROGRESS = StoryProgress(
    completed=frozenset(),
    waiting=frozenset(),
    quests=frozenset(),
    roster=SMALL_ROSTER,
    known_heroes=SMALL_ROSTER,
    regions={
        NEW_YORK,
    },
)
EVERY_CONTAINER = pytest.mark.parametrize(
    "container", CONTAINERS.resources, ids=lambda item: item.name
)


def _rolled(container: Resource, count: int) -> list[Kit]:
    chance = Random(7)
    operations = iter(dealt_operations(PROGRESS, 2 * count, chance))

    return [
        rolled_kit(container.asset, SMALL_ROSTER, operations, chance)
        for _ in range(count)
    ]


@pytest.mark.integration
@EVERY_CONTAINER
def test_heroes_who_have_not_joined_yet_are_never_rolled(container: Resource) -> None:
    assert_only_heroes_of(_rolled(container, 40), SMALL_ROSTER)


@pytest.mark.integration
@EVERY_CONTAINER
def test_containers_of_one_kind_hold_different_things(container: Resource) -> None:
    assert_contents_vary(_rolled(container, 10))


@pytest.mark.integration
@EVERY_CONTAINER
def test_a_rolled_container_stays_readable(container: Resource) -> None:
    kit = _rolled(container, 1)[0]

    assert_readable_to_the_end(kit)
    assert_links_only_to_itself_and_heroes(kit)


@pytest.mark.integration
def test_a_hero_op_asks_for_the_hero_of_its_story() -> None:
    cache = next(item for item in CONTAINERS.resources if item.name == "intel-cache")
    stories = {operation.name: operation for operation in read_loot().operations}
    needs_blade = stories["HeroOpNarrative_Unique_Hellcat_02"]
    needs_nobody = stories["HeroOpNarrative_Unique_Hellcat_01"]
    operations = iter(
        [
            needs_nobody,
            needs_blade,
        ]
    )
    kit = rolled_kit(cache.asset, SMALL_ROSTER, operations, Random(1))

    assert_operations_ask_for(
        kit,
        [
            "anyone",
            "Character_HR_BLAD",
        ],
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "container",
    [item for item in CONTAINERS.resources if "coil" in item.name],
    ids=lambda item: item.name,
)
def test_a_coil_offers_only_modifications_the_game_allows_on_the_card(
    container: Resource,
) -> None:
    assert_only_fitting_modifications(_rolled(container, 40))
