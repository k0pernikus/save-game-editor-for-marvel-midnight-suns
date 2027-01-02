from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from savegame_editor.containers.kits import ObjectId
from savegame_editor.hunter_gear.gear_catalogue import (
    GearSlot,
    HunterGear,
    read_hunter_gear,
)
from savegame_editor.inventory.asset_path import AssetPath


@dataclass(frozen=True, slots=True)
class ChangedGear:
    before: HunterGear
    after: HunterGear


@dataclass(frozen=True, slots=True)
class WantedGear:
    owned: Mapping[AssetPath, ObjectId] = field(default_factory=dict)
    recorded: Mapping[GearSlot, HunterGear] = field(default_factory=dict)
    current: Mapping[GearSlot, HunterGear] = field(default_factory=dict)

    @property
    def changed(self) -> tuple[ChangedGear, ...]:
        return tuple(
            ChangedGear(before=self.recorded[slot], after=gear)
            for slot, gear in self.current.items()
            if self.recorded[slot] != gear
        )

    def is_earned(self, gear: HunterGear) -> bool:
        return gear.path in self.owned

    @property
    def has_unearned_collars(self) -> bool:
        return any(
            gear.slot == "Collar" and not self.is_earned(gear)
            for gear in read_hunter_gear()
        )


def offered_gear(
    wanted: WantedGear, slot: GearSlot, *, is_unearned_offered: bool
) -> tuple[HunterGear, ...]:
    known = [gear for gear in read_hunter_gear() if gear.slot == slot]
    if is_unearned_offered and slot == "Collar":
        return tuple(known)

    worn = wanted.current[slot]

    return tuple(gear for gear in known if wanted.is_earned(gear) or gear == worn)


def with_worn_gear(wanted: WantedGear, gear: HunterGear) -> WantedGear:
    return replace(
        wanted,
        current={
            **wanted.current,
            gear.slot: gear,
        },
    )
