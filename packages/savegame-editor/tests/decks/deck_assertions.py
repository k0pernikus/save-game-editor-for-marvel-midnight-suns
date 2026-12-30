from collections import Counter
from collections.abc import Sequence

from small_history import hunter_card

from savegame_editor.containers.object_versions import (
    ObjectVersion,
    latest_fields,
    object_versions,
)
from savegame_editor.decks.deck_rules import FITS, verdict
from savegame_editor.decks.owned_decks import (
    GEAR_CLASS,
    NEW_CARD,
    Deck,
    OwnedCard,
)
from savegame_editor.unreal_format.byte_reader import int32_bytes


def assert_titles(actual: Sequence[OwnedCard], expected: Sequence[str]) -> None:
    titles = [owned.card.title for owned in actual]
    assert titles == list(expected), f"got {titles}"


def assert_same_cards(
    actual: Sequence[OwnedCard], expected: Sequence[OwnedCard]
) -> None:
    got = Counter(str(owned.object_id) for owned in actual)
    wanted = Counter(str(owned.object_id) for owned in expected)
    assert got == wanted, f"got the objects {got}, expected {wanted}"


def assert_refused(deck: Sequence[str], place: int, title: str, reason: str) -> None:
    cards = [hunter_card(held) for held in deck]
    actual = verdict(cards, place, hunter_card(title))
    assert actual == reason, f"{title} in place {place + 1}: {actual}"


def assert_fits(deck: Sequence[str], place: int, title: str) -> None:
    cards = [hunter_card(held) for held in deck]
    actual = verdict(cards, place, hunter_card(title))
    assert actual is FITS, f"{title} in place {place + 1}: {actual}"


def assert_one_new_card(before: Deck, after: Deck, expected_id: int) -> None:
    known = {owned.object_id for owned in (*before.cards, *before.spares)}
    now = [owned.object_id for owned in (*after.cards, *after.spares)]
    new = [number for number in now if number not in known]
    assert (new, len(now)) == (
        [
            expected_id,
        ],
        len(known) + 1,
    ), f"new cards: {new}"


def _gear(history: bytes) -> list[ObjectVersion]:
    return list(object_versions(history, (GEAR_CLASS,)))


def assert_other_cards_unchanged(
    before: bytes, after: bytes, changed: Sequence[int]
) -> None:
    pairs = zip(_gear(before), _gear(after), strict=False)
    different = [
        old.object_id
        for old, new in pairs
        if before[old.item.data_offset : old.fields[-1].end]
        != after[new.item.data_offset : new.fields[-1].end]
    ]
    assert different == list(changed), f"changed cards: {different}"


def assert_no_upgrade_effects(history: bytes, held: OwnedCard) -> None:
    assert held.object_id is not NEW_CARD, "the card has no object yet"
    values = latest_fields(history, GEAR_CLASS)[held.object_id].values
    effects = values["TacticalModifiers"]
    assert effects == int32_bytes(0), f"the card still has effects: {effects!r}"
