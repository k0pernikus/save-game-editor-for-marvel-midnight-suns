from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from random import Random

from savegame_editor.containers.hero_maps import EQUIPPED_FIELD, FOUND, FOUND_FIELD
from savegame_editor.containers.kits import PLAYER, ObjectId, example_card
from savegame_editor.containers.object_ids import id_property, ids_in, with_ids
from savegame_editor.containers.rolled_kits import rolled_card
from savegame_editor.containers.roster import PLAYER_CLASS
from savegame_editor.decks.card_catalogue import Card, read_cards
from savegame_editor.decks.owned_decks import (
    GEAR_CLASS,
    slot_key,
)
from savegame_editor.hero_stats.owned_stats import (
    BALANCE_CLASS,
    BONUS_FIELD,
    FRIENDSHIP_CLASS,
    bonus_key,
)
from savegame_editor.hero_stats.stat_rules import StatName
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.unreal_format.byte_reader import (
    int32_bytes,
    int64_bytes,
    name_bytes,
    path_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.changed_map import (
    BY_CHOICE,
    BY_ID,
    BY_PATH,
    END_OF_STRUCT,
    ChangedMap,
    map_bytes,
)
from savegame_editor.unreal_format.property_bytes import (
    map_property,
    number_property,
    object_property,
    struct_property,
)

COLLECTION = ObjectId(1)
HUNTER = ObjectId(2)
BALANCE = ObjectId(3)
FRIENDSHIP = ObjectId(4)
FIRST_CARD = 10
NEXT_ID = 100
FRAME = 1
FIRST_INVENTORY = 2
END_OF_OBJECT = END_OF_STRUCT + int32_bytes(0)


@dataclass(frozen=True, slots=True)
class SmallObject:
    class_name: str
    previous_version: int
    data: bytes


def hunter_card(title: str) -> Card:
    return next(
        card for card in read_cards() if (card.hero, card.title) == (PLAYER, title)
    )


def _id_field(name: str, number: int) -> bytes:
    return struct_property(name, "StateObjectID", id_property(ObjectId(number)))


def _results(entries: Mapping[int, int]) -> bytes:
    states = b"".join(
        id_property(ObjectId(number)) + int32_bytes(index)
        for number, index in entries.items()
    )
    element = (
        map_property(
            "GameStates",
            "StructProperty",
            "IntProperty",
            int32_bytes(0) + int32_bytes(len(entries)) + states,
        )
        + END_OF_STRUCT
    )
    value = b"".join(
        [
            int32_bytes(1),
            struct_property("Results", "GameStateResult", element),
        ]
    )

    return b"".join(
        [
            name_bytes("Results"),
            name_bytes("ArrayProperty"),
            int32_bytes(len(value)),
            int32_bytes(0),
            name_bytes("StructProperty"),
            b"\x00",
            value,
        ]
    )


def _slots(numbers: Mapping[int, int], cards: Mapping[int, Card]) -> bytes:
    entries = {
        slot_key(place): b"".join(
            [
                _id_field("ItemId", number),
                object_property("ItemTemplate", cards[number].gear),
                END_OF_STRUCT,
            ]
        )
        for place, number in numbers.items()
    }

    return map_bytes(EQUIPPED_FIELD, ChangedMap(shape=BY_PATH, entries=entries))


def _bonuses(values: Mapping[StatName, int]) -> bytes:
    entries = {bonus_key(name): int32_bytes(value) for name, value in values.items()}

    return map_bytes(BONUS_FIELD, ChangedMap(shape=BY_CHOICE, entries=entries))


def _gear(number: int, card: Card, owner: ObjectId) -> SmallObject:
    example = rolled_card(example_card(), card, Random(1))
    linked = {found.number for found in ids_in(example.data) if found.number > 0}
    new_ids = dict.fromkeys(linked, owner) | {
        example.object_id: ObjectId(number),
    }

    return SmallObject(
        class_name=GEAR_CLASS,
        previous_version=-1,
        data=with_ids(example.data, new_ids),
    )


def _stored(objects: Sequence[SmallObject]) -> bytes:
    table = b"".join(
        string_bytes(item.class_name)
        + int32_bytes(FRAME)
        + int32_bytes(0)
        + int32_bytes(0)
        + int32_bytes(item.previous_version)
        for item in objects
    )
    contents = b"".join(int64_bytes(len(item.data)) + item.data for item in objects)

    return bytes(8) + int32_bytes(len(objects)) + table + contents


def small_history(
    deck: Sequence[str], spares: Sequence[str], later: Mapping[int, str]
) -> bytes:
    titles = [
        *deck,
        *spares,
        *later.values(),
    ]
    cards = {
        FIRST_CARD + place: hunter_card(title) for place, title in enumerate(titles)
    }
    in_collection = range(FIRST_CARD + len(deck), FIRST_CARD + len(deck) + len(spares))
    added_later = {
        place: FIRST_CARD + len(deck) + len(spares) + number
        for number, place in enumerate(later)
    }
    replaced = {FIRST_CARD + place for place in later}
    held = {place: FIRST_CARD + place for place in range(len(deck))}
    listed = [
        *in_collection,
        *replaced,
    ]
    collection = ChangedMap(
        shape=BY_ID,
        entries={
            id_property(ObjectId(number)): path_bytes(cards[number].gear)
            for number in listed
        },
    )
    found = ChangedMap(
        shape=BY_PATH,
        entries={path_bytes(card.ability): FOUND for card in cards.values()},
    )
    hunter = FIRST_INVENTORY + 1

    return _stored(
        [
            SmallObject(
                "/Script/TurnBasedCore.GameStateHistory",
                -1,
                _id_field("NextObjectID", NEXT_ID) + END_OF_OBJECT,
            ),
            SmallObject(
                "/Script/TurnBasedCore.GameStateFrame",
                -1,
                _results(
                    {
                        COLLECTION: FIRST_INVENTORY,
                    }
                )
                + END_OF_OBJECT,
            ),
            SmallObject(
                INVENTORY_CLASS,
                -1,
                _id_field("ObjectID", COLLECTION)
                + map_bytes("ObjectSet", collection)
                + END_OF_OBJECT,
            ),
            SmallObject(
                PLAYER_CLASS,
                -1,
                _id_field("ObjectID", HUNTER)
                + _slots(held, cards)
                + map_bytes(FOUND_FIELD, found)
                + number_property("CharacterLevel", 10)
                + number_property("TotalCharacterLevelXP", 1500)
                + _bonuses(
                    {
                        "Crit": 10,
                        "Power": 4,
                    }
                )
                + _id_field("BalanceStateID", BALANCE)
                + _id_field("FriendDataID", FRIENDSHIP)
                + END_OF_OBJECT,
            ),
            SmallObject(
                PLAYER_CLASS, hunter, _slots(added_later, cards) + END_OF_OBJECT
            ),
            SmallObject(
                BALANCE_CLASS,
                -1,
                number_property("BalanceValue", -59)
                + _id_field("ObjectID", BALANCE)
                + END_OF_OBJECT,
            ),
            SmallObject(
                FRIENDSHIP_CLASS,
                -1,
                number_property("FriendshipXP", 18)
                + _id_field("ObjectID", FRIENDSHIP)
                + END_OF_OBJECT,
            ),
            *[
                _gear(number, card, COLLECTION if number in listed else HUNTER)
                for number, card in cards.items()
            ],
        ]
    )
