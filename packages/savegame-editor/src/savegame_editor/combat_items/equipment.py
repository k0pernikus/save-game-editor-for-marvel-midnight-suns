from collections.abc import Mapping
from dataclasses import dataclass, replace

from savegame_editor.battle.combo_edits import ABILITY_CLASS
from savegame_editor.combat_items.item_edits import item_like_the_example, rarity_path
from savegame_editor.combat_items.owned_items import (
    GEAR_CLASS,
    carried_gear,
    item_amounts,
)
from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.resources.combat_items import ITEMS, ITEMS_BY_ASSET, CombatItem
from savegame_editor.unreal_format.property_bytes import name_property, object_property
from savegame_editor.unreal_format.property_tags import properties

KIND_FIELDS = frozenset(
    {
        "GrantedAbilities",
        "Rarity",
        "SalvageResources",
    }
)


@dataclass(frozen=True, slots=True)
class EquippedItem:
    gear: ObjectId
    asset: AssetPath

    @property
    def label(self) -> str:
        return ITEMS_BY_ASSET[self.asset].resource.label


@dataclass(frozen=True, slots=True)
class WantedEquipment:
    recorded: tuple[EquippedItem, ...] = ()
    current: tuple[EquippedItem, ...] = ()
    offered: tuple[CombatItem, ...] = ()

    @property
    def changed(self) -> tuple[EquippedItem, ...]:
        return tuple(item for item in self.current if item not in self.recorded)


def owned_equipment(history: bytes) -> WantedEquipment:
    equipped = tuple(
        EquippedItem(gear=gear, asset=asset)
        for gear, asset in carried_gear(history).items()
    )
    found = item_amounts(history).found

    return WantedEquipment(
        recorded=equipped,
        current=equipped,
        offered=tuple(
            sorted(
                (item for item in ITEMS if item.resource.asset in found),
                key=lambda item: item.resource.label,
            )
        ),
    )


def with_equipped(
    wanted: WantedEquipment, place: int, asset: AssetPath
) -> WantedEquipment:
    return replace(
        wanted,
        current=tuple(
            replace(item, asset=asset) if number == place else item
            for number, item in enumerate(wanted.current)
        ),
    )


def _gear_fields(item: CombatItem) -> Mapping[str, bytes]:
    data = item_like_the_example(item).data
    fields: dict[str, bytes] = {}
    start = 0
    for found in properties(data, 0, numbered=True):
        if found.name in KIND_FIELDS:
            fields[found.name] = data[start : found.end]

        start = found.end

    return fields


def _ability_fields(item: CombatItem) -> Mapping[str, bytes]:
    asset = item.resource.asset

    return {
        "AbilityRarity": object_property("AbilityRarity", rarity_path(item.rarity)),
        "MyTemplate": object_property("MyTemplate", asset),
        "TemplateName_DEBUG": name_property(
            "TemplateName_DEBUG", cut_last(asset, ".").after
        ),
    }


def _abilities_of(history: bytes, gear: ObjectId) -> tuple[ObjectId, ...]:
    return tuple(
        number
        for number, fields in latest_fields(history, ABILITY_CLASS).items()
        for source in ids_in(fields.values.get("SourceObjectID", b""))
        if source.number == gear and "bRemoved" not in fields.values
    )


def with_equipment(history: bytes, wanted: WantedEquipment) -> bytes:
    if not wanted.changed:
        return history

    versions = newest_versions(history, (GEAR_CLASS, ABILITY_CLASS))
    edits: list[Edit] = []
    for equipped in wanted.changed:
        item = ITEMS_BY_ASSET[equipped.asset]
        edits += field_edits(history, versions[equipped.gear], _gear_fields(item))
        for ability in _abilities_of(history, equipped.gear):
            edits += field_edits(history, versions[ability], _ability_fields(item))

    return applied(history, edits)
