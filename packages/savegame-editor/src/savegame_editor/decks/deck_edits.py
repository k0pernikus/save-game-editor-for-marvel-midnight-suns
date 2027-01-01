from collections.abc import Iterator, Mapping, Sequence
from dataclasses import dataclass, replace
from itertools import count
from random import Random

from savegame_editor.containers.added_objects import (
    NewObject,
    added_object_edits,
    owner_field,
    placement,
)
from savegame_editor.containers.hero_maps import EQUIPPED_FIELD, FOUND, FOUND_FIELD
from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import ObjectId, example_card
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property, ids_in, with_ids
from savegame_editor.containers.object_versions import ObjectVersion
from savegame_editor.containers.rolled_kits import rolled_card
from savegame_editor.containers.roster import PLAYER_CLASS
from savegame_editor.decks.card_catalogue import Card
from savegame_editor.decks.owned_decks import (
    GEAR_CLASS,
    NEW_CARD,
    NO_MODIFICATION,
    OwnedCard,
    inventory_id,
    slot_key,
)
from savegame_editor.decks.wanted_deck import WantedDeck
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.inventory.object_table import (
    NO_PREVIOUS_VERSION,
    InventoryError,
)
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_ID,
    BY_PATH,
    END_OF_STRUCT,
    changed_map_in,
    map_bytes,
    with_entries,
    without_entries,
)
from savegame_editor.unreal_format.property_bytes import (
    flag_property,
    number_property,
    object_property,
    objects_property,
    struct_property,
)

COLLECTION_FIELD = "ObjectSet"


@dataclass(frozen=True, slots=True)
class Held:
    object_id: ObjectId
    owned: OwnedCard


@dataclass(frozen=True, slots=True)
class NewSpare:
    object_id: ObjectId
    card: Card


@dataclass(frozen=True, slots=True)
class PlacedDeck:
    wanted: WantedDeck
    held: tuple[Held, ...]
    new_spares: tuple[NewSpare, ...]


def _new_object(
    card: Card, object_id: ObjectId, owner: ObjectId, chance: Random
) -> NewObject:
    example = rolled_card(example_card(), card, chance)
    others = {found.number for found in ids_in(example.data) if found.number > 0}
    new_ids = dict.fromkeys(others, owner) | {
        example.object_id: object_id,
    }

    return NewObject(
        item=example, object_id=object_id, data=with_ids(example.data, new_ids)
    )


def _placed(wanted: WantedDeck, new_ids: Iterator[ObjectId]) -> PlacedDeck:
    return PlacedDeck(
        wanted=wanted,
        held=tuple(
            Held(
                object_id=next(new_ids)
                if owned.object_id is NEW_CARD
                else owned.object_id,
                owned=owned,
            )
            for owned in wanted.cards
        ),
        new_spares=tuple(
            NewSpare(object_id=next(new_ids), card=card) for card in wanted.new_spares
        ),
    )


def _slot_entry(held: Held) -> bytes:
    return b"".join(
        [
            struct_property("ItemId", "StateObjectID", id_property(held.object_id)),
            object_property("ItemTemplate", held.owned.template),
            END_OF_STRUCT,
        ]
    )


def _hero_fields(
    history: bytes, version: ObjectVersion, deck: PlacedDeck
) -> Mapping[str, bytes]:
    recorded = deck.wanted.recorded
    slots = {
        slot_key(place): _slot_entry(held)
        for place, held in enumerate(deck.held)
        if held.object_id != recorded.cards[place].object_id
    }
    found = {
        path_bytes(card.ability): FOUND
        for card in (*deck.wanted.plain_cards, *deck.wanted.new_spares)
        if card.ability not in recorded.found
    }
    fields = {
        EQUIPPED_FIELD: slots,
        FOUND_FIELD: found,
    }

    return {
        name: map_bytes(
            name,
            with_entries(
                changed_map_in(history, version.fields, name, BY_PATH), entries
            ),
        )
        for name, entries in fields.items()
        if entries
    }


def _upgrade_fields(card: Card) -> Mapping[str, bytes]:
    return {
        "TacticalModifiers": objects_property("TacticalModifiers", card.upgrade),
        "ItemLevel": number_property("ItemLevel", 1),
    }


def _fields_without_upgrade() -> Mapping[str, bytes]:
    return {
        "TacticalModifiers": objects_property("TacticalModifiers", ()),
        "ItemLevel": number_property("ItemLevel", 0),
    }


def _card_fields(held: Held, earlier: OwnedCard) -> Mapping[str, bytes]:
    owned = held.owned
    fields: dict[str, bytes] = {}
    if owned.is_upgraded and not earlier.is_upgraded:
        fields |= _upgrade_fields(owned.card)

    if earlier.is_upgraded and not owned.is_upgraded:
        fields |= _fields_without_upgrade()

    if owned.modification != earlier.modification:
        fields["TrainingTacticalMod"] = object_property(
            "TrainingTacticalMod", owned.modification.path
        )

    return fields


