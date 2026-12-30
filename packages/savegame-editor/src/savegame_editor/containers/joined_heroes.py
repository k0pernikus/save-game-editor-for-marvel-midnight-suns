from collections.abc import Mapping

from savegame_editor.containers.kits import ObjectId
from savegame_editor.containers.object_versions import latest_fields
from savegame_editor.unreal_format.byte_reader import string_bytes

HERO_CLASS = "/Script/CodaGame.GameState_CodaCharacter"
BLOCKED = string_bytes("Quest.Flag.Character.RequestBlocked")
LIFE_AT_THE_ABBEY = {
    "CardPacksOpened",
    "DaysUntilRestrictedActivitiesAvailable",
    "TopicList",
}


def has_joined(fields: Mapping[str, bytes]) -> bool:
    is_blocked = BLOCKED in fields.get("BehaviorQuestTags", b"")
    lives_at_the_abbey = not LIFE_AT_THE_ABBEY.isdisjoint(fields)

    return lives_at_the_abbey or not is_blocked


def joined_heroes(history: bytes) -> frozenset[ObjectId]:
    heroes = latest_fields(history, HERO_CLASS)

    return frozenset(
        hero for hero, fields in heroes.items() if has_joined(fields.values)
    )
