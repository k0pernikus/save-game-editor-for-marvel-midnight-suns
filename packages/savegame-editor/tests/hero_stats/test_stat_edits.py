from dataclasses import replace
from random import Random

import pytest
from small_history import hunter_card, small_history

from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.decks.owned_decks import owned_decks
from savegame_editor.decks.wanted_deck import unchanged, with_card
from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    CombatBonus,
    read_combat_bonuses,
)
from savegame_editor.hero_stats.owned_stats import owned_stats
from savegame_editor.hero_stats.stat_edits import with_stats
from savegame_editor.hero_stats.stat_rules import (
    STATS,
    HeroStats,
    WantedStats,
    with_balance,
    with_friendship,
    with_level,
    with_shown_value,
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
    spares=[],
    later={
        5: "Inspire",
    },
)


def _stronger(recorded: HeroStats) -> HeroStats:
    raised = with_level(recorded, recorded, 12)
    healthier = with_shown_value(raised, STATS[0], 500)

    balanced = with_balance(healthier, 30)

    return with_friendship(recorded, balanced, level=2, points=7)


@pytest.mark.integration
def test_stats_and_deck_of_one_hero_are_both_written() -> None:
    recorded = owned_stats(HISTORY)[0]
    wanted = _stronger(recorded)
    deck = with_card(unchanged(owned_decks(HISTORY)[0]), 0, hunter_card("Charge"))
    history = with_decks(
        HISTORY,
        [
            deck,
        ],
        Random(1),
    )

    changed = with_stats(
        history,
        [
            WantedStats(recorded=recorded, current=wanted),
        ],
    )

    assert owned_stats(changed) == (wanted,)
    assert owned_decks(changed)[0].cards[0].card.title == "Charge"


@pytest.mark.integration
def test_unchanged_stats_leave_the_save_alone() -> None:
    recorded = owned_stats(HISTORY)[0]

    kept = with_stats(
        HISTORY,
        [
            WantedStats(recorded=recorded, current=recorded),
        ],
    )

    assert kept == HISTORY


def _with_combat_bonus(history: bytes, bonus: CombatBonus) -> bytes:
    recorded = owned_stats(history)[0]
    wanted = replace(recorded, combat_bonus=bonus)

    return with_stats(
        history,
        [
            WantedStats(recorded=recorded, current=wanted),
        ],
    )


@pytest.mark.integration
def test_every_combat_bonus_is_written_and_can_be_taken_away() -> None:
    for bonus in read_combat_bonuses():
        rested = _with_combat_bonus(HISTORY, bonus)
        tired = _with_combat_bonus(rested, WITHOUT_BONUS)

        assert owned_stats(rested)[0].combat_bonus == bonus
        assert owned_stats(tired)[0].combat_bonus == WITHOUT_BONUS


@pytest.mark.integration
def test_a_numbered_combat_bonus_is_stored_like_in_the_game() -> None:
    redraws = next(
        bonus
        for bonus in read_combat_bonuses()
        if bonus.effect == "Start the mission with +2 Redraws."
    )
    stored = (
        b"/Game/Coda/Templates/CombatBonuses/CombatBonus_ExtraRedraws_2."
        b"CombatBonus_ExtraRedraws\x00\x03\x00\x00\x00"
    )

    assert stored in _with_combat_bonus(HISTORY, redraws)
