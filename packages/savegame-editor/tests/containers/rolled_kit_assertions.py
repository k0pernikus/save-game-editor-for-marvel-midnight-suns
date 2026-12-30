from collections.abc import Collection

from savegame_editor.containers.kits import HeroName, Kit
from savegame_editor.containers.loot import read_loot
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.unreal_format.byte_reader import int32_bytes, string_bytes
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


def assert_operations_ask_for(
    actual_kits: list[Kit], expected_heroes: Collection[str]
) -> None:
    actual = {hero for kit in actual_kits for hero in _required_heroes(kit)}
    assert actual == set(expected_heroes), f"operations ask for {actual}"


def assert_operations_take_place_in(
    actual_kits: list[Kit], expected_regions: Collection[str]
) -> None:
    contents = b"".join(item.data for kit in actual_kits for item in kit.objects)
    actual = {
        operation.region
        for operation in read_loot().operations
        if operation.path.encode() in contents
    }
    assert actual == set(expected_regions), f"operations take place in {actual}"
