import pytest
from deck_assertions import assert_fits, assert_refused

DECK = (
    "Slash",
    "Slash",
    "Quick Slash",
    "Quick Slash",
    "Heal",
    "Annihilation",
    "Whip",
    "Whip",
)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("place", "title", "reason"),
    [
        pytest.param(6, "Slash", "already 2 in the deck", id="a third copy"),
        pytest.param(6, "Charge", "already 4 Attacks", id="a fifth attack"),
        pytest.param(6, "Summon Charlie", "already 1 Legendary", id="two legendaries"),
        pytest.param(4, "Fury", "replaces the last Skill", id="no skill left"),
    ],
)
def test_a_card_that_breaks_a_rule_is_refused(
    place: int, title: str, reason: str
) -> None:
    assert_refused(DECK, place, title, reason)


@pytest.mark.integration
@pytest.mark.parametrize(
    ("place", "title"),
    [
        pytest.param(0, "Charge", id="one attack for another"),
        pytest.param(5, "Summon Charlie", id="one legendary for another"),
        pytest.param(4, "Dark Heal", id="one last skill for another"),
        pytest.param(0, "Slash", id="the card that is there"),
    ],
)
def test_a_card_may_take_the_place_of_its_like(place: int, title: str) -> None:
    assert_fits(DECK, place, title)
