from collections.abc import Mapping

from savegame_editor.containers.joined_heroes import HERO_CLASS
from savegame_editor.containers.kits import PLAYER, HeroName, ObjectId
from savegame_editor.containers.object_versions import (
    LatestFields,
    latest_fields,
    object_versions,
)
from savegame_editor.containers.roster import PLAYER_CLASS, roster_ids
from savegame_editor.hero_stats.stat_rules import (
    NO_BALANCE,
    STATS,
    Balance,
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


def owned_stats(history: bytes) -> tuple[HeroStats, ...]:
    bonuses = _bonuses(history)
    fields = {
        **latest_fields(history, HERO_CLASS),
        **latest_fields(history, PLAYER_CLASS),
    }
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
        )
        for hero, number in roster_ids(history).items()
        if hero in known and number in bonuses
    )
