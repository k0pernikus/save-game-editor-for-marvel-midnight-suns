from dataclasses import replace

import pytest

from savegame_editor.battle.battle_hand import (
    BattleCard,
    PlacedCard,
    WantedHand,
    opened_hand,
    with_combo,
)
from savegame_editor.battle.battle_values import (
    BattleValues,
    Count,
    Fighter,
    WantedValues,
    opened_values,
    with_block,
    with_count,
    with_health,
)
from savegame_editor.battle.hero_combos import HeroCombo, possible_combos
from savegame_editor.containers.kits import ObjectId

COUNTS: dict[Count, int] = {
    "Heroism": 4,
    "Moves": 1,
}


def _fighter(number: int, name: str, health: float) -> Fighter:
    return Fighter(
        object_id=ObjectId(number), name=name, health=health, most_health=176, block=0
    )


BLADE = _fighter(1, "Blade", 147)
MAGIK = _fighter(2, "Magik", 176)
STORM = _fighter(3, "Storm", 0)
COMBO = HeroCombo(card=ObjectId(9), first=ObjectId(1), second=ObjectId(2))


def _values(*fighters: Fighter) -> WantedValues:
    return opened_values(BattleValues(counts=COUNTS, fighters=fighters))


def _hand(values: WantedValues) -> WantedHand:
    card = BattleCard(object_id=COMBO.card, title="Hero Combo", owner="Blade + Magik")
    opened = opened_hand(ObjectId(99), 12, (PlacedCard(card=card, pile="Hand"),))

    return replace(opened, values=values, recorded_combos=(COMBO,), combos=(COMBO,))


@pytest.mark.unit
def test_health_changes_in_percent_and_the_maximum_stays() -> None:
    wanted = with_health(_values(BLADE), BLADE, 50)

    assert wanted.current.fighters == (replace(BLADE, health=88),)


@pytest.mark.unit
def test_going_back_to_the_first_percentage_restores_the_exact_health() -> None:
    opened = _values(BLADE)
    there = with_health(opened, BLADE, 10)

    assert with_health(there, there.current.fighters[0], BLADE.percent) == opened


@pytest.mark.unit
def test_a_knocked_out_hero_stays_as_they_are() -> None:
    opened = _values(STORM)

    assert with_health(opened, STORM, 100) == opened
    assert with_block(opened, STORM, 50) == opened


@pytest.mark.unit
def test_every_changed_value_is_listed() -> None:
    shielded = with_block(_values(BLADE, MAGIK), MAGIK, 50)
    wanted = with_count(shielded, "Heroism", 99)

    assert [
        (change.what, change.before, change.after) for change in wanted.changes
    ] == [
        ("Heroism", "4", "10"),
        ("Magik, Block", "0", "50"),
    ]


@pytest.mark.unit
def test_two_heroes_have_only_one_combo() -> None:
    assert possible_combos(COMBO, _values(BLADE, MAGIK).current) == (COMBO,)
    assert possible_combos(COMBO, _values(BLADE, MAGIK, STORM).current) == (COMBO,)


@pytest.mark.unit
def test_a_combo_can_take_another_hero_and_return() -> None:
    standing = replace(STORM, health=100)
    hand = _hand(_values(BLADE, MAGIK, standing))
    others = possible_combos(COMBO, hand.values.current)[1:]

    changed = with_combo(hand, others[0])

    assert len(others) == len(("Blade + Storm", "Magik + Storm"))
    assert (
        (changed)  # well-actually: multi-line
        .cards_in("Hand")[0]
        .owner
    ) == "Blade + Storm"
    assert changed.change_count == 1
    assert with_combo(changed, COMBO) == hand
