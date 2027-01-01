from dataclasses import replace

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.decks.card_catalogue import Modification, read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard

BLADE = HeroName("Character_HR_BLAD")


def _owned(title: str) -> OwnedCard:
    card = next(
        card for card in read_cards() if (card.hero, card.title) == (BLADE, title)
    )

    return OwnedCard(
        object_id=ObjectId(1),
        card=card,
        template=card.gear,
        is_upgraded=False,
        modification=NO_MODIFICATION,
    )


def _modified(title: str, modification: str) -> OwnedCard:
    held = _owned(title)

    return replace(
        held,
        modification=next(
            entry for entry in held.card.modifications if entry.title == modification
        ),
    )


def assert_effect(held: OwnedCard, text: str, *, cost: int, gain: int) -> None:
    actual = (held.effect_text, held.heroism_cost, held.heroism_gain)
    assert actual == (text, cost, gain)


@pytest.mark.integration
def test_an_upgrade_changes_the_text_and_the_cost() -> None:
    stake = _owned("Stake")

    assert_effect(stake, "Lifesteal.", cost=3, gain=0)
    assert_effect(
        replace(stake, is_upgraded=True),
        "+25% Offense damage. Lifesteal.",
        cost=2,
        gain=0,
    )


@pytest.mark.integration
def test_a_modification_changes_the_heroism_and_adds_its_effect() -> None:
    assert_effect(
        _modified("Savage", "-1 Heroism Cost"),
        "If target has Block, +200% Offense damage. -1 Heroism cost.",
        cost=1,
        gain=0,
    )
    assert_effect(
        _modified("Strike", "+1 Heroism Generated"),
        "Chain 2. +1 Heroism.",
        cost=0,
        gain=2,
    )


@pytest.mark.integration
def test_a_modification_the_editor_does_not_know_shows_its_name() -> None:
    unknown = Modification(title="AbilityMod_Unknown", path="/Game/AbilityMod_Unknown")

    assert_effect(
        replace(_owned("Strike"), modification=unknown),
        "Chain 2. AbilityMod_Unknown",
        cost=0,
        gain=1,
    )
