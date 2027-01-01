from collections.abc import Mapping

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.object_fields import (
    field_edits,
    newest_versions,
    removal_edits,
)
from savegame_editor.containers.object_versions import object_versions
from savegame_editor.containers.purchases import with_paid_pieces
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.built_upgrades import (
    COLOR_FIELD,
    PLACE_CLASS,
    RESEARCH_LEVEL,
    SHOWN_FIELD,
    UpgradePlace,
    piece_of,
    upgrade_places,
)
from savegame_editor.room_upgrades.new_frames import with_new_frames
from savegame_editor.room_upgrades.research_projects import with_finished_projects
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.unreal_format.property_bytes import object_property


def _is_touched(place: UpgradePlace, wanted: WantedUpgrades) -> bool:
    changed = wanted.added | wanted.removed

    return not changed.isdisjoint(place.supported)


def _shown(place: UpgradePlace, wanted: WantedUpgrades) -> list[AssetPath]:
    return [path for path in place.supported if path in wanted.standing]


def _emptied(history: bytes, wanted: WantedUpgrades) -> bytes:
    empty = {
        place.object_id
        for place in upgrade_places(history)
        if _is_touched(place, wanted) and not _shown(place, wanted)
    }
    versions = [
        version
        for version in object_versions(history, (PLACE_CLASS,))
        if version.object_id in empty
    ]

    return applied(history, removal_edits(history, versions, SHOWN_FIELD))


def _place_fields(place: UpgradePlace, wanted: WantedUpgrades) -> Mapping[str, bytes]:
    fields: dict[str, bytes] = {}
    shown = _shown(place, wanted)
    if shown and _is_touched(place, wanted):
        fields[SHOWN_FIELD] = object_property(SHOWN_FIELD, shown[-1])

    pieces = set(piece_of(place))
    for color in wanted.changed_colors:
        if color.piece in pieces:
            fields[COLOR_FIELD] = object_property(COLOR_FIELD, color.path)

    return fields


def _new_entries(wanted: WantedUpgrades) -> Mapping[AssetPath, int]:
    upgrades = wanted.added_upgrades
    paths = [
        *(upgrade.path for upgrade in upgrades),
        *(upgrade.unlock for upgrade in upgrades),
        *(research.unlock for research in wanted.finished_research),
        *(color.path for color in wanted.changed_colors),
    ]
    entries = dict.fromkeys(paths, 1) | dict.fromkeys(wanted.removed, 0)
    if wanted.is_level_changed:
        entries[RESEARCH_LEVEL] = wanted.level

    return entries


def with_upgrades(history: bytes, wanted: WantedUpgrades) -> bytes:
    if wanted.change_count == 0:
        return history

    paid = with_paid_pieces(
        with_amounts(history, _new_entries(wanted)),
        [color.path for color in wanted.changed_colors],
    )
    names = frozenset(research.name for research in wanted.finished_research)
    stocked = _emptied(with_finished_projects(paid, names), wanted)
    versions = newest_versions(stocked, (PLACE_CLASS,))
    edits: list[Edit] = []
    for place in upgrade_places(stocked):
        edits += field_edits(
            stocked, versions[place.object_id], _place_fields(place, wanted)
        )

    return with_new_frames(applied(stocked, edits), wanted)
