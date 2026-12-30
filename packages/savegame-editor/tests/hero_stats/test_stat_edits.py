from random import Random

import pytest
from small_history import hunter_card, small_history

from savegame_editor.decks.deck_edits import with_decks
from savegame_editor.decks.owned_decks import owned_decks
from savegame_editor.decks.wanted_deck import unchanged, with_card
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
