from dataclasses import replace
from random import Random

import pytest
from story_assertions import (
    assert_dealt_names,
    assert_different_within_a_cache,
    assert_no_story_twice,
    assert_offered,
    assert_repeats_are_even,
)

from savegame_editor.containers.kits import PLAYER, HeroName
from savegame_editor.containers.regions import NEW_YORK
from savegame_editor.containers.stories import StoryProgress, dealt_operations

FIRST = "HeroOpNarrative_Unique_Ironheart_01"
SECOND = "HeroOpNarrative_Unique_Ironheart_02"
WEREWOLVES = "HeroOpNarrative_Unique_WerewolvesofNewYork"
SOUTHWEST = "HeroOpNarrative_Unique_SHIELDIntroSouthwest"
HYDRA = "HeroOpNarrative_Repeatable_Hydra_Repeatable_A"
IRON_MAN = HeroName("Character_HR_IRNM")
MORBIUS = HeroName("Character_HR_MRBS")
START = StoryProgress(
    completed=frozenset(),
    waiting=frozenset(),
    quests=frozenset(),
    roster={
        PLAYER,
        IRON_MAN,
    },
    known_heroes={
        IRON_MAN,
    },
    regions={
        NEW_YORK,
    },
)

MANY_REPEATS = replace(
    START,
    completed={
        "HeroOpNarrative_HomelessShelter",
        "HeroOpNarrative_Unique_Jelby",
        "HeroOpNarrative_Unique_ColdWetDarkMarcoPolo",
        "HeroOpNarrative_Unique_MidnightHumanSnack",
    },
    known_heroes={
        HeroName("Character_HR_DDPL"),
        HeroName("Character_HR_VENM"),
    },
)


@pytest.mark.integration
def test_a_story_goes_on_only_after_its_earlier_part() -> None:
    assert_offered(
        START,
        expected=[
            FIRST,
        ],
        unexpected=[
            SECOND,
        ],
    )
    assert_offered(
        replace(
            START,
            completed={
                FIRST,
            },
        ),
        expected=[
            SECOND,
        ],
        unexpected=[
            FIRST,
        ],
    )


@pytest.mark.integration
def test_a_story_waits_for_the_hero_it_needs() -> None:
    progress = replace(
        START,
        completed={
            FIRST,
        },
        roster={
            PLAYER,
        },
    )

    assert_offered(
        progress,
        expected=[],
        unexpected=[
            SECOND,
        ],
    )


@pytest.mark.integration
def test_a_story_already_waiting_is_not_offered_again() -> None:
    assert_offered(
        replace(
            START,
            waiting={
                FIRST,
            },
        ),
        expected=[],
        unexpected=[
            FIRST,
        ],
    )


@pytest.mark.integration
def test_dlc_stories_need_the_dlc_and_its_hero() -> None:
    joined = replace(
        START,
        roster={
            PLAYER,
            MORBIUS,
        },
        known_heroes={
            MORBIUS,
        },
    )

    assert_offered(
        START,
        expected=[],
        unexpected=[
            WEREWOLVES,
        ],
    )
    assert_offered(
        joined,
        expected=[
            WEREWOLVES,
        ],
        unexpected=[],
    )


@pytest.mark.integration
def test_a_locked_region_hides_its_stories() -> None:
    progress = replace(
        START,
        completed={
            "HeroOpNarrative_Unique_SHIELD_Intro",
        },
        quests={
            "Quest_NQ130",
        },
    )

    assert_offered(
        progress,
        expected=[],
        unexpected=[
            SOUTHWEST,
        ],
    )


@pytest.mark.integration
def test_repeating_ops_fill_up_when_the_stories_run_out() -> None:
    dealt = dealt_operations(START, 200, Random(4))

    assert_no_story_twice(dealt)
    assert_dealt_names(dealt, expected=HYDRA)


@pytest.mark.integration
@pytest.mark.parametrize("seed", range(20))
def test_a_cache_never_holds_the_same_mission_twice(seed: int) -> None:
    dealt = dealt_operations(MANY_REPEATS, 200, Random(seed))

    assert_different_within_a_cache(dealt)


@pytest.mark.integration
def test_repeating_ops_are_spread_evenly() -> None:
    assert_repeats_are_even(dealt_operations(MANY_REPEATS, 200, Random(4)))
