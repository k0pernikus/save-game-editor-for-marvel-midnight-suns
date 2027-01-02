from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from functools import lru_cache

from savegame_editor.containers.hero_maps import (
    EMPTY_MAP,
    EQUIPPED_FIELD,
    FOUND_FIELD,
    OWNED,
    SLOTS,
    hero_maps,
)
from savegame_editor.containers.kits import CARETAKER, ObjectId
from savegame_editor.containers.listed_objects import ListedObject, listed_objects
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.containers.roster import hero_ids
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.inventory.object_table import REMEMBERED_TABLES
from savegame_editor.resources.combat_items import ITEMS_BY_ASSET
from savegame_editor.unreal_format.byte_reader import path_bytes
from savegame_editor.unreal_format.changed_map import ChangedMap

GEAR_CLASS = "/Script/CodaGame.GameState_Gear"
CARRIED_ITEMS = 3


@dataclass(frozen=True, slots=True)
class OwnedItem:
    asset: AssetPath
    listed: ListedObject


@dataclass(frozen=True, slots=True)
class ItemAmounts:
    stored: Mapping[AssetPath, int]
    carried: Mapping[AssetPath, int]
    found: frozenset[AssetPath]


@lru_cache(maxsize=REMEMBERED_TABLES)
def _kinds(history: bytes) -> Mapping[ObjectId, AssetPath]:
    paths = {asset: path_bytes(asset) for asset in ITEMS_BY_ASSET}

    return {
        number: asset
        for number, fields in latest_fields(history, GEAR_CLASS).items()
        for asset, path in paths.items()
        if path in fields.values["GrantedAbilities"]
    }


def _stored(history: bytes, kinds: Mapping[ObjectId, AssetPath]) -> list[OwnedItem]:
    return [
        OwnedItem(asset=kinds[listed.entry.object_id], listed=listed)
        for listed in listed_objects(history, (GEAR_CLASS,))
        if listed.entry.object_id in kinds
    ]


def stored_items(history: bytes) -> list[OwnedItem]:
    return _stored(history, _kinds(history))


def _of_the_caretaker(history: bytes, field: str) -> ChangedMap:
    heroes = hero_ids(history)
    if CARETAKER not in heroes:
        return EMPTY_MAP

    return hero_maps(history, field).get(heroes[CARETAKER], EMPTY_MAP)


def _slot(place: int) -> bytes:
    slot = f"EquipmentSlot_Item{place + 1}"

    return path_bytes(f"{SLOTS}/{slot}.{slot}")


def _carried_ids(slots: ChangedMap) -> Iterable[ObjectId]:
    keys = [_slot(place) for place in range(CARRIED_ITEMS)]

    return [
        found.number
        for key in keys
        if key in slots.entries
        for found in ids_in(slots.entries[key])
    ]


def carried_gear(history: bytes) -> Mapping[ObjectId, AssetPath]:
    kinds = _kinds(history)

    return {
        number: kinds[number]
        for number in _carried_ids(_of_the_caretaker(history, EQUIPPED_FIELD))
        if number in kinds
    }


def found_items(history: bytes) -> frozenset[AssetPath]:
    entries = _of_the_caretaker(history, FOUND_FIELD).entries

    return frozenset(
        asset
        for asset in ITEMS_BY_ASSET
        if OWNED in entries.get(path_bytes(asset), b"")
    )


def item_amounts(history: bytes) -> ItemAmounts:
    kinds = _kinds(history)
    stored = Counter(item.asset for item in _stored(history, kinds))
    carried = Counter(
        kinds[number]
        for number in _carried_ids(_of_the_caretaker(history, EQUIPPED_FIELD))
        if number in kinds
    )

    return ItemAmounts(
        stored=stored,
        carried=carried,
        found=found_items(history) | stored.keys() | carried.keys(),
    )
