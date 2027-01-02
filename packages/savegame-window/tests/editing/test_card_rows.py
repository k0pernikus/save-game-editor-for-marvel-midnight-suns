from dataclasses import replace

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.card_stock import with_amount
from savegame_editor.decks.owned_decks import NO_MODIFICATION, Deck, OwnedCard
from savegame_editor.decks.wanted_deck import WantedDeck, unchanged
from savegame_window.editing.card_rows import (
    CardFilter,
    card_inventory,
    what_gets_lost,
)

BLADE = HeroName("Character_HR_BLAD")
CARDS = {card.title: card for card in read_cards() if card.hero == BLADE}


def _owned(number: int, card: Card) -> OwnedCard:
    return OwnedCard(
        object_id=ObjectId(number),
        card=card,
        template=card.gear,
        is_upgraded=False,
        modification=NO_MODIFICATION,
    )


def _deck() -> WantedDeck:
    reaper = CARDS["Reaper"]
    modified = replace(_owned(20, reaper), modification=reaper.modifications[0])

    return unchanged(
        Deck(
            hero=BLADE,
            owner=ObjectId(1),
            cards=tuple(_owned(number, CARDS["Stake"]) for number in range(2, 10)),
            spares=(modified, _owned(21, reaper)),
            found=frozenset((reaper.ability, CARDS["Stake"].ability)),
        )
    )


def _titles(deck: WantedDeck, wanted: CardFilter) -> list[str]:
    return [
        row.stock.card.title
        for cards in card_inventory((deck,), wanted)
        for row in cards.rows
    ]


@pytest.mark.unit
def test_every_card_of_the_hero_is_listed_with_its_amounts() -> None:
    (blade,) = card_inventory((_deck(),), CardFilter())

    rows = {row.stock.card.title: row.texts[1:4] for row in blade.rows}
    assert (blade.title, blade.found, blade.known) == ("Blade", 2, len(CARDS))
    assert rows["Stake"] == ("Heroic", "8", "8")
    assert rows["Reaper"] == ("Attack", "2", "")
    assert rows["Glaive"] == ("Legendary", "", "")


@pytest.mark.unit
def test_a_card_names_the_modifications_of_its_copies() -> None:
    (blade,) = card_inventory((_deck(),), CardFilter())

    rows = {row.stock.card.title: row.texts[4] for row in blade.rows}
    assert rows["Reaper"] == CARDS["Reaper"].modifications[0].title
    assert rows["Stake"] == ""


@pytest.mark.unit
def test_a_search_looks_into_the_effects() -> None:
    assert _titles(_deck(), CardFilter(text="LIFESTEAL")) == [
        "Stake",
    ]


@pytest.mark.unit
def test_a_missing_card_stays_listed_once_it_is_ticked() -> None:
    ticked = with_amount(_deck(), CARDS["Savage"], 1)

    missing = _titles(ticked, CardFilter(only_missing=True))
    assert "Savage" in missing
    assert "Reaper" not in missing


@pytest.mark.unit
def test_only_modified_cards_are_named_as_lost() -> None:
    reaper = CARDS["Reaper"]

    assert what_gets_lost((with_amount(_deck(), reaper, 1),)) == ""
    assert what_gets_lost((with_amount(_deck(), reaper, 0),)) == (
        f"Modified cards you lose: Blade's Reaper with {reaper.modifications[0].title}"
    )
