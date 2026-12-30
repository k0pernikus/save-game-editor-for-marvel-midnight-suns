from collections.abc import Mapping

from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.object_ids import ids_in
from savegame_editor.containers.object_versions import (
    LatestFields,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import PLAYER_CLASS, roster_ids
from savegame_editor.hero_stats.combat_bonuses import (
    WITHOUT_BONUS,
    CombatBonus,
    combat_bonus_at,
)
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    NO_FRIENDSHIP,
    STATS,
    Balance,
    Friendship,
    HeroStats,
    StatName,
    read_tables,
)
from savegame_editor.unreal_format.byte_reader import Reader, int32_bytes, name_bytes
from savegame_editor.unreal_format.changed_map import (
    BY_CHOICE,
    ChangedMap,
    followed_by,
    read_changed_map,
)

BONUS_FIELD = "StatRewards"
LEVEL_FIELD = "CharacterLevel"
EXPERIENCE_FIELD = "TotalCharacterLevelXP"
BALANCE_FIELD = "BalanceValue"
COMBAT_BONUS_FIELD = "CombatBonus"
FRIENDSHIP_CLASS = "/Script/CodaGame.GameState_CharacterFriendshipData"
FRIENDSHIP_LEVEL_FIELD = "FriendLevelIndex"
FRIENDSHIP_POINTS_FIELD = "FriendshipXP"
PRESTIGE_FIELD = "PrestigeFriendLevel"
BALANCE_CLASS = "/Script/CodaGame.GameState_HunterBalance"


def bonus_key(name: StatName) -> bytes:
    return name_bytes(f"ECharStatType::{name}")


def _bonuses(history: bytes) -> Mapping[ObjectId, ChangedMap]:
    bonuses: dict[ObjectId, ChangedMap] = {}
    for version in object_versions(history, (HERO_CLASS, PLAYER_CLASS)):
        for found in version.fields:
            if found.name == BONUS_FIELD:
                earlier = bonuses.get(version.object_id, ChangedMap(shape=BY_CHOICE))
                later = read_changed_map(history, found, BY_CHOICE)
                bonuses[version.object_id] = followed_by(earlier, later)

    return bonuses


def _number(fields: LatestFields, name: str, start: int) -> int:
    return Reader(fields.values.get(name, int32_bytes(start)), 0).int32()


def _balance(history: bytes, hero: HeroName) -> Balance | NO_BALANCE:
    if hero != PLAYER:
        return NO_BALANCE

    found = latest_fields(history, BALANCE_CLASS)
    if len(found) != 1:
        return NO_BALANCE

    (object_id,) = found
    value = _number(found[object_id], BALANCE_FIELD, start=0)

    return Balance(object_id=object_id, value=value)


def _friendship(
    hero: LatestFields, known: Mapping[ObjectId, LatestFields]
) -> Friendship | NO_FRIENDSHIP:
    linked = ids_in(hero.values.get("FriendDataID", b""))
    if not linked or linked[0].number not in known:
        return NO_FRIENDSHIP

    fields = known[linked[0].number]

    return Friendship(
        object_id=linked[0].number,
        level=_number(fields, FRIENDSHIP_LEVEL_FIELD, start=0),
        points=_number(fields, FRIENDSHIP_POINTS_FIELD, start=0),
        prestige=_number(fields, PRESTIGE_FIELD, start=0),
    )


def _combat_bonus(hero: LatestFields) -> CombatBonus:
    if COMBAT_BONUS_FIELD not in hero.values:
        return WITHOUT_BONUS

    return combat_bonus_at(Reader(hero.values[COMBAT_BONUS_FIELD], 0).object_path())


def owned_stats(history: bytes) -> tuple[HeroStats, ...]:
    bonuses = _bonuses(history)
    fields = {
        **latest_fields(history, HERO_CLASS),
        **latest_fields(history, PLAYER_CLASS),
    }
    friends = latest_fields(history, FRIENDSHIP_CLASS)
    known = read_tables().heroes

    return tuple(
        HeroStats(
            hero=hero,
            object_id=number,
            level=_number(fields[number], LEVEL_FIELD, start=1),
            experience=_number(fields[number], EXPERIENCE_FIELD, start=0),
            bonuses={
                stat.name: Reader(
                    bonuses[number].entries.get(bonus_key(stat.name), int32_bytes(0)),
                    0,
                ).int32()
                for stat in STATS
            },
            balance=_balance(history, hero),
            friendship=_friendship(fields[number], friends),
            combat_bonus=_combat_bonus(fields[number]),
        )
        for hero, number in roster_ids(history).items()
        if hero in known and number in bonuses
    )
