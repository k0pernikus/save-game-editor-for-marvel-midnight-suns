from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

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
UPRIGHT = 0.622
SMALL = 0.704
WIDE = 1.392
ROOMS: Mapping[str, RoomTitle] = {
    "Strategy_HuntersRoom": "Hunter's Quarters",
    "Strategy_CommonRoom": "Common Room",
    "Strategy_WarRoom": "War Room",
    "Strategy_Library": "Library",
    "Strategy_CaretakersRoom": "Caretaker's Room",
    "Strategy_Barracks": "Barracks",
}
SMALL_FRAME_ACTOR = "BP_PhotoFrame_"
FRAME_ACTORS = (
    "BP_Frame_",
    SMALL_FRAME_ACTOR,
)
PORTRAIT = "_Portrait_"
WIDE_DESPITE_ITS_NAME = "BP_Frame_Portrait_08_2"
NOTHING = AssetPath("None")
SHAPES: Mapping[float, str] = {
    UPRIGHT: "upright",
    SMALL: "small and upright",
    WIDE: "wide",
}


@dataclass(frozen=True, slots=True)
class FramePlace:
    room: RoomTitle
    actor: str


@dataclass(frozen=True, slots=True)
class FoundFrame:
    object_id: ObjectId
    room: RoomTitle
    aspect: float
    picture: Picture
    comes_with: ComesWith = ALWAYS_THERE


def _frame_places(path: ActorPath) -> Iterable[FramePlace]:
    level = cut_last(path.level, ".").after
    actor = cut_last(path.actor, ".").after
    if level in ROOMS and actor.startswith(FRAME_ACTORS):
        yield FramePlace(room=ROOMS[level], actor=actor)


def _picture(fields: Mapping[str, bytes]) -> AssetPath:
    if PICTURE_FIELD not in fields:
        return NOTHING

    return AssetPath(Reader(fields[PICTURE_FIELD], 0).object_path())


def _aspect(place: FramePlace) -> float:
    if place.actor.startswith(SMALL_FRAME_ACTOR):
        return SMALL

    if PORTRAIT in place.actor and place.actor != WIDE_DESPITE_ITS_NAME:
        return UPRIGHT

    return WIDE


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
                    aspect=_aspect(place),
                    picture=pictures[picture],
                )


def _frames_to_come(history: bytes) -> Iterable[FoundFrame]:
    for spot in upgrade_places(history):
        if not spot.created:
            for place in _frame_places(spot.actors[0]):
                yield FoundFrame(
                    object_id=spot.object_id,
                    room=place.room,
                    aspect=_aspect(place),
                    picture=EMPTY,
                    comes_with=spot.supported[0],
                )


def _labeled(found: Iterable[FoundFrame]) -> Iterable[Frame]:
    counts: Counter[RoomTitle] = Counter()
    for frame in found:
        counts[frame.room] += 1
        yield Frame(
            object_id=frame.object_id,
            room=frame.room,
            label=f"Frame {counts[frame.room]}, {SHAPES[frame.aspect]}",
            aspect=frame.aspect,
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
