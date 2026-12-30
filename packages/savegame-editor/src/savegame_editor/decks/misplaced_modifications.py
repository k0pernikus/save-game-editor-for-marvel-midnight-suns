from collections.abc import Mapping
from dataclasses import dataclass
from functools import cache
from random import Random

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import LatestFields, latest_fields
from savegame_editor.containers.owned_containers import owned_containers
from savegame_editor.containers.roster import roster_ids
from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.owned_decks import (
    GEAR_CLASS,
    NEW_CARD,
    inventory_id,
    owned_cards,
    owner_of,
)
from savegame_editor.unreal_format.byte_reader import Reader, int32_bytes
from savegame_editor.unreal_format.property_bytes import (
    object_property,
    objects_property,
)

OFFERS_FIELD = "TrainingTacticalModOptions"
APPLIED_FIELD = "TrainingTacticalMod"
COIL_CLASS = "/Script/CodaGame.GameState_EnemyLoot"


@dataclass(frozen=True, slots=True)
class ModifiedCard:
    object_id: ObjectId
    card: Card
    offers: tuple[str, ...]
    applied: str


@cache
def _every_modification() -> frozenset[str]:
    return frozenset(
        modification.path
        for card in read_cards()
        for modification in card.modifications
    )


def _is_misplaced(card: Card, path: str) -> bool:
    fitting = {modification.path for modification in card.modifications}

    return path in _every_modification() and path not in fitting


def _offers(fields: LatestFields) -> tuple[str, ...]:
    reader = Reader(fields.values.get(OFFERS_FIELD, int32_bytes(0)), 0)

    return tuple(reader.object_path() for _ in range(reader.int32()))


def _in_unopened_coils(history: bytes) -> frozenset[ObjectId]:
    unopened = {owned.entry.object_id for owned in owned_containers(history)}

    return frozenset(
        found.number
        for number, coil in latest_fields(history, COIL_CLASS).items()
        if number in unopened
        for found in ids_in(coil.values.get("GeneratedCards", b""))
    )


def _obtainable(
    history: bytes, gear: Mapping[ObjectId, LatestFields]
) -> Mapping[ObjectId, LatestFields]:
    owners = {
        *roster_ids(history).values(),
        inventory_id(history),
    }
    in_coils = _in_unopened_coils(history)

    return {
        number: fields
        for number, fields in gear.items()
        if owner_of(fields) in owners or number in in_coils
    }


def misplaced_cards(history: bytes) -> tuple[ModifiedCard, ...]:
    gear = _obtainable(history, latest_fields(history, GEAR_CLASS))
    cards = [
        ModifiedCard(
            object_id=owned.object_id,
            card=owned.card,
            offers=_offers(gear[owned.object_id]),
            applied=owned.modification.path,
        )
        for owned in owned_cards(gear)
        if owned.object_id is not NEW_CARD
    ]

    return tuple(
        found
        for found in cards
        if any(
            _is_misplaced(found.card, path) for path in (found.applied, *found.offers)
        )
    )


def _repaired_fields(found: ModifiedCard, chance: Random) -> Mapping[str, bytes]:
    present = (found.applied, *found.offers)
    fresh = [
        modification.path
        for modification in found.card.modifications
        if modification.path not in present
    ]
    rolled = iter(chance.sample(fresh, len(present)))
    applied_path, *offers = [
        next(rolled) if _is_misplaced(found.card, path) else path for path in present
    ]
    fields: dict[str, bytes] = {}
    if tuple(offers) != found.offers:
        fields[OFFERS_FIELD] = objects_property(OFFERS_FIELD, offers)

    if applied_path != found.applied:
        fields[APPLIED_FIELD] = object_property(APPLIED_FIELD, applied_path)

    return fields


def with_repaired_modifications(history: bytes, chance: Random) -> bytes:
    misplaced = misplaced_cards(history)
    versions = newest_versions(history, (GEAR_CLASS,))
    edits: list[Edit] = []
    for found in misplaced:
        edits += field_edits(
            history, versions[found.object_id], _repaired_fields(found, chance)
        )

    return applied(history, edits)
