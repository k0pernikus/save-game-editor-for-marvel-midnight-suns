from dataclasses import replace

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.hero_stats.combat_bonuses import WITHOUT_BONUS
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    STATS,
    BalanceSide,
    Friendship,
    HeroStats,
    balance_side,
    shown_value,
    with_friendship_points,
    with_level,
    with_shown_value,
)

HEALTH, OFFENSE, CRITICAL_CHANCE = STATS[:3]
BLADE = HeroStats(
    hero=HeroName("Character_HR_BLAD"),
    object_id=ObjectId(85),
    level=10,
    experience=1453,
    bonuses={
        "Crit": 10,
    },
    balance=NO_BALANCE,
    friendship=Friendship(object_id=ObjectId(99), level=1, points=18, prestige=0),
    combat_bonus=WITHOUT_BONUS,
)


@pytest.mark.integration
def test_the_shown_values_are_those_of_the_game() -> None:
    shown = [shown_value(BLADE, stat) for stat in (HEALTH, OFFENSE, CRITICAL_CHANCE)]

    assert shown == [
        190,
        43,
        35,
    ]


@pytest.mark.integration
def test_a_higher_level_raises_health_and_keeps_the_bonus() -> None:
    stronger = with_shown_value(BLADE, HEALTH, 200)

    raised = with_level(BLADE, stronger, 11)

    assert (raised.experience, shown_value(raised, HEALTH)) == (1495, 223)


@pytest.mark.integration
def test_going_back_to_the_level_of_the_save_restores_the_experience() -> None:
    assert with_level(BLADE, with_level(BLADE, BLADE, 20), 10) == BLADE


@pytest.mark.integration
@pytest.mark.parametrize(
    ("wanted", "shown"),
    [
        pytest.param(5, 25, id="not below what the hero has anyway"),
        pytest.param(400, 100, id="not above a sure hit"),
    ],
)
def test_critical_chance_stays_within_its_limits(wanted: int, shown: int) -> None:
    limited = with_shown_value(BLADE, CRITICAL_CHANCE, wanted)

    assert shown_value(limited, CRITICAL_CHANCE) == shown


@pytest.mark.unit
@pytest.mark.parametrize(
    ("value", "side"),
    [
        (-20, "Dark"),
        (-19, "Balanced"),
        (19, "Balanced"),
        (20, "Light"),
    ],
)
def test_the_side_follows_the_balance(value: int, side: BalanceSide) -> None:
    assert balance_side(value) == side


@pytest.mark.integration
@pytest.mark.parametrize(
    ("recorded", "wanted", "kept"),
    [
        pytest.param(18, 50, 20, id="full, but no further"),
        pytest.param(23, 50, 23, id="more than needed stays as it was earned"),
        pytest.param(18, 4, 4, id="fewer than before"),
    ],
)
def test_friendship_points_end_at_the_next_level(
    recorded: int, wanted: int, kept: int
) -> None:
    friend = Friendship(object_id=ObjectId(99), level=1, points=recorded, prestige=0)
    blade = replace(BLADE, friendship=friend)

    changed = with_friendship_points(blade, blade, wanted)

    assert changed.friendship == replace(friend, points=kept)
