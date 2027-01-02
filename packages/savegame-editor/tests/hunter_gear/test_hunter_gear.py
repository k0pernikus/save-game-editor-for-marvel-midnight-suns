import pytest
from small_history import (
    COLLECTION,
    END_OF_OBJECT,
    FIRST_INVENTORY,
    HUNTER,
    NEXT_ID,
    SmallObject,
    id_field,
    results,
    stored,
)

from savegame_editor.containers.equipped_gear import slot_entry
from savegame_editor.containers.hero_maps import EQUIPPED_FIELD
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.listed_objects import listed_objects
from savegame_editor.containers.object_ids import id_property, ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.containers.roster import PLAYER_CLASS
from savegame_editor.decks.owned_decks import GEAR_CLASS
from savegame_editor.hunter_gear.collars import new_collar
from savegame_editor.hunter_gear.gear_catalogue import HunterGear, read_hunter_gear
from savegame_editor.hunter_gear.gear_edits import (
    gear_slot_key,
    owned_hunter_gear,
    with_hunter_gear,
)
from savegame_editor.hunter_gear.wanted_gear import (
    WantedGear,
    offered_gear,
    with_every_collar,
    with_worn_gear,
)
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_ID,
    BY_PATH,
    ChangedMap,
    map_bytes,
)

WORN = ObjectId(10)
SPARE = ObjectId(11)


def _gear(title: str) -> HunterGear:
    return next(gear for gear in read_hunter_gear() if gear.title == title)


OBSIDIAN = _gear("Obsidian Collar")
UNITY = _gear("Unity Collar")
IVORY = _gear("Ivory Collar")


def _collar(gear: HunterGear, number: ObjectId, owner: ObjectId) -> SmallObject:
    return SmallObject(GEAR_CLASS, -1, new_collar(gear.path, number, owner).data)


def _history() -> bytes:
    listed = ChangedMap(
        shape=BY_ID,
        entries={
            id_property(SPARE): path_bytes(UNITY.path),
        },
    )
    worn = ChangedMap(
        shape=BY_PATH,
        entries={
            gear_slot_key("Collar"): slot_entry(WORN, OBSIDIAN.path),
        },
    )

    return stored(
        [
            SmallObject(
                "/Script/TurnBasedCore.GameStateHistory",
                -1,
                id_field("NextObjectID", NEXT_ID) + END_OF_OBJECT,
            ),
            SmallObject(
                "/Script/TurnBasedCore.GameStateFrame",
                -1,
                results(
                    {
                        COLLECTION: FIRST_INVENTORY,
                    }
                )
                + END_OF_OBJECT,
            ),
            SmallObject(
                INVENTORY_CLASS,
                -1,
                id_field("ObjectID", COLLECTION)
                + map_bytes("ObjectSet", listed)
                + END_OF_OBJECT,
            ),
            SmallObject(
                PLAYER_CLASS,
                -1,
                id_field("ObjectID", HUNTER)
                + map_bytes(EQUIPPED_FIELD, worn)
                + END_OF_OBJECT,
            ),
            _collar(OBSIDIAN, WORN, HUNTER),
            _collar(UNITY, SPARE, COLLECTION),
        ]
    )


def _owners(history: bytes) -> dict[int, int]:
    return {
        number: ids_in(fields.values["OwnerID"])[0].number
        for number, fields in latest_fields(history, GEAR_CLASS).items()
    }


def assert_worn(history: bytes, gear: HunterGear, owned: int) -> None:
    now = owned_hunter_gear(history)
    assert (now.current["Collar"].title, len(now.owned)) == (gear.title, owned)


def _titles(wanted: WantedGear, *, is_unearned_offered: bool) -> list[str]:
    offered = offered_gear(wanted, "Collar", is_unearned_offered=is_unearned_offered)

    return [gear.title for gear in offered]


@pytest.mark.unit
def test_a_collar_not_earned_yet_is_only_offered_when_asked_for() -> None:
    opened = owned_hunter_gear(_history())

    assert _titles(opened, is_unearned_offered=False) == [
        "Obsidian Collar",
        "Unity Collar",
    ]
    assert "Ivory Collar" in _titles(opened, is_unearned_offered=True)


@pytest.mark.unit
def test_a_picked_collar_stays_offered_after_the_others_are_hidden_again() -> None:
    picked = with_worn_gear(owned_hunter_gear(_history()), IVORY)

    assert "Ivory Collar" in _titles(picked, is_unearned_offered=False)


@pytest.mark.unit
def test_two_collars_of_the_save_trade_places() -> None:
    history = _history()
    wanted = with_worn_gear(owned_hunter_gear(history), UNITY)

    edited = with_hunter_gear(history, wanted)

    assert_worn(edited, UNITY, owned=2)
    assert _owners(edited) == {
        WORN: COLLECTION,
        SPARE: HUNTER,
    }


@pytest.mark.unit
def test_a_new_collar_is_added_and_worn() -> None:
    history = _history()
    wanted = with_worn_gear(owned_hunter_gear(history), IVORY)

    edited = with_hunter_gear(history, wanted)

    assert_worn(edited, IVORY, owned=3)
    assert _owners(edited) == {
        WORN: COLLECTION,
        SPARE: COLLECTION,
        NEXT_ID: HUNTER,
    }


@pytest.mark.unit
def test_unlocking_every_collar_leaves_the_worn_one_on() -> None:
    history = _history()

    edited = with_hunter_gear(history, with_every_collar(owned_hunter_gear(history)))

    assert_worn(edited, OBSIDIAN, owned=6)
    assert set(_owners(edited).values()) == {
        HUNTER,
        COLLECTION,
    }
    assert len(listed_objects(edited, (GEAR_CLASS,))) == len(_owners(edited)) - 1


@pytest.mark.unit
def test_one_of_the_unlocked_collars_can_be_worn_right_away() -> None:
    history = _history()
    every = with_every_collar(owned_hunter_gear(history))

    edited = with_hunter_gear(history, with_worn_gear(every, IVORY))

    assert_worn(edited, IVORY, owned=6)
    assert list(_owners(edited).values()).count(HUNTER) == 1


@pytest.mark.unit
def test_going_back_to_the_worn_collar_changes_nothing() -> None:
    opened = owned_hunter_gear(_history())

    assert with_worn_gear(with_worn_gear(opened, UNITY), OBSIDIAN).changed == ()
