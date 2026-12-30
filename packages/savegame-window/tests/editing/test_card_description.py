from dataclasses import replace

import pytest

from savegame_editor.containers.kits import HeroName, ObjectId
from savegame_editor.decks.card_catalogue import Modification, read_cards
from savegame_editor.decks.owned_decks import NO_MODIFICATION, OwnedCard
from savegame_window.editing.card_description import card_description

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


def _fitting(held: OwnedCard, title: str) -> Modification:
    return next(entry for entry in held.card.modifications if entry.title == title)


@pytest.mark.integration
def test_a_card_tells_its_text_and_its_heroism() -> None:
    hunger = _owned("The Hunger")

    assert card_description(hunger) == (
        "Apply 2 Marked to every enemy with Bleed. Free.\n"
        "Heroism cost: 0, Heroism gain: 0"
    )
    assert card_description(replace(hunger, is_upgraded=True)) == (
        "Apply 2 Marked to every enemy with Bleed. Free. "
        "Recover Health equal to 100% Offense for each enemy with Bleed.\n"
        "Heroism cost: 0, Heroism gain: 0"
    )


@pytest.mark.integration
def test_an_upgrade_changes_the_heroism_cost() -> None:
    stake = _owned("Stake")

    assert card_description(stake) == ("Lifesteal.\nHeroism cost: 3, Heroism gain: 0")
    assert card_description(replace(stake, is_upgraded=True)) == (
        "+25% Offense damage. Lifesteal.\nHeroism cost: 2, Heroism gain: 0"
    )


@pytest.mark.integration
def test_a_modification_changes_the_heroism_and_names_its_effect() -> None:
    savage = _owned("Savage")
    strike = _owned("Strike")
    cheaper = replace(savage, modification=_fitting(savage, "-1 Heroism Cost"))
    richer = replace(strike, modification=_fitting(strike, "+1 Heroism Generated"))

    assert card_description(cheaper).splitlines()[1:] == [
        "Heroism cost: 1, Heroism gain: 0",
        "Modification: -1 Heroism cost.",
    ]
    assert card_description(richer).splitlines()[1:] == [
        "Heroism cost: 0, Heroism gain: 2",
        "Modification: +1 Heroism.",
    ]


@pytest.mark.integration
def test_a_modification_the_editor_does_not_know_shows_its_name() -> None:
    unknown = Modification(title="AbilityMod_Unknown", path="/Game/AbilityMod_Unknown")
    strike = replace(_owned("Strike"), modification=unknown)

    assert card_description(strike).splitlines()[-1] == (
        "Modification: AbilityMod_Unknown"
    )
