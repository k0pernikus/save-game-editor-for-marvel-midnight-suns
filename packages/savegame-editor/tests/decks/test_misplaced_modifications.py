from random import Random

import pytest
from small_history import FIRST_CARD, hunter_card, small_history

from savegame_editor.containers.added_objects import owner_field
from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.decks.card_catalogue import read_cards
from savegame_editor.decks.misplaced_modifications import (
    APPLIED_FIELD,
    OFFERS_FIELD,
    misplaced_cards,
    with_repaired_modifications,
)
from savegame_editor.decks.owned_decks import GEAR_CLASS
from savegame_editor.unreal_format.property_bytes import (
    object_property,
    objects_property,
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
        "Heal",
    ],
    later={},
)
SLASH = ObjectId(FIRST_CARD)
FITTING = hunter_card("Slash").modifications[0].path
MISPLACED = next(
    modification.path
    for card in read_cards()
    for modification in card.modifications
    if modification not in hunter_card("Slash").modifications
)
ONLY_IN_THE_GAME = "/Game/Coda/Mods/AbilityMod_LineWidth.AbilityMod_LineWidth"


def _with_modifications(offers: list[str], applied_path: str) -> bytes:
    version = newest_versions(HISTORY, (GEAR_CLASS,))[SLASH]

    return applied(
        HISTORY,
        field_edits(
            HISTORY,
            version,
            {
                OFFERS_FIELD: objects_property(OFFERS_FIELD, offers),
                APPLIED_FIELD: object_property(APPLIED_FIELD, applied_path),
            },
        ),
    )


@pytest.mark.integration
def test_a_repair_replaces_only_what_does_not_fit() -> None:
    history = _with_modifications(
        [
            FITTING,
            MISPLACED,
        ],
        MISPLACED,
    )
    before = dict(latest_fields(history, GEAR_CLASS))

    repaired = with_repaired_modifications(history, Random(3))

    after = dict(latest_fields(repaired, GEAR_CLASS))
    slash = after.pop(SLASH)
    del before[SLASH]
    assert [found.object_id for found in misplaced_cards(history)] == [
        SLASH,
    ]
    assert misplaced_cards(repaired) == ()
    assert FITTING.encode() in slash.values[OFFERS_FIELD]
    assert after == before


@pytest.mark.integration
def test_a_modification_the_editor_does_not_know_is_left_alone() -> None:
    history = _with_modifications(
        [
            FITTING,
            ONLY_IN_THE_GAME,
        ],
        FITTING,
    )

    assert with_repaired_modifications(history, Random(3)) == history


@pytest.mark.integration
def test_a_card_nobody_can_get_anymore_does_not_count() -> None:
    history = _with_modifications(
        [
            FITTING,
            MISPLACED,
        ],
        MISPLACED,
    )
    version = newest_versions(history, (GEAR_CLASS,))[SLASH]
    nobody = {
        "OwnerID": owner_field(ObjectId(0)),
    }

    left_behind = applied(history, field_edits(history, version, nobody))

    assert misplaced_cards(left_behind) == ()
