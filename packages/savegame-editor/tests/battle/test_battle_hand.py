import pytest

from savegame_editor.battle.battle_hand import (
    BattleCard,
    Pile,
    PlacedCard,
    WantedHand,
    opened_hand,
    with_card_in,
    with_special_card,
)
from savegame_editor.battle.special_cards import addable_cards, read_special_cards
from savegame_editor.containers.kits import ObjectId


def _card(number: int) -> BattleCard:
    return BattleCard(object_id=ObjectId(number), title=f"card {number}", owner="Blade")


def _hand(most_in_hand: int = 12) -> WantedHand:
    return opened_hand(
        ObjectId(99),
        most_in_hand,
        (
            PlacedCard(card=_card(1), pile="Hand"),
            PlacedCard(card=_card(2), pile="Hand"),
            PlacedCard(card=_card(3), pile="Draw pile"),
            PlacedCard(card=_card(4), pile="Draw pile"),
            PlacedCard(card=_card(5), pile="Draw pile"),
        ),
    )


def assert_piles(wanted: WantedHand, **expected: list[int]) -> None:
    fields: dict[str, Pile] = {
        "hand": "Hand",
        "draw": "Draw pile",
        "discards": "Played / Discarded",
    }
    actual = {
        name: [int(card.object_id) for card in wanted.cards_in(pile)]
        for name, pile in fields.items()
    }
    assert actual == expected


@pytest.mark.unit
def test_a_card_moves_and_the_others_keep_their_order() -> None:
    wanted = with_card_in(_hand(), _card(4), "Hand")

    assert_piles(
        wanted,
        hand=[
            1,
            2,
            4,
        ],
        draw=[
            3,
            5,
        ],
        discards=[],
    )
    assert wanted.change_count == 1


@pytest.mark.unit
def test_a_card_moved_there_and_back_is_no_change() -> None:
    there = with_card_in(_hand(), _card(3), "Hand")

    assert with_card_in(there, _card(3), "Draw pile") == _hand()


@pytest.mark.unit
def test_a_full_hand_takes_no_card() -> None:
    full = _hand(most_in_hand=2)

    assert with_card_in(full, _card(3), "Hand") == full


@pytest.mark.unit
def test_a_card_from_the_hand_can_be_discarded() -> None:
    wanted = with_card_in(_hand(), _card(1), "Played / Discarded")

    assert_piles(
        wanted,
        hand=[
            2,
        ],
        draw=[
            3,
            4,
            5,
        ],
        discards=[
            1,
        ],
    )


@pytest.mark.unit
def test_special_cards_are_added_to_the_hand_and_can_be_taken_out_again() -> None:
    rush, *_ = addable_cards([])

    once = with_special_card(_hand(), rush)
    twice = with_special_card(once, rush)

    assert twice.change_count == len(twice.added)
    assert twice.changed_piles == {
        "Hand",
    }
    assert with_card_in(twice, twice.cards_in("Hand")[-1], "Played / Discarded") == once


@pytest.mark.unit
def test_a_full_hand_takes_no_special_card() -> None:
    full = _hand(most_in_hand=2)

    assert with_special_card(full, addable_cards([])[0]) == full


@pytest.mark.unit
def test_charlies_cards_are_only_offered_when_charlie_fights() -> None:
    without = {
        card.owner
        for card in addable_cards(
            [
                "Character_HR_BLAD",
            ]
        )
    }
    together = {
        card.owner
        for card in addable_cards(
            [
                "Character_HR_CHRL",
            ]
        )
    }

    assert without == {
        "Mission card",
    }
    assert together == {
        "Mission card",
        "Charlie",
    }


@pytest.mark.integration
def test_a_hero_combo_costs_four_heroism() -> None:
    combo = read_special_cards()["Ability_HR_ComboBase"]

    assert (combo.heroism_cost, combo.heroism_gain) == ("4", "0")
