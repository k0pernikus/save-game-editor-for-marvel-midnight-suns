from collections.abc import Mapping

from savegame_editor.containers.added_objects import (
    added_object_edits,
    owner_field,
    placement,
)
from savegame_editor.containers.equipped_gear import collection_fields, slot_entry
from savegame_editor.containers.hero_maps import (
    EMPTY_MAP,
    EQUIPPED_FIELD,
    SLOTS,
    hero_maps,
)
from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import PLAYER, ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import (
    ObjectVersion,
    latest_fields,
)
from savegame_editor.containers.roster import PLAYER_CLASS, roster_ids
from savegame_editor.decks.owned_decks import GEAR_CLASS
from savegame_editor.hunter_gear.collars import TEMPLATE_FIELD, new_collar
from savegame_editor.hunter_gear.gear_catalogue import (
    GEAR_SLOTS,
    GearSlot,
    HunterGear,
    read_hunter_gear,
)
from savegame_editor.hunter_gear.wanted_gear import WantedGear
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.unreal_format.byte_reader import Reader, path_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    changed_map_in,
    map_bytes,
    with_entries,
)


def gear_slot_key(slot: GearSlot) -> bytes:
    name = f"EquipmentSlot_HR_HNTR_{slot}"

    return path_bytes(f"{SLOTS}/{name}.{name}")


def _owned(history: bytes) -> Mapping[AssetPath, ObjectId]:
    known = {gear.path for gear in read_hunter_gear()}
    numbers = {
        AssetPath(Reader(fields.values[TEMPLATE_FIELD], 0).object_path()): number
        for number, fields in latest_fields(history, GEAR_CLASS).items()
        if TEMPLATE_FIELD in fields.values and "bRemoved" not in fields.values
    }

    return {path: number for path, number in numbers.items() if path in known}


def _worn(
    history: bytes, owned: Mapping[AssetPath, ObjectId]
) -> Mapping[GearSlot, HunterGear]:
    hunter = roster_ids(history)[PLAYER]
    maps = hero_maps(history, EQUIPPED_FIELD)
    slots = maps.get(hunter, EMPTY_MAP)
    gear = {
        owned[known.path]: known for known in read_hunter_gear() if known.path in owned
    }
    worn: dict[GearSlot, HunterGear] = {}
    for slot in GEAR_SLOTS.values():
        for found in ids_in(slots.entries.get(gear_slot_key(slot), b""))[:1]:
            if found.number in gear:
                worn[slot] = gear[found.number]

    return worn


def owned_hunter_gear(history: bytes) -> WantedGear:
    owned = _owned(history)
    worn = _worn(history, owned)

    return WantedGear(owned=owned, recorded=worn, current=worn)


def _numbers(wanted: WantedGear, next_id: int) -> Mapping[AssetPath, ObjectId]:
    return {
        **wanted.owned,
        **{
            gear.path: ObjectId(next_id + place)
            for place, gear in enumerate(wanted.gained)
        },
    }


def _slot_fields(
    history: bytes,
    hero: ObjectVersion,
    wanted: WantedGear,
    numbers: Mapping[AssetPath, ObjectId],
) -> Mapping[str, bytes]:
    if not wanted.changed:
        return {}

    slots = {
        gear_slot_key(change.after.slot): slot_entry(
            numbers[change.after.path], change.after.path
        )
        for change in wanted.changed
    }
    worn = changed_map_in(history, hero.fields, EQUIPPED_FIELD, BY_PATH)

    return {
        EQUIPPED_FIELD: map_bytes(EQUIPPED_FIELD, with_entries(worn, slots)),
    }


def _placed_edits(
    history: bytes, wanted: WantedGear, numbers: Mapping[AssetPath, ObjectId]
) -> list[Edit]:
    versions = newest_versions(history, (PLAYER_CLASS, GEAR_CLASS, INVENTORY_CLASS))
    hunter = roster_ids(history)[PLAYER]
    collection = placement(history).inventory_id
    hero, inventory = versions[hunter], versions[collection]
    left = {
        numbers[change.before.path]: change.before.path for change in wanted.changed
    }
    joined = [
        numbers[change.after.path]
        for change in wanted.changed
        if change.after.path in wanted.owned
    ]
    stored = {
        numbers[gear.path]: gear.path
        for gear in wanted.gained
        if gear not in wanted.current.values()
    }
    owners = dict.fromkeys(left, collection) | dict.fromkeys(joined, hunter)
    edits = [
        *field_edits(history, hero, _slot_fields(history, hero, wanted, numbers)),
        *field_edits(
            history,
            inventory,
            collection_fields(history, inventory, left | stored, joined),
        ),
    ]
    for number, owner in owners.items():
        edits += field_edits(
            history,
            versions[number],
            {
                "OwnerID": owner_field(owner),
            },
        )

    return edits


def with_hunter_gear(history: bytes, wanted: WantedGear) -> bytes:
    if wanted.change_count == 0:
        return history

    place = placement(history)
    hunter = roster_ids(history)[PLAYER]
    numbers = _numbers(wanted, place.next_id.number)
    worn = wanted.current.values()
    new = [
        new_collar(
            gear.path,
            numbers[gear.path],
            hunter if gear in worn else place.inventory_id,
        )
        for gear in wanted.gained
    ]
    grown = history
    if new:
        grown = applied(history, added_object_edits(history, place, new))

    return applied(grown, _placed_edits(grown, wanted, numbers))
