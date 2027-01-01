from collections.abc import Mapping

from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.inventory.amounts import with_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.paintings.gallery import (
    EMPTY,
    Frame,
    Picture,
    WantedGallery,
    changed_stock,
)
from savegame_editor.paintings.hung_frames import (
    NOTHING,
    PICTURE_FIELD,
    SCALE_FIELD,
)
from savegame_editor.resources.paintings import read_paintings
from savegame_editor.room_upgrades.built_upgrades import upgrade_places
from savegame_editor.room_upgrades.new_frames import FRAME_CLASS
from savegame_editor.unreal_format.property_bytes import (
    float_property,
    object_property,
)

UNSCALED = 1.0


def _path(picture: Picture) -> AssetPath:
    if picture is EMPTY:
        return NOTHING

    return picture.resource.asset


def _scale(frame: Frame) -> float:
    picture = frame.picture
    if picture is EMPTY or picture.is_upright != frame.is_upright:
        return UNSCALED

    return frame.aspect / picture.aspect


def _hung_fields(frame: Frame) -> Mapping[str, bytes]:
    return {
        PICTURE_FIELD: object_property(PICTURE_FIELD, _path(frame.picture)),
        SCALE_FIELD: float_property(SCALE_FIELD, _scale(frame)),
    }


def _created_frames(history: bytes) -> Mapping[ObjectId, ObjectId]:
    return {
        place.object_id: place.created[0]
        for place in upgrade_places(history)
        if place.created
    }


def with_gallery(history: bytes, wanted: WantedGallery) -> bytes:
    if wanted.change_count == 0:
        return history

    stock = changed_stock(wanted)
    stocked = with_amounts(
        history,
        {
            painting.resource.asset: stock[painting.name]
            for painting in read_paintings()
            if painting.name in stock
        },
    )
    versions = newest_versions(stocked, (FRAME_CLASS,))
    created = _created_frames(stocked)
    edits: list[Edit] = []
    for frame in wanted.changed_frames:
        number = created.get(frame.object_id, frame.object_id)
        edits += field_edits(stocked, versions[number], _hung_fields(frame))

    return applied(stocked, edits)
