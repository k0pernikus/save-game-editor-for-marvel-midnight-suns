from random import Random

import pytest
from deck_assertions import (
    assert_no_upgrade_effects,
    assert_one_new_card,
    assert_other_cards_unchanged,
    assert_same_cards,
    assert_titles,
)
from small_history import FIRST_CARD, NEXT_ID, hunter_card, small_history

from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.decks.owned_decks import Deck, owned_decks
from savegame_editor.decks.wanted_deck import (
    unchanged,
    with_card,
    with_every_upgrade,
    with_modification,
    with_upgrade,
)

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
HISTORY = small_history(
    TITLES,
    spares=[
        "Fury",
        "Charge",
    ],
    later={},
)


def _deck(history: bytes) -> Deck:
    return owned_decks(history)[0]


@pytest.mark.integration
def test_a_card_swapped_in_the_game_is_read_from_the_later_version() -> None:
    history = small_history(
        TITLES,
        spares=[],
        later={
            5: "Inspire",
        },
    )

    deck = _deck(history)

    assert_titles(
        deck.cards,
        [
            *TITLES[:5],
            "Inspire",
            *TITLES[6:],
        ],
    )
    assert_titles(
        deck.spares,
        [
            "Dark Heal",
        ],
    )


@pytest.mark.integration
def test_a_swap_takes_the_spare_and_keeps_the_old_card() -> None:
    before = _deck(HISTORY)
    wanted = with_card(unchanged(before), 6, hunter_card("Fury"))

    after = _deck(
        with_decks(
            HISTORY,
            [
                wanted,
            ],
            Random(1),
        )
    )

    assert_same_cards(after.cards, wanted.cards)
    assert_same_cards(
        after.spares,
        [
            before.cards[6],
            before.spares[1],
        ],
    )


@pytest.mark.integration
def test_a_card_without_a_spare_is_a_new_object() -> None:
    before = _deck(HISTORY)
    wanted = with_card(unchanged(before), 0, hunter_card("Deadly Ground"))

    history = with_decks(
        HISTORY,
        [
            wanted,
        ],
        Random(1),
    )

    after = _deck(history)
    assert_titles(
        after.cards,
        [
            "Deadly Ground",
            *TITLES[1:],
        ],
    )
    assert_one_new_card(before, after, NEXT_ID)
    assert_other_cards_unchanged(
        HISTORY,
        history,
        changed=[
            FIRST_CARD,
        ],
    )


@pytest.mark.integration
def test_an_upgrade_and_a_modification_are_read_back() -> None:
    before = _deck(HISTORY)
    blade = hunter_card("Bladestorm")
    numbered = next(item for item in blade.modifications if "_50" in item.path)
    swapped = with_card(unchanged(before), 6, blade)
    upgraded = with_upgrade(swapped, 6, is_upgraded=True)

    wanted = with_modification(upgraded, 6, numbered)

    held = _deck(
        with_decks(
            HISTORY,
            [
                wanted,
            ],
            Random(1),
        )
    ).cards[6]
    assert (held.card, held.is_upgraded, held.modification) == (blade, True, numbered)


@pytest.mark.integration
def test_removing_an_upgrade_leaves_a_plain_card_with_its_modification() -> None:
    plain = unchanged(_deck(HISTORY))
    numbered = plain.cards[6].card.modifications[0]
    modified = with_modification(plain, 6, numbered)
    upgraded = with_decks(
        HISTORY,
        [
            with_upgrade(modified, 6, is_upgraded=True),
        ],
        Random(1),
    )
    wanted = with_upgrade(unchanged(_deck(upgraded)), 6, is_upgraded=False)

    history = with_decks(
        upgraded,
        [
            wanted,
        ],
        Random(1),
    )

    held = _deck(history).cards[6]
    assert (held.is_upgraded, held.modification) == (False, numbered)
    assert_no_upgrade_effects(history, held)


@pytest.mark.integration
def test_adding_a_removed_upgrade_again_leaves_nothing_to_save() -> None:
    history = with_decks(
        HISTORY,
        [
            with_upgrade(unchanged(_deck(HISTORY)), 6, is_upgraded=True),
        ],
        Random(1),
    )
    deck = unchanged(_deck(history))

    removed = with_upgrade(deck, 6, is_upgraded=False)

    assert (removed.change_count, with_upgrade(removed, 6, is_upgraded=True)) == (
        1,
        deck,
    )


@pytest.mark.integration
def test_swapping_back_leaves_nothing_to_save() -> None:
    deck = unchanged(_deck(HISTORY))
    upgraded = with_upgrade(deck, 6, is_upgraded=True)
    away = with_card(upgraded, 6, hunter_card("Fury"))

    back = with_card(away, 6, hunter_card("Whip"))

    assert back == deck


@pytest.mark.integration
def test_upgrading_everything_reaches_spares_and_replaced_cards() -> None:
    before = _deck(HISTORY)
    upgraded = with_every_upgrade(unchanged(before))
    wanted = with_card(upgraded, 6, hunter_card("Fury"))

    after = _deck(
        with_decks(
            HISTORY,
            [
                wanted,
            ],
            Random(1),
        )
    )

    assert all(owned.is_upgraded for owned in (*after.cards, *after.spares))
    assert_same_cards(
        after.spares,
        [
            before.cards[6],
            before.spares[1],
        ],
    )


@pytest.mark.integration
def test_upgraded_spares_count_as_changes() -> None:
    upgraded = with_every_upgrade(unchanged(_deck(HISTORY)))

    assert (upgraded.change_count, upgraded.is_fully_upgraded) == (10, True)
