from collections.abc import Mapping
from dataclasses import dataclass

import pytest
from small_history import END_OF_OBJECT, SmallObject, id_field, stored

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.inventory.inventory_versions import INVENTORY_CLASS
from savegame_editor.paintings.gallery import hung, with_painting
from savegame_editor.paintings.gallery_edits import with_gallery
from savegame_editor.paintings.hung_frames import owned_gallery
from savegame_editor.resources.paintings import read_paintings
from savegame_editor.room_upgrades.new_frames import FRAME_CLASS
from savegame_editor.unreal_format.byte_reader import int32_bytes, path_bytes
from savegame_editor.unreal_format.property_bytes import actor_property, map_property

LEVEL = "/Game/Coda/Maps/Strategy/Strategy_WarRoom.Strategy_WarRoom"
FERRYMAN = next(known for known in read_paintings() if known.title == "The Ferryman")


@dataclass(frozen=True, slots=True)
class StoredFrame:
    number: int
    actor: str


def _history(*frames: StoredFrame) -> bytes:
    amounts = path_bytes(FERRYMAN.resource.asset) + int32_bytes(1)
    inventory = map_property(
        "TemplateSet",
        "ObjectProperty",
        "IntProperty",
        int32_bytes(0) + int32_bytes(1) + amounts,
    )

    return stored(
        [
            SmallObject(
                INVENTORY_CLASS, -1, inventory + id_field("ObjectID", 1) + END_OF_OBJECT
            ),
            *[
                SmallObject(
                    FRAME_CLASS,
                    -1,
                    actor_property(
                        "TemplateActor", LEVEL, f"PersistentLevel.{frame.actor}"
                    )
                    + id_field("ObjectID", frame.number)
                    + END_OF_OBJECT,
                )
                for frame in frames
            ],
        ]
    )


def assert_shapes(history: bytes, shapes: Mapping[int, str]) -> None:
    read = {
        frame.object_id: "upright" if frame.is_upright else "wide"
        for frame in owned_gallery(history).frames
    }
    assert read == shapes


@pytest.mark.unit
def test_the_game_names_the_shape_of_every_frame_but_one() -> None:
    history = _history(
        StoredFrame(number=5, actor="BP_Frame_Portrait_6"),
        StoredFrame(number=6, actor="BP_Frame_Portrait_08_2"),
        StoredFrame(number=7, actor="BP_Frame_Landscape_2"),
        StoredFrame(number=8, actor="BP_PhotoFrame_03_6_ChildActorComponent_0"),
    )

    assert_shapes(
        history,
        {
            5: "upright",
            6: "wide",
            7: "wide",
            8: "upright",
        },
    )


@pytest.mark.unit
@pytest.mark.parametrize(
    ("actor", "title", "scale"),
    [
        ("BP_Frame_Portrait_2", "The Ferryman", "33b3593f"),
        ("BP_Frame_Landscape_2", "Sleep", "b152823f"),
    ],
)
def test_a_painting_is_scaled_like_the_game_does(
    actor: str, title: str, scale: str
) -> None:
    painting = next(known for known in read_paintings() if known.title == title)
    history = _history(StoredFrame(number=8, actor=actor))
    ticked = with_painting(owned_gallery(history), painting.name)

    edited = with_gallery(history, hung(ticked, ObjectId(8), painting))

    frame = latest_fields(edited, FRAME_CLASS)[ObjectId(8)]
    assert frame.values["Scale"].hex() == scale
