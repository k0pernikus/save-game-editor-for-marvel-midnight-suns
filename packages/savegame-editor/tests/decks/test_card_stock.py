from dataclasses import replace
from random import Random

import pytest
from deck_assertions import assert_same_cards, assert_titles
from small_history import hunter_card, small_history

from savegame_editor.decks.card_stock import stock_of, with_amount, with_every_card
from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.decks.owned_decks import Deck, owned_decks
from savegame_editor.decks.wanted_deck import WantedDeck, unchanged, with_card

TITLES = (
    "Slash",
    "Slash",
    "Quick Slash",
    "Quick Slash",
    "Heal",
    "Dark Heal",
    "Whip",
    "Whip",
)
SPARES = [
    "Fury",
    "Fury",
    "Charge",
]
HISTORY = small_history(TITLES, spares=SPARES, later={})
FURY = hunter_card("Fury")
WHIP = hunter_card("Whip")


def _opened() -> WantedDeck:
    return unchanged(owned_decks(HISTORY)[0])


def _with_a_modified_fury() -> WantedDeck:
    deck = _opened().recorded
    first, *others = deck.spares
    modified = replace(first, modification=FURY.modifications[0])

    return unchanged(replace(deck, spares=(modified, *others)))


def _saved(wanted: WantedDeck) -> Deck:
    history = with_decks(
        HISTORY,
        [
            wanted,
        ],
        Random(1),
    )

    return owned_decks(history)[0]


@pytest.mark.integration
def test_more_copies_are_new_spare_cards() -> None:
    after = _saved(with_amount(_opened(), FURY, 4))

    assert_titles(
        after.spares,
        [
            *SPARES,
            "Fury",
            "Fury",
        ],
    )
    assert_titles(after.cards, list(TITLES))


@pytest.mark.integration
def test_fewer_copies_are_gone_from_the_collection() -> None:
    after = _saved(with_amount(_opened(), FURY, 0))

    assert_titles(
        after.spares,
        [
            "Charge",
        ],
    )


@pytest.mark.integration
def test_a_card_in_the_deck_stays() -> None:
    wanted = with_amount(_opened(), WHIP, 0)

    assert wanted == _opened()


@pytest.mark.integration
def test_a_modified_copy_goes_last_and_is_named() -> None:
    opened = _with_a_modified_fury()

    one_left = with_amount(opened, FURY, 1)
    none_left = with_amount(opened, FURY, 0)

    assert stock_of(one_left, FURY).lost_modifications == ()
    assert stock_of(none_left, FURY).lost_modifications == (
        FURY.modifications[0].title,
    )


@pytest.mark.integration
def test_an_amount_changed_there_and_back_is_no_change() -> None:
    opened = _opened()

    for amount in (0, 7):
        there = with_amount(opened, FURY, amount)
        assert there.change_count == 1
        assert with_amount(there, FURY, len(SPARES) - 1) == opened


@pytest.mark.integration
def test_every_card_but_the_legendary_ones_is_granted_once() -> None:
    wanted = with_every_card(_opened())

    granted = [card.title for card in wanted.new_spares]
    assert len(granted) == len(set(granted))
    assert not any(card.is_legendary for card in wanted.new_spares)
    after = _saved(wanted)
    assert {card.ability for card in wanted.new_spares} <= after.found


@pytest.mark.integration
def test_a_swap_uses_the_card_that_was_just_added() -> None:
    inspire = hunter_card("Inspire")
    added = with_amount(_opened(), inspire, 1)

    swapped = with_card(added, 0, inspire)

    assert stock_of(swapped, inspire).amount == 1
    assert_same_cards(_saved(swapped).spares[1:], _opened().recorded.spares)
