from collections.abc import Mapping

from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_versions import object_versions
from savegame_editor.containers.roster import PLAYER_CLASS
from savegame_editor.unreal_format.changed_map import (
    BY_PATH,
    END_OF_STRUCT,
    ChangedMap,
    followed_by,
    read_changed_map,
)
from savegame_editor.unreal_format.property_bytes import flag_property, number_property

EQUIPPED_FIELD = "EquippedItemMap"
FOUND_FIELD = "AbilityDataMap"
SLOTS = "/Game/Coda/Templates/Items/EquipmentSlots"
OWNED = flag_property("bOwned")
FOUND = b"".join(
    [
        flag_property("bRevealed"),
        OWNED,
        number_property("CurrentMasteryXP", 0),
        number_property("CurrentMasteryLevel", 1),
        number_property("NumTimesTrainingModApplied", 0),
        END_OF_STRUCT,
    ]
)
EMPTY_MAP = ChangedMap(shape=BY_PATH)


def hero_maps(history: bytes, name: str) -> Mapping[ObjectId, ChangedMap]:
    maps: dict[ObjectId, ChangedMap] = {}
    for version in object_versions(history, (HERO_CLASS, PLAYER_CLASS)):
        for found in version.fields:
            if found.name == name:
                earlier = maps.get(version.object_id, EMPTY_MAP)
                later = read_changed_map(history, found, BY_PATH)
                maps[version.object_id] = followed_by(earlier, later)

    return maps
