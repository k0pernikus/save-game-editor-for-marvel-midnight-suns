from collections import Counter
from collections.abc import Collection, Mapping

from savegame_editor.combat_items.owned_items import found_items, stored_items
from savegame_editor.containers.added_objects import (
    ListedGroup,
    NewObject,
    placement,
    with_listed_groups,
)
from savegame_editor.containers.hero_maps import FOUND, FOUND_FIELD
from savegame_editor.containers.history_edits import applied
from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import CARETAKER, KitObject, ObjectId, read_kit
from savegame_editor.containers.listed_objects import without_objects
from savegame_editor.containers.nested_text import with_text
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import ids_in, with_ids
from savegame_editor.containers.roster import hero_ids
from savegame_editor.inventory.asset_path import AssetPath, asset_in
from savegame_editor.inventory.object_table import InventoryError
from savegame_editor.resources.combat_items import (
    ITEMS_BY_ASSET,
    CombatItem,
    Essence,
    Rarity,
    Salvage,
)
from savegame_editor.resources.currencies import FOLDER as CURRENCIES
from savegame_editor.unreal_format.byte_reader import (
    INT32_SIZE,
    int32_bytes,
    path_bytes,
    string_bytes,
)
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    changed_map_in,
    map_bytes,
    with_entries,
)

GEAR = asset_in("/Game/Coda/Templates/Items/Gear/CombatItems", asset="Gear_CombatItem")
RARITIES = "/Game/Coda/Templates/Items/Rarities"
EXAMPLE = next(
    item
    for item in ITEMS_BY_ASSET.values()
    if item.resource.name == "armor-piercing-charm"
)


def _currency(essence: Essence) -> str:
    return asset_in(CURRENCIES, asset=f"Currency_Crafting_{essence}")


def rarity_path(rarity: Rarity) -> str:
    return asset_in(RARITIES, asset=f"Rarity{rarity}")


def _salvage_entry(salvage: Salvage, amount: int) -> bytes:
    without_subpath = bytes(2 * INT32_SIZE)

    return b"".join(
        [
            string_bytes(_currency(salvage.essence)),
            without_subpath,
            int32_bytes(amount),
        ]
    )


def item_like_the_example(item: CombatItem) -> KitObject:
    example = read_kit("Gear_CombatItem", "savegame_editor.combat_items").objects[0]
    recorded = _salvage_entry(EXAMPLE.salvage, EXAMPLE.salvage.amount)
    if example.data.count(recorded) != 1:
        raise InventoryError("the combat item of the editor is damaged")

    data = example.data.replace(
        recorded, _salvage_entry(EXAMPLE.salvage, item.salvage.amount)
    )
    texts = {
        _currency(EXAMPLE.salvage.essence): _currency(item.salvage.essence),
        EXAMPLE.resource.asset: item.resource.asset,
        rarity_path(EXAMPLE.rarity): rarity_path(item.rarity),
    }
    for old, new in texts.items():
        data = data if old == new else with_text(data, old, new)

    return KitObject(
        class_name=example.class_name,
        native_size=example.native_size,
        object_id=example.object_id,
        data=data,
    )


def _new_item(asset: AssetPath, object_id: ObjectId, owner: ObjectId) -> ListedGroup:
    item = item_like_the_example(ITEMS_BY_ASSET[asset])
    others = {found.number for found in ids_in(item.data) if found.number > 0}
    new_ids = dict.fromkeys(others, owner) | {
        item.object_id: object_id,
    }

    return ListedGroup(
        template=GEAR,
        objects=(
            NewObject(
                item=item, object_id=object_id, data=with_ids(item.data, new_ids)
            ),
        ),
    )


def _with_new_items(history: bytes, assets: Collection[AssetPath]) -> bytes:
    if not assets:
        return history

    place = placement(history)

    return with_listed_groups(
        history,
        place,
        [
            _new_item(
                asset, ObjectId(place.next_id.number + number), place.inventory_id
            )
            for number, asset in enumerate(assets)
        ],
    )


def _with_found(history: bytes, assets: Collection[AssetPath]) -> bytes:
    unfound = set(assets) - found_items(history)
    if not unfound:
        return history

    heroes = hero_ids(history)
    if CARETAKER not in heroes:
        raise InventoryError("this save is too early in the game for new combat items")

    caretaker = newest_versions(history, (HERO_CLASS,))[heroes[CARETAKER]]
    found = with_entries(
        changed_map_in(history, caretaker.fields, FOUND_FIELD, BY_PATH),
        {path_bytes(asset): FOUND for asset in sorted(unfound)},
    )

    return applied(
        history,
        field_edits(
            history,
            caretaker,
            {
                FOUND_FIELD: map_bytes(FOUND_FIELD, found),
            },
        ),
    )


def with_item_totals(history: bytes, wanted: Mapping[AssetPath, int]) -> bytes:
    if not wanted:
        return history

    stored = stored_items(history)
    unwanted = [
        item.listed
        for asset, total in wanted.items()
        for item in [owned for owned in stored if owned.asset == asset][total:]
    ]
    have = Counter(item.asset for item in stored)
    missing = [
        asset for asset, total in wanted.items() for _ in range(total - have[asset])
    ]
    lowered = without_objects(history, unwanted)

    return _with_found(_with_new_items(lowered, missing), missing)
