from collections.abc import Mapping
from dataclasses import dataclass, field, replace

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.upgrade_catalogue import (
    ColoredPiece,
    RoomColor,
    Upgrade,
    UpgradeRoom,
)

OWN_ROOM: UpgradeRoom = "Hunter's Quarters"


@dataclass(frozen=True, slots=True)
class WantedUpgrades:
    available: tuple[Upgrade, ...] = ()
    built: frozenset[AssetPath] = frozenset()
    added: frozenset[AssetPath] = frozenset()
    researched: frozenset[AssetPath] = frozenset()
    recorded_colors: Mapping[ColoredPiece, RoomColor] = field(default_factory=dict)
    colors: Mapping[ColoredPiece, RoomColor] = field(default_factory=dict)

    @property
    def added_upgrades(self) -> tuple[Upgrade, ...]:
        return tuple(
            upgrade for upgrade in self.available if upgrade.path in self.added
        )

    @property
    def changed_colors(self) -> tuple[RoomColor, ...]:
        return tuple(
            color
            for piece, color in self.colors.items()
            if self.recorded_colors[piece] != color
        )

    @property
    def change_count(self) -> int:
        return len(self.added) + len(self.changed_colors)


def upgrades_of(wanted: WantedUpgrades, room: UpgradeRoom) -> tuple[Upgrade, ...]:
    return tuple(upgrade for upgrade in wanted.available if upgrade.room == room)


def is_ticked(wanted: WantedUpgrades, upgrade: Upgrade) -> bool:
    return upgrade.path in wanted.built | wanted.added


def _with_what_it_needs(wanted: WantedUpgrades, path: AssetPath) -> set[AssetPath]:
    found = {
        path,
    }
    for upgrade in wanted.available:
        if upgrade.path == path:
            for needed in upgrade.needs:
                found |= _with_what_it_needs(wanted, needed)

    return found


def with_upgrade(wanted: WantedUpgrades, path: AssetPath) -> WantedUpgrades:
    needed = _with_what_it_needs(wanted, path)

    return replace(wanted, added=(wanted.added | needed) - wanted.built)


def without_upgrade(wanted: WantedUpgrades, path: AssetPath) -> WantedUpgrades:
    dropped = {
        upgrade.path
        for upgrade in wanted.available
        if path in _with_what_it_needs(wanted, upgrade.path)
    }

    return replace(wanted, added=wanted.added - dropped)


def is_available(wanted: WantedUpgrades, upgrade: Upgrade) -> bool:
    return upgrade.room == OWN_ROOM or upgrade.path in wanted.researched | wanted.built


def missing_research(wanted: WantedUpgrades) -> int:
    return sum(not is_available(wanted, upgrade) for upgrade in wanted.available)


def with_available_upgrades_of(
    wanted: WantedUpgrades, room: UpgradeRoom
) -> WantedUpgrades:
    within_reach = {
        upgrade.path for upgrade in wanted.available if is_available(wanted, upgrade)
    }
    paths = {
        upgrade.path
        for upgrade in upgrades_of(wanted, room)
        if within_reach.issuperset(_with_what_it_needs(wanted, upgrade.path))
    }

    return replace(wanted, added=(wanted.added | paths) - wanted.built)


def with_color(wanted: WantedUpgrades, color: RoomColor) -> WantedUpgrades:
    return replace(
        wanted,
        colors={
            **wanted.colors,
            color.piece: color,
        },
    )
