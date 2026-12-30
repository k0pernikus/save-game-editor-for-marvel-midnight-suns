from collections.abc import Collection

from savegame_editor.containers.kits import HeroName, Kit, KitObject
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.decks.card_catalogue import read_cards
from savegame_editor.unreal_format.byte_reader import (
    Reader,
    int32_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.property_tags import find_property, properties

END_OF_OBJECT = string_bytes("None") + int32_bytes(0)


def assert_only_heroes_of(actual_kits: list[Kit], team: Collection[HeroName]) -> None:
    listed = {hero for kit in actual_kits for hero in kit.heroes.values()}
    others = {
        "HULK",
        "SRLW",
        "WLVR",
        "CPTA",
        "SPDR",
    }
    cards = {
        name
        for kit in actual_kits
        for item in kit.objects
        for name in others
        if f"Ability_HR_{name}_".encode() in item.data
    }
    assert (listed - set(team), cards) == (set(), set())


def assert_contents_vary(actual_kits: list[Kit]) -> None:
    contents = {tuple(item.data for item in kit.objects) for kit in actual_kits}
    assert len(contents) == len(actual_kits), "two containers hold the same"


def assert_readable_to_the_end(actual_kit: Kit) -> None:
    unread = [
        item.class_name
        for item in actual_kit.objects
        if not item.data[
            list(properties(item.data, 0, numbered=True))[-1].end :
        ].startswith(END_OF_OBJECT)
    ]
    assert not unread, f"sizes do not fit the contents of {unread}"


def _required_heroes(kit: Kit) -> list[str]:
    operations = [
        item.data
        for item in kit.objects
        if item.class_name.endswith("GameState_HeroOp")
    ]
    slots = [
        (data, find_property(data, "GeneratedJobSlots", 0, numbered=True))
        for data in operations
    ]
    found = [
        ids_in(data[slot.value_offset : slot.end])[-1].number for data, slot in slots
    ]

    return [kit.heroes[number] if number > 0 else "anyone" for number in found]


def assert_operations_ask_for(actual_kit: Kit, expected_heroes: list[str]) -> None:
    actual = _required_heroes(actual_kit)
    assert actual == expected_heroes, f"operations ask for {actual}"


def _options(card: KitObject) -> list[str]:
    found = find_property(card.data, "TrainingTacticalModOptions", 0, numbered=True)
    reader = Reader(card.data, found.value_offset)

    return [reader.object_path() for _ in range(reader.int32())]


def _applied(card: KitObject) -> list[str]:
    return [
        Reader(card.data, found.value_offset).object_path()
        for found in properties(card.data, 0, numbered=True)
        if found.name == "TrainingTacticalMod"
    ]


def _fitting(item: KitObject) -> set[str]:
    granted = find_property(item.data, "GrantedAbilities", 0, numbered=True)
    abilities = item.data[granted.value_offset : granted.end]

    return {
        modification.path
        for card in read_cards()
        if string_bytes(card.ability) in abilities
        for modification in card.modifications
    }


def assert_only_fitting_modifications(actual_kits: list[Kit]) -> None:
    cards = [card for kit in actual_kits for card in kit.objects[1:]]
    wrong = {
        option
        for card in cards
        for option in (*_options(card), *_applied(card))
        if option not in _fitting(card)
    }
    assert not wrong, f"modifications that do not fit their card: {wrong}"
