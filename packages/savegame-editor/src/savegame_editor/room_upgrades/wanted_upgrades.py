from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Final

from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.research_catalogue import Project, Research
from savegame_editor.room_upgrades.upgrade_catalogue import (
    ColoredPiece,
    RoomColor,
    Upgrade,
    UpgradeRoom,
)

OWN_ROOM: Final = "Hunter's Quarters"


@dataclass(frozen=True, slots=True)
class WantedUpgrades:
    available: tuple[Upgrade, ...] = ()
    built: frozenset[AssetPath] = frozenset()
    added: frozenset[AssetPath] = frozenset()
    removed: frozenset[AssetPath] = frozenset()
    researched: frozenset[AssetPath] = frozenset()
    projects: tuple[Project, ...] = ()
    picked_research: frozenset[str] = frozenset()
    recorded_level: int = 0
    level: int = 0
    recorded_colors: Mapping[ColoredPiece, RoomColor] = field(default_factory=dict)
    colors: Mapping[ColoredPiece, RoomColor] = field(default_factory=dict)

    @property
    def added_upgrades(self) -> tuple[Upgrade, ...]:
        return tuple(
            upgrade for upgrade in self.available if upgrade.path in self.added
        )

    @property
    def removed_upgrades(self) -> tuple[Upgrade, ...]:
        return tuple(
            upgrade for upgrade in self.available if upgrade.path in self.removed
        )

    @property
    def standing(self) -> frozenset[AssetPath]:
        return (self.built - self.removed) | self.added

    @property
    def finished_research(self) -> tuple[Research, ...]:
        needed = {upgrade.unlock for upgrade in self.added_upgrades}
        open_research = [
            project.research for project in self.projects if project.can_be_finished
        ]

        return tuple(
            research
            for research in open_research
            if research.name in self.picked_research or research.unlock in needed
        )

    @property
    def is_level_changed(self) -> bool:
        return self.level != self.recorded_level

    @property
    def changed_colors(self) -> tuple[RoomColor, ...]:
        return tuple(
            color
            for piece, color in self.colors.items()
            if self.recorded_colors[piece] != color
        )

    @property
    def change_count(self) -> int:
        rooms = len(self.added) + len(self.removed) + len(self.changed_colors)

        return rooms + len(self.finished_research) + self.is_level_changed


def upgrades_of(wanted: WantedUpgrades, room: UpgradeRoom) -> tuple[Upgrade, ...]:
    return tuple(upgrade for upgrade in wanted.available if upgrade.room == room)


def is_ticked(wanted: WantedUpgrades, upgrade: Upgrade) -> bool:
    return upgrade.path in wanted.standing


def _with_what_it_needs(wanted: WantedUpgrades, path: AssetPath) -> set[AssetPath]:
    found = {
        path,
    }
    for upgrade in wanted.available:
        if upgrade.path == path:
            for needed in upgrade.needs:
                found |= _with_what_it_needs(wanted, needed)

    return found


def _with_standing(wanted: WantedUpgrades, paths: set[AssetPath]) -> WantedUpgrades:
    return replace(
        wanted,
        added=(wanted.added | paths) - wanted.built,
        removed=wanted.removed - paths,
    )


def with_upgrade(wanted: WantedUpgrades, path: AssetPath) -> WantedUpgrades:
    return _with_standing(wanted, _with_what_it_needs(wanted, path))


def without_upgrade(wanted: WantedUpgrades, path: AssetPath) -> WantedUpgrades:
    dropped = {
        upgrade.path
        for upgrade in wanted.available
        if path in _with_what_it_needs(wanted, upgrade.path)
    }

    removable = {
        upgrade.path for upgrade in wanted.available if upgrade.room != OWN_ROOM
    }

    return replace(
        wanted,
        added=wanted.added - dropped,
        removed=wanted.removed | (wanted.built & dropped & removable),
    )


def is_finished(wanted: WantedUpgrades, project: Project) -> bool:
    return project.state == "finished" or project.research in wanted.finished_research


def with_research(wanted: WantedUpgrades, research: Research) -> WantedUpgrades:
    return replace(
        wanted,
        picked_research=wanted.picked_research
        | {
            research.name,
        },
    )


def without_research(wanted: WantedUpgrades, research: Research) -> WantedUpgrades:
    for upgrade in wanted.added_upgrades:
        if upgrade.unlock == research.unlock:
            wanted = without_upgrade(wanted, upgrade.path)

    return replace(
        wanted,
        picked_research=wanted.picked_research
        - {
            research.name,
        },
    )


def with_research_level(wanted: WantedUpgrades, level: int) -> WantedUpgrades:
    return replace(wanted, level=level)


def is_available(wanted: WantedUpgrades, upgrade: Upgrade) -> bool:
    picked = {
        research.unlock
        for research in wanted.finished_research
        if research.name in wanted.picked_research
    }
    is_researched = upgrade.path in wanted.researched | wanted.built

    return upgrade.room == OWN_ROOM or is_researched or upgrade.unlock in picked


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

    return _with_standing(wanted, paths)


def with_color(wanted: WantedUpgrades, color: RoomColor) -> WantedUpgrades:
    return replace(
        wanted,
        colors={
            **wanted.colors,
            color.piece: color,
        },
    )
