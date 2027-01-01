from collections.abc import Mapping
from dataclasses import replace
from random import Random

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.hero_stats.combat_bonuses import WITHOUT_BONUS
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    Friendship,
    HeroStats,
    WantedStats,
)
from savegame_editor.resources.catalogue import GIFTS
from savegame_editor.resources.combat_items import PLENTY_OF_ITEMS
from savegame_editor.resources.gifts import PLENTY_OF_GIFTS
from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.form import Form, changes, opened_form
from savegame_window.editing.quick_actions import (
    ACTION_GROUPS,
    ON_THEIR_OWN,
    Options,
    QuickAction,
    what_is_left,
    with_all_actions,
)

BLADE = HeroName("Character_HR_BLAD")
CREDITS = ResourceName("credits")
SALVE = ResourceName("healing-salve")
WOLFSBANE = ResourceName("wolfsbane")
GIFT = GIFTS.resources[0].name


def _friendship(level: int, points: int) -> Friendship:
    return Friendship(object_id=ObjectId(9), level=level, points=points, prestige=0)


def _options() -> Options:
    return Options(random=Random(1))


def _action(title: str) -> QuickAction:
    return next(
        action
        for group in (*ACTION_GROUPS, ON_THEIR_OWN)
        for action in group.actions
        if action.title == title
    )


def _opened(recorded: Mapping[ResourceName, int]) -> Form:
    return opened_form(recorded, {}, [], [])


def _with_friend(level: int, points: int) -> Form:
    blade = HeroStats(
        hero=BLADE,
        object_id=ObjectId(1),
        level=12,
        experience=0,
        bonuses={},
        balance=NO_BALANCE,
        friendship=_friendship(level, points),
        combat_bonus=WITHOUT_BONUS,
    )

    return replace(_opened({}), stats=(WantedStats(recorded=blade, current=blade),))


@pytest.mark.unit
def test_raising_neither_lowers_an_amount_nor_fills_one_not_found_yet() -> None:
    form = _opened(
        {
            CREDITS: 90_000,
            SALVE: 0,
        }
    )
    raised = _action("Raise resources, reagents and combat items").apply(
        form, _options()
    )

    amounts = changes(raised).amounts
    assert amounts[SALVE] == PLENTY_OF_ITEMS
    assert {
        CREDITS,
        WOLFSBANE,
        GIFT,
    }.isdisjoint(amounts)


@pytest.mark.unit
@pytest.mark.parametrize(
    ("points", "expected"),
    [
        (3, 20),
        (27, 27),
    ],
)
def test_friendship_is_filled_up_without_raising_its_level(
    points: int, expected: int
) -> None:
    form = _with_friend(level=1, points=points)

    filled = _action("Fill up friendship points").apply(form, _options())

    assert filled.stats[0].current.friendship == _friendship(1, expected)


@pytest.mark.unit
def test_doing_everything_leaves_the_levels_alone() -> None:
    opened = _with_friend(level=1, points=3)

    form = with_all_actions(opened, _options())

    assert form.stats[0].current.level == opened.stats[0].current.level
    assert changes(form).amounts[GIFT] == PLENTY_OF_GIFTS


@pytest.mark.unit
def test_an_action_says_what_it_would_do_until_it_is_done() -> None:
    action = _action("Raise all heroes to the highest level")
    form = _with_friend(level=1, points=3)
    done = action.apply(form, _options())

    assert what_is_left(action, form, includes_rewards=False).startswith("1 hero,")
    assert what_is_left(action, done, includes_rewards=False) == ""
