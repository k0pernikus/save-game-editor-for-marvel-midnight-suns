import pytest

from savegame_editor.containers.kits import PLAYER, ObjectId
from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, Deck, OwnedCard
from savegame_editor.decks.wanted_deck import WantedDeck, unchanged
from savegame_window.editing.card_menu import card_menu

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
        "Holy Flame (not found yet)",
        "Quick Slash",
        "Slash (already 2 in the deck)",
    ]
    assert _attacks(is_unfound_offered=True) == [
        "Charge",
        "Holy Flame",
        "Quick Slash",
        "Slash (already 2 in the deck)",
    ]
