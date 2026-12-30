from random import Random

import pytest
from kit_assertions import assert_links_only_to_itself_and_heroes
from rolled_kit_assertions import (
    assert_contents_vary,
    assert_only_heroes_of,
    assert_operations_ask_for,
    assert_operations_take_place_in,
    assert_readable_to_the_end,
)

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.regions import NEW_YORK, RegionName
from savegame_editor.containers.rolled_kits import Progress, rolled_kit
from savegame_editor.resources.catalogue import CONTAINERS
from savegame_editor.resources.resource import Resource

SMALL_ROSTER = {
    PLAYER,
    HeroName("Character_HR_BLAD"),
    HeroName("Character_HR_CPTM"),
    HeroName("Character_HR_NICO"),
}
EARLY = Progress(
    team=SMALL_ROSTER,
    regions={
        NEW_YORK,
    },
)
LATER = Progress(
    team=SMALL_ROSTER,
    regions={
        NEW_YORK,
        RegionName("Region_Southwest"),
    },
)
EVERY_CONTAINER = pytest.mark.parametrize(
    "container", CONTAINERS.resources, ids=lambda item: item.name
)


@pytest.mark.integration
@EVERY_CONTAINER
def test_heroes_who_have_not_joined_yet_are_never_rolled(container: Resource) -> None:
    kits = [rolled_kit(container.asset, EARLY, Random(seed)) for seed in range(40)]

    assert_only_heroes_of(kits, SMALL_ROSTER)


@pytest.mark.integration
@EVERY_CONTAINER
def test_containers_of_one_kind_hold_different_things(container: Resource) -> None:
    chance = Random(7)
    kits = [rolled_kit(container.asset, EARLY, chance) for _ in range(10)]

    assert_contents_vary(kits)


@pytest.mark.integration
@EVERY_CONTAINER
def test_a_rolled_container_stays_readable(container: Resource) -> None:
    kit = rolled_kit(container.asset, EARLY, Random(3))

    assert_readable_to_the_end(kit)
    assert_links_only_to_itself_and_heroes(kit)


@pytest.mark.integration
def test_some_hero_ops_ask_for_a_hero_of_the_roster_but_never_the_hunter() -> None:
    cache = next(item for item in CONTAINERS.resources if item.name == "intel-cache")
    chance = Random(11)
    kits = [rolled_kit(cache.asset, EARLY, chance) for _ in range(60)]

    assert_operations_ask_for(
        kits,
        {
            "anyone",
        }
        | (
            SMALL_ROSTER
            - {
                PLAYER,
            }
        ),
    )


@pytest.mark.integration
@pytest.mark.parametrize(
    "progress",
    [
        EARLY,
        LATER,
    ],
    ids=[
        "one region",
        "two regions",
    ],
)
def test_hero_ops_take_place_in_unlocked_regions(progress: Progress) -> None:
    cache = next(item for item in CONTAINERS.resources if item.name == "intel-cache")
    chance = Random(13)
    kits = [rolled_kit(cache.asset, progress, chance) for _ in range(80)]

    assert_operations_take_place_in(kits, progress.regions)
