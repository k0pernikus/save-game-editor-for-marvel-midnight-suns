from savegame_editor.containers.added_objects import (
    NewObject,
    added_object_edits,
    placement,
)
from savegame_editor.containers.history_edits import Edit, applied
from savegame_editor.containers.kits import KitObject, ObjectId
from savegame_editor.containers.object_fields import field_edits, newest_versions
from savegame_editor.containers.object_ids import id_property
from savegame_editor.room_upgrades.built_upgrades import (
    CREATED_FIELD,
    PLACE_CLASS,
    PLACE_OF_A_FRAME,
    UpgradePlace,
    upgrade_places,
)
from savegame_editor.room_upgrades.upgrade_catalogue import read_upgrades
from savegame_editor.room_upgrades.wanted_upgrades import WantedUpgrades
from savegame_editor.unreal_format.byte_reader import int32_bytes
from savegame_editor.unreal_format.changed_map import END_OF_STRUCT
from savegame_editor.unreal_format.property_bytes import (
    actor_property,
    flag_property,
    struct_property,
    structs_property,
)

FRAME_CLASS = "/Script/CodaGame.GameState_CollectableSlot"
FRAME_SIZE = 224
FRAMES = "Frames"


def _empty_frame(place: UpgradePlace, object_id: ObjectId) -> bytes:
    actor = place.actors[0]

    return b"".join(
        [
            actor_property(PLACE_OF_A_FRAME, actor.level, actor.actor),
            struct_property("ObjectID", "StateObjectID", id_property(object_id)),
            flag_property("bReadOnly"),
            flag_property("bInPlay"),
            END_OF_STRUCT,
            int32_bytes(0),
        ]
    )


def _places_without_their_frame(
    history: bytes, wanted: WantedUpgrades
) -> list[UpgradePlace]:
    with_a_frame = {
        upgrade.path
        for upgrade in read_upgrades().upgrades
        if upgrade.group == FRAMES and upgrade.path in wanted.added
    }

    return [
        place
        for place in upgrade_places(history)
        if not place.created and not with_a_frame.isdisjoint(place.supported)
    ]


def with_new_frames(history: bytes, wanted: WantedUpgrades) -> bytes:
    places = _places_without_their_frame(history, wanted)
    if not places:
        return history

    where = placement(history)
    versions = newest_versions(history, (PLACE_CLASS,))
    new: list[NewObject] = []
    links: list[Edit] = []
    for number, place in enumerate(places):
        object_id = ObjectId(where.next_id.number + number)
        data = _empty_frame(place, object_id)
        item = KitObject(
            class_name=FRAME_CLASS,
            native_size=FRAME_SIZE,
            object_id=object_id,
            data=data,
        )
        new.append(NewObject(item=item, object_id=object_id, data=data))
        link = structs_property(
            CREATED_FIELD,
            "StateObjectID",
            [
                id_property(object_id),
            ],
        )
        links += field_edits(
            history,
            versions[place.object_id],
            {
                CREATED_FIELD: link,
            },
        )

    return applied(
        history,
        [
            *added_object_edits(history, where, new),
            *links,
        ],
    )
