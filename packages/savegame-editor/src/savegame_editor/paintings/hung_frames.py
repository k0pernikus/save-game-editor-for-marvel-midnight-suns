from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from struct import pack

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.foundation.text_cut import cut_last
from savegame_editor.inventory.amounts import current_amounts
from savegame_editor.inventory.asset_path import AssetPath
from savegame_editor.paintings.gallery import (
    ALWAYS_THERE,
    EMPTY,
    ComesWith,
    Frame,
    Picture,
    RoomTitle,
    WantedGallery,
    opened_gallery,
)
from savegame_editor.resources.paintings import read_paintings
from savegame_editor.room_upgrades.built_upgrades import (
    PLACE_OF_A_FRAME,
    upgrade_places,
)
from savegame_editor.room_upgrades.new_frames import FRAME_CLASS
from savegame_editor.unreal_format.byte_reader import ActorPath, Reader

PICTURE_FIELD = "PlacedItem"
SCALE_FIELD = "Scale"
UPRIGHT_SCALE = 0.85
ROOMS: Mapping[str, RoomTitle] = {
    "Strategy_HuntersRoom": "Hunter's Quarters",
    "Strategy_CommonRoom": "Common Room",
    "Strategy_WarRoom": "War Room",
    "Strategy_Library": "Library",
    "Strategy_CaretakersRoom": "Caretaker's Room",
    "Strategy_Barracks": "Barracks",
}
FRAME_ACTOR = "BP_Frame_"
NOTHING = AssetPath("None")


@dataclass(frozen=True, slots=True)
class FramePlace:
    room: RoomTitle
    actor: str


@dataclass(frozen=True, slots=True)
class FoundFrame:
    object_id: ObjectId
    room: RoomTitle
    is_upright: bool
    picture: Picture
    comes_with: ComesWith = ALWAYS_THERE


def _frame_places(path: ActorPath) -> Iterable[FramePlace]:
    level = cut_last(path.level, ".").after
    actor = cut_last(path.actor, ".").after
    if level in ROOMS and actor.startswith(FRAME_ACTOR):
        yield FramePlace(room=ROOMS[level], actor=actor)


def _picture(fields: Mapping[str, bytes]) -> AssetPath:
    if PICTURE_FIELD not in fields:
        return NOTHING

    return AssetPath(Reader(fields[PICTURE_FIELD], 0).object_path())


def _is_upright(fields: Mapping[str, bytes], actor: str) -> bool:
    if SCALE_FIELD in fields:
        return fields[SCALE_FIELD] == pack("<f", UPRIGHT_SCALE)

    return "_Portrait_" in actor


def _found_frames(history: bytes) -> Iterable[FoundFrame]:
    pictures: dict[AssetPath, Picture] = {
        painting.resource.asset: painting for painting in read_paintings()
    }
    pictures[NOTHING] = EMPTY
    for object_id, fields in latest_fields(history, FRAME_CLASS).items():
        picture = _picture(fields.values)
        reader = Reader(fields.values[PLACE_OF_A_FRAME], 0)
        for place in _frame_places(reader.actor_path()):
            if picture in pictures:
                yield FoundFrame(
                    object_id=object_id,
                    room=place.room,
                    is_upright=_is_upright(fields.values, place.actor),
                    picture=pictures[picture],
                )


def _frames_to_come(history: bytes) -> Iterable[FoundFrame]:
    for spot in upgrade_places(history):
        if not spot.created:
            for place in _frame_places(spot.actors[0]):
                yield FoundFrame(
                    object_id=spot.object_id,
                    room=place.room,
                    is_upright=_is_upright({}, place.actor),
                    picture=EMPTY,
                    comes_with=spot.supported[0],
                )


def _labeled(found: Iterable[FoundFrame]) -> Iterable[Frame]:
    counts: Counter[RoomTitle] = Counter()
    for frame in found:
        counts[frame.room] += 1
        shape = "upright" if frame.is_upright else "wide"
        yield Frame(
            object_id=frame.object_id,
            room=frame.room,
            label=f"Frame {counts[frame.room]}, {shape}",
            is_upright=frame.is_upright,
            picture=frame.picture,
            comes_with=frame.comes_with,
        )


def owned_gallery(history: bytes) -> WantedGallery:
    amounts = current_amounts(history)
    stored = {
        painting.name: amounts[painting.resource.asset].value
        for painting in read_paintings()
        if painting.resource.asset in amounts
    }

    found = [
        *_found_frames(history),
        *_frames_to_come(history),
    ]

    return opened_gallery(stored, tuple(_labeled(found)))