def _earlier(held: Held, wanted: WantedDeck) -> OwnedCard:
    recorded = wanted.recorded
    fresh = replace(held.owned, is_upgraded=False, modification=NO_MODIFICATION)
    known = [
        owned
        for owned in (*recorded.cards, *recorded.spares)
        if owned.object_id == held.object_id
    ]

    return next(iter(known), fresh)


def _left(deck: PlacedDeck) -> list[OwnedCard]:
    held = {held.object_id for held in deck.held} | deck.wanted.removed

    return [
        owned for owned in deck.wanted.recorded.cards if owned.object_id not in held
    ]


def _joined(deck: PlacedDeck) -> list[ObjectId]:
    before = {owned.object_id for owned in deck.wanted.recorded.cards}

    return [
        held.object_id
        for held in deck.held
        if held.owned.object_id is not NEW_CARD and held.object_id not in before
    ]


def _known_id(owned: OwnedCard) -> ObjectId:
    if owned.object_id is NEW_CARD:
        raise InventoryError("a new card cannot leave a deck")

    return owned.object_id


def _collection_fields(
    history: bytes, version: ObjectVersion, decks: Sequence[PlacedDeck]
) -> Mapping[str, bytes]:
    left = {
        id_property(_known_id(owned)): path_bytes(owned.template)
        for deck in decks
        for owned in _left(deck)
    }
    added = {
        id_property(spare.object_id): path_bytes(spare.card.gear)
        for deck in decks
        for spare in deck.new_spares
    }
    gone = tuple(
        id_property(number)
        for deck in decks
        for number in (*_joined(deck), *sorted(deck.wanted.removed))
    )
    listed = left | added
    if not listed and not gone:
        return {}

    current = changed_map_in(history, version.fields, COLLECTION_FIELD, BY_ID)
    changed = with_entries(without_entries(current, gone), listed)
    if version.item.previous_version == NO_PREVIOUS_VERSION:
        changed = replace(changed, removed=())

    return {
        COLLECTION_FIELD: map_bytes(COLLECTION_FIELD, changed),
    }


def _new_objects(
    decks: Sequence[PlacedDeck], collection: ObjectId, chance: Random
) -> list[NewObject]:
    held = [
        _new_object(held.owned.card, held.object_id, deck.wanted.recorded.owner, chance)
        for deck in decks
        for held in deck.held
        if held.owned.object_id is NEW_CARD
    ]
    spare = [
        _new_object(spare.card, spare.object_id, collection, chance)
        for deck in decks
        for spare in deck.new_spares
    ]

    return [
        *held,
        *spare,
    ]


def _owner_fields(
    held: Held, joined: Sequence[ObjectId], owner: ObjectId
) -> Mapping[str, bytes]:
    if held.object_id not in joined:
        return {}

    return {
        "OwnerID": owner_field(owner),
    }


def _rest_fields(
    owned: OwnedCard, deck: PlacedDeck, collection: ObjectId
) -> Mapping[str, bytes]:
    fields: dict[str, bytes] = {}
    if owned in deck.wanted.upgraded_rest:
        fields |= _upgrade_fields(owned.card)

    if owned in _left(deck):
        fields["OwnerID"] = owner_field(collection)

    return fields


def _one_deck_edits(
    history: bytes,
    versions: Mapping[ObjectId, ObjectVersion],
    deck: PlacedDeck,
    collection: ObjectId,
) -> list[Edit]:
    owner = deck.wanted.recorded.owner
    hero = versions[owner]
    joined = _joined(deck)
    edits = field_edits(history, hero, _hero_fields(history, hero, deck))
    for held in deck.held:
        moved = _owner_fields(held, joined, owner)
        changed = _card_fields(held, _earlier(held, deck.wanted))
        edits += field_edits(
            history,
            versions[held.object_id],
            {
                **moved,
                **changed,
            },
        )

    for owned in deck.wanted.rest:
        edits += field_edits(
            history,
            versions[_known_id(owned)],
            _rest_fields(owned, deck, collection),
        )

    for number in sorted(deck.wanted.removed):
        edits += field_edits(
            history,
            versions[number],
            {
                "bRemoved": flag_property("bRemoved"),
            },
        )

    return edits


def _deck_edits(history: bytes, decks: Sequence[PlacedDeck]) -> list[Edit]:
    versions = newest_versions(
        history, (HERO_CLASS, PLAYER_CLASS, GEAR_CLASS, INVENTORY_CLASS)
    )
    collection = inventory_id(history)
    inventory = versions[collection]
    edits = field_edits(
        history, inventory, _collection_fields(history, inventory, decks)
    )
    for deck in decks:
        edits += _one_deck_edits(history, versions, deck, collection)

    return edits


def with_decks(history: bytes, wanted: Sequence[WantedDeck], chance: Random) -> bytes:
    changed = [deck for deck in wanted if deck.change_count]
    if not changed:
        return history

    place = placement(history)
    new_ids = map(ObjectId, count(place.next_id.number))
    decks = [_placed(deck, new_ids) for deck in changed]
    new = _new_objects(decks, inventory_id(history), chance)
    grown = applied(history, added_object_edits(history, place, new))

    return applied(grown, _deck_edits(grown, decks))
