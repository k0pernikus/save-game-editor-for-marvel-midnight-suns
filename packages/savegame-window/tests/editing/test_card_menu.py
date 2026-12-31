from dataclasses import replace

import pytest

from savegame_editor.containers.kits import PLAYER, ObjectId
from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, Deck, OwnedCard
from savegame_editor.decks.wanted_deck import WantedDeck, unchanged
from savegame_window.editing.card_menu import card_menu, deck_summary
from savegame_window.editing.form import (
    changes,
    opened_form,
    with_every_deck_upgraded,
)

TITLES = (
    "Slash",
    "Slash",
    "Quick Slash",
    "Heal",
    "Heal",
    "Dark Heal",
    "Whip",
    "Whip",
)


def _card(title: str) -> Card:
    return next(
        card for card in read_cards() if (card.hero, card.title) == (PLAYER, title)
    )


def _deck() -> WantedDeck:
    cards = [_card(title) for title in TITLES]

    return unchanged(
        Deck(
            hero=PLAYER,
            owner=ObjectId(1),
            cards=tuple(
                OwnedCard(
                    object_id=ObjectId(number),
                    card=card,
                    template=card.gear,
                    is_upgraded=False,
                    modification=NO_MODIFICATION,
                )
                for number, card in enumerate(cards, 2)
            ),
            spares=(),
            found=frozenset(card.ability for card in cards),
        )
    )


def _attacks(*, is_unfound_offered: bool) -> list[str]:
    groups = card_menu(_deck(), 2, is_unfound_offered=is_unfound_offered)

    return [option.label for option in groups[0].options][:4]


@pytest.mark.integration
def test_unfound_cards_say_so_until_they_are_enabled() -> None:
    assert _attacks(is_unfound_offered=False) == [
        "Charge (not found yet)",
        "☼ Holy Flame (not found yet)",
        "Quick Slash",
        "Slash (already 2 in the deck)",
    ]
    assert _attacks(is_unfound_offered=True) == [
        "Charge",
        "☼ Holy Flame",
        "Quick Slash",
        "Slash (already 2 in the deck)",
    ]


@pytest.mark.integration
def test_the_summary_counts_light_and_dark_cards_of_the_hunter() -> None:
    assert deck_summary(_deck()).split("     ")[-2:] == [
        "☼ Light: 2",
        "☾ Dark: 3",
    ]


@pytest.mark.integration
def test_upgrading_every_deck_leaves_modifications_and_upgraded_cards_alone() -> None:
    deck = _deck().recorded
    upgraded = replace(deck.cards[0], is_upgraded=True)
    changed = replace(deck, cards=(upgraded, *deck.cards[1:]))
    form = opened_form(
        {},
        {},
        [
            changed,
        ],
        [],
    )

    wanted = changes(with_every_deck_upgraded(form)).decks[0]

    assert wanted.changed_places == (1, 2, 3, 4, 5, 6, 7)
    assert all(held.is_upgraded for held in wanted.cards)
    assert {held.modification for held in wanted.cards} == {
        NO_MODIFICATION,
    }
