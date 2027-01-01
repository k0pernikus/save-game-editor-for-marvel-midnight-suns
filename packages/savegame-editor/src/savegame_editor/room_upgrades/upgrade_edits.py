from collections.abc import Mapping

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.purchases import with_paid_pieces
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.room_upgrades.built_upgrades import (
    COLOR_FIELD,
    PLACE_CLASS,
    SHOWN_FIELD,
    UpgradePlace,
    piece_of,
    upgrade_places,
)
from savegame_editor.room_upgrades.new_frames import with_new_frames
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.unreal_format.property_bytes import object_property


def _place_fields(place: UpgradePlace, wanted: WantedUpgrades) -> Mapping[str, bytes]:
    fields: dict[str, bytes] = {}
    if not wanted.added.isdisjoint(place.supported):
        owned = wanted.built | wanted.added
        shown = [path for path in place.supported if path in owned][-1]
        fields[SHOWN_FIELD] = object_property(SHOWN_FIELD, shown)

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
        *(color.path for color in wanted.changed_colors),
    ]

    return dict.fromkeys(paths, 1)


def with_upgrades(history: bytes, wanted: WantedUpgrades) -> bytes:
    if wanted.change_count == 0:
        return history

    stocked = with_paid_pieces(
        with_amounts(history, _new_entries(wanted)),
        [color.path for color in wanted.changed_colors],
    )
    versions = newest_versions(stocked, (PLACE_CLASS,))
    edits: list[Edit] = []
    for place in upgrade_places(stocked):
        edits += field_edits(
            stocked, versions[place.object_id], _place_fields(place, wanted)
        )

    return with_new_frames(applied(stocked, edits), wanted)
