from dataclasses import replace

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.decks.card_catalogue import read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, Deck, OwnedCard
from savegame_editor.decks.wanted_deck import with_every_upgrade
from savegame_editor.hero_stats.combat_bonuses import WITHOUT_BONUS
from savegame_editor.hero_stats.stat_rules import (
    NO_FRIENDSHIP,
    Balance,
    HeroStats,
    with_balance,
    with_level,
)
from savegame_editor.resources.resource import ResourceName
from savegame_window.editing.change_list import change_list
from savegame_window.editing.form import (
    Form,
    opened_form,
    with_deck,
    with_shuffled_contents,
    with_stats,
    with_value,
)

BLADE = HeroName("Character_HR_BLAD")
CREDITS = ResourceName("credits")


def _owned(number: int, title: str, *, is_upgraded: bool) -> OwnedCard:
    card = next(
        card for card in read_cards() if (card.hero, card.title) == (BLADE, title)
    )

    return OwnedCard(
        object_id=ObjectId(number),
        card=card,
        template=card.gear,
        is_upgraded=is_upgraded,
        modification=NO_MODIFICATION,
    )


def _deck() -> Deck:
    return Deck(
        hero=BLADE,
        owner=ObjectId(1),
        cards=(
            _owned(2, "Strike", is_upgraded=True),
            _owned(3, "Stake", is_upgraded=False),
        ),
        spares=(_owned(4, "Savage", is_upgraded=False),),
        found=frozenset(),
    )


def _stats() -> HeroStats:
    return HeroStats(
        hero=BLADE,
        object_id=ObjectId(1),
        level=10,
        experience=0,
        bonuses={},
        balance=Balance(object_id=ObjectId(5), value=-67),
        friendship=NO_FRIENDSHIP,
        combat_bonus=WITHOUT_BONUS,
    )


def _opened() -> Form:
    return opened_form(
        {
            CREDITS: 11,
        },
        {},
        [
            _deck(),
        ],
        [
            _stats(),
        ],
    )


def _lines(form: Form) -> list[str]:
    return [
        f"{change.what}: {change.before} -> {change.after}"
        for change in change_list(form)
    ]


@pytest.mark.integration
def test_amounts_and_shuffled_contents_are_listed() -> None:
    form = with_shuffled_contents(with_value(_opened(), CREDITS, 500))

    assert _lines(form) == [
        "Credits: 11 -> 500",
        "Contents of the containers: as saved -> shuffled",
    ]


@pytest.mark.integration
def test_rarities_are_listed_with_what_they_belong_to() -> None:
    form = with_value(_opened(), ResourceName("epic-gamma-coil"), 3)

    assert _lines(with_value(form, ResourceName("epic-blueprint"), 2)) == [
        "Blueprints, Epic: 0 -> 2",
        "Gamma Coils, Epic: 0 -> 3",
    ]


@pytest.mark.integration
def test_upgraded_cards_are_listed_with_their_place_and_spares() -> None:
    form = _opened()

    assert _lines(with_deck(form, with_every_upgrade(form.decks[0]))) == [
        "Blade, card 2: Stake -> Stake, upgraded",
        "Blade, spare card: Savage -> Savage, upgraded",
    ]


@pytest.mark.integration
def test_a_level_lists_the_stats_that_rise_with_it() -> None:
    form = _opened()
    hero = form.stats[0]
    leveled = with_level(hero.recorded, hero.current, 11)
    wanted = replace(hero, current=with_balance(leveled, 30))
    lines = _lines(with_stats(form, wanted))

    assert lines[0] == "Blade, Level: 10 -> 11"
    assert lines[1].startswith("Blade, Health: 190 -> ")
    assert lines[2].startswith("Blade, Offense: 43 -> ")
    assert lines[3:] == [
        "Blade, Balance: Dark 67 -> Light 30",
    ]


@pytest.mark.integration
def test_an_unchanged_save_lists_nothing() -> None:
    assert change_list(_opened()) == ()
