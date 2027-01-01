from collections.abc import Mapping, Sequence

from savegame_editor.battle.battle_hand import (
    NO_BATTLE,
    BattleHand,
    WantedHand,
)
from savegame_editor.battle.combo_edits import ABILITY_CLASS, id_field, with_combos
from savegame_editor.battle.current_battle import (
    DECK_CLASS,
    PILE_FIELDS,
    battle_of,
)
from savegame_editor.battle.fighters import fighters, with_values
from savegame_editor.battle.special_cards import SpecialCard
from savegame_editor.containers.added_objects import (
    NewObject,
    added_object_edits,
    placement,
)
from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.kits import KitObject, ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.unreal_format.byte_reader import int32_bytes
from savegame_editor.unreal_format.changed_map import END_OF_STRUCT
from savegame_editor.unreal_format.property_bytes import (
    flag_property,
    name_property,
    object_property,
    structs_property,
)

ABILITY_SIZE = 440
TEMPORARY_FIELD = "TemporaryIDs"


def _ids_bytes(field: str, numbers: Sequence[ObjectId]) -> bytes:
    return structs_property(
        field, "StateObjectID", [id_property(number) for number in numbers]
    )


def _new_ability(
    special: SpecialCard, object_id: ObjectId, owner: ObjectId
) -> NewObject:
    data = b"".join(
        [
            id_field("OwnerID", owner),
            id_field("CasterID", owner),
            object_property("MyTemplate", special.path),
            name_property("TemplateName_DEBUG", cut_last(special.path, ".").after),
            id_field("ObjectID", object_id),
            flag_property("bReadOnly"),
            flag_property("bInPlay"),
            END_OF_STRUCT,
            int32_bytes(0),
        ]
    )
    item = KitObject(
        class_name=ABILITY_CLASS,
        native_size=ABILITY_SIZE,
        object_id=object_id,
        data=data,
    )

    return NewObject(item=item, object_id=object_id, data=data)


def _owner(history: bytes, wanted: WantedHand, special: SpecialCard) -> ObjectId:
    if special.belongs_to_the_mission:
        return battle_of(history, wanted.deck)

    return fighters(history, wanted.deck)[special.fighter]


def _with_piles(
    history: bytes, wanted: WantedHand, numbers: Mapping[ObjectId, ObjectId]
) -> bytes:
    fields = {
        field: _ids_bytes(
            field,
            [
                numbers.get(card.object_id, card.object_id)
                for card in wanted.cards_in(pile)
            ],
        )
        for pile, field in PILE_FIELDS.items()
        if pile in wanted.changed_piles
    }
    if numbers:
        deck = latest_fields(history, DECK_CLASS)[wanted.deck].values
        known = [found.number for found in ids_in(deck.get(TEMPORARY_FIELD, b""))]
        fields[TEMPORARY_FIELD] = _ids_bytes(
            TEMPORARY_FIELD,
            [
                *known,
                *numbers.values(),
            ],
        )

    version = newest_versions(history, (DECK_CLASS,))[wanted.deck]

    return applied(history, field_edits(history, version, fields))


def with_hand(history: bytes, wanted: BattleHand) -> bytes:
    if wanted is NO_BATTLE or wanted.change_count == 0:
        return history

    valued = with_values(history, wanted.values, wanted.deck)
    combined = with_combos(valued, wanted.changed_combos)
    if not wanted.changed_piles:
        return combined

    return _with_cards(combined, wanted)


def _with_cards(history: bytes, wanted: WantedHand) -> bytes:
    if not wanted.added:
        return _with_piles(history, wanted, {})

    place = placement(history)
    numbers = {
        card.object_id: ObjectId(place.next_id.number + number)
        for number, card in enumerate(wanted.added)
    }
    new = [
        _new_ability(
            card.special,
            numbers[card.object_id],
            _owner(history, wanted, card.special),
        )
        for card in wanted.added
    ]

    return _with_piles(
        applied(history, added_object_edits(history, place, new)), wanted, numbers
    )
